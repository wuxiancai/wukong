from unittest.mock import patch

import main
from test_barge_in import FakeMonitor, FakeProcess


def test_say_receives_text_before_optional_stop_listener(tmp_path):
    program = tmp_path / "fake-tool"
    program.write_text("")
    program.chmod(0o700)
    process = FakeProcess()

    class SlowStopListener(FakeMonitor):
        def start(self):
            assert process.written == "现在是七点"
            assert process.closed, "say must be able to synthesize before listener starts"
            super().start()

        def wait_ready(self, *args, **kwargs):
            raise AssertionError("audio must never wait for the stop listener")

    with patch("main.BargeInMonitor", SlowStopListener), patch("main.subprocess.Popen", return_value=process):
        assert main.speak_text("现在是七点", say_command=program,
                               barge_in_helper=program, stop_requested=lambda: False)
    assert process.terminated
    assert SlowStopListener.instances[-1].closed


def test_stop_after_sending_text_does_not_start_listener(tmp_path):
    program = tmp_path / "fake-tool"
    program.touch(mode=0o700)
    process = FakeProcess()
    with patch("main.BargeInMonitor") as monitor, patch("main.subprocess.Popen", return_value=process):
        assert not main.speak_text("现在是七点", say_command=program, barge_in_helper=program,
                                   stop_requested=lambda: process.closed)
    monitor.assert_not_called()
    assert process.terminated


def test_bundle_helper_launches_exact_member_with_ticket_without_registration(tmp_path):
    from barge_in import BargeInMonitor

    app = tmp_path / "other build" / "DaShengBargeIn.app"
    executable = app / "Contents" / "MacOS" / "dasheng-barge-in"
    executable.parent.mkdir(parents=True)
    executable.touch(mode=0o700)
    with patch("barge_in.PROJECT_ROOT", tmp_path), patch("barge_in.subprocess.run") as register, \
            patch("barge_in.subprocess.Popen", return_value=FakeProcess()) as launched:
        monitor = BargeInMonitor(app)
        monitor.start()
        control_files = set((tmp_path / ".build").iterdir())
        monitor.close()

    register.assert_not_called()
    launched.assert_called_once()
    output, = (item for item in control_files if item.suffix == ".jsonl")
    ticket, = (item for item in control_files if item.suffix == ".pid")
    assert launched.call_args.args[0] == [
        str(executable), "--authorized-only", "--output", str(output),
        "--pid-file", str(ticket), "--timeout", "20",
    ]
    assert not list((tmp_path / ".build").iterdir())


def test_playback_can_finish_before_listener_is_ready(tmp_path):
    program = tmp_path / "fake-tool"
    program.touch(mode=0o700)
    process = FakeProcess()
    timeline = []

    class PendingStopListener(FakeMonitor):
        def poll(self):
            assert process.written
            process.returncode = 0
            timeline.append("say finished while listener pending")
            return None

        def close(self):
            timeline.append("listener revoked")
            super().close()

    with patch("main.BargeInMonitor", PendingStopListener), patch(
        "main.subprocess.Popen", return_value=process
    ) as say:
        assert not main.speak_text("现在是七点", say_command=program, barge_in_helper=program)
    say.assert_called_once()
    assert timeline == ["say finished while listener pending", "listener revoked"]


def test_cancel_between_say_launch_and_handoff_never_sends_text(tmp_path):
    program = tmp_path / "fake-tool"
    program.touch(mode=0o700)
    process = FakeProcess()
    cancelled = False

    def launch(*args, **kwargs):
        nonlocal cancelled
        cancelled = True
        return process

    with patch("main.BargeInMonitor") as monitor, patch("main.subprocess.Popen", side_effect=launch):
        assert not main.speak_text("现在是七点", say_command=program, barge_in_helper=program,
                                   stop_requested=lambda: cancelled)
    assert not process.written
    assert process.terminated
    monitor.assert_not_called()
