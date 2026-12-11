import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main


class SpeechTest(unittest.TestCase):
    def test_speak_text_uses_fixed_chinese_voice(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            say_command = Path(temp_dir) / "say"
            say_command.touch(mode=0o755)
            captured_command: list[str] = []
            captured_input: str | None = None

            def fake_run(
                command: list[str],
                *,
                capture_output: bool,
                text: bool,
                check: bool,
                input: str | None = None,
            ) -> subprocess.CompletedProcess[str]:
                nonlocal captured_input
                captured_command.extend(command)
                captured_input = input
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch("main.subprocess.run", side_effect=fake_run):
                main.speak_text(
                    "你好，我是大圣。",
                    say_command=say_command,
                    voice="Tingting",
                    barge_in_helper=None,
                )

            self.assertEqual(
                captured_command,
                [str(say_command), "-v", "Tingting", "-f", "-"],
            )
            self.assertEqual(captured_input, "你好，我是大圣。")

    def test_speak_text_passes_option_like_text_only_through_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            say_command = Path(temp_dir) / "say"
            say_command.touch(mode=0o755)
            captured_command: list[str] = []
            captured_input: str | None = None

            def fake_run(
                command: list[str],
                *,
                capture_output: bool,
                text: bool,
                check: bool,
                input: str | None = None,
            ) -> subprocess.CompletedProcess[str]:
                nonlocal captured_input
                captured_command.extend(command)
                captured_input = input
                return subprocess.CompletedProcess(command, 0, "", "")

            option_like_text = "-f /etc/passwd"
            with patch("main.subprocess.run", side_effect=fake_run):
                main.speak_text(
                    option_like_text,
                    say_command=say_command,
                    voice="Tingting",
                    barge_in_helper=None,
                )

        self.assertEqual(
            captured_command,
            [str(say_command), "-v", "Tingting", "-f", "-"],
        )
        self.assertEqual(captured_input, option_like_text)

    def test_speak_failure_does_not_expose_subprocess_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            say_command = Path(temp_dir) / "say"
            say_command.touch(mode=0o755)
            canary = "剪贴板敏感正文"

            with (
                patch(
                    "main.subprocess.run",
                    return_value=subprocess.CompletedProcess(
                        [],
                        1,
                        canary,
                        canary,
                    ),
                ),
                self.assertRaisesRegex(RuntimeError, "^say 朗读失败$") as raised,
            ):
                main.speak_text(
                    canary,
                    say_command=say_command,
                    voice="Tingting",
                    barge_in_helper=None,
                )

        self.assertNotIn(canary, str(raised.exception))

    def test_speak_text_applies_bounded_rate_to_say(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            say_command = Path(temp_dir) / "say"
            say_command.touch(mode=0o755)
            with patch(
                "main.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ) as run:
                main.speak_text(
                    "语速测试",
                    say_command=say_command,
                    voice="Tingting",
                    barge_in_helper=None,
                    rate=0.8,
                )

        self.assertEqual(
            run.call_args.args[0],
            [str(say_command), "-v", "Tingting", "-r", "140", "-f", "-"],
        )

    def test_speak_text_omits_rate_flag_at_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            say_command = Path(temp_dir) / "say"
            say_command.touch(mode=0o755)
            with patch(
                "main.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ) as run:
                main.speak_text(
                    "默认语速",
                    say_command=say_command,
                    barge_in_helper=None,
                    rate=1.0,
                )

        self.assertNotIn("-r", run.call_args.args[0])

    def test_speak_text_rejects_rate_outside_ui_range(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "0.8–1.6"):
            main.speak_text("语速测试", rate=1.7)

    def test_empty_text_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "朗读文本不能为空"):
            main.speak_text("  ")


if __name__ == "__main__":
    unittest.main()
