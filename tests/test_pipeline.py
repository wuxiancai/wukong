import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import call, patch

import main


class PipelineTest(unittest.TestCase):
    def test_exit_command_ends_continuous_session_without_llm(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "ensure_transcription_ready"),
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(main, "transcribe_audio", return_value="退出对话"),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
            patch.object(main.sys, "argv", ["main.py"]),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.main()

        chat.assert_not_called()
        speak.assert_not_called()
        rendered = output.getvalue()
        self.assertIn("连续会话已启动", rendered)
        self.assertIn("已退出连续会话", rendered)

    def test_silent_mode_keeps_dialogue_but_stops_speaking(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "ensure_transcription_ready"),
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(
                main,
                "transcribe_audio",
                side_effect=["你好", "别出声，只显示文字", "现在几点", "退出对话"],
            ),
            patch.object(main, "chat_completion", return_value="第一轮回复") as chat,
            patch.object(main, "handle_volume_command", return_value=None),
            patch.object(main, "is_probable_volume_command", return_value=False),
            patch.object(
                main,
                "handle_status_query",
                side_effect=lambda text: (
                    "现在是 10:00" if text == "现在几点" else None
                ),
            ),
            patch.object(main, "speak_text") as speak,
            patch.object(main.sys, "argv", ["main.py"]),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.main()

        chat.assert_called_once_with("你好")
        speak.assert_called_once_with("第一轮回复")
        rendered = output.getvalue()
        self.assertIn("[静音模式] 已开启", rendered)
        self.assertIn("助手回复：现在是 10:00", rendered)
        self.assertIn("[静音模式] 跳过语音朗读", rendered)

    def test_repeat_replays_last_reply_without_repeating_command(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "ensure_transcription_ready"),
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(
                main,
                "transcribe_audio",
                side_effect=["你好", "再说一遍", "退出对话"],
            ),
            patch.object(main, "chat_completion", return_value="第一轮回复") as chat,
            patch.object(main, "handle_volume_command", return_value=None) as volume,
            patch.object(main, "is_probable_volume_command", return_value=False),
            patch.object(main, "handle_status_query", return_value=None),
            patch.object(main, "handle_file_find", return_value=None),
            patch.object(main, "handle_shortcut_list", return_value=None),
            patch.object(main, "speak_text") as speak,
            patch.object(main.sys, "argv", ["main.py"]),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.main()

        chat.assert_called_once_with("你好")
        volume.assert_called_once_with("你好")
        self.assertEqual(
            speak.call_args_list,
            [
                call("第一轮回复"),
                call("第一轮回复"),
            ],
        )
        self.assertIn("命中会话控制", output.getvalue())

    def test_restore_speech_turns_silent_mode_off(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "ensure_transcription_ready"),
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(
                main,
                "transcribe_audio",
                side_effect=[
                    "你好",
                    "别出声，只显示文字",
                    "恢复朗读",
                    "再说一遍",
                    "退出对话",
                ],
            ),
            patch.object(main, "chat_completion", return_value="第一轮回复") as chat,
            patch.object(main, "handle_volume_command", return_value=None),
            patch.object(main, "is_probable_volume_command", return_value=False),
            patch.object(main, "handle_status_query", return_value=None),
            patch.object(main, "handle_file_find", return_value=None),
            patch.object(main, "handle_shortcut_list", return_value=None),
            patch.object(main, "speak_text") as speak,
            patch.object(main.sys, "argv", ["main.py"]),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.main()

        chat.assert_called_once_with("你好")
        self.assertEqual(
            speak.call_args_list,
            [
                call("第一轮回复"),
                call("已恢复语音朗读"),
                call("第一轮回复"),
            ],
        )
        self.assertIn("[静音模式] 已关闭", output.getvalue())

    def test_volume_command_skips_llm_and_speaks_confirmation(self) -> None:
        audio_path = Path("reports/recording.wav")
        calls: list[str] = []

        def fake_record(path: Path) -> Path:
            calls.append("record")
            return audio_path

        def fake_transcribe(path: Path) -> str:
            calls.append("transcribe")
            return "音量调到30%"

        def fake_fastpath(text: str) -> str:
            calls.append("fastpath")
            self.assertEqual(text, "音量调到30%")
            return "音量 30%"

        def fake_speak(text: str) -> None:
            calls.append(f"speak:{text}")

        output = io.StringIO()
        with (
            patch.object(main, "record_audio", side_effect=fake_record),
            patch.object(main, "transcribe_audio", side_effect=fake_transcribe),
            patch.object(main, "handle_volume_command", side_effect=fake_fastpath),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text", side_effect=fake_speak),
            redirect_stdout(output),
        ):
            main.run_voice_turn(main.SessionState())

        self.assertEqual(
            calls,
            ["record", "transcribe", "fastpath", "speak:音量 30%"],
        )
        chat.assert_not_called()
        rendered = output.getvalue()
        self.assertIn("识别结果：音量调到30%", rendered)
        self.assertIn("命中音量快路径", rendered)
        self.assertIn("助手回复：音量 30%", rendered)
        self.assertIn("正在朗读确认...", rendered)

    def test_probable_volume_miss_requests_repeat_without_llm(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(
                main,
                "transcribe_audio",
                return_value="请把应量调到30%",
            ),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.run_voice_turn(main.SessionState())

        chat.assert_not_called()
        speak.assert_called_once_with("我没听清这条音量指令，请再说一次")
        rendered = output.getvalue()
        self.assertIn("识别结果：请把应量调到30%", rendered)
        self.assertIn("未命中音量快路径：疑似音量指令", rendered)
        self.assertIn("助手回复：我没听清这条音量指令，请再说一次", rendered)
        self.assertNotIn("进入 LLM 聊天", rendered)

    def test_status_query_skips_llm_and_speaks_result(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(main, "transcribe_audio", return_value="现在几点"),
            patch.object(main, "handle_volume_command", return_value=None),
            patch.object(main, "is_probable_volume_command", return_value=False),
            patch.object(
                main,
                "handle_status_query",
                return_value="现在是 09:08",
            ),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.run_voice_turn(main.SessionState())

        chat.assert_not_called()
        speak.assert_called_once_with("现在是 09:08")
        rendered = output.getvalue()
        self.assertIn("命中系统状态快路径", rendered)
        self.assertIn("助手回复：现在是 09:08", rendered)
        self.assertNotIn("进入 LLM 聊天", rendered)

    def test_file_find_skips_llm_and_speaks_summary(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(main, "transcribe_audio", return_value="找一下 README 文件"),
            patch.object(main, "handle_volume_command", return_value=None),
            patch.object(main, "is_probable_volume_command", return_value=False),
            patch.object(main, "handle_status_query", return_value=None),
            patch.object(
                main,
                "handle_file_find",
                return_value="找到 1 个，第一个是 README.md",
            ),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.run_voice_turn(main.SessionState())

        chat.assert_not_called()
        speak.assert_called_once_with("找到 1 个，第一个是 README.md")
        rendered = output.getvalue()
        self.assertIn("命中文件查找快路径", rendered)
        self.assertIn("助手回复：找到 1 个，第一个是 README.md", rendered)
        self.assertNotIn("进入 LLM 聊天", rendered)

    def test_file_find_runs_before_volume_clarification(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(
                main,
                "transcribe_audio",
                return_value="找一下调整音量的文件",
            ),
            patch.object(main, "handle_volume_command", return_value=None),
            patch.object(main, "handle_status_query", return_value=None),
            patch.object(
                main,
                "handle_file_find",
                return_value="找到 1 个，第一个是 音量说明.txt",
            ),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.run_voice_turn(main.SessionState())

        chat.assert_not_called()
        speak.assert_called_once_with("找到 1 个，第一个是 音量说明.txt")
        self.assertIn("命中文件查找快路径", output.getvalue())
        self.assertNotIn("我没听清这条音量指令", output.getvalue())

    def test_shortcut_list_skips_llm_and_speaks_summary(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(main, "transcribe_audio", return_value="我有哪些快捷指令"),
            patch.object(main, "handle_volume_command", return_value=None),
            patch.object(main, "is_probable_volume_command", return_value=False),
            patch.object(main, "handle_status_query", return_value=None),
            patch.object(main, "handle_file_find", return_value=None),
            patch.object(
                main,
                "handle_shortcut_list",
                return_value="共有 1 个，前五个是 早安流程",
            ),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                main.run_voice_turn(main.SessionState())

        chat.assert_not_called()
        speak.assert_called_once_with("共有 1 个，前五个是 早安流程")
        self.assertIn("命中快捷指令列表快路径", output.getvalue())

    def test_volume_execution_failure_is_reported_to_user(self) -> None:
        audio_path = Path("reports/recording.wav")

        with (
            patch.object(main, "ensure_transcription_ready"),
            patch.object(main, "record_audio", return_value=audio_path),
            patch.object(main, "transcribe_audio", return_value="音量调到30%"),
            patch.object(
                main,
                "handle_volume_command",
                side_effect=RuntimeError("音量操作失败：Not authorized"),
            ),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
            patch.object(main.sys, "argv", ["main.py"]),
        ):
            with self.assertRaisesRegex(
                SystemExit,
                "错误：音量操作失败：Not authorized",
            ):
                main.main()

        chat.assert_not_called()
        speak.assert_not_called()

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

        def fake_fastpath(text: str) -> None:
            calls.append("fastpath")
            self.assertEqual(text, "你好，我是测试语音。")
            return None

        def fake_chat(text: str) -> str:
            calls.append("chat")
            self.assertEqual(text, "你好，我是测试语音。")
            return "你好，我是大圣。"

        def fake_speak(text: str) -> None:
            calls.append(f"speak:{text}")

        output = io.StringIO()
        with (
            patch.object(main, "record_audio", side_effect=fake_record),
            patch.object(main, "transcribe_audio", side_effect=fake_transcribe),
            patch.object(main, "handle_volume_command", side_effect=fake_fastpath),
            patch.object(main, "is_probable_volume_command", return_value=False),
            patch.object(main, "handle_status_query", return_value=None),
            patch.object(main, "handle_file_find", return_value=None),
            patch.object(main, "handle_shortcut_list", return_value=None),
            patch.object(main, "chat_completion", side_effect=fake_chat),
            patch.object(main, "speak_text", side_effect=fake_speak),
            redirect_stdout(output),
        ):
            main.run_voice_turn(main.SessionState())

        self.assertEqual(
            calls,
            [
                "record",
                "transcribe",
                "fastpath",
                "chat",
                "speak:你好，我是大圣。",
            ],
        )
        rendered = output.getvalue()
        self.assertIn("识别结果：你好，我是测试语音。", rendered)
        self.assertIn("进入 LLM 聊天", rendered)
        self.assertIn("助手回复：你好，我是大圣。", rendered)
        self.assertIn("正在朗读回复...", rendered)


if __name__ == "__main__":
    unittest.main()
