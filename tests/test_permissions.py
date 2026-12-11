import io
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import ANY, Mock, patch

import main
import permissions
from fastpath import AppResolution
from intent_matcher import IntentMatch
from permissions import (
    NativePermissionRunner,
    PermissionUnavailable,
    RuntimeSafetyState,
    ScreenshotCancelled,
    capture_display_image,
    handle_accessibility_command,
    handle_automation_command,
    handle_screen_capture_command,
    handle_vision_command,
    read_text_context,
    redact_sensitive_text,
    replace_text_value,
    runtime_safety_state,
    send_media_control,
    TextSelectionContext,
    text_history,
)


_runtime_safety_patcher = None


def setUpModule() -> None:
    global _runtime_safety_patcher
    _runtime_safety_patcher = patch.object(
        main,
        "runtime_safety_state",
        return_value=RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    _runtime_safety_patcher.start()


def tearDownModule() -> None:
    if _runtime_safety_patcher is not None:
        _runtime_safety_patcher.stop()


class FakeRunner:
    def __init__(
        self,
        *,
        status: dict[str, object] | None = None,
        error: dict[str, object] | None = None,
        selected_text: str = "选中的测试文本",
    ) -> None:
        self.status = status or {
            "ok": True,
            "accessibility": True,
            "screen_capture": True,
            "vision_ocr": True,
        }
        self.error = error
        self.selected_text = selected_text
        self.calls: list[list[str]] = []
        self.inputs: list[tuple[list[str], str | None]] = []
        self.output_paths: list[Path] = []

    def run(
        self,
        arguments: list[str] | tuple[str, ...],
        *,
        input_text: str | None = None,
    ) -> dict[str, object]:
        self.calls.append(list(arguments))
        self.inputs.append((list(arguments), input_text))
        if self.error is not None:
            raise PermissionUnavailable(
                str(self.error.get("permission", "accessibility")),
                str(self.error["code"]),
                str(self.error["message"]),
            )
        if list(arguments) == ["status"]:
            return self.status
        if list(arguments) == ["ax-insert-text", "--stdin"]:
            return {"ok": True, "verified": True}
        if list(arguments) == ["ax-read-selected"]:
            return {"ok": True, "text": self.selected_text}
        if list(arguments)[:1] == ["screen-capture-info"]:
            return {
                "ok": True,
                "window": {
                    "title": "测试窗口",
                    "app": "Fixture",
                    "pid": 123,
                    "window_id": 456,
                },
            }
        if list(arguments)[:1] == ["screen-capture-expected-window"]:
            output_index = list(arguments).index("--output") + 1
            output_path = Path(list(arguments)[output_index])
            output_path.write_bytes(b"\x89PNG\r\n\x1a\nfixture")
            self.output_paths.append(output_path)
            return {
                "ok": True, "bytes": output_path.stat().st_size,
                "window": {"pid": 123, "window_id": 456},
            }
        if list(arguments)[:1] in (["screen-capture-expected-ocr"], ["ocr-image"]):
            input_or_output = (
                "--output" if "screen-capture-expected-ocr" in arguments else "--input"
            )
            path_index = list(arguments).index(input_or_output) + 1
            image_path = Path(list(arguments)[path_index])
            if input_or_output == "--output":
                image_path.write_bytes(b"\x89PNG\r\n\x1a\nfixture")
                self.output_paths.append(image_path)
            return {
                "ok": True,
                "window": {"pid": 123, "window_id": 456},
                "text": "屏幕文字识别测试\n密码: fake-secret-value",
                "line_count": 2,
                "blocks": [],
            }
        return {"ok": True}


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


class AccessibilityPermissionTest(unittest.TestCase):
    def test_bound_selection_requires_nonempty_text_and_native_binding(self) -> None:
        runner = Mock()
        for reply in ({"text": "合成无令牌"}, {"text": "", "selection_token": "fake"}, {}):
            with self.subTest(reply=reply):
                runner.run.reset_mock()
                runner.run.return_value = reply
                with self.assertRaises(PermissionUnavailable):
                    permissions.read_bound_selected_text(runner=runner)
                runner.run.assert_called_once_with(["ax-read-selected", "--bound"])
        runner.run.return_value = {"text": "合成选区", "selection_token": "focus-a"}
        self.assertEqual(permissions.read_bound_selected_text(runner=runner), ("合成选区", "focus-a"))

    def test_text_context_reads_selection_and_passes_optional_pid(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "role": "AXTextArea",
            "text": "abc",
            "selection_start": 1,
            "selection_length": 2,
            "context_token": "token",
        }

        context = read_text_context(pid=42, runner=runner)

        self.assertEqual(
            context,
            TextSelectionContext(
                role="AXTextArea",
                text="abc",
                selection_start=1,
                selection_length=2,
                context_token="token",
            ),
        )
        runner.run.assert_called_once_with(["ax-text-context", "--pid", "42"])

    def test_text_context_rejects_invalid_native_response(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "role": "AXTextArea",
            "text": "abc",
            "selection_start": "1",
            "selection_length": 0,
            "context_token": "token",
        }

        with self.assertRaisesRegex(RuntimeError, "文本上下文"):
            read_text_context(runner=runner)

    def test_replace_text_value_passes_context_and_stdin(self) -> None:
        runner = Mock()
        runner.run.return_value = {"ok": True, "characters": 3}

        replace_text_value(
            "xyz",
            context_token="token",
            selection_start=2,
            selection_length=0,
            pid=42,
            runner=runner,
        )

        runner.run.assert_called_once_with(
            [
                "ax-replace-value",
                "--context-token",
                "token",
                "--selection-start",
                "2",
                "--selection-length",
                "0",
                "--stdin",
                "--pid",
                "42",
            ],
            input_text="xyz",
        )

    def test_replace_text_value_propagates_context_changed(self) -> None:
        runner = Mock()
        runner.run.side_effect = PermissionUnavailable(
            "system",
            "AX_TEXT_CONTEXT_CHANGED",
            "上下文已变化",
        )

        with self.assertRaisesRegex(PermissionUnavailable, "上下文已变化"):
            replace_text_value(
                "xyz",
                context_token="stale",
                selection_start=1,
                selection_length=0,
                runner=runner,
            )

    def test_text_history_supports_undo_and_redo(self) -> None:
        for action in ("undo", "redo"):
            with self.subTest(action=action):
                runner = Mock()
                runner.run.return_value = {"ok": True}

                text_history(action, pid=42, runner=runner)

                runner.run.assert_called_once_with(
                    ["ax-text-history", "--action", action, "--pid", "42"]
                )

    def test_text_history_rejects_unknown_action(self) -> None:
        with self.assertRaisesRegex(ValueError, "undo.*redo"):
            text_history("delete")

    def test_input_source_helper_uses_fixed_target_and_verifies_result(self) -> None:
        runner = Mock()
        runner.run.return_value = {"changed": False}
        self.assertEqual(permissions.select_input_source("英文", runner=runner), {"changed": False})
        runner.run.assert_called_once_with(["input-source-select", "英文"])
        runner.run.reset_mock()
        with self.assertRaises(ValueError):
            permissions.select_input_source("--pid", runner=runner)
        runner.run.assert_not_called()
        runner.run.return_value = {"changed": 1}
        with self.assertRaises(RuntimeError):
            permissions.select_input_source("中文", runner=runner)

    def test_media_control_uses_fixed_action_arguments(self) -> None:
        runner = Mock()
        runner.run.return_value = {"ok": True, "action": "next"}

        send_media_control("next", runner=runner)

        runner.run.assert_called_once_with(
            ["media-control", "--action", "next"]
        )

    def test_media_control_rejects_unknown_action(self) -> None:
        with self.assertRaisesRegex(ValueError, "媒体控制动作"):
            send_media_control("shell")

    def test_runtime_safety_state_parses_lock_and_secure_input(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "screen_locked": True,
            "secure_input": True,
        }

        state = runtime_safety_state(runner=runner)

        self.assertEqual(
            state,
            RuntimeSafetyState(screen_locked=True, secure_input=True),
        )
        self.assertFalse(state.safe)
        self.assertEqual(state.pause_reason, "screen_locked")
        runner.run.assert_called_once_with(["runtime-safety"])

    def test_runtime_safety_unknown_is_not_a_safe_unlocked_state(self) -> None:
        for native in ({"screen_locked": None}, {}):
            with self.subTest(native=native):
                runner = Mock()
                runner.run.return_value = {"ok": True, "secure_input": False, **native}
                state = runtime_safety_state(runner=runner)
                self.assertIsNone(state.screen_locked)
                self.assertFalse(state.safe)
                self.assertEqual(state.pause_reason, "screen_lock_unknown")

    def test_runtime_safety_state_rejects_invalid_native_response(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "screen_locked": "false",
            "secure_input": False,
        }

        with self.assertRaisesRegex(RuntimeError, "运行时安全状态"):
            runtime_safety_state(runner=runner)

    def test_microphone_occupancy_parses_busy_and_device(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "busy": True,
            "device_name": "测试麦克风",
        }

        state = permissions.microphone_occupancy(runner=runner)

        self.assertTrue(state.busy)
        self.assertEqual(state.device_name, "测试麦克风")
        runner.run.assert_called_once_with(["microphone-occupancy"])

    def test_microphone_occupancy_rejects_invalid_native_response(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "busy": "false",
            "device_name": "测试麦克风",
        }

        with self.assertRaisesRegex(RuntimeError, "麦克风占用状态"):
            permissions.microphone_occupancy(runner=runner)

    def test_ensure_microphone_available_rejects_busy_device(self) -> None:
        with patch.object(
            main,
            "microphone_occupancy",
            return_value=permissions.MicrophoneOccupancyState(
                busy=True,
                device_name="测试麦克风",
            ),
        ):
            with self.assertRaises(permissions.MicrophoneBusy) as raised:
                main.ensure_microphone_available()

        self.assertIn("测试麦克风", str(raised.exception))

    def test_missing_permission_returns_actionable_message(self) -> None:
        runner = FakeRunner(
            error={
                "permission": "accessibility",
                "code": "ACCESSIBILITY_PERMISSION_MISSING",
                "message": "需要辅助功能权限",
            }
        )

        result = handle_accessibility_command(
            "窗口放左边",
            match("window.tile", position="left"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertIn("辅助功能", result.message or "")
        self.assertIn("系统设置", result.message or "")

    def test_fullscreen_requires_explicit_readback_before_reporting_success(self) -> None:
        for flag in (False, None, "true", True):
            with self.subTest(flag=flag):
                runner = Mock()
                runner.run.return_value = {
                    "ok": True, "window": {} if flag is None else {"fullscreen": flag},
                }
                result = handle_accessibility_command(
                    "窗口全屏", match("window.size", action="fullscreen"), runner=runner,
                )
                self.assertIs(result.succeeded, flag is True)
                if flag is not True:
                    self.assertIn("未能确认", result.message or "")
                runner.run.assert_called_once_with(["ax-resize-window", "--action", "fullscreen"])

    def test_window_layout_failure_reports_confirmed_or_unconfirmed_restoration(self) -> None:
        for restored in ("已恢复原位", "未能确认恢复原位"):
            with self.subTest(restored=restored):
                reason = f"窗口最小尺寸超过单格，无法放入，{restored}"
                runner = FakeRunner(error={
                    "permission": "accessibility", "code": "AX_WINDOW_TOO_LARGE", "message": reason,
                })
                result = handle_accessibility_command(
                    "窗口放左边", match("window.tile", position="left"), runner=runner,
                )
                self.assertFalse(result.succeeded)
                self.assertEqual(result.message, reason)

    def test_revocation_during_operation_returns_failure_without_crash(self) -> None:
        runner = FakeRunner(
            error={
                "permission": "accessibility",
                "code": "AX_WRITE_FAILED",
                "message": "无法写入窗口坐标",
            }
        )

        result = handle_accessibility_command(
            "窗口放左边",
            match("window.tile", position="left"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertEqual(
            result.speech_text,
            "辅助功能操作失败，请检查窗口或选中文本后重试",
        )

    def test_selected_text_reads_and_speaks(self) -> None:
        runner = FakeRunner(selected_text="测试选中文本")

        result = handle_accessibility_command(
            "读一下选中的",
            match("text.read_aloud", scope="selection"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.speech_text, "测试选中文本")
        self.assertIn(["ax-read-selected"], runner.calls)

    def test_explicit_selection_read_is_left_for_accessibility_handler(self) -> None:
        result = main.handle_read_aloud_command(
            "读一下选中的",
            main.SessionState(),
        )

        self.assertFalse(result.handled)

    def test_selected_text_write_never_echoes_content(self) -> None:
        runner = FakeRunner()
        secret = "需要写入但不回显"

        result = handle_accessibility_command(
            f"帮我写：{secret}",
            match("text.dictate", content=secret),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertNotIn(secret, result.message or "")
        self.assertNotIn(secret, result.speech_text or "")
        self.assertIn(
            ["ax-insert-text", "--stdin"],
            runner.calls,
        )
        self.assertIn(
            (["ax-insert-text", "--stdin"], secret),
            runner.inputs,
        )

    def test_dictation_context_inserts_at_captured_cursor(self) -> None:
        context = TextSelectionContext(
            role="AXTextArea",
            text="abc",
            selection_start=1,
            selection_length=0,
            context_token="dictation-token",
        )
        with (
            patch.object(permissions, "read_text_context", return_value=context),
            patch.object(
                permissions,
                "replace_text_value",
                return_value={"ok": True, "cursor_restored": True},
            ) as replace,
        ):
            result = handle_accessibility_command(
                "",
                match("text.dictate", content="XY"),
                context_token="dictation-token",
            )

        self.assertTrue(result.handled)
        replace.assert_called_once_with(
            "aXYbc",
            context_token="dictation-token",
            selection_start=3,
            selection_length=0,
            runner=ANY,
        )

    def test_dictation_and_repeat_never_replace_existing_selection(self) -> None:
        for intent in ("text.dictate", "text.edit.repeat"):
            with self.subTest(intent=intent):
                runner = Mock()
                runner.run.return_value = {
                    "role": "AXTextArea", "text": "原文夹具", "selection_start": 1,
                    "selection_length": 2, "context_token": "bound",
                }
                result = handle_accessibility_command(
                    "", match(intent, content="新文字"), context_token="bound", runner=runner,
                )
                self.assertFalse(result.succeeded)
                self.assertIn("光标", result.message or "")
                self.assertEqual([c.args[0][0] for c in runner.run.call_args_list], ["ax-text-context"])

    def test_no_context_dictation_and_repeat_use_only_verified_insertion(self) -> None:
        for intent in ("text.dictate", "text.edit.repeat"):
            for case in ("nonempty_or_unknown", "unverified", "verified"):
                with self.subTest(intent=intent, case=case):
                    runner = Mock()

                    def fake_native(args, **_kwargs):
                        if args[0] == "ax-insert-text" and case == "nonempty_or_unknown":
                            raise PermissionUnavailable(
                                "accessibility", "AX_TEXT_INSERTION_REQUIRED", "fixture",
                            )
                        if args[0] == "ax-text-context":
                            raise PermissionUnavailable(
                                "accessibility", "AX_TEXT_CONTEXT_UNAVAILABLE", "fixture",
                            )
                        return {"ok": True, "verified": case == "verified"}

                    runner.run.side_effect = fake_native
                    result = handle_accessibility_command(
                        "", match(intent, content="新文字"), runner=runner,
                    )
                    self.assertEqual(result.succeeded, case == "verified")
                    self.assertEqual(runner.run.call_args_list[0].args[0][0], "ax-insert-text")
                    if case != "verified":
                        self.assertEqual(runner.run.call_count, 1)
                        self.assertNotIn("已写入", result.message or "")
                        self.assertNotIn("已重复", result.message or "")

    def test_failed_or_stale_ax_dictation_does_not_fall_back_to_clipboard(self) -> None:
        for token, returned_token, expected_calls in (
            (None, None, ["ax-insert-text"]),
            ("before", "before", ["ax-text-context", "ax-replace-value"]),
            ("before", "different", ["ax-text-context"]),
        ):
            with self.subTest(expected_calls=expected_calls):
                runner = Mock()

                def fail_write(arguments, **_kwargs):
                    if arguments[0] == "ax-text-context":
                        return {
                            "role": "AXTextArea",
                            "text": "fixture",
                            "selection_start": 0,
                            "selection_length": 0,
                            "context_token": returned_token,
                        }
                    raise PermissionUnavailable("accessibility", "AX_TEXT_WRITE_FAILED", "AX write failed")

                runner.run.side_effect = fail_write
                with patch.object(permissions.subprocess, "run", side_effect=AssertionError(
                    "must not run a clipboard or keyboard command"
                )):
                    result = handle_accessibility_command(
                        "", match("text.dictate", content="合成测试"),
                        context_token=token, runner=runner,
                    )

                self.assertFalse(result.succeeded)
                self.assertEqual(
                    [call.args[0][0] for call in runner.run.call_args_list], expected_calls
                )

    def test_dictation_captures_post_write_insertion_for_later_rewrite(self) -> None:
        before = TextSelectionContext(
            role="AXTextArea",
            text="abc",
            selection_start=1,
            selection_length=0,
            context_token="before-token",
        )
        after = TextSelectionContext(
            role="AXTextArea",
            text="aXYbc",
            selection_start=3,
            selection_length=0,
            context_token="after-token",
        )
        with (
            patch.object(
                permissions,
                "read_text_context",
                side_effect=[before, after],
            ),
            patch.object(
                permissions,
                "replace_text_value",
                return_value={"ok": True, "cursor_restored": True},
            ),
        ):
            result = handle_accessibility_command(
                "",
                match("text.dictate", content="XY"),
                context_token="before-token",
            )

        self.assertEqual(result.insertion.text, "XY")
        self.assertEqual(result.insertion.full_text, "aXYbc")
        self.assertEqual(result.insertion.selection_start, 1)
        self.assertEqual(result.insertion.selection_length, 2)

    def test_stale_dictation_context_never_calls_replace(self) -> None:
        context = TextSelectionContext(
            role="AXTextArea",
            text="abc",
            selection_start=1,
            selection_length=0,
            context_token="new-token",
        )
        with (
            patch.object(permissions, "read_text_context", return_value=context),
            patch.object(permissions, "replace_text_value") as replace,
        ):
            result = handle_accessibility_command(
                "",
                match("text.dictate", content="XY"),
                context_token="old-token",
            )

        self.assertFalse(result.succeeded)
        self.assertIn("光标或文本已变化", result.message or "")
        replace.assert_not_called()

    def test_delete_sentence_executes_from_current_ax_text_context(self) -> None:
        context = TextSelectionContext(
            role="AXTextArea",
            text="第一句。第二句。",
            selection_start=8,
            selection_length=0,
            context_token="context-token",
        )
        with (
            patch.object(permissions, "read_text_context", return_value=context),
            patch.object(
                permissions,
                "replace_text_value",
                return_value={"ok": True},
            ) as replace,
        ):
            result = handle_accessibility_command(
                "删掉上一句",
                match(
                    "text.edit.delete",
                    unit="sentence",
                    count=1,
                    direction="back",
                ),
            )

        self.assertTrue(result.handled)
        self.assertTrue(result.succeeded)
        replace.assert_called_once_with(
            "第一句。",
            context_token="context-token",
            selection_start=4,
            selection_length=0,
            runner=ANY,
        )

    def test_text_edit_context_changed_keeps_original_text(self) -> None:
        context = TextSelectionContext(
            role="AXTextArea",
            text="第一句。第二句。",
            selection_start=8,
            selection_length=0,
            context_token="stale-token",
        )
        with (
            patch.object(permissions, "read_text_context", return_value=context),
            patch.object(
                permissions,
                "replace_text_value",
                side_effect=PermissionUnavailable(
                    "accessibility",
                    "AX_TEXT_CONTEXT_CHANGED",
                    "光标或文本已变化",
                ),
            ) as replace,
        ):
            result = handle_accessibility_command(
                "删掉上一句",
                match(
                    "text.edit.delete",
                    unit="sentence",
                    count=1,
                    direction="back",
                ),
            )

        self.assertTrue(result.handled)
        self.assertFalse(result.succeeded)
        self.assertIn("光标或文本已变化", result.message or "")
        self.assertEqual(context.text, "第一句。第二句。")
        replace.assert_called_once()

    def test_unsafe_secure_field_never_calls_replace(self) -> None:
        with (
            patch.object(
                permissions,
                "read_text_context",
                side_effect=PermissionUnavailable(
                    "accessibility",
                    "SECURE_FIELD",
                    "安全输入框中的内容不读取",
                ),
            ),
            patch.object(permissions, "replace_text_value") as replace,
        ):
            result = handle_accessibility_command(
                "删掉上一句",
                match(
                    "text.edit.delete",
                    unit="sentence",
                    count=1,
                    direction="back",
                ),
            )

        self.assertTrue(result.handled)
        self.assertFalse(result.succeeded)
        self.assertIn("安全输入框", result.message or "")
        replace.assert_not_called()

    def test_text_history_uses_selected_editor_action(self) -> None:
        with patch.object(
            permissions,
            "text_history",
            return_value={"ok": True},
        ) as history:
            result = handle_accessibility_command(
                "重做",
                match("text.edit.undo", action="redo", count=1),
            )

        self.assertTrue(result.handled)
        self.assertTrue(result.succeeded)
        history.assert_called_once_with("redo", runner=ANY)

    def test_text_edit_reports_cursor_restore_fallback_without_claiming_rollback(self) -> None:
        context = TextSelectionContext(
            role="AXTextArea",
            text="第一句。第二句。",
            selection_start=8,
            selection_length=0,
            context_token="context-token",
        )
        with (
            patch.object(permissions, "read_text_context", return_value=context),
            patch.object(
                permissions,
                "replace_text_value",
                return_value={"ok": True, "cursor_restored": False},
            ),
        ):
            result = handle_accessibility_command(
                "删掉上一句",
                match(
                    "text.edit.delete",
                    unit="sentence",
                    count=1,
                    direction="back",
                ),
            )

        self.assertTrue(result.handled)
        self.assertTrue(result.succeeded)
        self.assertIn("无法恢复光标", result.message or "")
        self.assertNotIn("原文未改变", result.message or "")

    def test_window_and_resize_commands_use_accessibility(self) -> None:
        runner = FakeRunner()

        tile = handle_accessibility_command(
            "窗口放左边",
            match("window.tile", position="left"),
            runner=runner,
        )
        resize = handle_accessibility_command(
            "最大化",
            match("window.size", action="maximize"),
            runner=runner,
        )

        self.assertTrue(tile.handled)
        self.assertTrue(resize.handled)
        self.assertIn(
            ["ax-arrange-window", "--position", "left"],
            runner.calls,
        )
        self.assertIn(
            ["ax-resize-window", "--action", "maximize"],
            runner.calls,
        )

    def test_menu_invocation_uses_exact_path(self) -> None:
        runner = FakeRunner()

        result = handle_accessibility_command(
            "打开文件菜单里的保存",
            match("app.menu_invoke", menu_path="文件/保存"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertIn(
            ["ax-invoke-menu", "--path", "文件/保存"],
            runner.calls,
        )

    def test_menu_titles_reads_current_app_menu_paths(self) -> None:
        runner = Mock()
        runner.run.return_value = {
            "ok": True,
            "pid": 42,
            "titles": ["File/New Tab", "Window/Next Tab"],
        }

        titles = permissions.list_menu_titles(pid=42, runner=runner)

        self.assertEqual(titles, ("File/New Tab", "Window/Next Tab"))
        runner.run.assert_called_once_with(["ax-menu-titles", "--pid", "42"])

    def test_tabs_are_read_and_selected_by_index(self) -> None:
        runner = Mock()
        runner.run.side_effect = [
            {
                "ok": True,
                "pid": 42,
                "tabs": [
                    {"index": 1, "title": "Docs", "selected": False},
                    {"index": 2, "title": "Mail", "selected": True},
                ],
            },
            {"ok": True, "pid": 42, "index": 2, "already_selected": True},
        ]

        tabs = permissions.list_tabs(pid=42, runner=runner)
        selected = permissions.select_tab(2, pid=42, runner=runner)

        self.assertEqual(
            tabs,
            (
                {"index": 1, "title": "Docs", "selected": False},
                {"index": 2, "title": "Mail", "selected": True},
            ),
        )
        self.assertTrue(selected["already_selected"])
        self.assertEqual(
            runner.run.call_args_list,
            [
                unittest.mock.call(["ax-tabs", "--pid", "42"]),
                unittest.mock.call(["ax-select-tab", "--index", "2", "--pid", "42"]),
            ],
        )

    def test_navigation_resolves_title_in_one_native_call_with_stdin(self) -> None:
        runner = Mock()
        runner.run.return_value = {"ok": True, "index": 2, "title": "合成标签", "already_selected": False}
        result = permissions.navigate_tab(pid=42, title="合成标签", runner=runner)
        self.assertEqual(result["index"], 2)
        runner.run.assert_called_once_with(
            ["ax-navigate-tab", "--pid", "42"], input_text='{"index": null, "title": "合成标签"}',
        )

    def test_trash_path_uses_fixed_native_command(self) -> None:
        runner = Mock()
        runner.run.return_value = {"ok": True}

        permissions.trash_path("/Users/example/temporary.txt", runner=runner)

        runner.run.assert_called_once_with(
            ["trash-path", "--path", "/Users/example/temporary.txt"]
        )

    def test_unsafe_menu_is_degraded(self) -> None:
        runner = FakeRunner(
            error={
                "permission": "accessibility",
                "code": "UNSAFE_MENU",
                "message": "该菜单操作可能造成不可逆影响",
            }
        )

        result = handle_accessibility_command(
            "点删除",
            match("app.menu_invoke", menu_path="文件/删除"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertIn("不可逆", result.message or "")

    def test_pipeline_permission_failure_skips_llm(self) -> None:
        with (
            patch.object(
                main,
                "record_audio",
                return_value=main.PROJECT_ROOT / "reports" / "recording.wav",
            ),
            patch.object(main, "transcribe_audio", return_value="窗口放左边"),
            patch.object(
                main,
                "handle_accessibility_command",
                return_value=main.PermissionCommandResult(
                    handled=True,
                    message="需要辅助功能权限",
                    speech_text="需要辅助功能权限",
                ),
            ),
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            main.run_voice_turn(main.SessionState())

        chat.assert_not_called()
        speak.assert_called_once_with("需要辅助功能权限")

    def test_automation_switch_resolves_running_app_and_activates(self) -> None:
        runner = Mock()
        runner.run.return_value = {"ok": True, "active": True}
        app_path = main.PROJECT_ROOT / "tests" / "fixtures" / "Finder.app"

        with patch(
            "fastpath.resolve_app_path",
            return_value=AppResolution(path=app_path, match_count=1),
        ):
            result = handle_automation_command(
                match("app.switch", app="Finder"),
                runner=runner,
            )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, "automation")
        self.assertEqual(result.message, "已切换到 Finder")
        self.assertTrue(result.succeeded)
        runner.run.assert_called_once_with(
            ["automation-activate", "--app-path", str(app_path), "--prompt"],
        )

    def test_default_browser_activation_uses_native_resolver(self) -> None:
        runner = FakeRunner()

        result = permissions.activate_default_browser(runner=runner)

        self.assertEqual(result, {"ok": True})
        self.assertIn(
            ["automation-activate-default-browser", "--prompt"],
            runner.calls,
        )

    def test_automation_permission_missing_degrades(self) -> None:
        runner = FakeRunner(
            error={
                "permission": "automation",
                "code": "AUTOMATION_PERMISSION_MISSING",
                "message": "需要 Automation 权限",
            }
        )
        app_path = main.PROJECT_ROOT / "tests" / "fixtures" / "Finder.app"

        with patch(
            "fastpath.resolve_app_path",
            return_value=AppResolution(path=app_path, match_count=1),
        ):
            result = handle_automation_command(
                match("app.switch", app="Finder"),
                runner=runner,
            )

        self.assertTrue(result.handled)
        self.assertIn("自动化", result.message or "")
        self.assertIn("系统设置", result.message or "")

    def test_automation_target_not_running_degrades(self) -> None:
        runner = FakeRunner(
            error={
                "permission": "automation",
                "code": "AUTOMATION_TARGET_NOT_RUNNING",
                "message": "目标 App 当前未运行",
            }
        )
        app_path = main.PROJECT_ROOT / "tests" / "fixtures" / "Finder.app"

        with patch(
            "fastpath.resolve_app_path",
            return_value=AppResolution(path=app_path, match_count=1),
        ):
            result = handle_automation_command(
                match("app.switch", app="Finder"),
                runner=runner,
            )

        self.assertEqual(result.message, "目标 App 当前未运行，请先打开它")

    def test_automation_revocation_is_detected_on_next_operation(self) -> None:
        app_path = main.PROJECT_ROOT / "tests" / "fixtures" / "Finder.app"
        runner = Mock()
        runner.run.side_effect = [
            {"ok": True, "active": True},
            PermissionUnavailable(
                "automation",
                "AUTOMATION_PERMISSION_DENIED",
                "Automation 权限已被拒绝",
            ),
        ]

        with patch(
            "fastpath.resolve_app_path",
            return_value=AppResolution(path=app_path, match_count=1),
        ):
            first = handle_automation_command(
                match("app.switch", app="Finder"),
                runner=runner,
            )
            second = handle_automation_command(
                match("app.switch", app="Finder"),
                runner=runner,
            )

        self.assertEqual(first.message, "已切换到 Finder")
        self.assertIn("已被拒绝", second.message or "")
        self.assertEqual(runner.run.call_count, 2)

    def test_automation_direction_is_not_handled(self) -> None:
        result = handle_automation_command(
            match("app.switch", direction="next"),
            runner=FakeRunner(),
        )

        self.assertFalse(result.handled)

    def test_current_window_capture_announces_and_cleans_temp_file(self) -> None:
        runner = FakeRunner()
        output = io.StringIO()

        with redirect_stdout(output):
            result = handle_screen_capture_command(
                match("sys.screenshot", scope="window"),
                runner=runner,
            )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, "screen_capture")
        self.assertEqual(result.message, "已截取当前窗口并复制到剪贴板")
        self.assertIn("正在读取 测试窗口", output.getvalue())
        self.assertEqual(len(runner.output_paths), 1)
        self.assertFalse(runner.output_paths[0].exists())
        self.assertIn(
            ["screen-copy-image", "--input", str(runner.output_paths[0])],
            runner.calls,
        )

    def test_window_capture_and_ocr_send_announced_identity_to_native_helper(self) -> None:
        for intent, command, route in (
            (match("sys.screenshot", scope="window"), "screen-capture-expected-window", handle_screen_capture_command),
            (match("screen.extract", scope="window", type="text"), "screen-capture-expected-ocr", handle_vision_command),
        ):
            with self.subTest(command=command):
                class SwitchedWindowRunner(FakeRunner):
                    def run(self, args, **kwargs):
                        if args[0] == command and args[-5:] == [
                            "--pid", "123", "--expected-window-id", "456", "--prompt",
                        ]:
                            raise PermissionUnavailable(
                                "screen_capture", "SCREEN_CAPTURE_WINDOW_CHANGED", "窗口已切换",
                            )
                        return super().run(args, **kwargs)

                runner = SwitchedWindowRunner()
                with redirect_stdout(io.StringIO()):
                    result = route(intent, runner=runner)

                self.assertFalse(result.succeeded)
                self.assertIn("窗口已变化或无法核对", result.message or "")
                self.assertEqual(runner.output_paths, [])

    def test_stale_window_hint_never_publishes_a_different_window(self) -> None:
        hint = {"title": "原窗口", "pid": 123, "window_id": 456}

        for operation in ("screenshot", "ocr"):
            for identity in (
                {"pid": 124, "window_id": 456},
                {"pid": 123, "window_id": 457},
                {"pid": 123},
            ):
                with self.subTest(operation=operation, identity=identity):
                    runner = FakeRunner()
                    captured_paths = []

                    def capture(path, **kwargs):
                        path.write_bytes(b"temporary screenshot")
                        captured_paths.append(path)
                        return {"window": identity, "text": "未告知窗口的原文"}

                    with (
                        patch("permissions.capture_window_info", return_value=hint),
                        patch("permissions.capture_window_image", side_effect=capture),
                        patch("permissions.capture_window_ocr", side_effect=capture),
                        patch("permissions.copy_image_to_clipboard") as copy,
                        redirect_stdout(io.StringIO()),
                    ):
                        if operation == "screenshot":
                            result = handle_screen_capture_command(
                                match("sys.screenshot", scope="window"), runner=runner,
                            )
                        else:
                            result = handle_vision_command(
                                match("screen.extract", scope="window", type="text"), runner=runner,
                            )

                    self.assertFalse(result.succeeded)
                    self.assertIn("窗口已变化或无法核对", result.message or "")
                    self.assertNotIn("未告知窗口的原文", result.message or "")
                    copy.assert_not_called()
                    self.assertEqual(len(captured_paths), 1)
                    self.assertFalse(captured_paths[0].exists())

    def test_current_window_capture_permission_missing_degrades(self) -> None:
        runner = FakeRunner(
            error={
                "permission": "screen_capture",
                "code": "SCREEN_CAPTURE_PERMISSION_MISSING",
                "message": "需要屏幕录制权限",
            }
        )

        result = handle_screen_capture_command(
            match("sys.screenshot", scope="window"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertIn("屏幕录制", result.message or "")
        self.assertIn("系统设置", result.message or "")

    def test_screen_capture_revocation_mid_read_degrades(self) -> None:
        runner = Mock()
        runner.run.side_effect = [
            {
                "ok": True,
                "window": {"title": "测试窗口", "app": "Fixture", "pid": 123, "window_id": 456},
            },
            PermissionUnavailable(
                "screen_capture",
                "SCREEN_CAPTURE_PERMISSION_MISSING",
                "屏幕录制权限在读取过程中被撤销",
            ),
        ]

        result = handle_screen_capture_command(
            match("sys.screenshot", scope="window"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertIn("屏幕录制", result.message or "")

    def test_full_screen_capture_copies_to_clipboard(self) -> None:
        runner = FakeRunner()
        with patch(
            "permissions.capture_display_image",
            side_effect=lambda path, *, selection=False: path.write_bytes(b"png"),
        ) as capture:
            result = handle_screen_capture_command(
                match("sys.screenshot", scope="full", destination="clipboard"),
                runner=runner,
            )

        self.assertTrue(result.handled)
        self.assertEqual(result.message, "已截取整个屏幕并复制到剪贴板")
        capture.assert_called_once()
        self.assertFalse(capture.call_args.args[0].exists())

    def test_screenshot_clipboard_publication_failure_does_not_report_success_or_retry(self) -> None:
        runner = FakeRunner()
        fake_run = runner.run

        def fail_publication(arguments, **kwargs):
            result = fake_run(arguments, **kwargs)
            if arguments[0] == "screen-copy-image":
                raise PermissionUnavailable("system", "CLIPBOARD_WRITE_FAILED", "无法把截图写入剪贴板")
            return result

        with patch.object(runner, "run", side_effect=fail_publication):
            result = handle_screen_capture_command(
                match("sys.screenshot", scope="window", destination="clipboard"),
                runner=runner,
            )

        self.assertFalse(result.succeeded)
        self.assertIn("无法把截图写入剪贴板", result.message or "")
        self.assertEqual([call[0] for call in runner.calls], [
            "screen-capture-info", "screen-capture-expected-window", "screen-copy-image",
        ])
        self.assertFalse(runner.output_paths[0].exists())

    def test_selection_cancel_returns_cancelled_without_copy(self) -> None:
        runner = FakeRunner()
        with patch(
            "permissions.capture_display_image",
            side_effect=ScreenshotCancelled("用户取消"),
        ):
            result = handle_screen_capture_command(
                match("sys.screenshot", scope="selection", destination="clipboard"),
                runner=runner,
            )

        self.assertTrue(result.handled)
        self.assertFalse(result.succeeded)
        self.assertEqual(result.message, "已取消截图")
        self.assertNotIn(
            ["screen-copy-image"],
            [call[:1] for call in runner.calls],
        )

    def test_scoped_screenshot_saves_atomically_to_known_directory(self) -> None:
        runner = FakeRunner()
        with tempfile.TemporaryDirectory() as temp_dir:
            destination_dir = Path(temp_dir)
            with (
                patch.dict(
                    "permissions.SCREENSHOT_DIRECTORIES",
                    {"Desktop": destination_dir},
                ),
                patch(
                    "permissions.capture_display_image",
                    side_effect=lambda path, *, selection=False: path.write_bytes(b"png"),
                ),
            ):
                result = handle_screen_capture_command(
                    match(
                        "sys.screenshot",
                        scope="full",
                        destination="Desktop",
                    ),
                    runner=runner,
                )

            saved = list(destination_dir.glob("*.png"))
            self.assertTrue(result.handled)
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].read_bytes(), b"png")
            self.assertIn(str(saved[0]), result.message or "")

    def test_screenshot_does_not_overwrite_file_created_at_publication(self) -> None:
        native_replace = permissions.os.replace
        native_link = permissions.os.link
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp)
            competing_files = []

            def collide_once(publish, source, target):
                if not competing_files and target.parent == destination:
                    target.write_bytes(b"user file")
                    competing_files.append(target)
                return publish(source, target)

            with (
                patch.dict("permissions.SCREENSHOT_DIRECTORIES", {"Desktop": destination}),
                patch("permissions.capture_display_image", side_effect=lambda path, **kwargs: path.write_bytes(b"png")),
                patch("permissions.os.replace", side_effect=lambda source, target: collide_once(native_replace, source, target)),
                patch("permissions.os.link", side_effect=lambda source, target: collide_once(native_link, source, target)),
                redirect_stdout(io.StringIO()),
            ):
                result = handle_screen_capture_command(
                    match("sys.screenshot", scope="full", destination="Desktop"), runner=FakeRunner(),
                )

            self.assertTrue(result.succeeded)
            self.assertEqual(len(competing_files), 1)
            self.assertEqual(competing_files[0].read_bytes(), b"user file")
            saved = next(path for path in destination.glob("*.png") if path != competing_files[0])
            self.assertTrue(saved.name.endswith("-2.png"))
            self.assertEqual(saved.read_bytes(), b"png")

    def test_capture_display_image_uses_fixed_args_for_selection(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "selection.png"

            def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
                output.write_bytes(b"png")
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch("permissions.subprocess.run", side_effect=fake_run) as run:
                capture_display_image(output, selection=True)

        self.assertEqual(run.call_args.args[0][0], "/usr/sbin/screencapture")
        self.assertIn("-i", run.call_args.args[0])
        self.assertIn("-x", run.call_args.args[0])

    def test_capture_display_image_empty_output_is_cancelled(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "selection.png"
            with patch(
                "permissions.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ):
                with self.assertRaises(ScreenshotCancelled):
                    capture_display_image(output, selection=True)

    def test_window_ocr_redacts_before_display_and_cleans_temp_file(self) -> None:
        runner = FakeRunner()
        output = io.StringIO()

        with redirect_stdout(output):
            result = handle_vision_command(
                match("screen.extract", scope="window", type="text"),
                runner=runner,
            )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, "vision_ocr")
        self.assertIn("屏幕文字识别测试", result.message or "")
        self.assertIn("[已脱敏]", result.message or "")
        self.assertNotIn("fake-secret-value", result.message or "")
        self.assertIn("正在读取 测试窗口", output.getvalue())
        self.assertEqual(len(runner.output_paths), 1)
        self.assertFalse(runner.output_paths[0].exists())
        self.assertIn(
            ["screen-capture-expected-ocr", "--output", str(runner.output_paths[0]), "--pid", "123",
             "--expected-window-id", "456", "--prompt"],
            runner.calls,
        )

    def test_window_ocr_screen_permission_missing_degrades(self) -> None:
        runner = FakeRunner(
            error={
                "permission": "screen_capture",
                "code": "SCREEN_CAPTURE_PERMISSION_MISSING",
                "message": "需要屏幕录制权限",
            }
        )

        result = handle_vision_command(
            match("screen.extract", scope="window", type="text"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertIn("屏幕录制", result.message or "")

    def test_window_ocr_vision_failure_degrades(self) -> None:
        runner = Mock()
        runner.run.side_effect = [
            {
                "ok": True,
                "window": {"title": "测试窗口", "app": "Fixture", "pid": 123, "window_id": 456},
            },
            PermissionUnavailable(
                "vision",
                "VISION_RECOGNITION_FAILED",
                "Vision OCR 执行失败",
            ),
        ]

        result = handle_vision_command(
            match("screen.extract", scope="window", type="text"),
            runner=runner,
        )

        self.assertTrue(result.handled)
        self.assertIn("文字识别失败", result.message or "")

    def test_ocr_non_text_type_is_not_expanded(self) -> None:
        result = handle_vision_command(
            match("screen.extract", scope="window", type="table"),
            runner=FakeRunner(),
        )

        self.assertTrue(result.handled)
        self.assertIn("纯文本", result.message or "")

    def test_ocr_no_text_returns_explicit_message(self) -> None:
        runner = Mock()
        window = {"title": "测试窗口", "app": "Fixture", "pid": 123, "window_id": 456}
        runner.run.side_effect = [
            {"ok": True, "window": window},
            {"ok": True, "window": window, "text": "", "line_count": 0, "blocks": []},
        ]

        result = handle_vision_command(
            match("screen.extract", scope="window", type="text"),
            runner=runner,
        )

        self.assertEqual(result.message, "当前窗口没有识别到文字")

    def test_selected_text_is_not_intercepted_by_clipboard_read_aloud(self) -> None:
        with (
            patch.object(
                main,
                "record_audio",
                return_value=main.PROJECT_ROOT / "reports" / "recording.wav",
            ),
            patch.object(main, "transcribe_audio", return_value="读一下选中的"),
            patch.object(
                main,
                "handle_accessibility_command",
                return_value=main.PermissionCommandResult(
                    handled=True,
                    message="正在朗读选中的 4 个字符。",
                    speech_text="选中文本",
                ),
            ) as accessibility,
            patch.object(
                main,
                "handle_read_aloud_command",
                return_value=main.ReadAloudResult(handled=False),
            ) as read_aloud,
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            with patch("sys.stdout"):
                main.run_voice_turn(main.SessionState())

        accessibility.assert_called_once()
        read_aloud.assert_called_once_with("读一下选中的", ANY)
        chat.assert_not_called()
        speak.assert_called_once_with("选中文本")

    def test_pipeline_app_switch_uses_appleevents_before_llm(self) -> None:
        with (
            patch.object(
                main,
                "record_audio",
                return_value=main.PROJECT_ROOT / "reports" / "recording.wav",
            ),
            patch.object(main, "transcribe_audio", return_value="切到访达"),
            patch.object(
                main,
                "handle_accessibility_command",
                return_value=main.PermissionCommandResult(handled=False),
            ),
            patch.object(
                main,
                "handle_automation_command",
                return_value=main.PermissionCommandResult(
                    handled=True,
                    message="已切换到 Finder",
                    speech_text="已切换到 Finder",
                    kind="automation",
                ),
            ) as automation,
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            with patch("sys.stdout"):
                main.run_voice_turn(main.SessionState())

        automation.assert_called_once()
        chat.assert_not_called()
        speak.assert_called_once_with("已切换到 Finder")

    def test_pipeline_window_capture_uses_screen_route_before_llm(self) -> None:
        with (
            patch.object(
                main,
                "record_audio",
                return_value=main.PROJECT_ROOT / "reports" / "recording.wav",
            ),
            patch.object(main, "transcribe_audio", return_value="截当前窗口"),
            patch.object(
                main,
                "handle_accessibility_command",
                return_value=main.PermissionCommandResult(handled=False),
            ),
            patch.object(
                main,
                "handle_automation_command",
                return_value=main.PermissionCommandResult(handled=False),
            ),
            patch.object(
                main,
                "handle_screen_capture_command",
                return_value=main.PermissionCommandResult(
                    handled=True,
                    message="已截取当前窗口并复制到剪贴板",
                    speech_text="已截取当前窗口并复制到剪贴板",
                    kind="screen_capture",
                ),
            ) as screen_capture,
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            with patch("sys.stdout"):
                main.run_voice_turn(main.SessionState())

        screen_capture.assert_called_once()
        chat.assert_not_called()
        speak.assert_called_once_with("已截取当前窗口并复制到剪贴板")

    def test_pipeline_window_ocr_uses_vision_route_before_llm(self) -> None:
        with (
            patch.object(
                main,
                "record_audio",
                return_value=main.PROJECT_ROOT / "reports" / "recording.wav",
            ),
            patch.object(main, "transcribe_audio", return_value="提取当前窗口的文字"),
            patch.object(
                main,
                "handle_accessibility_command",
                return_value=main.PermissionCommandResult(handled=False),
            ),
            patch.object(
                main,
                "handle_automation_command",
                return_value=main.PermissionCommandResult(handled=False),
            ),
            patch.object(
                main,
                "handle_screen_capture_command",
                return_value=main.PermissionCommandResult(handled=False),
            ),
            patch.object(
                main,
                "handle_vision_command",
                return_value=main.PermissionCommandResult(
                    handled=True,
                    message="当前窗口文字（已脱敏）：\n测试文字",
                    speech_text="已提取当前窗口文字，共 4 个字符",
                    kind="vision_ocr",
                ),
            ) as vision,
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
        ):
            with patch("sys.stdout"):
                main.run_voice_turn(main.SessionState())

        vision.assert_called_once()
        chat.assert_not_called()
        speak.assert_called_once_with("已提取当前窗口文字，共 4 个字符")


class NativePermissionRunnerTest(unittest.TestCase):
    def test_missing_helper_returns_actionable_error(self) -> None:
        runner = NativePermissionRunner(
            helper=main.PROJECT_ROOT / ".build" / "missing-permissions"
        )

        with self.assertRaises(PermissionUnavailable) as raised:
            runner.run(["status"])

        self.assertEqual(raised.exception.code, "HELPER_NOT_BUILT")
        self.assertIn("make build-permissions", raised.exception.message)

    def test_malformed_native_response_is_a_permission_error(self) -> None:
        runner = NativePermissionRunner()
        completed = Mock(returncode=0, stdout="not-json")

        with patch("permissions.subprocess.run", return_value=completed):
            with self.assertRaises(PermissionUnavailable) as raised:
                runner.run(["status"])

        self.assertEqual(raised.exception.code, "INVALID_RESPONSE")


class RedactionTest(unittest.TestCase):
    def test_redacts_required_sensitive_values(self) -> None:
        text = (
            "密码: abc123\n"
            "卡号 6222 0212 3456 7890\n"
            "身份证 11010519900307123X\n"
            "API key sk-super-secret-value-123\n"
        )

        redacted = redact_sensitive_text(text)

        self.assertNotIn("abc123", redacted)
        self.assertNotIn("6222 0212 3456 7890", redacted)
        self.assertNotIn("11010519900307123X", redacted)
        self.assertNotIn("sk-super-secret-value-123", redacted)
        self.assertIn("[已脱敏]", redacted)
        self.assertIn("[银行卡号已脱敏]", redacted)
        self.assertIn("[身份证号已脱敏]", redacted)
        self.assertIn("[密钥已脱敏]", redacted)

    def test_normal_text_is_preserved(self) -> None:
        text = "DaSheng 权限验证通过，普通数字 2026。"
        self.assertEqual(redact_sensitive_text(text), text)

    def test_redaction_is_idempotent(self) -> None:
        once = redact_sensitive_text("密码=hello 卡号 6222021234567890")
        self.assertEqual(redact_sensitive_text(once), once)

    def test_redacts_api_key_next_to_cjk_characters(self) -> None:
        text = "确认执行sk-abcdefghijklmnopqrstuvwxyz后继续"

        redacted = redact_sensitive_text(text)

        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", redacted)
        self.assertIn("[密钥已脱敏]", redacted)


if __name__ == "__main__":
    unittest.main()


def test_native_ax_does_not_choose_first_of_two_distinct_complete_menu_paths(tmp_path):
    import sys

    import pytest

    if sys.platform != "darwin":
        pytest.skip("测试原生菜单匹配源码需要 macOS SDK")
    root = Path(__file__).resolve().parents[1]
    raw = (root / "native/permission_helper.swift").read_text()
    start = raw.index("func normalizedMenuTitle(")
    end = raw.index("func unsafeMenuPath(", start)
    template = (root / "tests/fixtures/ax_unique_menu.swift").read_text()
    source = tmp_path / "test_ax_menu.swift"
    source.write_text(template.replace("// PRODUCTION", raw[start:end]))
    result = subprocess.run(["/usr/bin/swift", str(source)], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_menu_failure_guidance_describes_requested_action_and_never_retries():
    from unittest.mock import Mock, patch

    expected = "未执行指定菜单项"
    for code in ("MENU_ITEM_NOT_FOUND", "MENU_ITEM_DISABLED", "MENU_ITEM_AMBIGUOUS"):
        error = PermissionUnavailable("accessibility", code, "synthetic")
        runner = Mock()
        runner.run.side_effect = error
        result = handle_accessibility_command(
            "", match("app.menu_invoke", menu_path="编辑/全选"), runner=runner,
        )
        assert result.handled and not result.succeeded
        assert result.message is not None and expected in result.message
        assert "撤销" not in result.message and "手动" in result.message
        runner.run.assert_called_once()

        if code != "MENU_ITEM_AMBIGUOUS":
            with patch("permissions.text_history", side_effect=error) as history:
                undo = handle_accessibility_command("", match("text.edit.undo", action="undo"))
            assert undo.message is not None and "撤销或重做" in undo.message
            assert not undo.succeeded
            history.assert_called_once()


def test_tab_menu_unavailable_reports_tab_action_not_text_history():
    from tab_control import handle_tab_command

    invoker = unittest.mock.Mock(side_effect=PermissionUnavailable("accessibility", "MENU_ITEM_DISABLED", "synthetic"))
    result = handle_tab_command(
        match("tab.manage", action="new"),
        frontmost=lambda: {"app": "Safari", "pid": 7},
        menu_reader=lambda **_: ("File/New Tab",),
        invoker=invoker,
    )
    assert not result.success
    assert "未执行指定菜单项" in result.message and "撤销" not in result.message
    invoker.assert_called_once()


def test_permission_diagnostics_do_not_request_or_infer_authorization():
    runner = FakeRunner(status={"ok": True, "accessibility": False,
                                "screen_capture": False, "vision_ocr": True})
    assert permissions.permission_status(runner)["accessibility"] is False
    assert permissions.permission_status(runner)["screen_capture"] is False

    app_path = Path("/fixture/Running.app")
    automation = Mock()
    automation.run.return_value = {"ok": True, "running": True, "permission": "denied"}
    assert permissions.automation_status(app_path, runner=automation)["permission"] == "denied"

    assert runner.calls == [["status"], ["status"]]
    automation.run.assert_called_once_with(["automation-status", "--app-path", str(app_path)])
