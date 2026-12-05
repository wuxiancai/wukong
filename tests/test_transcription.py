import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main


class TranscriptionTest(unittest.TestCase):
    def test_missing_model_has_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            whisper_cli = root / "whisper-cli"
            whisper_cli.touch(mode=0o755)
            model_path = root / "missing.bin"

            with self.assertRaisesRegex(RuntimeError, "找不到模型文件"):
                main.ensure_transcription_ready(
                    whisper_cli=whisper_cli,
                    model_path=model_path,
                )

    def test_transcription_uses_chinese_and_reads_text_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            audio_path = root / "recording.wav"
            audio_path.write_bytes(b"test audio")
            model_path = root / "ggml-small.bin"
            model_path.write_bytes(b"test model")
            whisper_cli = root / "whisper-cli"
            whisper_cli.touch(mode=0o755)
            captured_command: list[str] = []

            def fake_run(
                command: list[str],
                *,
                capture_output: bool,
                text: bool,
                check: bool,
            ) -> subprocess.CompletedProcess[str]:
                captured_command.extend(command)
                output_base = Path(command[command.index("-of") + 1])
                output_base.with_suffix(".txt").write_text(
                    "你好，世界。\n",
                    encoding="utf-8",
                )
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch("main.subprocess.run", side_effect=fake_run):
                transcript = main.transcribe_audio(
                    audio_path,
                    whisper_cli=whisper_cli,
                    model_path=model_path,
                )

            self.assertIn("zh", captured_command)
            self.assertIn("-otxt", captured_command)
            self.assertIn("-nt", captured_command)
            self.assertIn("--prompt", captured_command)
            prompt_index = captured_command.index("--prompt")
            prompt = captured_command[prompt_index + 1]
            self.assertEqual(transcript, "你好,世界")
            self.assertEqual(
                prompt,
                "以下是普通话的简体中文句子。用户可能会说："
                "朗读剪贴板内容、读一下上一条回复、全读、不读、"
                "开个终端、打开 Terminal、Safari、音量、静音。",
            )

    def test_transcription_simplifies_traditional_whisper_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            audio_path = root / "recording.wav"
            audio_path.write_bytes(b"test audio")
            model_path = root / "ggml-small.bin"
            model_path.write_bytes(b"test model")
            whisper_cli = root / "whisper-cli"
            whisper_cli.touch(mode=0o755)

            def fake_run(
                command: list[str],
                *,
                capture_output: bool,
                text: bool,
                check: bool,
            ) -> subprocess.CompletedProcess[str]:
                output_base = Path(command[command.index("-of") + 1])
                output_base.with_suffix(".txt").write_text(
                    "朗讀簡帖板上的內容。\n",
                    encoding="utf-8",
                )
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch("main.subprocess.run", side_effect=fake_run):
                transcript = main.transcribe_audio(
                    audio_path,
                    whisper_cli=whisper_cli,
                    model_path=model_path,
                )

            self.assertEqual(transcript, "朗读简帖板上的内容")

    def test_transcription_preserves_english_spaces(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            audio_path = root / "recording.wav"
            audio_path.write_bytes(b"test audio")
            model_path = root / "ggml-small.bin"
            model_path.write_bytes(b"test model")
            whisper_cli = root / "whisper-cli"
            whisper_cli.touch(mode=0o755)

            def fake_run(
                command: list[str],
                *,
                capture_output: bool,
                text: bool,
                check: bool,
            ) -> subprocess.CompletedProcess[str]:
                output_base = Path(command[command.index("-of") + 1])
                output_base.with_suffix(".txt").write_text(
                    "hello  world\n",
                    encoding="utf-8",
                )
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch("main.subprocess.run", side_effect=fake_run):
                transcript = main.transcribe_audio(
                    audio_path,
                    whisper_cli=whisper_cli,
                    model_path=model_path,
                )

            self.assertEqual(transcript, "hello world")


if __name__ == "__main__":
    unittest.main()
