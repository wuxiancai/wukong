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

            def fake_run(
                command: list[str],
                *,
                capture_output: bool,
                text: bool,
                check: bool,
            ) -> subprocess.CompletedProcess[str]:
                captured_command.extend(command)
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch("main.subprocess.run", side_effect=fake_run):
                main.speak_text(
                    "你好，我是大圣。",
                    say_command=say_command,
                    voice="Tingting",
                )

            self.assertEqual(
                captured_command,
                [str(say_command), "-v", "Tingting", "你好，我是大圣。"],
            )

    def test_empty_text_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "朗读文本不能为空"):
            main.speak_text("  ")


if __name__ == "__main__":
    unittest.main()
