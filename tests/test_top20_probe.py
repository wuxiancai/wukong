from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import permissions
from permissions import NativePermissionRunner, PermissionUnavailable
from scripts.probe_top20_accessibility import (
    TOP20_APPS,
    RunningApp,
    probe_running_apps,
)


class Top20ProbeTest(unittest.TestCase):
    def test_top20_definition_contains_unique_expected_apps(self) -> None:
        names = [app.name for app in TOP20_APPS]

        self.assertEqual(len(names), 20)
        self.assertEqual(len(set(names)), 20)
        self.assertIn("Safari", names)
        self.assertIn("TextEdit", names)

    def test_probe_skips_when_accessibility_permission_is_missing(self) -> None:
        window_info = Mock()
        menu_info = Mock()
        focused_info = Mock()
        capability_info = Mock()

        result = probe_running_apps(
            status_checker=lambda: {"accessibility": False},
            running_apps=[RunningApp("Terminal", 10)],
            window_info=window_info,
            menu_info=menu_info,
            focused_info=focused_info,
            capability_info=capability_info,
        )

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["apps"], [])
        window_info.assert_not_called()
        menu_info.assert_not_called()
        focused_info.assert_not_called()
        capability_info.assert_not_called()

    def test_probe_redacts_titles_and_isolates_per_app_failures(self) -> None:
        def window_info(*, pid: int) -> dict[str, object]:
            if pid == 11:
                raise PermissionUnavailable(
                    "accessibility",
                    "AX_FAILED",
                    "窗口失败",
                )
            return {
                "windows": [
                    {"title": "private window title", "width": 100},
                ]
            }

        def menu_info(*, pid: int) -> tuple[str, ...]:
            return ("private menu title", "Edit")

        def focused_info(*, pid: int) -> dict[str, object]:
            return {
                "role": "AXTextField",
                "subrole": "AXStandardWindow",
                "title": "private control title",
            }

        def capability_info(*, pid: int) -> dict[str, object]:
            return {
                "c2_frame_writable": True,
                "c3_selected_text_readable": pid == 12,
                "c4_selected_text_writable": pid == 12,
            }

        result = probe_running_apps(
            status_checker=lambda: {"accessibility": True},
            running_apps=[
                RunningApp("Terminal", 11),
                RunningApp("TextEdit", 12),
            ],
            window_info=window_info,
            menu_info=menu_info,
            focused_info=focused_info,
            capability_info=capability_info,
        )

        self.assertEqual(result["status"], "ok")
        encoded = str(result)
        self.assertNotIn("private window title", encoded)
        self.assertNotIn("private menu title", encoded)
        self.assertNotIn("private control title", encoded)
        self.assertEqual(result["apps"][0]["c1"]["status"], "error")
        self.assertEqual(result["apps"][0]["c5"]["status"], "ok")
        self.assertEqual(result["apps"][1]["c1"]["window_count"], 1)
        self.assertTrue(result["apps"][1]["c2_c3_c4"]["c2_frame_writable"])
        self.assertTrue(result["apps"][1]["c2_c3_c4"]["c3_selected_text_readable"])
        self.assertEqual(result["apps"][1]["c5"]["menu_title_count"], 2)
        self.assertEqual(result["apps"][1]["c6"]["role"], "AXTextField")

    def test_focused_element_permission_wrapper_uses_pid_and_fixed_command(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "role": "AXTextField",
            "subrole": "",
            "title": "",
        }

        result = permissions.focused_element_info(pid=42, runner=runner)

        self.assertEqual(result["role"], "AXTextField")
        runner.run.assert_called_once_with(["ax-focused", "--pid", "42"])

    def test_accessibility_capability_wrapper_uses_pid_and_fixed_command(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "c1_windows_readable": True,
            "window_count": 1,
            "c2_frame_writable": True,
            "c3_selected_text_readable": True,
            "c4_selected_text_writable": True,
            "c5_menu_readable": True,
            "c6_focused_readable": True,
        }

        result = permissions.accessibility_capabilities(pid=42, runner=runner)

        self.assertTrue(result["c2_frame_writable"])
        runner.run.assert_called_once_with(["ax-capabilities", "--pid", "42"])


if __name__ == "__main__":
    unittest.main()
