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


@pytest.mark.parametrize("outcome", ["normal", "asr_error", "cancel", "pause"])
def test_headless_voice_turn_removes_temporary_audio(monkeypatch, tmp_path, outcome):
    import wave

    import numpy as np

    main = app_engine.main
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path.with_name(tmp_path.name + "-events.jsonl")))

    monkeypatch.setattr(main, "_cloud_consent_override", False)
    safe = app_engine.permissions.RuntimeSafetyState(False, False)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: safe)
    monkeypatch.setattr(main, "ensure_microphone_available", lambda: None)
    monkeypatch.setattr(main, "resolve_input_device", lambda **_: SimpleNamespace(index=None))
    replies = []

    def respond(reply, *_args, **_kwargs):
        assert list(tmp_path.iterdir()) == []
        replies.append(reply)

    monkeypatch.setattr(main, "respond", respond)
    monkeypatch.setattr(main, "should_record_asr_observation", lambda *_: False)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_args, **_kwargs: None)

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: safe)
    monkeypatch.setattr(main, "record_audio", engine._record_audio)
    engine.commands.put(app_engine.EngineCommand("start_recording", None, {}))
    terminal_command = "abort" if outcome == "cancel" else "stop_recording"
    engine.commands.put(app_engine.EngineCommand(terminal_command, None, {}))

    class SyntheticStream:
        def __init__(self, *, callback, **_):
            self.callback = callback

        def __enter__(self):
            self.callback(np.zeros((4, main.CHANNELS), dtype=np.int16), 4, None, None)

        def __exit__(self, *_):
            if outcome == "pause":
                engine._dispatch(app_engine.EngineCommand("pause_microphone", None, {"seconds": 900}))

    seen = []

    def local_asr(path):
        assert path.parent.parent == tmp_path
        with wave.open(str(path), "rb") as audio:
            assert audio.getnframes() == 4
        seen.append(path)
        if outcome == "asr_error":
            raise RuntimeError("synthetic ASR failure")
        return "现在几点"

    monkeypatch.setattr(main.sd, "InputStream", SyntheticStream)
    monkeypatch.setattr(main, "transcribe_audio", local_asr)
    if outcome == "normal":
        assert main.run_voice_turn(engine._session_state)
        assert len(replies) == 1 and replies[0].startswith("现在是")
    elif outcome == "asr_error":
        with pytest.raises(RuntimeError, match="synthetic ASR failure"):
            main.run_voice_turn(engine._session_state)
    else:
        with pytest.raises(app_engine.EngineAbort):
            main.run_voice_turn(engine._session_state)

    assert len(seen) == (1 if outcome in {"normal", "asr_error"} else 0)
    assert list(tmp_path.iterdir()) == []
