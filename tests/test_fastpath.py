import subprocess
import unittest
from unittest.mock import patch

import fastpath


class FastpathTest(unittest.TestCase):
    def test_sets_absolute_volume(self) -> None:
        calls: list[list[str]] = []

        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            calls.append(command)
            return subprocess.CompletedProcess(command, 0, "", "")

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            reply = fastpath.handle_volume_command("音量调到30%")

        self.assertEqual(reply, "音量 30%")
        self.assertEqual(
            calls,
            [["/usr/bin/osascript", "-e", "set volume output volume 30"]],
        )

    def test_clamps_volume_above_100(self) -> None:
        calls: list[list[str]] = []

        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            calls.append(command)
            return subprocess.CompletedProcess(command, 0, "", "")

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            reply = fastpath.handle_volume_command("音量调到150%")

        self.assertEqual(reply, "音量 100%（已到上限）")
        self.assertEqual(calls[-1][-1], "set volume output volume 100")

    def test_normalizes_chinese_number(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_volume_command("把声音调到百分之三十")

        self.assertEqual(reply, "音量 30%")
        self.assertEqual(run.call_args.args[0][-1], "set volume output volume 30")

    def test_real_asr_typo_is_not_executed(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_volume_command("请把应量调到30%")

        self.assertIsNone(reply)
        run.assert_not_called()

    def test_real_asr_typo_is_probable_volume_command(self) -> None:
        self.assertTrue(fastpath.is_probable_volume_command("请把应量调到30%"))

    def test_raises_volume_by_ten(self) -> None:
        calls: list[list[str]] = []

        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            calls.append(command)
            if command[-1] == "get volume settings":
                return subprocess.CompletedProcess(
                    command,
                    0,
                    "output volume:40, input volume:69, alert volume:100, output muted:false",
                    "",
                )
            return subprocess.CompletedProcess(command, 0, "", "")

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            reply = fastpath.handle_volume_command("大声一点")

        self.assertEqual(reply, "音量 50%")
        self.assertEqual(calls[-1][-1], "set volume output volume 50")

    def test_lowers_volume_by_ten_and_clamps_at_zero(self) -> None:
        calls: list[list[str]] = []

        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            calls.append(command)
            if command[-1] == "get volume settings":
                return subprocess.CompletedProcess(
                    command,
                    0,
                    "output volume:5, input volume:69, alert volume:100, output muted:false",
                    "",
                )
            return subprocess.CompletedProcess(command, 0, "", "")

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            reply = fastpath.handle_volume_command("小声一点")

        self.assertEqual(reply, "音量 0%")
        self.assertEqual(calls[-1][-1], "set volume output volume 0")

    def test_mutes_system_output(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_volume_command("静音")

        self.assertEqual(reply, "已静音")
        self.assertEqual(run.call_args.args[0][-1], "set volume output muted true")

    def test_unmutes_system_output(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_volume_command("取消静音")

        self.assertEqual(reply, "已取消静音")
        self.assertEqual(run.call_args.args[0][-1], "set volume output muted false")

    def test_guards_do_not_execute_volume(self) -> None:
        utterances = [
            "我昨天把音量调到30%了",
            "音量调到30%怎么说",
            "别把音量关掉",
            "你好",
            "音量调到-10",
        ]

        with patch("fastpath.subprocess.run") as run:
            for utterance in utterances:
                with self.subTest(utterance=utterance):
                    self.assertIsNone(fastpath.handle_volume_command(utterance))
        run.assert_not_called()

    def test_guarded_text_and_chat_are_not_probable_volume_commands(self) -> None:
        utterances = [
            "我昨天把音量调到30%了",
            "音量调到30%怎么说",
            "别把音量关掉",
            "你好",
        ]

        for utterance in utterances:
            with self.subTest(utterance=utterance):
                self.assertFalse(fastpath.is_probable_volume_command(utterance))

    def test_execution_failure_is_explicit(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess(
                [],
                1,
                "",
                "Not authorized",
            ),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                r"音量操作失败：请检查当前终端是否有控制系统音量的权限。系统信息：Not authorized",
            ):
                fastpath.handle_volume_command("音量调到30%")


if __name__ == "__main__":
    unittest.main()
