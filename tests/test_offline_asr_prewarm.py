from pathlib import Path
import subprocess
import threading
import wave

import app_engine
import offline_asr_prewarm as warmup


def test_warmup_runs_a_single_silent_local_clip_and_removes_it(monkeypatch):
    checked, events = [], []
    class Child:
        def __init__(self, command, **options):
            path = Path(command[-1])
            with wave.open(str(path), "rb") as clip:
                assert (clip.getframerate(), clip.getnchannels(), clip.getsampwidth()) == (16000, 1, 2)
                assert not any(clip.readframes(clip.getnframes()))
            assert options["stdout"] == subprocess.DEVNULL
            checked.append(path)
        def wait(self, timeout):
            return 0

    monkeypatch.setattr(warmup.subprocess, "Popen", Child)
    task = warmup.OfflineASRPrewarm(lambda audio, _: ["whisper", str(audio)], lambda: True,
                                 lambda **fields: events.append(fields), idle_seconds=0)
    task.run()
    task.run()
    assert [x["phase"] for x in events] == ["started", "completed"]
    assert len(checked) == 1 and not checked[0].exists()


def test_readiness_is_checked_and_cancel_before_wait_does_not_spawn(monkeypatch):
    starts, phases = [], []
    monkeypatch.setattr(warmup.subprocess, "Popen", lambda *_a, **_k: starts.append(True))
    report = lambda **e: phases.append(e["phase"])
    skipped = warmup.OfflineASRPrewarm(lambda *_: [], lambda: False, report, idle_seconds=0)
    skipped.run()
    cancelled = warmup.OfflineASRPrewarm(lambda *_: [], lambda: True, report, idle_seconds=0)
    cancelled.cancel()
    cancelled.run()
    assert phases == ["skipped", "cancelled"] and not starts


def test_running_warmup_terminates_after_cancellation(monkeypatch):
    begun, stop, events = threading.Event(), [], []
    class Child:
        def __init__(self, *_a, **_k):
            self.ended = threading.Event()
        def wait(self, timeout):
            begun.set()
            if not self.ended.wait(timeout):
                raise subprocess.TimeoutExpired("whisper", timeout)
            return -15
        def terminate(self):
            stop.append("terminate")
            self.ended.set()

    monkeypatch.setattr(warmup.subprocess, "Popen", Child)
    task = warmup.OfflineASRPrewarm(lambda *_: ["whisper"], lambda: True,
                                 lambda **fields: events.append(fields), idle_seconds=0)
    job = threading.Thread(target=task.run)
    job.start()
    try:
        assert begun.wait(2)
        task.cancel()
    finally:
        job.join(2)
    assert not job.is_alive() and stop == ["terminate"]
    assert [x["phase"] for x in events] == ["started", "cancelled"]


def test_engine_cancels_before_dispatch_even_if_pending_user_recording(monkeypatch):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    calls = []
    class Job:
        def cancel(self):
            calls.append("cancel")
    engine._asr_prewarm = Job()
    monkeypatch.setattr(engine, "_dispatch_active", lambda cmd: calls.append(cmd.command_type) or True)
    engine._dispatch(app_engine.EngineCommand("start_recording", None, {}), user_recording=True)
    assert calls == ["cancel", "start_recording"]


def test_prewarm_is_opt_in_and_does_not_run_in_cloud_modes(monkeypatch):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.delenv("DASHENG_ASR_PREWARM", raising=False)
    monkeypatch.setattr(app_engine, "OfflineASRPrewarm",
                        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("未授权预热")))
    engine._start_asr_prewarm()
    monkeypatch.setenv("DASHENG_ASR_PREWARM", "1")
    engine._asr_settings = app_engine.models_gateway.Settings("local_repair", "fixture")
    engine._start_asr_prewarm()
    assert engine._asr_prewarm is None
