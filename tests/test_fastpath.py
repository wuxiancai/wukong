import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch
from zoneinfo import ZoneInfo

import fastpath


class FastpathTest(unittest.TestCase):
    def test_lock_screen_uses_fixed_macos_shortcut(self) -> None:
        with patch("fastpath.run_osascript") as run:
            fastpath.lock_screen()

        run.assert_called_once_with(
            'tell application "System Events" to key code 12 '
            "using {control down, command down}"
        )

    def test_lock_screen_reports_automation_failure(self) -> None:
        with patch(
            "fastpath.run_osascript",
            side_effect=RuntimeError("denied"),
        ):
            with self.assertRaisesRegex(RuntimeError, "System Events"):
                fastpath.lock_screen()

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

    def test_readonly_command_uses_effective_task_timeout(self) -> None:
        with (
            patch("fastpath.effective_command_timeout", return_value=0.75),
            patch(
                "fastpath.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, "ok", ""),
            ) as run,
        ):
            fastpath.run_readonly_command(
                ["/usr/bin/true"],
                failure_prefix="测试",
            )

        self.assertEqual(run.call_args.kwargs["timeout"], 0.75)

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

    def test_traditional_volume_command_executes(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_volume_command("把聲音調到百分之三十")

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

    def test_appearance_switch_sets_dark_and_verifies_readback(self) -> None:
        match = SimpleNamespace(
            intent="sys.appearance.toggle",
            slots={"mode": "dark"},
        )
        with (
            patch(
                "fastpath.read_system_appearance",
                side_effect=["light", "dark"],
            ),
            patch("fastpath.set_system_appearance") as set_appearance,
        ):
            reply = fastpath.handle_appearance_command(match)

        self.assertEqual(reply, "已切换到深色模式")
        set_appearance.assert_called_once_with("dark")

    def test_appearance_switch_is_idempotent(self) -> None:
        with (
            patch(
                "fastpath.read_system_appearance",
                return_value="light",
            ),
            patch("fastpath.set_system_appearance") as set_appearance,
        ):
            reply = fastpath.handle_appearance_command(
                SimpleNamespace(
                    intent="sys.appearance.toggle",
                    slots={"mode": "light"},
                )
            )

        self.assertEqual(reply, "已经是浅色模式")
        set_appearance.assert_not_called()

    def test_appearance_toggle_chooses_opposite_mode(self) -> None:
        with (
            patch(
                "fastpath.read_system_appearance",
                side_effect=["dark", "light"],
            ),
            patch("fastpath.set_system_appearance") as set_appearance,
        ):
            reply = fastpath.handle_appearance_command(
                SimpleNamespace(
                    intent="sys.appearance.toggle",
                    slots={"mode": "toggle"},
                )
            )

        self.assertEqual(reply, "已切换到浅色模式")
        set_appearance.assert_called_once_with("light")

    def test_set_system_appearance_uses_fixed_appleevents_command(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            fastpath.set_system_appearance("dark")

        command = run.call_args.args[0]
        self.assertEqual(command[0], "/usr/bin/osascript")
        self.assertEqual(command[1], "-e")
        self.assertIn("System Events", command[2])
        self.assertIn("set dark mode to true", command[2])

    def test_appearance_permission_failure_has_actionable_message(self) -> None:
        with (
            patch(
                "fastpath.read_system_appearance",
                return_value="light",
            ),
            patch(
                "fastpath.set_system_appearance",
                side_effect=RuntimeError("permission"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "自动化权限"):
                fastpath.handle_appearance_command(
                    SimpleNamespace(
                        intent="sys.appearance.toggle",
                        slots={"mode": "dark"},
                    )
                )

    def test_media_control_maps_fixed_actions(self) -> None:
        cases = {
            "play": "已发送媒体播放/暂停键",
            "pause": "已发送媒体播放/暂停键",
            "next": "已切换到下一首",
            "prev": "已切换到上一首",
        }
        for action, expected in cases.items():
            with (
                self.subTest(action=action),
                patch("fastpath.send_media_control") as send_media,
            ):
                reply = fastpath.handle_media_control(
                    SimpleNamespace(
                        intent="sys.media.control",
                        slots={"action": action},
                    )
                )
                self.assertEqual(reply, expected)
                send_media.assert_called_once_with(action)

    def test_media_control_reports_accessibility_failure(self) -> None:
        from permissions import PermissionUnavailable

        with patch(
            "fastpath.send_media_control",
            side_effect=PermissionUnavailable(
                "accessibility",
                "ACCESSIBILITY_PERMISSION_MISSING",
                "missing",
            ),
        ):
            reply = fastpath.handle_media_control(
                SimpleNamespace(
                    intent="sys.media.control",
                    slots={"action": "next"},
                )
            )

        self.assertIn("辅助功能权限", reply or "")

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

    def test_status_query_returns_time_and_weekday(self) -> None:
        now = datetime(2026, 12, 5, 9, 8, tzinfo=ZoneInfo("Asia/Shanghai"))

        self.assertEqual(
            fastpath.handle_status_query("现在几点", now=now),
            "现在是 09:08",
        )
        self.assertEqual(
            fastpath.handle_status_query("现在几点了", now=now),
            "现在是 09:08",
        )
        self.assertEqual(
            fastpath.handle_status_query("今天几号", now=now),
            "今天是 12月5日",
        )
        self.assertEqual(
            fastpath.handle_status_query("今天星期几", now=now),
            "今天是 12月5日，星期六",
        )

    def test_status_query_returns_battery(self) -> None:
        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(
                command,
                0,
                "Now drawing from 'Battery Power'\n"
                " -InternalBattery-0 (id=1) 87%; discharging; 2:15 remaining present: true",
                "",
            )

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            reply = fastpath.handle_status_query("还剩多少电")

        self.assertEqual(reply, "电量 87%，使用电池")

    def test_status_query_returns_disk_space(self) -> None:
        with patch(
            "fastpath.shutil.disk_usage",
            return_value=SimpleNamespace(free=120 * 1024**3),
        ):
            reply = fastpath.handle_status_query("磁盘还剩多少空间")

        self.assertEqual(reply, "磁盘剩余 120 GB")

    def test_status_query_returns_local_ip(self) -> None:
        outputs = {
            ("route", "-n", "get", "default"): "interface: en0\n",
            ("ipconfig", "getifaddr", "en0"): "192.168.1.23\n",
        }

        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            command_key = (command[0].rsplit("/", 1)[-1], *command[1:])
            return subprocess.CompletedProcess(command, 0, outputs[command_key], "")

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            reply = fastpath.handle_status_query("本机 IP")

        self.assertEqual(reply, "本机 IP 192.168.1.23")

    def test_status_query_accepts_ip_question_phrase(self) -> None:
        with patch(
            "fastpath.query_local_ip",
            return_value="本机 IP 192.168.1.23",
        ):
            self.assertEqual(
                fastpath.handle_status_query("本机 IP 是多少"),
                "本机 IP 192.168.1.23",
            )

    def test_status_query_returns_volume_and_cpu(self) -> None:
        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(
                command,
                0,
                "CPU usage: 2.50% user, 3.50% sys, 94.00% idle",
                "",
            )

        with patch("fastpath.read_current_volume", return_value=50), patch(
            "fastpath.subprocess.run",
            side_effect=fake_run,
        ):
            self.assertEqual(
                fastpath.handle_status_query("当前音量多少"),
                "当前音量 50%",
            )
            self.assertEqual(
                fastpath.handle_status_query("CPU占用多少"),
                "CPU 占用 6%",
            )

    def test_wifi_status_query_returns_current_network(self) -> None:
        outputs = {
            ("networksetup", "-listallhardwareports"): (
                "Hardware Port: Wi-Fi\nDevice: en0\n\n"
                "Hardware Port: Ethernet\nDevice: en1\n"
            ),
            ("networksetup", "-getairportpower", "en0"): (
                "Wi-Fi Power (en0): On\n"
            ),
            ("networksetup", "-getairportnetwork", "en0"): (
                "Current Wi-Fi Network: HomeWiFi\n"
            ),
        }

        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            command_key = (command[0].rsplit("/", 1)[-1], *command[1:])
            return subprocess.CompletedProcess(command, 0, outputs[command_key], "")

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            reply = fastpath.handle_status_query("我连的哪个 Wi-Fi")

        self.assertEqual(reply, "当前 Wi-Fi：HomeWiFi")

    def test_wifi_status_query_reports_disconnected_or_off(self) -> None:
        mode = {"value": "disconnected"}

        def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            if command[-1] == "-listallhardwareports":
                output = "Hardware Port: Wi-Fi\nDevice: en0\n"
            elif "-getairportpower" in command:
                output = (
                    "Wi-Fi Power (en0): Off\n"
                    if mode["value"] == "off"
                    else "Wi-Fi Power (en0): On\n"
                )
            elif mode["value"] == "disconnected":
                output = "You are not associated with an AirPort network.\n"
            else:
                output = "Current Wi-Fi Network: HomeWiFi\n"
            return subprocess.CompletedProcess(command, 0, output, "")

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            self.assertEqual(
                fastpath.handle_status_query("我连的什么 Wi-Fi"),
                "当前没有连接 Wi-Fi",
            )
            mode["value"] = "off"
            self.assertEqual(
                fastpath.handle_status_query("我连的什么 Wi-Fi"),
                "Wi-Fi 已关闭",
            )

    def test_wifi_toggle_is_idempotent(self) -> None:
        with (
            patch("fastpath.discover_wifi_interface", return_value="en0"),
            patch("fastpath.read_wifi_power", return_value="off"),
            patch("fastpath.run_wifi_setting") as run_setting,
        ):
            reply = fastpath.handle_wifi_command(
                SimpleNamespace(
                    intent="sys.network.wifi",
                    slots={"state": "off"},
                )
            )

        self.assertEqual(reply, "Wi-Fi 已关闭")
        run_setting.assert_not_called()

    def test_wifi_toggle_sets_and_verifies_on(self) -> None:
        with (
            patch("fastpath.discover_wifi_interface", return_value="en0"),
            patch(
                "fastpath.read_wifi_power",
                side_effect=["off", "on"],
            ),
            patch("fastpath.run_wifi_setting") as run_setting,
        ):
            reply = fastpath.handle_wifi_command(
                SimpleNamespace(
                    intent="sys.network.wifi",
                    slots={"state": "on"},
                )
            )

        self.assertEqual(reply, "Wi-Fi 已开启")
        run_setting.assert_called_once_with("en0", "on")

    def test_wifi_cycle_turns_off_then_on(self) -> None:
        with (
            patch("fastpath.discover_wifi_interface", return_value="en0"),
            patch(
                "fastpath.read_wifi_power",
                side_effect=["on", "off", "on"],
            ),
            patch("fastpath.run_wifi_setting") as run_setting,
        ):
            reply = fastpath.handle_wifi_command(
                SimpleNamespace(
                    intent="sys.network.wifi",
                    slots={"state": "cycle"},
                )
            )

        self.assertEqual(reply, "Wi-Fi 已重启")
        self.assertEqual(
            run_setting.call_args_list,
            [call("en0", "off"), call("en0", "on")],
        )

    def test_wifi_toggle_rejects_readback_mismatch(self) -> None:
        with (
            patch("fastpath.discover_wifi_interface", return_value="en0"),
            patch(
                "fastpath.read_wifi_power",
                side_effect=["off", "off"],
            ),
            patch("fastpath.run_wifi_setting"),
        ):
            with self.assertRaisesRegex(RuntimeError, "未生效"):
                fastpath.handle_wifi_command(
                    SimpleNamespace(
                        intent="sys.network.wifi",
                        slots={"state": "on"},
                    )
                )

    def test_wifi_setting_uses_fixed_networksetup_arguments(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            fastpath.run_wifi_setting("en0", "off")

        self.assertEqual(
            run.call_args.args[0],
            ["/usr/sbin/networksetup", "-setairportpower", "en0", "off"],
        )

    def test_status_query_failure_is_explicit(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 1, "", "pmset failed"),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "状态查询失败：pmset failed",
            ):
                fastpath.handle_status_query("还剩多少电")

    def test_status_query_ignores_chat(self) -> None:
        self.assertIsNone(fastpath.handle_status_query("你好"))

    def test_volume_like_search_is_not_volume_clarification(self) -> None:
        for utterance in (
            "搜索调节音量的教程",
            "讲一下音量调节技巧",
        ):
            with self.subTest(utterance=utterance):
                self.assertFalse(
                    fastpath.is_probable_volume_command(utterance)
                )

    def test_file_find_returns_limited_summary(self) -> None:
        paths = [
            "/Users/test/Desktop/README.md",
            "/Users/test/Documents/README.txt",
            "/Users/test/Downloads/README.pdf",
            "/Users/test/README",
        ]

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "\n".join(paths), ""),
        ) as run:
            reply = fastpath.handle_file_find("找一下 README 文件")

        self.assertEqual(reply, "找到 4 个，第一个是 README.md")
        self.assertIn("-name", run.call_args.args[0])
        self.assertIn("readme", run.call_args.args[0])

    def test_file_find_returns_no_result_message(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ):
            reply = fastpath.handle_file_find("找一下 README 文件")

        self.assertEqual(reply, "没有找到相关文件")

    def test_file_find_removes_download_folder_phrase(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_file_find("搜索下载文件夹里的 PDF")

        self.assertEqual(reply, "没有找到相关文件")
        self.assertIn(
            'kMDItemContentTypeTree == "public.pdf"',
            run.call_args.args[0][-1],
        )

    def test_file_find_limits_long_result_summary(self) -> None:
        paths = [f"/Users/test/README-{index}.md" for index in range(12)]

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "\n".join(paths), ""),
        ):
            reply = fastpath.handle_file_find("找一下 README 文件")

        self.assertEqual(
            reply,
            "找到 10 个以上，前三个是 README-0.md、README-1.md、README-2.md",
        )

    def test_file_find_pdf_with_recent_days_uses_spotlight_filters(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_file_find("找一下最近7天的 PDF 文件")

        self.assertEqual(reply, "没有找到相关文件")
        query = run.call_args.args[0][-1]
        self.assertIn('kMDItemContentTypeTree == "public.pdf"', query)
        self.assertIn("kMDItemFSContentChangeDate >= $time.today(-7)", query)

    def test_file_find_strips_recent_change_words(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            fastpath.handle_file_find("找一下今天修改的 README 文件")

        query = run.call_args.args[0][-1]
        self.assertIn('kMDItemFSName == "*readme*"c', query)
        self.assertIn("kMDItemFSContentChangeDate >= $time.today(0)", query)
        self.assertNotIn("修改", query)

    def test_file_find_image_today_uses_desktop_and_date_filter(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            fastpath.handle_file_find("找一下今天桌面上的图片")

        command = run.call_args.args[0]
        self.assertIn(str(fastpath.Path.home() / "Desktop"), command)
        query = command[-1]
        self.assertIn('kMDItemContentTypeTree == "public.image"', query)
        self.assertIn("kMDItemFSContentChangeDate >= $time.today(0)", query)

    def test_file_find_code_yesterday_uses_date_range(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            fastpath.handle_file_find("找一下昨天的代码")

        query = run.call_args.args[0][-1]
        self.assertIn('kMDItemContentTypeTree == "public.source-code"', query)
        self.assertIn("kMDItemFSContentChangeDate >= $time.today(-1)", query)
        self.assertIn("kMDItemFSContentChangeDate < $time.today(0)", query)

    def test_file_find_document_last_week_uses_extension_filter(self) -> None:
        now = datetime(2026, 12, 5, 9, 8, tzinfo=ZoneInfo("Asia/Shanghai"))

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            fastpath.handle_file_find("找一下上周的文档", now=now)

        query = run.call_args.args[0][-1]
        self.assertIn("*.docx", query)
        self.assertIn("kMDItemFSContentChangeDate >= $time.today(-12)", query)
        self.assertIn("kMDItemFSContentChangeDate < $time.today(-5)", query)

    def test_shortcut_list_summarizes_first_five(self) -> None:
        output = "\n".join(["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta"])

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, output, ""),
        ):
            reply = fastpath.handle_shortcut_list("我有哪些快捷指令")

        self.assertEqual(
            reply,
            "共有 6 个，前五个是 Alpha、Beta、Gamma、Delta、Epsilon",
        )

    def test_shortcut_list_filters_by_name(self) -> None:
        output = "\n".join(["备份笔记", "早安流程", "备份照片"])

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, output, ""),
        ):
            reply = fastpath.handle_shortcut_list("有没有跟备份相关的")

        self.assertEqual(reply, "找到 2 个：备份笔记、备份照片")

    def test_shortcut_list_accepts_top50_phrase_with_filler(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "早安流程\n", ""),
        ):
            reply = fastpath.handle_shortcut_list("列一下能跑的流程")

        self.assertEqual(reply, "共有 1 个，前五个是 早安流程")

    def test_shortcut_list_empty_and_failure(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ):
            self.assertEqual(
                fastpath.handle_shortcut_list("列出能跑的流程"),
                "没有可用的快捷指令",
            )

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 1, "", "shortcuts failed"),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "快捷指令查询失败：shortcuts failed",
            ):
                fastpath.handle_shortcut_list("我有哪些快捷指令")

    def test_shortcut_list_ignores_chat(self) -> None:
        self.assertIsNone(fastpath.handle_shortcut_list("你好"))

    def test_file_find_failure_is_explicit(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 1, "", "mdfind failed"),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "文件查找失败：mdfind failed",
            ):
                fastpath.handle_file_find("找一下 README 文件")

    def test_web_search_is_not_treated_as_file_find(self) -> None:
        with patch("fastpath.subprocess.run") as run:
            self.assertIsNone(fastpath.handle_file_find("搜索 Swift 教程"))
        run.assert_not_called()

    def test_file_find_guards_search_like_questions_and_urls(self) -> None:
        utterances = [
            "搜索 Docker 教程",
            "搜索 invoice 模板",
            "找一下 PDF 怎么编辑",
            "搜索 https://example.com/file.pdf",
            "找一下代码优化的最佳实践",
        ]

        with patch("fastpath.subprocess.run") as run:
            for utterance in utterances:
                with self.subTest(utterance=utterance):
                    self.assertIsNone(fastpath.handle_file_find(utterance))
        run.assert_not_called()

    def test_file_find_preserves_english_word_boundaries(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_file_find("find my resume")

        self.assertEqual(reply, "没有找到相关文件")
        self.assertEqual(run.call_args.args[0][-1], "my resume")

    def test_file_find_preserves_chinese_character_li(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_file_find("搜索阿里文件")

        self.assertEqual(reply, "没有找到相关文件")
        self.assertEqual(run.call_args.args[0][-1], "阿里")

    def test_status_volume_error_has_status_context(self) -> None:
        with patch(
            "fastpath.read_current_volume",
            side_effect=RuntimeError("音量操作失败：读取失败"),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "状态查询失败：音量操作失败：读取失败",
            ):
                fastpath.handle_status_query("当前音量多少")

    def test_file_find_missing_command_has_file_context(self) -> None:
        with patch("fastpath.subprocess.run", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(
                RuntimeError,
                "文件查找失败：找不到系统命令",
            ):
                fastpath.handle_file_find("找一下 README 文件")

    def test_app_open_parser_accepts_explicit_alias_commands(self) -> None:
        cases = [
            ("打开 Safari", "Safari"),
            ("启动 Xcode", "Xcode"),
            ("open Chrome", "Google Chrome"),
            ("开个终端", "Terminal"),
            ("打开一个中端", "中端"),
            ("打开中端", "中端"),
            ("开一个中端", "中端"),
            ("帮我打开代码编辑器", "Visual Studio Code"),
            ("把微信开一下", "WeChat"),
        ]

        for utterance, expected in cases:
            with self.subTest(utterance=utterance):
                self.assertEqual(fastpath.parse_app_open_target(utterance), expected)

    def test_app_open_parser_ignores_dictation_urls_files_and_folders(self) -> None:
        utterances = [
            "帮我写：打开 Safari 然后搜索天气",
            "打开 github.com",
            "打开下载文件夹",
            "打开 report.pdf",
            "打开当前窗口",
        ]

        for utterance in utterances:
            with self.subTest(utterance=utterance):
                self.assertIsNone(fastpath.parse_app_open_target(utterance))

    def test_app_open_resolve_uses_exact_spotlight_query(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            app_path = fastpath.Path(temp_dir) / "Terminal.app"
            app_path.mkdir()

            with patch(
                "fastpath.subprocess.run",
                return_value=subprocess.CompletedProcess(
                    [],
                    0,
                    f"{app_path}\n",
                    "",
                ),
            ) as run:
                result = fastpath.resolve_app_path("Terminal")

        self.assertEqual(
            result,
            fastpath.AppResolution(path=app_path, match_count=1),
        )
        self.assertEqual(
            run.call_args.args[0],
            [
                "/usr/bin/mdfind",
                "kMDItemContentType == 'com.apple.application-bundle' && "
                "kMDItemFSName == 'Terminal.app'cd",
            ],
        )

    def test_app_open_resolve_deduplicates_identical_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            app_path = fastpath.Path(temp_dir) / "Terminal.app"
            app_path.mkdir()

            with patch(
                "fastpath.subprocess.run",
                return_value=subprocess.CompletedProcess(
                    [],
                    0,
                    f"{app_path}\n{app_path}\n",
                    "",
                ),
            ):
                result = fastpath.resolve_app_path("Terminal")

        self.assertEqual(
            result,
            fastpath.AppResolution(path=app_path, match_count=1),
        )

    def test_app_open_resolve_distinguishes_empty_and_ambiguous(self) -> None:
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ):
            empty = fastpath.resolve_app_path("Missing")
        self.assertEqual(empty, fastpath.AppResolution(path=None, match_count=0))

        with tempfile.TemporaryDirectory() as temp_dir:
            root = fastpath.Path(temp_dir)
            first = root / "A" / "Terminal.app"
            second = root / "B" / "Terminal.app"
            first.mkdir(parents=True)
            second.mkdir(parents=True)

            with patch(
                "fastpath.subprocess.run",
                return_value=subprocess.CompletedProcess(
                    [],
                    0,
                    f"{first}\n{second}\n",
                    "",
                ),
            ):
                ambiguous = fastpath.resolve_app_path("Terminal")

        self.assertEqual(
            ambiguous,
            fastpath.AppResolution(path=None, match_count=2),
        )

    def test_app_open_resolve_rejects_unsafe_names_without_running(self) -> None:
        unsafe_names = [
            "-f",
            "Folder/Terminal",
            "Folder\\Terminal",
            '\"Terminal\"',
            "'Terminal'",
            "*",
            "Terminal?",
        ]

        with patch("fastpath.subprocess.run") as run:
            for app_name in unsafe_names:
                with self.subTest(app_name=app_name):
                    self.assertEqual(
                        fastpath.resolve_app_path(app_name),
                        fastpath.AppResolution(path=None, match_count=0),
                    )
        run.assert_not_called()

    def test_app_open_execute_uses_fixed_path_argument(self) -> None:
        app_path = fastpath.Path("/System/Applications/Utilities/Terminal.app")

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            fastpath.open_app_path(app_path)

        self.assertEqual(
            run.call_args.args[0],
            ["/usr/bin/open", str(app_path)],
        )

    def test_app_open_handler_returns_success(self) -> None:
        app_path = fastpath.Path("/System/Applications/Utilities/Terminal.app")
        with (
            patch.object(
                fastpath,
                "resolve_app_path",
                return_value=fastpath.AppResolution(path=app_path, match_count=1),
            ),
            patch.object(fastpath, "open_app_path") as open_app,
        ):
            reply = fastpath.handle_app_open("开个终端")

        self.assertEqual(reply, "已打开 Terminal")
        open_app.assert_called_once_with(
            app_path,
            open_command=fastpath.OPEN,
        )

    def test_app_open_handler_distinguishes_missing_and_ambiguous(self) -> None:
        with (
            patch.object(
                fastpath,
                "resolve_app_path",
                return_value=fastpath.AppResolution(path=None, match_count=0),
            ),
            patch.object(fastpath, "list_installed_apps", return_value=()),
        ):
            self.assertEqual(
                fastpath.handle_app_open("打开 Missing"),
                "没有找到 Missing，可能未安装",
            )

        with (
            patch.object(
                fastpath,
                "resolve_app_path",
                return_value=fastpath.AppResolution(path=None, match_count=2),
            ),
            patch.object(fastpath, "open_app_path") as open_app,
        ):
            self.assertEqual(
                fastpath.handle_app_open("打开 Terminal"),
                "找到多个 Terminal 应用，暂未打开",
            )
        open_app.assert_not_called()

    def test_app_open_handler_maps_lookup_and_open_failures(self) -> None:
        with patch.object(
            fastpath,
            "resolve_app_path",
            side_effect=RuntimeError("应用查找失败：mdfind failed"),
        ):
            self.assertEqual(
                fastpath.handle_app_open("打开 Terminal"),
                "查找应用失败，请稍后重试",
            )

        app_path = fastpath.Path("/System/Applications/Utilities/Terminal.app")
        with (
            patch.object(
                fastpath,
                "resolve_app_path",
                return_value=fastpath.AppResolution(path=app_path, match_count=1),
            ),
            patch.object(
                fastpath,
                "open_app_path",
                side_effect=RuntimeError("open failed"),
            ),
        ):
            self.assertEqual(
                fastpath.handle_app_open("打开 Terminal"),
                "打开 Terminal 失败",
            )

    def test_list_installed_apps_uses_one_cached_broad_query(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = fastpath.Path(temp_dir)
            terminal = root / "Terminal.app"
            safari = root / "Safari.app"
            terminal.mkdir()
            safari.mkdir()
            output = (
                f"{terminal}\n{safari}\n{terminal}\n"
                "relative/Notes.app\n/usr/bin/not-an-app\n"
            )

            with (
                patch(
                    "fastpath.subprocess.run",
                    return_value=subprocess.CompletedProcess([], 0, output, ""),
                ) as run,
                patch.object(fastpath, "_INSTALLED_APPS_CACHE", {}),
            ):
                first = fastpath.list_installed_apps()
                second = fastpath.list_installed_apps()

        run.assert_called_once_with(
            [
                "/usr/bin/mdfind",
                "kMDItemContentType == 'com.apple.application-bundle'",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        self.assertIs(first, second)
        self.assertEqual(
            set(first),
            {
                fastpath.InstalledApp(name="Terminal", path=terminal),
                fastpath.InstalledApp(name="Safari", path=safari),
            },
        )

    def test_app_open_phonetic_high_maps_alias_candidate_to_terminal(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            terminal = fastpath.Path(temp_dir) / "Terminal.app"
            terminal.mkdir()
            calls: list[list[str]] = []

            def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
                calls.append(command)
                if command[0] == "/usr/bin/mdfind":
                    query = command[1]
                    if query == "kMDItemContentType == 'com.apple.application-bundle'":
                        return subprocess.CompletedProcess(command, 0, f"{terminal}\n", "")
                    if "kMDItemFSName == '中端.app'" in query:
                        return subprocess.CompletedProcess(command, 0, "", "")
                    if "kMDItemFSName == 'Terminal.app'" in query:
                        return subprocess.CompletedProcess(command, 0, f"{terminal}\n", "")
                    raise AssertionError(f"unexpected query: {query}")
                return subprocess.CompletedProcess(command, 0, "", "")

            with (
                patch("fastpath.subprocess.run", side_effect=fake_run),
                patch.object(fastpath, "_INSTALLED_APPS_CACHE", {}),
            ):
                reply = fastpath.handle_app_open("打开中端")

        self.assertEqual(reply, "已打开 Terminal")
        self.assertIn(["/usr/bin/open", str(terminal)], calls)

    def test_app_open_phonetic_low_asks_confirmation_without_open(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            terminal = fastpath.Path(temp_dir) / "Terminal.app"
            terminal.mkdir()
            calls: list[list[str]] = []

            def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
                calls.append(command)
                if command[0] == "/usr/bin/mdfind":
                    query = command[1]
                    if query == "kMDItemContentType == 'com.apple.application-bundle'":
                        return subprocess.CompletedProcess(command, 0, f"{terminal}\n", "")
                    return subprocess.CompletedProcess(command, 0, "", "")
                raise AssertionError("open must not be called for low confidence")

            with (
                patch("fastpath.subprocess.run", side_effect=fake_run),
                patch.object(fastpath, "_INSTALLED_APPS_CACHE", {}),
            ):
                reply = fastpath.handle_app_open("打开终湍")

        self.assertEqual(reply, "你是要打开 终端 吗？请再说一次完整应用名")
        self.assertFalse(any(command[0] == "/usr/bin/open" for command in calls))

    def test_app_open_phonetic_ambiguity_does_not_open(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = fastpath.Path(temp_dir)
            terminal = root / "Terminal.app"
            zhongduan = root / "忠端.app"
            terminal.mkdir()
            zhongduan.mkdir()

            def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
                if command[0] == "/usr/bin/mdfind":
                    query = command[1]
                    if query == "kMDItemContentType == 'com.apple.application-bundle'":
                        return subprocess.CompletedProcess(
                            command, 0, f"{terminal}\n{zhongduan}\n", ""
                        )
                    return subprocess.CompletedProcess(command, 0, "", "")
                raise AssertionError("open must not be called for ambiguous candidates")

            with (
                patch("fastpath.subprocess.run", side_effect=fake_run),
                patch.object(fastpath, "_INSTALLED_APPS_CACHE", {}),
            ):
                reply = fastpath.handle_app_open("打开中端")

        self.assertEqual(reply, "找到多个 中端 应用，暂未打开")

    def test_app_open_exact_spotlight_match_skips_catalog_scan(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            terminal = fastpath.Path(temp_dir) / "Terminal.app"
            terminal.mkdir()

            with (
                patch(
                    "fastpath.subprocess.run",
                    return_value=subprocess.CompletedProcess(
                        [], 0, f"{terminal}\n", ""
                    ),
                ),
                patch.object(fastpath, "list_installed_apps") as catalog,
            ):
                reply = fastpath.handle_app_open("打开 Terminal")

        self.assertEqual(reply, "已打开 Terminal")
        catalog.assert_not_called()

    def test_browser_search_builds_fixed_engine_urls(self) -> None:
        self.assertEqual(
            fastpath.build_search_url("google", "Swift 教程"),
            "https://www.google.com/search?q=Swift+%E6%95%99%E7%A8%8B",
        )
        self.assertEqual(
            fastpath.build_search_url("bing", "天气"),
            "https://www.bing.com/search?q=%E5%A4%A9%E6%B0%94",
        )
        self.assertEqual(
            fastpath.build_search_url("baidu", "天气"),
            "https://www.baidu.com/s?wd=%E5%A4%A9%E6%B0%94",
        )

    def test_browser_search_uses_default_browser_with_safe_url(self) -> None:
        match = SimpleNamespace(
            intent="browser.search",
            slots={"query": "Swift 教程", "engine": "google"},
        )

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_browser_search(match)

        self.assertEqual(reply, "已在 Google 搜索")
        self.assertEqual(
            run.call_args.args[0],
            [
                "/usr/bin/open",
                "https://www.google.com/search?q=Swift+%E6%95%99%E7%A8%8B",
            ],
        )

    def test_browser_search_opens_explicit_http_url(self) -> None:
        match = SimpleNamespace(
            intent="browser.search",
            slots={"url": "https://example.com/path?q=1"},
        )

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_browser_search(match)

        self.assertEqual(reply, "已打开网址")
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/bin/open", "https://example.com/path?q=1"],
        )

    def test_browser_url_validation_rejects_unsafe_schemes_and_credentials(self) -> None:
        for url in (
            "file:///etc/passwd",
            "javascript:alert(1)",
            "https://user:pass@example.com",
            "https://example.com:bad/path",
        ):
            with self.subTest(url=url):
                with self.assertRaises(RuntimeError):
                    fastpath.validate_browser_url(url)

    def test_browser_search_failure_is_explicit(self) -> None:
        match = SimpleNamespace(
            intent="browser.search",
            slots={"query": "天气", "engine": "google"},
        )

        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 1, "", "failed"),
        ):
            reply = fastpath.handle_browser_search(match)

        self.assertEqual(reply, "浏览器搜索失败，请稍后重试")

    def test_browser_search_handler_ignores_other_intents(self) -> None:
        self.assertIsNone(
            fastpath.handle_browser_search(
                SimpleNamespace(intent="file.find", slots={})
            )
        )

    def test_shortcut_run_uses_exact_listed_name(self) -> None:
        match = SimpleNamespace(
            intent="shortcut.run",
            slots={"name": "新建快捷指令"},
        )
        with (
            patch(
                "fastpath.run_readonly_command",
                return_value="新建快捷指令\nOpen App 1\n",
            ),
            patch(
                "fastpath.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ) as run,
        ):
            reply = fastpath.handle_shortcut_run(match)

        self.assertEqual(reply, "已运行快捷指令：新建快捷指令")
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/bin/shortcuts", "run", "新建快捷指令"],
        )

    def test_shortcut_run_rejects_unlisted_or_fuzzy_name(self) -> None:
        with (
            patch(
                "fastpath.run_readonly_command",
                return_value="新建快捷指令\n",
            ),
            patch("fastpath.subprocess.run") as run,
        ):
            reply = fastpath.handle_shortcut_run(
                SimpleNamespace(
                    intent="shortcut.run",
                    slots={"name": "新建快捷"},
                )
            )

        self.assertEqual(reply, "没有找到快捷指令 新建快捷")
        run.assert_not_called()

    def test_shortcut_run_prefers_full_name_from_original_command(self) -> None:
        match = SimpleNamespace(
            intent="shortcut.run",
            slots={"name": "新建"},
        )
        with (
            patch(
                "fastpath.run_readonly_command",
                return_value="新建快捷指令\n",
            ),
            patch(
                "fastpath.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ) as run,
        ):
            reply = fastpath.handle_shortcut_run(
                match,
                text="运行新建快捷指令",
            )

        self.assertEqual(reply, "已运行快捷指令：新建快捷指令")
        self.assertEqual(run.call_args.args[0][-1], "新建快捷指令")

    def test_shortcut_run_failure_has_explicit_message(self) -> None:
        with (
            patch(
                "fastpath.run_readonly_command",
                return_value="新建快捷指令\n",
            ),
            patch(
                "fastpath.subprocess.run",
                return_value=subprocess.CompletedProcess([], 1, "", "failed"),
            ),
        ):
            reply = fastpath.handle_shortcut_run(
                SimpleNamespace(
                    intent="shortcut.run",
                    slots={"name": "新建快捷指令"},
                )
            )

        self.assertEqual(reply, "运行快捷指令失败")

    def test_shortcut_run_ignores_other_intents(self) -> None:
        self.assertIsNone(
            fastpath.handle_shortcut_run(
                SimpleNamespace(intent="shortcut.list", slots={})
            )
        )

    def test_file_open_whitelisted_folder_uses_absolute_path(self) -> None:
        match = SimpleNamespace(
            intent="file.open",
            slots={"target_type": "folder", "path": "downloads"},
        )
        with patch(
            "fastpath.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as run:
            reply = fastpath.handle_file_open(match, "打开下载文件夹")

        self.assertEqual(reply, "已打开 Downloads")
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/bin/open", str(Path.home() / "Downloads")],
        )

    def test_file_open_direct_path_uses_default_app(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp_dir:
            target = Path(temp_dir) / "sample.md"
            target.write_text("sample", encoding="utf-8")
            match = SimpleNamespace(
                intent="file.open",
                slots={"target_type": "file", "query": "sample.md"},
            )
            with patch(
                "fastpath.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ) as run:
                reply = fastpath.handle_file_open(
                    match,
                    f"打开 {target}",
                )

        self.assertEqual(reply, "已打开 sample.md")
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/bin/open", str(target.resolve())],
        )

    def test_file_open_rejects_paths_outside_allowed_roots(self) -> None:
        match = SimpleNamespace(
            intent="file.open",
            slots={"target_type": "file", "query": "/etc/passwd"},
        )

        reply = fastpath.handle_file_open(match, "打开 /etc/passwd")

        self.assertEqual(reply, "打开文件失败，请检查路径或默认 App")

    def test_file_open_requires_unique_search_result(self) -> None:
        match = SimpleNamespace(
            intent="file.open",
            slots={"target_type": "file", "query": "README 文件"},
        )
        with patch(
            "fastpath.run_readonly_command",
            return_value="/Users/wuxiancai/a/README.md\n/Users/wuxiancai/b/README.md\n",
        ), patch(
            "fastpath.resolve_open_path",
            side_effect=lambda path: path,
        ):
            reply = fastpath.handle_file_open(match, "打开 README 文件")

        self.assertEqual(reply, "找到多个匹配文件，请说出完整路径")

    def test_file_open_no_result_is_explicit(self) -> None:
        match = SimpleNamespace(
            intent="file.open",
            slots={"target_type": "file", "query": "不存在文件"},
        )
        with patch("fastpath.run_readonly_command", return_value=""):
            reply = fastpath.handle_file_open(match, "打开不存在文件")

        self.assertEqual(reply, "没有找到要打开的文件")

    def test_file_open_ignores_other_intents(self) -> None:
        self.assertIsNone(
            fastpath.handle_file_open(
                SimpleNamespace(intent="file.find", slots={}),
                "找一下 README",
            )
        )


if __name__ == "__main__":
    unittest.main()
