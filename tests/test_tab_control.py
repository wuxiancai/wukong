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

    def test_close_other_tabs_uses_unique_menu_path(self) -> None:
        invoked: list[tuple[str, int, int]] = []
        outcome = handle_tab_command(
            match("tab.manage", action="close_others", _target_pid=7, _target_window=91),
            tab_target_reader=lambda: {"app": "Safari", "pid": 7, "window_id": 91},
            menu_reader=lambda *, pid: (
                "Window/Close Other Tabs",
                "Window/Close Tab",
            ),
            invoker=lambda path, *, pid, tab_window_id: invoked.append((path, pid, tab_window_id)),
        )

        self.assertEqual(outcome, TabOutcome(True, "已关闭其他标签页"))
        self.assertEqual(invoked, [("Window/Close Other Tabs", 7, 91)])

    def test_close_others_rejects_changed_or_missing_target_without_reading_menu(self) -> None:
        for slots, current in (
            ({}, {"pid": 7, "window_id": 91}),
            ({"_target_pid": True, "_target_window": 91}, {"pid": 1, "window_id": 91}),
            ({"_target_pid": 7, "_target_window": 91}, {"pid": 8, "window_id": 91}),
            ({"_target_pid": 7, "_target_window": 91}, {"pid": 7, "window_id": 92}),
            ({"_target_pid": 7, "_target_window": 91}, {}),
        ):
            with self.subTest(slots=slots, current=current):
                menu_reader = Mock()
                invoker = Mock()
                activator = Mock()
                outcome = handle_tab_command(
                    match("tab.manage", action="close_others", **slots),
                    tab_target_reader=lambda: current,
                    menu_reader=menu_reader,
                    invoker=invoker,
                    default_browser_activator=activator,
                )
                self.assertFalse(outcome.success)
                menu_reader.assert_not_called()
                invoker.assert_not_called()
                activator.assert_not_called()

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

    def test_index_and_unique_title_select_standard_tabs(self) -> None:
        tabs = (
            {"index": 1, "title": "Docs", "selected": False},
            {"index": 2, "title": "Mail", "selected": False},
        )
        cases = (
            (match("tab.navigate", index=2), "已切换到第 2 个标签页：Mail"),
            (match("tab.navigate", title="docs"), "已切换到第 1 个标签页：Docs"),
        )
        for intent_match, expected in cases:
            with self.subTest(slots=intent_match.slots):
                selected: list[tuple[int, int]] = []
                outcome = handle_tab_command(
                    intent_match,
                    frontmost=lambda: {"app": "Safari", "pid": 7},
                    menu_reader=lambda *, pid: (),
                    invoker=Mock(),
                    tab_reader=lambda *, pid: tabs,
                    tab_selector=lambda index, *, pid: selected.append((index, pid)),
                )

                self.assertTrue(outcome.success)
                self.assertEqual(outcome.message, expected)
                expected_selection = (
                    [(intent_match.slots["index"], 7)]
                    if "index" in intent_match.slots
                    else [(1, 7)]
                )
                self.assertEqual(selected, expected_selection)

    def test_index_selection_activates_default_browser_before_selecting(self) -> None:
        events: list[tuple[object, ...]] = []
        foreground = iter(
            (
                {"app": "ChatGPT", "pid": 99},
                {"app": "Safari浏览器", "pid": 7},
            )
        )

        def read_tabs(*, pid: int) -> tuple[dict[str, object], ...]:
            events.append(("read", pid))
            return (
                {"index": 3, "title": "Example Domain", "selected": False},
            )

        def select_tab(index: int, *, pid: int) -> None:
            events.append(("select", index, pid))

        outcome = handle_tab_command(
            match("tab.navigate", index=3),
            frontmost=lambda: next(foreground),
            default_browser_activator=lambda: events.append(("activate",))
            or {"active": True},
            tab_reader=read_tabs,
            tab_selector=select_tab,
        )

        self.assertEqual(
            outcome,
            TabOutcome(True, "已切换到第 3 个标签页：Example Domain"),
        )
        self.assertEqual(
            events,
            [("activate",), ("read", 7), ("select", 3, 7)],
        )

    def test_index_selection_stops_when_default_browser_cannot_activate(self) -> None:
        activator = Mock(
            side_effect=PermissionUnavailable(
                "automation",
                "AUTOMATION_TARGET_NOT_RUNNING",
                "默认浏览器当前未运行",
            )
        )
        tab_reader = Mock()
        tab_selector = Mock()

        outcome = handle_tab_command(
            match("tab.navigate", index=3),
            frontmost=lambda: {"app": "ChatGPT", "pid": 99},
            default_browser_activator=activator,
            tab_reader=tab_reader,
            tab_selector=tab_selector,
        )

        self.assertFalse(outcome.success)
        self.assertIn("未运行", outcome.message)
        activator.assert_called_once_with()
        tab_reader.assert_not_called()
        tab_selector.assert_not_called()

    def test_index_selection_retries_activation_once_when_browser_stays_background(self) -> None:
        events: list[tuple[object, ...]] = []
        foreground = iter(
            (
                {"app": "计算器", "pid": 99},
                {"app": "Google Chrome", "pid": 7},
            )
        )
        activation_results = iter(({"active": False}, {"active": True}))

        def read_frontmost() -> dict[str, object]:
            result = next(foreground)
            events.append(("frontmost", result["app"]))
            return result

        def activate_default_browser() -> dict[str, object]:
            events.append(("activate",))
            return next(activation_results)

        def read_tabs(*, pid: int) -> tuple[dict[str, object], ...]:
            events.append(("read", pid))
            return ({"index": 3, "title": "Example Domain", "selected": False},)

        def select_tab(index: int, *, pid: int) -> None:
            events.append(("select", index, pid))

        outcome = handle_tab_command(
            match("tab.navigate", index=3),
            frontmost=read_frontmost,
            default_browser_activator=activate_default_browser,
            tab_reader=read_tabs,
            tab_selector=select_tab,
        )

        self.assertEqual(
            outcome,
            TabOutcome(True, "已切换到第 3 个标签页：Example Domain"),
        )
        self.assertEqual(
            events,
            [
                ("frontmost", "计算器"),
                ("activate",),
                ("activate",),
                ("frontmost", "Google Chrome"),
                ("read", 7),
                ("select", 3, 7),
            ],
        )

    def test_index_selection_stops_after_two_unsuccessful_activation_attempts(self) -> None:
        activator = Mock(return_value={"active": False})
        tab_reader = Mock()
        tab_selector = Mock()

        outcome = handle_tab_command(
            match("tab.navigate", index=3),
            frontmost=lambda: {"app": "计算器", "pid": 99},
            default_browser_activator=activator,
            tab_reader=tab_reader,
            tab_selector=tab_selector,
        )

        self.assertFalse(outcome.success)
        self.assertIn("未切换到前台", outcome.message)
        self.assertEqual(activator.call_count, 2)
        tab_reader.assert_not_called()
        tab_selector.assert_not_called()

    def test_index_selection_requires_default_browser_to_be_frontmost(self) -> None:
        foreground = iter(
            (
                {"app": "ChatGPT", "pid": 99},
                {"app": "ChatGPT", "pid": 99},
            )
        )
        tab_reader = Mock()
        tab_selector = Mock()

        outcome = handle_tab_command(
            match("tab.navigate", index=3),
            frontmost=lambda: next(foreground),
            default_browser_activator=lambda: {"active": True},
            tab_reader=tab_reader,
            tab_selector=tab_selector,
        )

        self.assertFalse(outcome.success)
        self.assertIn("未成为当前 App", outcome.message)
        tab_reader.assert_not_called()
        tab_selector.assert_not_called()

    def test_tab_selection_rejects_missing_ambiguous_or_already_selected(self) -> None:
        cases = (
            (match("tab.navigate", index=4), "序号超出范围"),
            (match("tab.navigate", title="missing"), "没有找到"),
            (match("tab.navigate", title="docs"), "多个"),
            (match("tab.navigate", index=2), "已在第 2 个标签页"),
        )
        tabs = (
            {"index": 1, "title": "Docs", "selected": False},
            {"index": 2, "title": "Mail", "selected": True},
            {"index": 3, "title": "Docs", "selected": False},
        )
        for intent_match, expected in cases:
            with self.subTest(slots=intent_match.slots):
                selector = Mock()
                outcome = handle_tab_command(
                    intent_match,
                    frontmost=lambda: {"app": "Safari", "pid": 7},
                    menu_reader=lambda *, pid: (),
                    invoker=Mock(),
                    tab_reader=lambda *, pid: tabs,
                    tab_selector=selector,
                )

                if "已在" in expected:
                    self.assertTrue(outcome.success)
                else:
                    self.assertFalse(outcome.success)
                self.assertIn(expected, outcome.message)
                selector.assert_not_called()

    def test_unsupported_app_or_action_is_rejected_before_menu_invocation(self) -> None:
        cases = (
            (
                match("tab.manage", action="new"),
                lambda: {"app": "Notes", "pid": 8},
            ),
            (
                match("tab.manage", action="unknown"),
                lambda: {"app": "Safari", "pid": 8},
            ),
            (
                match("tab.navigate", direction="next"),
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

    def test_localized_supported_app_names_are_accepted(self) -> None:
        tabs = (
            {"index": 1, "title": "Docs", "selected": False},
            {"index": 2, "title": "Mail", "selected": True},
        )
        selected = Mock()
        safari_outcome = handle_tab_command(
            match("tab.navigate", index=1),
            frontmost=lambda: {"app": "Safari浏览器", "pid": 7},
            tab_reader=lambda *, pid: tabs,
            tab_selector=selected,
        )

        self.assertEqual(safari_outcome, TabOutcome(True, "已切换到第 1 个标签页：Docs"))
        selected.assert_called_once_with(1, pid=7)

        invoked = Mock()
        terminal_outcome = handle_tab_command(
            match("tab.manage", action="new"),
            frontmost=lambda: {"app": "终端", "pid": 9},
            menu_reader=lambda *, pid: ("Shell/New Tab",),
            invoker=invoked,
        )

        self.assertEqual(terminal_outcome, TabOutcome(True, "已新建标签页"))
        invoked.assert_called_once_with("Shell/New Tab", pid=9)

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

    def test_ambiguous_tab_group_is_rejected_without_pressing(self) -> None:
        selector = Mock()
        outcome = handle_tab_command(
            match("tab.navigate", index=2),
            frontmost=lambda: {"app": "Safari浏览器", "pid": 11},
            tab_reader=lambda *, pid: (_ for _ in ()).throw(
                PermissionUnavailable(
                    "accessibility",
                    "TAB_GROUP_AMBIGUOUS",
                    "当前 App 有多个标签页集合，无法安全确定目标",
                )
            ),
            tab_selector=selector,
        )

        self.assertFalse(outcome.success)
        self.assertIn("标签页结构不明确", outcome.message)
        selector.assert_not_called()
