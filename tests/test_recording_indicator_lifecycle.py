from types import SimpleNamespace

import pytest

import app_engine


@pytest.mark.parametrize("failure", ["resolve", "open", "exit", "abort", "stop_recording", "confirm_execution", "cancel_confirmation"])
def test_capture_indicator_matches_stream_lifecycle(monkeypatch, tmp_path, failure):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine.commands.put(app_engine.EngineCommand("start_recording", None, {}))
    engine.commands.put(app_engine.EngineCommand(failure if failure in {"abort", "confirm_execution", "cancel_confirmation"} else "stop_recording", None, {}))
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

    monkeypatch.setattr(app_engine.main, "resolve_input_device", resolve)
    monkeypatch.setattr(app_engine.main.sd, "InputStream", Stream)
    monkeypatch.setattr(app_engine, "emit_event", observe)
    if failure in {"confirm_execution", "cancel_confirmation"}:
        monkeypatch.setattr(engine, "_use_gui_confirmation", lambda command: command.command_type == failure)
        assert engine._record_audio(tmp_path / "unused.wav") == tmp_path / "unused.wav"
        assert timeline == ["opened", True, "closed", False]
        return
    expected = {"abort": "录音已取消", "stop_recording": "没有收到麦克风音频数据"}.get(failure, failure)
    with pytest.raises((RuntimeError, app_engine.EngineAbort), match=expected):
        engine._record_audio(tmp_path / "unused.wav")
    assert timeline == ([] if failure in {"resolve", "open"} else ["opened", True, "closed", False])
