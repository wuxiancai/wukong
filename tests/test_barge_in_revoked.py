from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.mark.skipif(shutil.which("swift") is None, reason="needs Swift")
@pytest.mark.parametrize("revoke_during", ["prepare", "start"])
def test_revocation_during_macos_audio_start_does_not_leave_an_active_input(tmp_path, revoke_during):
    native = Path(__file__).resolve().parents[1] / "native" / "barge_in_helper.swift"
    source = native.read_text()
    begin = source.index("        engine.prepare()")
    end = source.index("        task = recognizer.recognitionTask", begin)
    lines = source[begin:end]
    fixture = tmp_path / "revoked.swift"
    fixture.write_text("""
    final class Fixture {
        var permitted = true
        let engine = Engine()
        struct Input {
            func removeTap(onBus: Int) { print("tap removed") }
        }
        let input = Input()
        final class Engine {
            var prepareHook: () -> Void = {}
            var startHook: () -> Void = {}
            func prepare() { prepareHook() }
            func start() throws { print("audio started"); startHook() }
            func stop() { print("audio stopped") }
        }
        func launchIsActive() -> Bool { permitted }
        func start() throws -> Bool {
            if CommandLine.arguments[1] == "prepare" {
                engine.prepareHook = { self.permitted = false }
            } else {
                engine.startHook = { self.permitted = false }
            }
    """ + lines + """
            return true
        }
    }
    print("ready=" + String(try Fixture().start()))
    """)
    output = subprocess.run(["swift", str(fixture), revoke_during], check=True, capture_output=True,
                            text=True, timeout=30)
    assert ("audio started" in output.stdout) == (revoke_during == "start")
    assert output.stdout.splitlines().count("tap removed") == 1
    assert output.stdout.splitlines().count("audio stopped") == 1
    assert "ready=false" in output.stdout


def test_exited_launchservices_wrapper_is_not_a_native_exit_confirmation(tmp_path, monkeypatch):
    import barge_in
    from unittest.mock import Mock

    monitor = barge_in.BargeInMonitor()
    monitor._pid_path = tmp_path / "pending.pid"
    monitor._pid_path.write_text("12345\n")
    wrapper = Mock()
    wrapper.poll.return_value = 0
    monitor.process = wrapper

    def same_child_still_alive(pid):
        assert pid == 12345
        assert not monitor._pid_path.exists(), "revoke before checking actual child"
        return False

    monkeypatch.setattr(monitor, "_stop_and_confirm_helper", same_child_still_alive, raising=False)
    monkeypatch.setattr(barge_in.os, "kill", Mock())
    with pytest.raises(barge_in.BargeInError, match="尚未确认"):
        monitor.close()
    wrapper.wait.assert_not_called()


def test_unknown_helper_exit_blocks_queued_and_new_capture(monkeypatch, tmp_path):
    import app_engine

    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(app_engine.main, "runtime_safety_block_reason", lambda: None)
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available",
                        lambda: pytest.fail("must not probe or open input before the helper exits"))
    engine = app_engine.HeadlessEngine()
    engine._read_runtime_safety = lambda **unused: app_engine.permissions.RuntimeSafetyState(False, False)

    def say(_text, **unused):
        engine._dispatch(app_engine.EngineCommand("start_recording", None, {}), user_recording=True)
        raise app_engine.barge_in.BargeInError("RELEASE_UNCONFIRMED", "未确认")

    monkeypatch.setattr(app_engine, "_original_speak_text", say)
    engine._speak_text("合成播报")
    assert ("state", {"value": "idle"}) not in events
    assert ("microphone_unavailable", {"code": "listener_release_unconfirmed"}) in events
    assert ("state", {"value": "paused"}) in events
    engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))
    engine._dispatch(app_engine.EngineCommand("start_recording", None, {}), user_recording=True)
    command = app_engine.EngineCommand("abort", None, {})
    engine.commands.put(command)
    with pytest.raises(app_engine.EngineAbort):
        engine._record_audio(tmp_path / "must-not-open.wav")


def test_parent_allows_current_listener_to_release_input_before_forced_exit(tmp_path, monkeypatch):
    import barge_in
    from types import SimpleNamespace

    bundle = tmp_path / "known.app"
    helper = bundle / "Contents/MacOS/dasheng-barge-in"
    helper.parent.mkdir(parents=True)
    helper.touch()
    signals = []
    clock = [1.0]

    class PidPath:
        def __call__(self, pid, buf, size):
            buf.value = str(helper).encode()
            return len(buf.value)

    monkeypatch.setattr(barge_in.ctypes, "CDLL", lambda *_: SimpleNamespace(proc_pidpath=PidPath()))
    monkeypatch.setattr(barge_in.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(barge_in.time, "sleep", lambda n: clock.__setitem__(0, clock[0] + n))

    def send(pid, signal):
        assert pid == 12345
        if signal:
            signals.append(signal)
        if clock[0] >= 1.08:
            raise ProcessLookupError()

    monkeypatch.setattr(barge_in.os, "kill", send)
    assert barge_in.BargeInMonitor(bundle)._stop_and_confirm_helper(12345)
    assert not signals, "the matching listener should be allowed to stop audio and exit on revoked ticket"


@pytest.mark.skipif(shutil.which("swift") is None, reason="needs Swift")
def test_native_ticket_cancellation_runs_graceful_cleanup_once(tmp_path):
    text = (Path(__file__).resolve().parents[1] / "native" / "barge_in_helper.swift").read_text()
    start = text.index("    func watchLaunchTicket()")
    end = text.index("    func finish(", start)
    fixture = tmp_path / "watch.swift"
    fixture.write_text("""
    import Foundation
    final class Stub {
        var finished = false
        func launchIsActive() -> Bool { false }
        func finish(detected: Bool) {
            precondition(!finished && !detected)
            finished = true
            print("closed through normal path")
        }
    """ + text[start:end] + """
    }
    let stub = Stub()
    stub.watchLaunchTicket()
    stub.watchLaunchTicket()
    """)
    result = subprocess.run(["swift", str(fixture)], check=True, capture_output=True,
                            text=True, timeout=30)
    assert result.stdout.splitlines() == ["closed through normal path"]
