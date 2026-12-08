from __future__ import annotations

import unittest
from unittest.mock import Mock

from intent_matcher import IntentMatch
from permissions import PermissionUnavailable
from tab_control import TabOutcome, handle_tab_command


def match(intent: str, **slots: object) -> IntentMatch:
    return IntentMatch(
        intent=intent,
        slots=slots,
        rid="test",
        risk="R1",
        path="fast",
        confidence=1.0,
        reason="test",
        source="test",
    )


class TabControlTest(unittest.TestCase):
    def test_new_tab_invokes_unique_real_menu_path(self) -> None:
        invoked: list[tuple[str, int]] = []
        outcome = handle_tab_command(
            match("tab.manage", action="new"),
            frontmost=lambda: {"app": "Google Chrome", "pid": 42},
            menu_reader=lambda *, pid: (
                "File/New Window",
                "File/New Tab",
                "History/Reopen Closed Tab",
            ),
            invoker=lambda path, *, pid: invoked.append((path, pid)),
        )

        self.assertEqual(
            outcome,
            TabOutcome(True, "已新建标签页"),
        )
        self.assertEqual(invoked, [("File/New Tab", 42)])

    def test_next_and_previous_tab_use_unique_menu_paths(self) -> None:
        for direction, label, menu_path in (
            ("next", "已切换到下一个标签页", "Window/Next Tab"),
            ("prev", "已切换到上一个标签页", "Window/Previous Tab"),
        ):
            with self.subTest(direction=direction):
                invoked: list[tuple[str, int]] = []
                outcome = handle_tab_command(
                    match("tab.navigate", direction=direction),
                    frontmost=lambda: {"app": "Safari", "pid": 7},
                    menu_reader=lambda *, pid: (
                        "Window/Next Tab",
                        "Window/Previous Tab",
                    ),
                    invoker=lambda path, *, pid: invoked.append((path, pid)),
                )
                self.assertTrue(outcome.success)
                self.assertEqual(outcome.message, label)
                self.assertEqual(invoked, [(menu_path, 7)])

    def test_unsupported_app_or_action_is_rejected_before_menu_invocation(self) -> None:
        cases = (
            (
                match("tab.manage", action="new"),
                lambda: {"app": "Notes", "pid": 8},
            ),
            (
                match("tab.manage", action="close_others"),
                lambda: {"app": "Safari", "pid": 8},
            ),
            (
                match("tab.navigate", index=3),
                lambda: {"app": "Safari", "pid": 8},
            ),
        )
        for intent_match, frontmost in cases:
            with self.subTest(slots=intent_match.slots):
                invoker = Mock()
                outcome = handle_tab_command(
                    intent_match,
                    frontmost=frontmost,
                    menu_reader=lambda *, pid: ("File/New Tab",),
                    invoker=invoker,
                )
                self.assertFalse(outcome.success)
                invoker.assert_not_called()

    def test_missing_or_ambiguous_menu_item_never_invokes(self) -> None:
        for titles, message in (
            (("File/New Window",), "没有找到"),
            (("File/New Tab", "Shell/New Tab"), "多个"),
        ):
            with self.subTest(titles=titles):
                invoker = unittest.mock.Mock()
                outcome = handle_tab_command(
                    match("tab.manage", action="new"),
                    frontmost=lambda: {"app": "Terminal", "pid": 9},
                    menu_reader=lambda *, pid: titles,
                    invoker=invoker,
                )
                self.assertFalse(outcome.success)
                self.assertIn(message, outcome.message)
                invoker.assert_not_called()

    def test_accessibility_failure_is_returned_without_guessing(self) -> None:
        outcome = handle_tab_command(
            match("tab.manage", action="close"),
            frontmost=lambda: {"app": "Safari", "pid": 10},
            menu_reader=lambda *, pid: (_ for _ in ()).throw(
                PermissionUnavailable(
                    "accessibility",
                    "MENU_BAR_NOT_FOUND",
                    "当前 App 没有可访问菜单栏",
                )
            ),
            invoker=Mock(),
        )

        self.assertFalse(outcome.success)
        self.assertIn("辅助功能", outcome.message)
