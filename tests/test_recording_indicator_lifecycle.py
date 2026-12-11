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
        assert list((tmp_path / "dasheng-audio-v1").iterdir()) == []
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
        assert path.parent.parent == tmp_path / "dasheng-audio-v1"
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
    assert list((tmp_path / "dasheng-audio-v1").iterdir()) == []


_CAPTURE_OWNER = r"""
import os
from pathlib import Path
import subprocess
import sys
import wave
import main
from permissions import RuntimeSafetyState

root, mode, ready, release, finished = sys.argv[1:]
root = Path(root)
ready, release, finished = int(ready), int(release), int(finished)
main.PROJECT_ROOT = root
main.ENV_PATH = root / "fixture-no-env"
main.runtime_safety_state = lambda: RuntimeSafetyState(False, False)
main.respond = lambda *args, **kwargs: None

def record(path):
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(64))
    return path

main.record_audio = record

if mode == "child":
    worker = '''
import os,sys
from pathlib import Path
audio,transcript,ready,release,finished=sys.argv[1:]
ready,release,finished=int(ready),int(release),int(finished)
assert Path(audio).is_file()
Path(transcript).write_text("现在几点")
os.write(ready, os.fsencode(audio))
assert os.read(release,1)==b'q'
assert Path(audio).is_file() and Path(transcript).is_file()
os.write(finished,b'done')
'''
    run_child = subprocess.run
    def run_with_fixture_fds(*args, **kwargs):
        kwargs["pass_fds"] = (*kwargs.get("pass_fds", ()), ready, release, finished)
        return run_child(*args, **kwargs)
    main.subprocess.run = run_with_fixture_fds
    main.build_whisper_command = lambda audio, _model, output: [
        sys.executable, "-c", worker, str(audio), str(output.with_suffix(".txt")),
        str(ready), str(release), str(finished),
    ]
    main.transcribe_audio = lambda audio: main._run_whisper_cli(audio, root)
else:
    def transcribe(path):
        os.write(ready, os.fsencode(path))
        os.read(release, 1)
        raise main.UnclearSpeech("合成回合")
    main.transcribe_audio = transcribe

main.run_voice_turn(main.SessionState(silent_mode=True))
"""


def _fixture_read(fd, timeout=8):
    import os
    import selectors

    with selectors.DefaultSelector() as selector:
        selector.register(fd, selectors.EVENT_READ)
        assert selector.select(timeout), "合成进程未抵达约定时点"
    return os.read(fd, 8192)


def _owned_capture_fixture(root, *, mode):
    import os
    import subprocess
    import sys
    from contextlib import contextmanager
    from pathlib import Path

    @contextmanager
    def fixture():
        ready_r, ready_w = os.pipe()
        release_r, release_w = os.pipe()
        finished_r, finished_w = os.pipe()
        worker = subprocess.Popen(
            [sys.executable, "-c", _CAPTURE_OWNER, str(root), mode,
             str(ready_w), str(release_r), str(finished_w)],
            pass_fds=(ready_w, release_r, finished_w),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for fd in (ready_w, release_r, finished_w):
            os.close(fd)
        released = False
        try:
            raw = _fixture_read(ready_r)
            assert raw
            target = Path(os.fsdecode(raw))
            assert target.is_relative_to(root) and target.name == "recording.wav"
            assert target.parent.parent.name == "dasheng-audio-v1"

            def release():
                nonlocal released
                os.write(release_w, b"q")
                released = True
                if mode == "child":
                    assert _fixture_read(finished_r) == b"done"
                    # EOF means the synthetic worker has closed every inherited FD.
                    assert _fixture_read(finished_r) == b""

            yield worker, target, release
        finally:
            if worker.poll() is None:
                worker.kill()
            worker.wait(timeout=5)
            if not released and mode == "child":
                try:
                    os.write(release_w, b"q")
                    _fixture_read(finished_r)
                    _fixture_read(finished_r)
                except (OSError, AssertionError):
                    pass
            for fd in (ready_r, release_w, finished_r):
                os.close(fd)

    return fixture()


@pytest.mark.parametrize("use_kill", [False, True])
def test_next_run_reclaims_owned_interrupted_audio_only(tmp_path, use_kill):
    old = tmp_path / "dasheng-legacy-fixture"
    old.mkdir()
    outside = old / "recording.wav"
    outside.write_bytes(b"not owned by new runtime")
    with _owned_capture_fixture(tmp_path, mode="parent") as (owner, target, _release):
        import audio_temp

        (owner.kill if use_kill else owner.terminate)()
        assert owner.wait(timeout=5) == (-9 if use_kill else -15)
        assert target.exists()
        # The next real recording workspace performs the bounded, one-time recovery.
        with audio_temp.recording_workspace(tmp_path) as new_recording:
            assert not target.parent.exists()
            assert outside.read_bytes() == b"not owned by new runtime"
            assert new_recording.parent.parent == target.parent.parent
        assert not new_recording.parent.exists()


def test_recovery_waits_for_live_whisper_lease_after_its_parent_is_killed(tmp_path):
    with _owned_capture_fixture(tmp_path, mode="child") as (owner, target, release):
        import audio_temp

        audio_temp.recover_abandoned_recordings(tmp_path)
        assert target.exists()
        owner.kill()
        assert owner.wait(timeout=5) == -9
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert target.exists()
        release()
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert not target.parent.exists()


def test_orphaned_whisper_transcript_is_reclaimed_only_after_worker_releases_lease(tmp_path):
    import audio_temp

    legacy = tmp_path / "dasheng-whisper-legacy-fixture"
    legacy.mkdir()
    unrelated = legacy / "transcript.txt"
    unrelated.write_text("not owned")
    with _owned_capture_fixture(tmp_path, mode="child") as (owner, wav, release):
        expected = wav.with_name("transcript.txt")
        # The old helper wrote outside the leased recording directory.
        generated = [path for path in [expected, *tmp_path.glob("dasheng-whisper-*/transcript.txt")]
                     if path.is_file() and path != unrelated]
        assert len(generated) == 1
        owned = generated[0]
        owner.kill()
        assert owner.wait(timeout=5) == -9
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert owned.is_file() and wav.is_file()
        release()
        with audio_temp.recording_workspace(tmp_path):
            assert not owned.exists()
            assert owned == expected
            assert not wav.parent.exists()
            assert unrelated.read_text() == "not owned"


def test_owned_whisper_transcript_is_removed_after_normal_voice_turn(tmp_path):
    with _owned_capture_fixture(tmp_path, mode="child") as (owner, wav, release):
        transcript = wav.with_name("transcript.txt")
        assert transcript.is_file()
        release()
        assert owner.wait(timeout=5) == 0
        assert not wav.parent.exists()


def test_standalone_whisper_still_uses_its_own_temp_without_claiming_input(monkeypatch, tmp_path):
    main = app_engine.main
    source = tmp_path / "external-fixture.wav"
    source.write_bytes(b"synthetic external input")
    recorded = []
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)

    def build(audio, model, output):
        assert audio == source
        recorded.append(output)
        return ["mock-whisper", str(output)]

    def run(command, **options):
        assert "pass_fds" not in options
        recorded[-1].with_suffix(".txt").write_text("合成结果")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(main, "build_whisper_command", build)
    monkeypatch.setattr(main.subprocess, "run", run)
    assert main._run_whisper_cli(source, tmp_path) == "合成结果"
    assert len(recorded) == 1 and recorded[-1].parent.name.startswith("dasheng-whisper-")
    assert not recorded[-1].parent.exists()
    assert source.read_bytes() == b"synthetic external input"


def test_recovery_does_not_follow_symlinks_or_touch_unknown_entries(tmp_path):
    import os

    external = tmp_path / "outside"
    external.mkdir()
    sentinel = external / "recording.wav"
    sentinel.write_bytes(b"not owned")
    with _owned_capture_fixture(tmp_path, mode="parent") as (owner, target, _release):
        import audio_temp

        owner.kill()
        owner.wait(timeout=5)
        private_root = target.parent.parent
        # Never traverse a symlinked take, or operate on any unrecognized payload.
        (private_root / ("take-" + "a" * 32)).symlink_to(external, target_is_directory=True)
        unknown = target.parent / "private-notes.txt"
        unknown.write_bytes(b"not app audio")
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert target.exists() and unknown.read_bytes() == b"not app audio"
        unknown.unlink()

        text_artifact = target.with_name("transcript.txt")
        text_artifact.symlink_to(sentinel)
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert target.is_file() and text_artifact.is_symlink() and sentinel.read_bytes() == b"not owned"
        text_artifact.unlink()
        os.link(sentinel, text_artifact)
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert target.is_file() and text_artifact.is_file() and sentinel.read_bytes() == b"not owned"
        text_artifact.unlink()

        target.unlink()
        target.symlink_to(sentinel)
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert target.is_symlink() and sentinel.read_bytes() == b"not owned"
        target.unlink()

        os.link(sentinel, target)
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert target.is_file() and sentinel.read_bytes() == b"not owned"
        target.unlink()

        lease = target.parent / ".lease"
        lease.unlink()
        lease.symlink_to(sentinel)
        audio_temp.recover_abandoned_recordings(tmp_path)
        assert lease.is_symlink()


def test_recovery_will_not_use_a_symlinked_private_root(tmp_path):
    import audio_temp

    elsewhere = tmp_path / "fixture-elsewhere"
    elsewhere.mkdir()
    protected = elsewhere / "keep.wav"
    protected.write_bytes(b"belongs to another directory")
    private_root = tmp_path / audio_temp.ROOT_NAME
    private_root.symlink_to(elsewhere, target_is_directory=True)

    audio_temp.recover_abandoned_recordings(tmp_path)
    with pytest.raises(OSError):
        with audio_temp.recording_workspace(tmp_path):
            pytest.fail("不能在未知目录中开始录音")
    assert list(elsewhere.iterdir()) == [protected]
    assert protected.read_bytes() == b"belongs to another directory"
