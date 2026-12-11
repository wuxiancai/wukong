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
        for slots, native_result, expected in (
            ({"index": 2}, {"index": 2, "title": "Mail", "already_selected": False}, "已切换到第 2 个标签页：Mail"),
            ({"title": "docs"}, {"index": 1, "title": "Docs", "already_selected": False}, "已切换到第 1 个标签页：Docs"),
            ({"title": "docs"}, {"index": 1, "title": "Docs", "already_selected": True}, "已在第 1 个标签页：Docs"),
        ):
            with self.subTest(slots=slots, native_result=native_result):
                navigator = Mock(return_value=native_result)
                outcome = handle_tab_command(
                    match("tab.navigate", **slots),
                    frontmost=lambda: {"app": "Safari", "pid": 7},
                    invoker=Mock(side_effect=AssertionError("不能走菜单")),
                    tab_navigator=navigator,
                )
                self.assertEqual(outcome, TabOutcome(True, expected))
                navigator.assert_called_once_with(pid=7, **slots)

    def test_index_selection_activates_default_browser_before_selecting(self) -> None:
        for retries, app in ((0, "Safari浏览器"), (1, "Google Chrome")):
            with self.subTest(retries=retries):
                events = []
                foreground = iter(({"app": "ChatGPT", "pid": 99}, {"app": app, "pid": 7}))
                activation = iter([False] * retries + [True])

                def navigate(*, pid, index):
                    events.append(("navigate", pid, index))
                    return {"index": index, "title": "Docs", "already_selected": False}

                outcome = handle_tab_command(
                    match("tab.navigate", index=3),
                    frontmost=lambda: next(foreground),
                    default_browser_activator=lambda: events.append(("activate",)) or {"active": next(activation), "pid": 7},
                    tab_navigator=navigate,
                )
                self.assertEqual(outcome, TabOutcome(True, "已切换到第 3 个标签页：Docs"))
                self.assertEqual(events, [("activate",)] * (retries + 1) + [("navigate", 7, 3)])

    def test_index_selection_stops_when_default_browser_cannot_activate(self) -> None:
        for activation, expected, calls in (
            (PermissionUnavailable("automation", "AUTOMATION_TARGET_NOT_RUNNING", "默认浏览器当前未运行"), "未运行", 1),
            ({"active": False}, "未切换到前台", 2),
            ({"active": True}, "未成为当前 App", 1),
        ):
            with self.subTest(expected=expected):
                activator = Mock(
                    side_effect=activation if isinstance(activation, Exception) else None,
                    return_value=activation,
                )
                navigator = Mock()
                outcome = handle_tab_command(
                    match("tab.navigate", index=3),
                    frontmost=lambda: {"app": "ChatGPT", "pid": 99},
                    default_browser_activator=activator,
                    tab_navigator=navigator,
                )
                self.assertFalse(outcome.success)
                self.assertIn(expected, outcome.message)
                self.assertEqual(activator.call_count, calls)
                navigator.assert_not_called()

    def test_a_different_supported_browser_is_not_the_activated_default(self) -> None:
        navigator = Mock()
        foreground = iter(({"app": "ChatGPT", "pid": 99}, {"app": "Safari", "pid": 17}))
        outcome = handle_tab_command(
            match("tab.navigate", index=1),
            frontmost=lambda: next(foreground),
            default_browser_activator=lambda: {"active": True, "pid": 123},
            tab_navigator=navigator,
        )
        self.assertEqual(outcome, TabOutcome(False, "默认浏览器未成为当前 App，未选择标签页"))
        navigator.assert_not_called()

    def test_tab_selection_reports_native_rejection_without_fallback(self) -> None:
        for code, expected in (
            ("TAB_INDEX_OUT_OF_RANGE", "标签页序号超出范围"),
            ("TAB_TITLE_NOT_FOUND", "没有找到匹配的标签页"),
            ("TAB_TITLE_AMBIGUOUS", "找到多个同名标签页，未执行"),
            ("TAB_TARGET_CHANGED", "原窗口或标签已变化，未选择"),
        ):
            with self.subTest(code=code):
                navigator = Mock(side_effect=PermissionUnavailable("accessibility", code, expected))
                outcome = handle_tab_command(
                    match("tab.navigate", title="docs"),
                    frontmost=lambda: {"app": "Safari", "pid": 7},
                    invoker=Mock(side_effect=AssertionError("不能走菜单")),
                    tab_navigator=navigator,
                )
                self.assertEqual(outcome, TabOutcome(False, expected))
                navigator.assert_called_once_with(pid=7, title="docs")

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
        selected = Mock(return_value={"index": 1, "title": "Docs", "already_selected": False})
        safari_outcome = handle_tab_command(
            match("tab.navigate", index=1),
            frontmost=lambda: {"app": "Safari浏览器", "pid": 7},
            tab_navigator=selected,
        )

        self.assertEqual(safari_outcome, TabOutcome(True, "已切换到第 1 个标签页：Docs"))
        selected.assert_called_once_with(index=1, pid=7)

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
        navigator = Mock(side_effect=PermissionUnavailable("accessibility", "TAB_GROUP_AMBIGUOUS", "ambiguous"))
        outcome = handle_tab_command(
            match("tab.navigate", index=2),
            frontmost=lambda: {"app": "Safari浏览器", "pid": 11},
            tab_navigator=navigator,
        )
        self.assertEqual(outcome, TabOutcome(False, "当前 App 的标签页结构不明确，未执行切换"))
        navigator.assert_called_once_with(pid=11, index=2)


def test_native_navigation_compares_window_and_tab_object_before_pressing(tmp_path):
    from pathlib import Path
    import subprocess
    import sys

    import pytest

    if sys.platform != "darwin":
        pytest.skip("测试 Swift 原生决策路径需要 macOS SDK")
    root = Path(__file__).resolve().parents[1]
    raw = (root / "native/permission_helper.swift").read_text()
    start = raw.index("private struct TabNavigationSelector:")
    end = raw.index("struct TabCloseTarget:", start)
    template = (root / "tests/fixtures/tab_navigation_guard.swift").read_text()
    source = tmp_path / "test_navigation.swift"
    source.write_text(template.replace("// PRODUCTION", raw[start:end]))
    # 只运行带假 AX/工作空间的源码，禁止启动真 helper 或触碰真实浏览器。
    result = subprocess.run(["/usr/bin/swift", str(source)], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
