import tempfile
import unittest
import wave
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import main


class TranscriptionTest(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.model_path = root / "whisper"
        self.model_path.mkdir()
        (self.model_path / main.WHISPER_MODEL_FILENAME).write_bytes(b"model")
        self.cli_path = root / "whisper-cli"
        self.cli_path.write_text("#!/bin/sh\n", encoding="utf-8")
        self.cli_path.chmod(0o755)
        self.enterContext(patch.object(main, "WHISPER_CLI", self.cli_path))
        self.audio_path = root / "recording.wav"
        with wave.open(str(self.audio_path), "wb") as wav_file:
            wav_file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav_file.writeframes(b"\x00\x00\x00\x40\x00\x80")

    def test_missing_model_has_clear_error(self) -> None:
        (self.model_path / main.WHISPER_MODEL_FILENAME).unlink()
        with self.assertRaisesRegex(RuntimeError, main.WHISPER_MODEL_FILENAME):
            main.ensure_transcription_ready(model_path=self.model_path)

    def test_missing_cli_has_clear_error(self) -> None:
        with patch.object(main, "WHISPER_CLI", self.model_path / "missing"):
            with self.assertRaisesRegex(RuntimeError, "whisper-cli"):
                main.ensure_transcription_ready(model_path=self.model_path)

    def test_transcription_uses_whisper_cpp_model_and_command(self) -> None:
        def fake_run(command: list[str], **kwargs: object) -> CompletedProcess[str]:
            output_base = Path(command[command.index("-of") + 1])
            output_base.with_suffix(".txt").write_text("你好，世界。\n", encoding="utf-8")
            return CompletedProcess(command, 0, "", "")

        with patch.object(main.subprocess, "run", side_effect=fake_run) as run:
            transcript = main.transcribe_audio(self.audio_path, model_path=self.model_path)

        self.assertEqual(transcript, "你好,世界")
        command = run.call_args.args[0]
        self.assertEqual(command[0], str(self.cli_path))
        self.assertEqual(
            command[command.index("-m") + 1],
            str(self.model_path / main.WHISPER_MODEL_FILENAME),
        )
        self.assertEqual(command[command.index("-f") + 1], str(self.audio_path))
        self.assertEqual(command[command.index("-l") + 1], "zh")
        self.assertIn("-nt", command)
        self.assertIn("-otxt", command)
        self.assertEqual(command[command.index("--prompt") + 1], main.build_asr_prompt_hints())
        self.assertEqual(run.call_args.kwargs, {
            "capture_output": True,
            "text": True,
            "check": False,
        })

    def test_transcription_normalizes_traditional_text_and_preserves_english_spaces(self) -> None:
        for raw, expected in [
            ("朗讀簡帖板上的內容。\n", "朗读简帖板上的内容"),
            ("hello  world\n", "hello world"),
        ]:
            with (
                self.subTest(raw=raw),
                patch.object(main, "_run_whisper_cli", return_value=raw),
            ):
                self.assertEqual(
                    main.transcribe_audio(self.audio_path, model_path=self.model_path),
                    expected,
                )

    def test_empty_transcription_has_clear_error(self) -> None:
        with (
            patch.object(main, "_run_whisper_cli", return_value=" "),
            self.assertRaisesRegex(RuntimeError, "本地转写结果为空"),
        ):
            main.transcribe_audio(self.audio_path, model_path=self.model_path)

    def test_cli_failure_does_not_expose_subprocess_output(self) -> None:
        completed = CompletedProcess(["whisper-cli"], 1, "secret stdout", "secret stderr")
        with (
            patch.object(main.subprocess, "run", return_value=completed),
            self.assertRaisesRegex(RuntimeError, "whisper.cpp 转写失败") as raised,
        ):
            main.transcribe_audio(self.audio_path, model_path=self.model_path)
        self.assertNotIn("secret", str(raised.exception))
