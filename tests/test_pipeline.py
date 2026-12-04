import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main


class PipelineTest(unittest.TestCase):
    def test_voice_turn_runs_all_stages_in_order(self) -> None:
        calls: list[str] = []
        audio_path = Path("reports/recording.wav")

        def fake_record(path: Path) -> Path:
            calls.append("record")
            self.assertEqual(path, main.OUTPUT_PATH)
            return audio_path

        def fake_transcribe(path: Path) -> str:
            calls.append("transcribe")
            self.assertEqual(path, audio_path)
            return "你好，我是测试语音。"

        def fake_chat(text: str) -> str:
            calls.append("chat")
            self.assertEqual(text, "你好，我是测试语音。")
            return "你好，我是大圣。"

        def fake_speak(text: str) -> None:
            calls.append(f"speak:{text}")

        output = io.StringIO()
        with (
            patch.object(
                main,
                "ensure_transcription_ready",
                side_effect=lambda: calls.append("ensure"),
            ),
            patch.object(main, "record_audio", side_effect=fake_record),
            patch.object(main, "transcribe_audio", side_effect=fake_transcribe),
            patch.object(main, "chat_completion", side_effect=fake_chat),
            patch.object(main, "speak_text", side_effect=fake_speak),
            patch.object(main.sys, "argv", ["main.py"]),
            redirect_stdout(output),
        ):
            main.main()

        self.assertEqual(
            calls,
            [
                "ensure",
                "record",
                "transcribe",
                "chat",
                "speak:你好，我是大圣。",
            ],
        )
        rendered = output.getvalue()
        self.assertIn("识别结果：你好，我是测试语音。", rendered)
        self.assertIn("助手回复：你好，我是大圣。", rendered)
        self.assertIn("正在朗读回复...", rendered)


if __name__ == "__main__":
    unittest.main()
