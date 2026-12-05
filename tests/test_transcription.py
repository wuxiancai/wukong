import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

import main


class TranscriptionTest(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.model_path = root / "whisper"
        self.model_path.mkdir()
        (self.model_path / "config.json").touch()
        (self.model_path / "weights.safetensors").touch()
        self.audio_path = root / "recording.wav"
        with wave.open(str(self.audio_path), "wb") as wav_file:
            wav_file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav_file.writeframes(np.array([0, 16384, -32768], dtype="<i2").tobytes())

    def test_missing_model_has_clear_error(self) -> None:
        (self.model_path / "weights.safetensors").unlink()
        with self.assertRaisesRegex(RuntimeError, "weights.safetensors"):
            main.ensure_transcription_ready(model_path=self.model_path)

    def test_transcription_uses_local_model_and_normalized_pcm(self) -> None:
        with patch("mlx_whisper.transcribe", return_value={"text": "你好，世界。\n"}) as transcribe:
            transcript = main.transcribe_audio(self.audio_path, model_path=self.model_path)

        self.assertEqual(transcript, "你好,世界")
        transcribe.assert_called_once()
        sample_input = transcribe.call_args.args[0]
        np.testing.assert_array_equal(sample_input, [0, 0.5, -1])
        self.assertEqual(sample_input.dtype, np.float32)
        self.assertEqual(transcribe.call_args.kwargs, {
            "path_or_hf_repo": str(self.model_path),
            "language": "zh",
            "initial_prompt": main.build_asr_prompt_hints(),
            "without_timestamps": True,
        })
        self.assertTrue(self.audio_path.is_file())

    def test_transcription_normalizes_traditional_text_and_preserves_english_spaces(self) -> None:
        for raw, expected in [
            ("朗讀簡帖板上的內容。\n", "朗读简帖板上的内容"),
            ("hello  world\n", "hello world"),
        ]:
            with self.subTest(raw=raw), patch("mlx_whisper.transcribe", return_value={"text": raw}):
                self.assertEqual(
                    main.transcribe_audio(self.audio_path, model_path=self.model_path),
                    expected,
                )

    def test_empty_transcription_has_clear_error(self) -> None:
        with (
            patch("mlx_whisper.transcribe", return_value={"text": " "}),
            self.assertRaisesRegex(RuntimeError, "本地转写结果为空"),
        ):
            main.transcribe_audio(self.audio_path, model_path=self.model_path)
