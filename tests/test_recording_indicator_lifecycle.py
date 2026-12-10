from types import SimpleNamespace

import pytest

import app_engine


@pytest.mark.parametrize("failure", ["resolve", "open", "exit", "abort", "stop_recording", "confirm_execution", "cancel_confirmation",
                                    "pause", "pause_then_resume"])
def test_capture_indicator_matches_stream_lifecycle(monkeypatch, tmp_path, failure):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine.commands.put(app_engine.EngineCommand("start_recording", None, {}))
    if not failure.startswith("pause"):
        command = failure if failure in {"abort", "confirm_execution", "cancel_confirmation"} else "stop_recording"
        engine.commands.put(app_engine.EngineCommand(command, None, {}))
    timeline = []
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: None)

    def resolve(**kwargs):
        if failure == "resolve":
            raise RuntimeError("resolve")
        return SimpleNamespace(index=None)

    class Stream:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            if failure == "open":
                raise RuntimeError("open")
            timeline.append("opened")
            return self

        def __exit__(self, *args):
            timeline.append("closed")
            if failure == "exit":
                raise RuntimeError("exit")

    def observe(kind, **fields):
        if kind == "recording":
            timeline.append(fields["active"])
            if fields["active"] and failure.startswith("pause"):
                engine._dispatch(app_engine.EngineCommand("pause_microphone", None, {"seconds": 900}))
                if failure == "pause_then_resume":
                    engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))
                # 无独立暂停信号的旧引擎只能靠这个后备命令结束采集。
                engine.commands.put(app_engine.EngineCommand("stop_recording", None, {}))

    monkeypatch.setattr(app_engine.main, "resolve_input_device", resolve)
    monkeypatch.setattr(app_engine.main.sd, "InputStream", Stream)
    monkeypatch.setattr(app_engine, "emit_event", observe)
    if failure in {"confirm_execution", "cancel_confirmation"}:
        monkeypatch.setattr(engine, "_use_gui_confirmation", lambda command: command.command_type == failure)
        assert engine._record_audio(tmp_path / "unused.wav") == tmp_path / "unused.wav"
        assert timeline == ["opened", True, "closed", False]
        return
    if failure.startswith("pause"):
        with pytest.raises(app_engine.EngineAbort):
            engine._record_audio(tmp_path / "unused.wav")
        assert timeline == ["opened", True, "closed", False]
        assert not (tmp_path / "unused.wav").exists()
        return
    expected = {"abort": "录音已取消", "stop_recording": "没有收到麦克风音频数据"}.get(failure, failure)
    with pytest.raises((RuntimeError, app_engine.EngineAbort), match=expected):
        engine._record_audio(tmp_path / "unused.wav")
    assert timeline == ([] if failure in {"resolve", "open"} else ["opened", True, "closed", False])


@pytest.mark.parametrize("resume_immediately", [False, True])
def test_pause_during_stream_close_discards_buffered_audio(monkeypatch, tmp_path, resume_immediately):
    import numpy as np

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine.commands.put(app_engine.EngineCommand("start_recording", None, {}))
    engine.commands.put(app_engine.EngineCommand("stop_recording", None, {}))
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: None)
    monkeypatch.setattr(app_engine.main, "resolve_input_device", lambda **_: SimpleNamespace(index=None))
    recording_events = []

    class Stream:
        def __init__(self, *, callback, **kwargs):
            self.callback = callback

        def __enter__(self):
            self.callback(np.zeros((4, app_engine.main.CHANNELS), dtype=np.int16), 4, None, None)

        def __exit__(self, *args):
            engine._dispatch(app_engine.EngineCommand("pause_microphone", None, {"seconds": 900}))
            if resume_immediately:
                engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))

    def observe(kind, **fields):
        if kind.startswith("recording"):
            recording_events.append((kind, fields.get("active")))

    monkeypatch.setattr(app_engine.main.sd, "InputStream", Stream)
    monkeypatch.setattr(app_engine, "emit_event", observe)
    output_path = tmp_path / "must-not-write.wav"
    with pytest.raises(app_engine.EngineAbort, match="本段录音已丢弃"):
        engine._record_audio(output_path)
    assert not output_path.exists()
    assert recording_events == [("recording", True), ("recording", False)]
