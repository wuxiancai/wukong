import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import mlx.core as mx
import numpy as np

import main


class SpeechTest(unittest.TestCase):
    def test_speak_text_uses_local_custom_voice_and_model_sample_rate(self) -> None:
        audio = mx.array([0.125, -0.125], dtype=mx.bfloat16)
        model = Mock()
        model.generate_custom_voice.side_effect = lambda **kwargs: iter([
            SimpleNamespace(audio=audio, sample_rate=24_000),
        ])

        with patch.object(main, "load_tts_model", return_value=model) as load, patch.object(main.sd, "play") as play:
            main.speak_text(" 你好，我是大圣。 ")
            main.speak_text("-f /etc/passwd")

        self.assertEqual(load.call_args.args, (main.TTS_MODEL_PATH,))
        self.assertEqual(model.generate_custom_voice.call_args_list[0].kwargs, {
            "text": "你好，我是大圣。",
            "speaker": "Vivian",
            "language": "auto",
        })
        self.assertEqual(model.generate_custom_voice.call_args.kwargs["text"], "-f /etc/passwd")
        self.assertEqual(play.call_count, 2)
        np.testing.assert_array_equal(play.call_args.args[0], [0.125, -0.125])
        self.assertEqual(play.call_args.args[0].dtype, np.float32)
        self.assertEqual(play.call_args.args[1], 24_000)
        self.assertTrue(play.call_args.kwargs["blocking"])

    def test_model_missing_speech_tokenizer_config_has_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            model_path = Path(temp_dir)
            with (
                patch("mlx_audio.tts.utils.load_model") as upstream_load,
                self.assertRaisesRegex(RuntimeError, "speech_tokenizer/config.json"),
            ):
                main.load_tts_model(model_path)
            upstream_load.assert_not_called()

    def test_long_read_does_not_drop_text(self) -> None:
        text = "大圣正在测试朗读。续读下一句。" * 50
        model = Mock()
        model.generate_custom_voice.side_effect = lambda **kwargs: iter([
            SimpleNamespace(audio=mx.array([0.1]), sample_rate=24_000),
        ])
        with patch.object(main, "load_tts_model", return_value=model), patch.object(main.sd, "play"):
            main.speak_text(text)
        chunks = [item.kwargs["text"] for item in model.generate_custom_voice.call_args_list]
        self.assertEqual("".join(chunks), text)
        self.assertGreater(len(chunks), 1)

    def test_speak_failure_does_not_expose_backend_error_with_clipboard_text(self) -> None:
        model = Mock()
        canary = "剪贴板敏感正文"
        model.generate_custom_voice.side_effect = ValueError(canary)
        with (
            patch.object(main, "load_tts_model", return_value=model),
            self.assertRaisesRegex(RuntimeError, "^MLX-Audio 朗读失败$") as raised,
        ):
            main.speak_text(canary)
        self.assertNotIn(canary, str(raised.exception))
        self.assertTrue(raised.exception.__suppress_context__)

    def test_empty_text_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "朗读文本不能为空"):
            main.speak_text("  ")
