import io
import json
import shutil
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from barge_in import BargeInError, BargeInMonitor, parse_message


class FakeProcess:
    def __init__(self) -> None:
        self.stdin = self
        self.stdout = io.StringIO()
        self.stderr = io.StringIO()
        self.returncode = None
        self.terminated = False
        self.written = ""
        self.closed = False

    def write(self, text: str) -> int:
        self.written += text
        return len(text)

    def close(self) -> None:
        self.closed = True

    def poll(self):
        return self.returncode

    def terminate(self) -> None:
        self.terminated = True
        self.returncode = 0

    def kill(self) -> None:
        self.terminated = True
        self.returncode = -9

    def wait(self, timeout: float | None = None) -> int:
        return int(self.returncode or 0)


class FakeMonitor:
    instances: list["FakeMonitor"] = []

    def __init__(self, helper: Path, *, timeout: float) -> None:
        self.helper = helper
        self.timeout = timeout
        self.started = False
        self.closed = False
        self.poll_count = 0
        self.__class__.instances.append(self)

    def start(self) -> None:
        self.started = True

    def wait_ready(self) -> None:
        return None

    def poll(self) -> bool:
        self.poll_count += 1
        return True

    def close(self) -> None:
        self.closed = True


class BargeInProtocolTest(unittest.TestCase):
    def test_parses_ready_and_detected_messages(self) -> None:
        self.assertEqual(
            parse_message('{"ok":true,"status":"ready"}')["status"],
            "ready",
        )
        self.assertTrue(
            parse_message('{"ok":true,"detected":true}')["detected"]
        )

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "needs macOS Swift")
    def test_native_result_never_serializes_recognized_body(self) -> None:
        # Run the production finalizer and writer with stub audio objects only.
        source = (Path(__file__).resolve().parents[1] / "native" / "barge_in_helper.swift").read_text()
        emitter = "func emit(" + source.split("func emit(", 1)[1].split("\n\nfunc fail(", 1)[0]
        finalizer = "    func finish(" + source.split("    func finish(", 1)[1].split("\n}\n", 1)[0]
        # Accept the old signature in the fixture so red evidence is the JSON body, not a compile error.
        previous_parameter = ', phrase: "synthetic content unrelated to stop"' if "phrase:" in finalizer.split("{", 1)[0] else ""
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "finalizer.swift"
            executable = Path(directory) / "barge-finalizer-fixture"
            fixture.write_text(
                """import Foundation
var outputHandle = FileHandle.standardOutput
struct Input { func removeTap(onBus: Int) {} }
struct Engine {
    let inputNode = Input()
    func stop() {}
}
struct Request { func endAudio() {} }
struct Task { func cancel() {} }
final class Fixture {
    let engine = Engine()
    let request = Request()
    let task: Task? = Task()
    var finished = false
"""
                + finalizer
                + "\n}\n"
                + emitter
                + f'\nFixture().finish(detected: CommandLine.arguments[1] == "hit"{previous_parameter})\n',
                encoding="utf-8",
            )
            subprocess.run(["swiftc", str(fixture), "-o", str(executable)], check=True, timeout=60)
            for argument, expected in (("hit", True), ("no-hit", False)):
                with self.subTest(argument=argument):
                    result = subprocess.run([str(executable), argument], check=True,
                                            capture_output=True, text=True, timeout=10)
                    self.assertEqual(json.loads(result.stdout), {"ok": True, "detected": expected})

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "needs macOS Swift")
    def test_native_stop_matches_complete_candidate_not_words_inside_a_sentence(self) -> None:
        source = (Path(__file__).resolve().parents[1] / "native" / "barge_in_helper.swift").read_text()
        matching = "func normalizedStopText" + source.split("func normalizedStopText", 1)[1].split(
            "func argumentValue", 1
        )[0]
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "match.swift"
            executable = Path(directory) / "stop-text-fixture"
            fixture.write_text(
                "import Foundation\n"
                + matching
                + "\nfor sample in CommandLine.arguments.dropFirst() { print(requestedStop(sample)) }\n",
                encoding="utf-8",
            )
            subprocess.run(
                ["swiftc", str(fixture), "-o", str(executable)],
                check=True, capture_output=True, text=True, timeout=60,
            )
            samples = {
                "停": "true",
                "请停一下": "true",
                "不要停": "false",
                "不用停": "false",
                "别停继续说": "false",
                "停电了吗": "false",
                "取消订单怎么操作": "false",
                "刚才说停止了吗": "false",
                "暂停": "false",
            }
            result = subprocess.run(
                [str(executable), *samples], capture_output=True, text=True, check=True, timeout=10,
            )
            self.assertEqual(result.stdout.splitlines(), list(samples.values()))

    def test_permission_error_is_stable(self) -> None:
        with self.assertRaises(BargeInError) as raised:
            parse_message(
                json.dumps(
                    {
                        "ok": False,
                        "code": "MICROPHONE_PERMISSION_MISSING",
                        "message": "需要麦克风权限",
                    }
                )
            )

        self.assertEqual(
            raised.exception.code,
            "MICROPHONE_PERMISSION_MISSING",
        )

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "needs macOS Swift")
    def test_native_capture_is_gated_to_on_device(self) -> None:
        # Compile the production preflight verbatim, substituting only framework
        # state and the first site that would access the input node.
        source = (Path(__file__).resolve().parents[1] / "native" / "barge_in_helper.swift").read_text()
        preflight = source.split("    func start() throws {", 1)[1].split(
            "        let input = engine.inputNode", 1,
        )[0]
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "preflight.swift"
            executable = Path(directory) / "barge-preflight-fixture"
            fixture.write_text(
                """import Foundation
func fail(_ code: String, _ message: String) -> Never {
    print("rejected:" + code)
    exit(2)
}
struct Recognizer {
    let supportsOnDeviceRecognition: Bool
    let isAvailable = true
}
struct Request {
    enum Hint { case dictation }
    var shouldReportPartialResults = false
    var requiresOnDeviceRecognition = false
    var addsPunctuation = true
    var contextualStrings: [String] = []
    var taskHint: Hint = .dictation
}
let recognizer = Recognizer(supportsOnDeviceRecognition: CommandLine.arguments[1] == "local")
var request = Request()
func start() throws {
"""
                + preflight
                + """
    print("capture;local=" + String(request.requiresOnDeviceRecognition))
}
try start()
""",
                encoding="utf-8",
            )
            subprocess.run(["swiftc", str(fixture), "-o", str(executable)],
                           check=True, capture_output=True, text=True, timeout=30)
            unsupported = subprocess.run([str(executable), "remote-only"], capture_output=True,
                                         text=True, check=False, timeout=5)
            supported = subprocess.run([str(executable), "local"], capture_output=True,
                                       text=True, check=False, timeout=5)
        self.assertEqual((unsupported.returncode, unsupported.stdout.strip()),
                         (2, "rejected:SPEECH_ON_DEVICE_UNAVAILABLE"))
        self.assertEqual((supported.returncode, supported.stdout.strip()),
                         (0, "capture;local=true"))

    def test_close_waits_for_launched_app_even_before_ready(self) -> None:
        from unittest.mock import Mock
        import signal

        with tempfile.TemporaryDirectory() as directory:
            monitor = BargeInMonitor()
            monitor._pid_path = Path(directory) / "helper.pid"
            monitor._pid_path.write_text("901\n", encoding="utf-8")
            launcher = Mock()
            launcher.poll.return_value = None
            monitor.process = launcher
            with patch("barge_in.os.kill") as kill:
                monitor.close()

            kill.assert_called_once_with(901, signal.SIGTERM)
            launcher.wait.assert_called_once()
            launcher.terminate.assert_not_called()
            self.assertFalse((Path(directory) / "helper.pid").exists())

    def test_monitor_keeps_last_detected_message(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "events.jsonl"
            output.write_text(
                '{"ok":true,"detected":true,"phrase":"停"}\n',
                encoding="utf-8",
            )
            monitor = BargeInMonitor()
            monitor._output_path = output

            self.assertTrue(monitor.poll(0.1))
            self.assertEqual(
                monitor.last_message,
                {"ok": True, "detected": True, "phrase": "停"},
            )


class InterruptibleSpeechTest(unittest.TestCase):
    def setUp(self) -> None:
        FakeMonitor.instances.clear()

    def test_detected_stop_terminates_say(self) -> None:
        process = FakeProcess()
        with (
            patch("main.BargeInMonitor", FakeMonitor),
            patch("main.subprocess.Popen", return_value=process),
            patch("builtins.print") as print_output,
        ):
            interrupted = main.speak_text(
                "这是一段很长的朗读",
                say_command=Path("/usr/bin/say"),
                barge_in_helper=main.BARGE_IN_HELPER,
            )

        self.assertTrue(interrupted)
        self.assertTrue(process.terminated)
        self.assertEqual(process.written, "这是一段很长的朗读")
        self.assertTrue(FakeMonitor.instances[0].closed)
        print_output.assert_any_call("朗读已停止")

    def test_gui_stop_terminates_say_even_without_voice_monitor(self) -> None:
        process = FakeProcess()
        checks = iter((False, False, True))
        with patch("main.subprocess.Popen", return_value=process):
            result = main.speak_text(
                "旧的确认播报",
                say_command=Path("/usr/bin/say"),
                barge_in_helper=None,
                stop_requested=lambda: next(checks, True),
            )
        self.assertFalse(result, "GUI 停止不能伪装成语音停用词")
        self.assertTrue(process.terminated)
        self.assertEqual(process.written, "旧的确认播报")

    def test_speech_without_barge_in_returns_not_interrupted(self) -> None:
        with patch(
            "main.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ):
            interrupted = main.speak_text(
                "普通朗读",
                say_command=Path("/usr/bin/say"),
                barge_in_helper=None,
            )

        self.assertFalse(interrupted)

    def test_monitor_permission_failure_falls_back_to_blocking_say(self) -> None:
        class FailingMonitor(FakeMonitor):
            def wait_ready(self) -> None:
                raise BargeInError(
                    "SPEECH_RECOGNITION_PERMISSION_MISSING",
                    "需要语音识别权限",
                )

        with (
            patch("main.BargeInMonitor", FailingMonitor),
            patch(
                "main.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ) as run,
            patch("builtins.print"),
        ):
            main.speak_text(
                "你好",
                say_command=Path("/usr/bin/say"),
                barge_in_helper=main.BARGE_IN_HELPER,
            )

        run.assert_called_once()
        self.assertTrue(FailingMonitor.instances[0].closed)

    def test_on_device_unavailable_preserves_gui_stop(self) -> None:
        class LocalSpeechUnavailable(FakeMonitor):
            def wait_ready(self, *, stop_requested=None) -> bool:
                raise BargeInError("SPEECH_ON_DEVICE_UNAVAILABLE", "设备不支持本机停止词")

        process = FakeProcess()
        checks = iter((False, False, True))
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "pretend-say"
            fixture.write_text("", encoding="utf-8")
            fixture.chmod(0o700)
            with (
                patch("main.BargeInMonitor", LocalSpeechUnavailable),
                patch("main.subprocess.Popen", return_value=process),
                patch("builtins.print"),
            ):
                result = main.speak_text(
                    "要停止的播报",
                    say_command=fixture,
                    barge_in_helper=fixture,
                    stop_requested=lambda: next(checks, True),
                )
        self.assertFalse(result, "GUI 停止不应被报告成识别到停用词")
        self.assertTrue(process.terminated)
        self.assertEqual(process.written, "要停止的播报")
        self.assertTrue(LocalSpeechUnavailable.instances[0].closed)

    def test_interruptible_say_includes_nondefault_rate(self) -> None:
        process = FakeProcess()
        with (
            patch("main.BargeInMonitor", FakeMonitor),
            patch("main.subprocess.Popen", return_value=process) as popen,
            patch("builtins.print"),
        ):
            main.speak_text(
                "快速朗读",
                say_command=Path("/usr/bin/say"),
                barge_in_helper=main.BARGE_IN_HELPER,
                rate=1.6,
            )

        self.assertIn("-r", popen.call_args.args[0])
        self.assertIn("280", popen.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
