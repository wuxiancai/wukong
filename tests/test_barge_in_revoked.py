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


def test_mismatched_ticket_cannot_release_or_signal_another_process(tmp_path, monkeypatch):
    import barge_in
    from unittest.mock import Mock

    monitor = barge_in.BargeInMonitor()
    monitor._pid_path = tmp_path / "pending.pid"
    monitor._pid_path.write_text("12345\n")
    child = Mock(pid=12346)
    monitor.process = child
    other_process_signal = Mock()
    monkeypatch.setattr(barge_in.os, "kill", other_process_signal)
    with pytest.raises(barge_in.BargeInError, match="尚未确认"):
        monitor.close()
    child.wait.assert_called_once_with(timeout=0.35)
    child.terminate.assert_not_called()
    other_process_signal.assert_not_called()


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


def test_parent_reaps_the_same_real_silent_child_after_revoking_its_ticket(tmp_path, monkeypatch):
    import barge_in
    import sys
    from textwrap import dedent
    from unittest.mock import Mock

    bundle = tmp_path / "DaShengBargeIn.app"
    binary = bundle / "Contents/MacOS/dasheng-barge-in"
    binary.parent.mkdir(parents=True)
    stopped = tmp_path / "normal-exit"
    binary.write_text(
        "#!" + sys.executable + "\n" + dedent(f"""
            import fcntl, os, sys, time
            from pathlib import Path
            args = sys.argv[1:]
            ticket = Path(args[args.index("--pid-file") + 1])
            output = Path(args[args.index("--output") + 1])
            with ticket.open("r+") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                if not ticket.exists():
                    sys.exit(0)
                f.write(f"{{os.getpid()}}\\n")
            output.write_text('{{"ok":true,"status":"ready"}}\\n')
            deadline = time.monotonic() + 2
            while ticket.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            if ticket.exists():
                sys.exit(2)
            Path({str(stopped)!r}).write_text("released")
        """), encoding="utf-8",
    )
    binary.chmod(0o700)
    monkeypatch.setattr(barge_in, "PROJECT_ROOT", tmp_path)
    monitor = barge_in.BargeInMonitor(bundle, timeout=10)
    monitor.start()
    child = monitor.process
    assert child is not None
    assert monitor.wait_ready(timeout=1)
    assert monitor._pid_path is not None
    ticket = monitor._pid_path
    assert int(ticket.read_text()) == child.pid
    terminate = Mock(wraps=child.terminate)
    monkeypatch.setattr(child, "terminate", terminate)
    monitor.close()

    assert stopped.read_text() == "released"
    assert child.returncode == 0 and child.poll() == 0
    assert not ticket.exists()
    terminate.assert_not_called()


def test_direct_child_uses_existing_bounded_fallback_only_after_grace():
    import barge_in
    from unittest.mock import Mock, call

    child = Mock()
    child.wait.side_effect = [
        subprocess.TimeoutExpired("fixture", 0.35),
        subprocess.TimeoutExpired("fixture", 0.8),
        0,
    ]
    child.poll.return_value = None
    assert barge_in.BargeInMonitor._stop_and_confirm_helper(child)
    assert child.wait.call_args_list == [call(timeout=0.35), call(timeout=0.8), call(timeout=0.25)]
    child.terminate.assert_called_once()
    child.kill.assert_called_once()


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


@pytest.mark.skipif(shutil.which("swift") is None, reason="needs Swift")
def test_native_rejects_missing_launch_arguments_before_any_permission_check(tmp_path):
    source = (Path(__file__).resolve().parents[1] / "native" / "barge_in_helper.swift").read_text()
    start = source.index("        let arguments = Array(CommandLine.arguments.dropFirst())")
    end = source.index("        let session = BargeInSession", start)
    arg_start = source.index("func argumentValue(")
    arg_end = source.index("\n}", arg_start) + len("\n}")
    fixture = tmp_path / "preflight.swift"
    fixture.write_text("""
import Foundation
var outputHandle: FileHandle? = nil
enum Authorization { case authorized }
typealias SFSpeechRecognizerAuthorizationStatus = Authorization
enum SFSpeechRecognizer {
    static func authorizationStatus() -> Authorization {
        print("speech authorization checked")
        return .authorized
    }
}
enum AVCaptureDevice {
    enum Media { case audio }
    static func authorizationStatus(for _: Media) -> Authorization {
        print("microphone authorization checked")
        return .authorized
    }
}
func requestSpeechAuthorization() async -> Authorization {
    return SFSpeechRecognizer.authorizationStatus()
}
func requestMicrophoneAuthorization() async -> Bool {
    return AVCaptureDevice.authorizationStatus(for: .audio) == .authorized
}
func fail(_ code: String, _ message: String) -> Never {
    print("rejected")
    exit(2)
}
""" + source[arg_start:arg_end] + """
@MainActor
func preflight() async {
""" + source[start:end] + """
    print("input would be prepared")
}
await preflight()
""", encoding="utf-8")
    ticket = tmp_path / "ticket.pid"
    wire = tmp_path / "wire.jsonl"
    ticket.touch()
    wire.touch()
    valid = ["--authorized-only", "--output", str(wire), "--pid-file", str(ticket), "--timeout", "10"]
    invalid = (
        [],
        valid[1:],
        valid[:1] + valid[3:],
        valid[:3] + valid[5:],
        valid[:-2],
        valid[:-1] + ["inf"],
        valid[:-1] + ["-1"],
    )
    executable = tmp_path / "preflight"
    subprocess.run(["swiftc", str(fixture), "-o", str(executable)],
                   check=True, capture_output=True, text=True, timeout=40)
    for args in invalid:
        result = subprocess.run([str(executable), *args], capture_output=True, text=True, timeout=5)
        assert "authorization checked" not in result.stdout, args
        assert "input would be prepared" not in result.stdout, args
    result = subprocess.run([str(executable), *valid], capture_output=True, text=True, timeout=5)
    assert "input would be prepared" in result.stdout


@pytest.mark.parametrize("source_is_bundle", [True, False])
def test_parent_starts_the_exact_signed_helper_with_full_arguments(tmp_path, monkeypatch, source_is_bundle):
    import barge_in
    from unittest.mock import Mock

    bundle = tmp_path / "DaShengBargeIn.app"
    binary = bundle / "Contents/MacOS/dasheng-barge-in"
    binary.parent.mkdir(parents=True)
    binary.touch(mode=0o700)
    monkeypatch.setattr(barge_in, "PROJECT_ROOT", tmp_path)
    launch = Mock()
    monkeypatch.setattr(barge_in.subprocess, "Popen", launch)
    monitor = barge_in.BargeInMonitor(bundle if source_is_bundle else binary, timeout=10)
    monitor.start()

    argv = launch.call_args.args[0]
    assert argv[0] == str(binary)
    assert argv[1:] == [
        "--authorized-only", "--output", str(monitor._output_path),
        "--pid-file", str(monitor._pid_path), "--timeout", "10",
    ]
    assert monitor._pid_path is not None and monitor._pid_path.is_file()
    assert monitor._output_path is not None and monitor._output_path.is_file()
    assert monitor._pid_path.stat().st_mode & 0o777 == 0o600
    assert monitor._output_path.stat().st_mode & 0o777 == 0o600


def test_pid_registration_race_revokes_the_ticket_before_waiting_for_exit(tmp_path, monkeypatch):
    import barge_in
    from unittest.mock import Mock

    monitor = barge_in.BargeInMonitor()
    ticket = tmp_path / "pid"
    ticket.touch()
    monitor._pid_path = ticket

    def registration_locked(*_args):
        raise BlockingIOError("child is registering")

    def reap(*, timeout):
        assert not ticket.exists(), "never leave a usable ticket while waiting on an uncertain child"
        return 0

    monkeypatch.setattr(barge_in.fcntl, "flock", registration_locked)
    monitor.process = Mock(pid=12345)
    monitor.process.wait.side_effect = reap
    with pytest.raises(barge_in.BargeInError, match="尚未确认"):
        monitor.close()
