"""macOS 系统权限适配、主链路分流与敏感文本脱敏。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Callable, Protocol, Sequence

from operation_timeout import effective_command_timeout
from text_editing import (
    TextEditContext,
    TextInsertion,
    delete_all,
    delete_characters,
    delete_paragraph,
    delete_sentence,
    insert_text,
)


PROJECT_ROOT = Path(__file__).resolve().parent
PERMISSION_HELPER = PROJECT_ROOT / ".build" / "dasheng-permissions"
SCREENSHOT_COMMAND = Path("/usr/sbin/screencapture")
SCREENSHOT_DIRECTORIES = {
    "Desktop": Path.home() / "Desktop",
    "Downloads": Path.home() / "Downloads",
    "Documents": Path.home() / "Documents",
}
PERMISSION_SETTINGS_URL = (
    "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
)
AUTOMATION_SETTINGS_URL = (
    "x-apple.systempreferences:com.apple.preference.security?Privacy_Automation"
)


class CommandRunner(Protocol):
    def run(
        self,
        arguments: Sequence[str],
        *,
        input_text: str | None = None,
    ) -> dict[str, object]: ...


class PermissionUnavailable(RuntimeError):
    """权限缺失或执行中被撤销，可由主流程转换为中文降级提示。"""

    def __init__(self, permission: str, code: str, message: str) -> None:
        super().__init__(message)
        self.permission = permission
        self.code = code
        self.message = message


class ScreenshotCancelled(RuntimeError):
    """用户取消交互式截图。"""


class MicrophoneBusy(RuntimeError):
    """默认输入设备正被其他进程使用。"""

    def __init__(self, device_name: str) -> None:
        self.device_name = device_name
        super().__init__(
            f"麦克风当前忙（{device_name}），请稍后重试"
        )


@dataclass(frozen=True)
class RuntimeSafetyState:
    screen_locked: bool | None
    secure_input: bool

    @property
    def safe(self) -> bool:
        return self.screen_locked is False and not self.secure_input

    @property
    def pause_reason(self) -> str | None:
        if self.screen_locked:
            return "screen_locked"
        if self.secure_input:
            return "secure_input"
        if self.screen_locked is None:
            return "screen_lock_unknown"
        return None


class SystemStateManager:
    """归拢宿主暂停、主动锁屏与原生探针；暂停不等于已观测到锁屏。"""

    def __init__(self, probe: Callable[[], RuntimeSafetyState]) -> None:
        self._probe = probe
        self._guard = Lock()
        self._stop_reason: str | None = None
        self._generation = 0

    @property
    def stop_reason(self) -> str | None:
        with self._guard:
            return self._stop_reason

    def suspend(self) -> None:
        self._stop("system_session_suspended")

    def request_lock(self) -> None:
        self._stop("lock_requested")

    def finish_lock_request(self) -> bool:
        with self._guard:
            if self._stop_reason != "lock_requested":
                return False
            self._stop_reason = "lock_resume_required"
            self._generation += 1
            return True

    def _stop(self, reason: str) -> None:
        with self._guard:
            if self._stop_reason != "lock_requested":
                self._stop_reason = reason
                self._generation += 1

    def read(self, *, resume: bool = False) -> RuntimeSafetyState:
        with self._guard:
            reason = self._stop_reason
            if reason == "lock_requested" or (reason is not None and not resume):
                return RuntimeSafetyState(None, False)
            generation = self._generation

        # 不持锁等 helper；期间若有暂停事件，旧读数一律失效。
        state = self._probe()
        with self._guard:
            if generation != self._generation:
                return RuntimeSafetyState(None, False)
            if resume and reason is not None and state.safe:
                self._stop_reason = None
                self._generation += 1
            return state


@dataclass(frozen=True)
class MicrophoneOccupancyState:
    busy: bool
    device_name: str


@dataclass(frozen=True)
class TextSelectionContext:
    role: str
    text: str
    selection_start: int
    selection_length: int
    context_token: str


class NativePermissionRunner:
    def __init__(
        self,
        helper: Path = PERMISSION_HELPER,
        *,
        timeout: float = 15,
    ) -> None:
        self.helper = helper
        self.timeout = timeout

    def run(
        self,
        arguments: Sequence[str],
        *,
        input_text: str | None = None,
    ) -> dict[str, object]:
        if not self.helper.is_file():
            raise PermissionUnavailable(
                "accessibility",
                "HELPER_NOT_BUILT",
                "系统权限适配器尚未构建，请先运行 make build-permissions",
            )
        try:
            completed = subprocess.run(
                [str(self.helper), *arguments],
                capture_output=True,
                input=input_text,
                text=True,
                timeout=effective_command_timeout(self.timeout),
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise PermissionUnavailable(
                "system",
                "TIMEOUT",
                "系统权限操作超时，请稍后重试",
            ) from exc
        except (OSError, UnicodeError) as exc:
            raise PermissionUnavailable(
                "system",
                "HELPER_START_FAILED",
                "系统权限适配器启动失败",
            ) from exc

        try:
            result = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise PermissionUnavailable(
                "system",
                "INVALID_RESPONSE",
                "系统权限适配器返回了无法解析的结果",
            ) from exc
        if not isinstance(result, dict):
            raise PermissionUnavailable(
                "system",
                "INVALID_RESPONSE",
                "系统权限适配器返回格式错误",
            )
        if completed.returncode != 0 or result.get("ok") is not True:
            code = str(result.get("code") or "NATIVE_ERROR")
            message = str(result.get("message") or "系统权限操作失败")
            permission = permission_for_code(code)
            raise PermissionUnavailable(permission, code, message)
        return result


def permission_for_code(code: str) -> str:
    if code.startswith("ACCESSIBILITY_") or code.startswith("AX_") or code in {
        "WINDOW_NOT_FOUND",
        "FOCUSED_ELEMENT_NOT_FOUND",
        "SECURE_FIELD",
        "MENU_BAR_NOT_FOUND",
        "MENU_ITEM_NOT_FOUND",
        "MENU_ITEM_DISABLED",
        "UNSAFE_MENU",
    }:
        return "accessibility"
    if code.startswith("AUTOMATION_"):
        return "automation"
    if code.startswith("SCREEN_CAPTURE_"):
        return "screen_capture"
    if code.startswith("VISION_"):
        return "vision"
    return "system"


def permission_status(
    runner: CommandRunner | None = None,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    return runner.run(["status"])


def runtime_safety_state(
    runner: CommandRunner | None = None,
) -> RuntimeSafetyState:
    runner = runner or NativePermissionRunner()
    result = runner.run(["runtime-safety"])
    screen_locked = result.get("screen_locked")
    secure_input = result.get("secure_input")
    if (screen_locked is not None and not isinstance(screen_locked, bool)) or not isinstance(secure_input, bool):
        raise RuntimeError("系统返回的运行时安全状态无效")
    return RuntimeSafetyState(
        screen_locked=screen_locked,
        secure_input=secure_input,
    )


def microphone_occupancy(
    runner: CommandRunner | None = None,
) -> MicrophoneOccupancyState:
    runner = runner or NativePermissionRunner()
    result = runner.run(["microphone-occupancy"])
    busy = result.get("busy")
    device_name = result.get("device_name")
    if not isinstance(busy, bool) or not isinstance(device_name, str):
        raise RuntimeError("系统返回的麦克风占用状态无效")
    return MicrophoneOccupancyState(
        busy=busy,
        device_name=device_name,
    )


def accessibility_message(error: PermissionUnavailable, *, text_history: bool = False) -> str:
    if error.code == "ACCESSIBILITY_PERMISSION_MISSING":
        return (
            "需要辅助功能权限才能执行这个操作。"
            "请打开系统设置 → 隐私与安全性 → 辅助功能，允许当前终端后重试"
        )
    if error.code == "SECURE_FIELD":
        return "检测到安全输入框，已停止读取或写入"
    if error.code == "AX_TEXT_CONTEXT_CHANGED":
        return "光标或文本已变化，已取消写入，请重试"
    if error.code == "AX_TEXT_INSERTION_REQUIRED":
        return "未写入：请把光标放到插入位置，不要选中文字"
    if error.code == "AX_TEXT_FOCUS_CHANGED":
        return "目标 App 或光标已变化，未写入"
    if error.code == "AX_TEXT_INSERTION_UNVERIFIED":
        return "无法确认写入结果，未重试；请检查当前文本"
    if error.code in {
        "AX_TEXT_CONTEXT_UNAVAILABLE",
        "FOCUSED_ELEMENT_NOT_FOUND",
    }:
        return "当前控件不支持安全文本编辑"
    if error.code == "AX_TEXT_WRITE_FAILED":
        return "文本写回失败，原文未改变"
    if error.code in {"MENU_ITEM_NOT_FOUND", "MENU_ITEM_DISABLED"}:
        if text_history:
            return "当前 App 的编辑菜单不可用，未执行撤销或重做"
        return "当前 App 的菜单项不可用，未执行指定菜单项；请在原 App 手动检查菜单"
    if error.code == "MENU_ITEM_AMBIGUOUS":
        return "找到多个菜单目标，未执行指定菜单项；请在原 App 手动检查菜单"
    if error.code in {"TAB_GROUP_NOT_FOUND", "TAB_GROUP_AMBIGUOUS"}:
        return "当前 App 的标签页结构不明确，未执行切换"
    if error.code == "TAB_PRESS_FAILED":
        return "标签页切换失败，请重试"
    if error.code == "WINDOW_NOT_FOUND":
        return "当前 App 没有可操作窗口"
    if error.code in {"AX_WINDOW_TOO_LARGE", "AX_WINDOW_FRAME_UNVERIFIED", "AX_WINDOW_WRITE_FAILED"}:
        return str(error.message)
    if error.code == "UNSAFE_MENU":
        return "这个菜单操作可能造成不可逆影响，已拒绝执行"
    if error.code == "TIMEOUT":
        return "系统权限操作超时，请稍后重试"
    return "辅助功能操作失败，请检查窗口或选中文本后重试"


def automation_message(error: PermissionUnavailable) -> str:
    if error.code == "AUTOMATION_PERMISSION_MISSING":
        return (
            "需要自动化权限才能切换这个 App。"
            "请在系统设置 → 隐私与安全性 → 自动化中允许当前终端后重试"
        )
    if error.code == "AUTOMATION_PERMISSION_DENIED":
        return "自动化权限已被拒绝，请在系统设置的“自动化”中重新允许"
    if error.code == "AUTOMATION_TARGET_NOT_RUNNING":
        return "目标 App 当前未运行，请先打开它"
    if error.code == "AUTOMATION_INVALID_APP":
        return "没有找到可切换的目标 App"
    if error.code == "TIMEOUT":
        return "自动化操作等待授权超时，请检查系统弹窗后重试"
    return "App 切换失败，请检查自动化权限后重试"


def screen_capture_message(error: PermissionUnavailable) -> str:
    if error.code == "SCREEN_CAPTURE_PERMISSION_MISSING":
        return (
            "需要屏幕录制权限才能读取窗口内容。"
            "请在系统设置 → 隐私与安全性 → 屏幕与系统音频录制中允许当前终端后重试"
        )
    if error.code == "SCREEN_CAPTURE_WINDOW_NOT_FOUND":
        return "当前 App 没有可读取窗口"
    if error.code == "SCREEN_CAPTURE_WINDOW_CHANGED":
        return "窗口已变化或无法核对，未保留结果；请回到目标窗口后重试"
    if error.code == "SCREEN_CAPTURE_ENUMERATION_FAILED":
        return "无法枚举当前窗口，请稍后重试"
    if error.code == "SCREEN_CAPTURE_WRITE_FAILED":
        return "无法保存临时截图，请检查磁盘空间"
    if error.code == "CLIPBOARD_WRITE_FAILED":
        return "无法把截图写入剪贴板，可以改为保存截图文件"
    if error.code == "TIMEOUT":
        return "屏幕读取超时，请检查系统授权弹窗后重试"
    return "读取当前窗口失败，请检查屏幕录制权限后重试"


def vision_message(error: PermissionUnavailable) -> str:
    if error.code == "VISION_IMAGE_NOT_FOUND":
        return "OCR 图片不存在，请重新读取窗口"
    if error.code == "VISION_RECOGNITION_FAILED":
        return "文字识别失败，请稍后重试"
    if error.code == "TIMEOUT":
        return "文字识别超时，请稍后重试"
    return "文字识别失败，请稍后重试"


def frontmost_window_info(
    runner: CommandRunner | None = None,
    *,
    pid: int | None = None,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-windows"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    return runner.run(arguments)


def read_selected_text(
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> str:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-read-selected"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    result = runner.run(arguments)
    text = result.get("text")
    if not isinstance(text, str):
        raise RuntimeError("读取选中文本失败")
    return text


def read_bound_selected_text(*, runner: CommandRunner | None = None) -> tuple[str, str]:
    """只读取所选文字与当次绑定，缺少绑定时不退回旧接口。"""
    runner = runner or NativePermissionRunner()
    result = runner.run(["ax-read-selected", "--bound"])
    text, token = result.get("text"), result.get("selection_token")
    if not isinstance(text, str) or not text.strip() or not isinstance(token, str) or not token:
        raise PermissionUnavailable(
            "accessibility", "AX_TEXT_CONTEXT_UNAVAILABLE", "无法核对当前选区",
        )
    return text, token


def focused_element_info(
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-focused"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    return runner.run(arguments)


def accessibility_capabilities(
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-capabilities"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    return runner.run(arguments)


def list_tabs(
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> tuple[dict[str, object], ...]:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-tabs"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    result = runner.run(arguments)
    raw_tabs = result.get("tabs")
    if not isinstance(raw_tabs, list):
        raise RuntimeError("系统返回的标签页列表无效")
    tabs: list[dict[str, object]] = []
    for raw_tab in raw_tabs:
        if not isinstance(raw_tab, dict):
            raise RuntimeError("系统返回的标签页列表无效")
        index = raw_tab.get("index")
        title = raw_tab.get("title")
        selected = raw_tab.get("selected")
        if (
            not isinstance(index, int)
            or isinstance(index, bool)
            or index < 1
            or not isinstance(title, str)
            or not isinstance(selected, bool)
        ):
            raise RuntimeError("系统返回的标签页列表无效")
        tabs.append(
            {
                "index": index,
                "title": title,
                "selected": selected,
            }
        )
    return tuple(tabs)


def select_tab(
    index: int,
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> dict[str, object]:
    if not isinstance(index, int) or isinstance(index, bool) or index < 1:
        raise ValueError("标签页序号必须是正整数")
    runner = runner or NativePermissionRunner()
    arguments = ["ax-select-tab", "--index", str(index)]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    return runner.run(arguments)


def navigate_tab(
    *,
    pid: int,
    index: int | None = None,
    title: str | None = None,
    runner: CommandRunner | None = None,
) -> dict[str, object]:
    """读取、匹配和点击留在同一个原生进程，避免把旧位置交给新窗口。"""
    runner = runner or NativePermissionRunner()
    return runner.run(
        ["ax-navigate-tab", "--pid", str(pid)],
        input_text=json.dumps({"index": index, "title": title}, ensure_ascii=False),
    )


def write_selected_text(
    text: str,
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
    insertion_only: bool = False,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-insert-text" if insertion_only else "ax-write-selected", "--stdin"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    return runner.run(arguments, input_text=text)


def select_input_source(
    target: str, *, runner: CommandRunner | None = None,
) -> dict[str, object]:
    if target not in {"中文", "英文", "拼音", "五笔"}:
        raise ValueError("不支持的原生输入法目标")
    runner = runner or NativePermissionRunner()
    result = runner.run(["input-source-select", target])
    if not isinstance(result.get("changed"), bool):
        raise RuntimeError("系统未确认输入法状态")
    return result


def send_media_control(
    action: str,
    *,
    runner: CommandRunner | None = None,
) -> dict[str, object]:
    if action not in {"play", "pause", "next", "prev"}:
        raise ValueError("不支持的媒体控制动作")
    runner = runner or NativePermissionRunner()
    return runner.run(["media-control", "--action", action])


def read_focused_value(
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> str:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-read-value"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    result = runner.run(arguments)
    text = result.get("text")
    if not isinstance(text, str):
        raise RuntimeError("读取控件文本失败")
    return text


def read_text_context(
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> TextSelectionContext:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-text-context"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    result = runner.run(arguments)
    role = result.get("role")
    text = result.get("text")
    selection_start = result.get("selection_start")
    selection_length = result.get("selection_length")
    context_token = result.get("context_token")
    if (
        not isinstance(role, str)
        or not isinstance(text, str)
        or not isinstance(selection_start, int)
        or isinstance(selection_start, bool)
        or not isinstance(selection_length, int)
        or isinstance(selection_length, bool)
        or not isinstance(context_token, str)
        or not context_token
        or selection_start < 0
        or selection_length < 0
        or selection_start + selection_length > len(text)
    ):
        raise RuntimeError("系统返回的文本上下文无效")
    return TextSelectionContext(
        role=role,
        text=text,
        selection_start=selection_start,
        selection_length=selection_length,
        context_token=context_token,
    )


def replace_text_value(
    text: str,
    *,
    context_token: str,
    selection_start: int,
    selection_length: int,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> dict[str, object]:
    if not context_token:
        raise ValueError("context_token 不能为空")
    if selection_start < 0 or selection_length < 0:
        raise ValueError("选区位置不能为负数")
    runner = runner or NativePermissionRunner()
    arguments = [
        "ax-replace-value",
        "--context-token",
        context_token,
        "--selection-start",
        str(selection_start),
        "--selection-length",
        str(selection_length),
        "--stdin",
    ]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    return runner.run(arguments, input_text=text)


def text_history(
    action: str,
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> dict[str, object]:
    if action not in {"undo", "redo"}:
        raise ValueError("文本历史动作必须是 undo 或 redo")
    runner = runner or NativePermissionRunner()
    arguments = ["ax-text-history", "--action", action]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    return runner.run(arguments)


def arrange_front_window(
    position: str,
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
    record_undo: bool = False,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-arrange-window", "--position", position]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    if record_undo:
        arguments.append("--undo-snapshot")
    return runner.run(arguments)


def set_window_frame(
    *,
    pid: int,
    x: int,
    y: int,
    width: int,
    height: int,
    runner: CommandRunner | None = None,
    window_id: int | None = None,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    command = "ax-restore-window" if window_id is not None else "ax-set-frame"
    args = [command, "--pid", str(pid), "--x", str(x), "--y", str(y),
            "--width", str(width), "--height", str(height)]
    if window_id is not None:
        args.extend(["--window-id", str(window_id)])
    return runner.run(args)


def resize_front_window(
    action: str,
    *,
    runner: CommandRunner | None = None,
    record_undo: bool = False,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-resize-window", "--action", action]
    if record_undo:
        arguments.append("--undo-snapshot")
    result = runner.run(arguments)
    if action == "fullscreen":
        window = result.get("window")
        if not isinstance(window, dict) or window.get("fullscreen") is not True:
            raise PermissionUnavailable(
                "accessibility", "AX_WINDOW_WRITE_FAILED",
                "未能确认原窗口已进入全屏，请检查窗口",
            )
    return result


def tab_close_target(
    *, runner: CommandRunner | None = None
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    result = runner.run(["ax-tab-close-target"])
    if (
        result.get("app") not in ("Safari", "Google Chrome", "Terminal")
        or any(type(result.get(key)) is not int or result[key] <= 0
               for key in ("pid", "window_id"))
    ):
        raise RuntimeError("无法确认关闭标签页的窗口")
    return result


def invoke_menu(
    menu_path: str,
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
    tab_window_id: int | None = None,
) -> None:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-invoke-menu", "--path", menu_path]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    if tab_window_id is not None:
        arguments.extend(["--tab-window-id", str(tab_window_id)])
    runner.run(arguments)


def list_menu_titles(
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
) -> tuple[str, ...]:
    runner = runner or NativePermissionRunner()
    arguments = ["ax-menu-titles"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    result = runner.run(arguments)
    titles = result.get("titles")
    if (
        not isinstance(titles, list)
        or not all(isinstance(title, str) for title in titles)
    ):
        raise RuntimeError("读取菜单标题失败")
    return tuple(titles)


def trash_path(
    path: str,
    *,
    runner: CommandRunner | None = None,
) -> None:
    if not path:
        raise ValueError("废纸篓目标不能为空")
    runner = runner or NativePermissionRunner()
    runner.run(["trash-path", "--path", path])


def automation_status(
    app_path: Path,
    *,
    runner: CommandRunner | None = None,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    return runner.run(["automation-status", "--app-path", str(app_path)])


def read_exact_app_state(
    bundle_id: str, app_path: Path, *, wait: bool = False,
    runner: CommandRunner | None = None,
) -> str:
    """只读原应用身份和是否前台，不申请权限、不返回别的应用信息。"""
    runner = runner or NativePermissionRunner()
    args = ["exact-app-state", "--app-path", str(app_path), "--bundle-id", bundle_id]
    if wait:
        args.append("--wait")
    state = runner.run(args).get("state")
    if state not in {"absent", "running", "frontmost"}:
        raise RuntimeError("无法核验指定 App 的启动结果")
    return state


def activate_running_app(
    app_path: Path,
    *,
    runner: CommandRunner | None = None,
    prompt: bool = True,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["automation-activate", "--app-path", str(app_path)]
    if prompt:
        arguments.append("--prompt")
    return runner.run(arguments)


def activate_default_browser(
    *,
    runner: CommandRunner | None = None,
    prompt: bool = True,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["automation-activate-default-browser"]
    if prompt:
        arguments.append("--prompt")
    return runner.run(arguments)


def capture_window_info(
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
    prompt: bool = True,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    arguments = ["screen-capture-info"]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    if prompt:
        arguments.append("--prompt")
    result = runner.run(arguments)
    window = result.get("window")
    if not isinstance(window, dict):
        raise RuntimeError("读取窗口信息失败")
    return window


def _capture_window_identity(window: object) -> tuple[int, int]:
    if isinstance(window, dict):
        pid, window_id = window.get("pid"), window.get("window_id")
        if type(pid) is int and pid > 0 and type(window_id) is int and window_id > 0:
            return pid, window_id
    raise PermissionUnavailable(
        "screen_capture", "SCREEN_CAPTURE_WINDOW_CHANGED", "窗口已变化或无法核对",
    )


def _require_announced_capture_window(
    announced: tuple[int, int], capture: dict[str, object],
) -> None:
    if _capture_window_identity(capture.get("window")) != announced:
        raise PermissionUnavailable(
            "screen_capture", "SCREEN_CAPTURE_WINDOW_CHANGED", "窗口已变化或无法核对",
        )


def capture_window_image(
    output_path: Path,
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
    expected_window_id: int | None = None,
    prompt: bool = True,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    kind = "screen-capture-expected-window" if expected_window_id is not None else "screen-capture-window"
    arguments = [kind, "--output", str(output_path)]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    if expected_window_id is not None:
        arguments.extend(["--expected-window-id", str(expected_window_id)])
    if prompt:
        arguments.append("--prompt")
    return runner.run(arguments)


def copy_image_to_clipboard(
    input_path: Path,
    *,
    runner: CommandRunner | None = None,
) -> None:
    runner = runner or NativePermissionRunner()
    runner.run(["screen-copy-image", "--input", str(input_path)])


def ocr_image(
    input_path: Path,
    *,
    runner: CommandRunner | None = None,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    return runner.run(["ocr-image", "--input", str(input_path)])


def capture_window_ocr(
    output_path: Path,
    *,
    runner: CommandRunner | None = None,
    pid: int | None = None,
    expected_window_id: int | None = None,
    prompt: bool = True,
) -> dict[str, object]:
    runner = runner or NativePermissionRunner()
    kind = "screen-capture-expected-ocr" if expected_window_id is not None else "screen-capture-ocr"
    arguments = [kind, "--output", str(output_path)]
    if pid is not None:
        arguments.extend(["--pid", str(pid)])
    if expected_window_id is not None:
        arguments.extend(["--expected-window-id", str(expected_window_id)])
    if prompt:
        arguments.append("--prompt")
    return runner.run(arguments)


def capture_display_image(
    output_path: Path,
    *,
    selection: bool = False,
) -> None:
    arguments = [str(SCREENSHOT_COMMAND), "-x"]
    if selection:
        arguments.append("-i")
    arguments.extend(["-t", "png", str(output_path)])
    try:
        completed = subprocess.run(
            arguments,
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(120 if selection else 20),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        output_path.unlink(missing_ok=True)
        if selection:
            raise ScreenshotCancelled("截图选区超时") from exc
        raise RuntimeError("全屏截图超时") from exc
    except (FileNotFoundError, OSError) as exc:
        raise RuntimeError("找不到系统截图命令") from exc

    if (
        completed.returncode != 0
        or not output_path.is_file()
        or output_path.stat().st_size == 0
    ):
        output_path.unlink(missing_ok=True)
        if selection:
            raise ScreenshotCancelled("用户取消截图")
        raise RuntimeError("全屏截图失败")
    output_path.chmod(0o600)


@dataclass(frozen=True)
class PermissionCommandResult:
    handled: bool
    message: str | None = None
    speech_text: str | None = None
    kind: str | None = None
    succeeded: bool = True
    insertion: TextInsertion | None = None
    safety_block_reason: str | None = None
    window_undo_snapshot: dict[str, object] | None = None


@dataclass(frozen=True)
class ScreenText:
    label: str
    text: str


def _intent_value(match: object | None, name: str) -> object | None:
    if match is None:
        return None
    return getattr(match, name, None)


def _slot(match: object | None, name: str) -> object | None:
    slots = _intent_value(match, "slots")
    return slots.get(name) if isinstance(slots, dict) else None


def _insert_text_at_context(
    content: str,
    expected_token: str,
    runner: CommandRunner,
) -> tuple[dict[str, object], int]:
    current = read_text_context(runner=runner)
    if current.context_token != expected_token:
        raise PermissionUnavailable(
            "accessibility",
            "AX_TEXT_CONTEXT_CHANGED",
            "光标或文本已变化，请重试",
        )
    if current.selection_length != 0:
        raise PermissionUnavailable(
            "accessibility", "AX_TEXT_INSERTION_REQUIRED", "已有文字处于选中状态",
        )
    edited = insert_text(
        TextEditContext(
            text=current.text,
            selection_start=current.selection_start,
            selection_length=current.selection_length,
            context_token=current.context_token,
        ),
        content,
    )
    result = replace_text_value(
        edited.text,
        context_token=current.context_token,
        selection_start=edited.selection_start,
        selection_length=edited.selection_length,
        runner=runner,
    )
    return result, edited.selection_start - len(content)


def _write_at_verified_cursor(content: str, runner: CommandRunner) -> None:
    # 无上下文令牌时复用原生仅插入路径，不调用会替换选区的接口。
    if write_selected_text(content, runner=runner, insertion_only=True).get("verified") is not True:
        raise PermissionUnavailable(
            "accessibility", "AX_TEXT_INSERTION_UNVERIFIED", "未确认写入结果",
        )


def _capture_text_insertion(
    content: str,
    expected_start: int | None,
    runner: CommandRunner,
) -> TextInsertion | None:
    if not content:
        return None
    try:
        current = read_text_context(runner=runner)
    except (PermissionUnavailable, RuntimeError, OSError):
        return None
    start = expected_start
    if start is None:
        if current.selection_length != 0:
            return None
        start = current.selection_start - len(content)
    end = start + len(content)
    if start < 0 or end > len(current.text) or current.text[start:end] != content:
        return None
    return TextInsertion(
        text=content,
        full_text=current.text,
        selection_start=start,
        selection_length=len(content),
    )


def handle_accessibility_command(
    text: str,
    intent_match: object | None,
    *,
    runner: CommandRunner | None = None,
    allow_delete_all: bool = False,
    context_token: str | None = None,
    record_window_undo: bool = False,
) -> PermissionCommandResult:
    intent = _intent_value(intent_match, "intent")
    runner = runner or NativePermissionRunner()
    try:
        if intent == "text.read_aloud" and _slot(intent_match, "scope") == "selection":
            selected = read_selected_text(runner=runner)
            if not selected:
                return PermissionCommandResult(
                    handled=True,
                    message="当前没有选中的文本",
                    speech_text="当前没有选中的文本",
                    kind="accessibility",
                    succeeded=False,
                )
            return PermissionCommandResult(
                handled=True,
                message=f"正在朗读选中的 {len(selected)} 个字符。",
                speech_text=selected,
                kind="accessibility",
            )

        if intent == "text.dictate":
            content = _slot(intent_match, "content")
            if not isinstance(content, str) or not content:
                return PermissionCommandResult(
                    handled=True,
                    message="没有可写入的文字",
                    speech_text="没有可写入的文字",
                    kind="accessibility",
                    succeeded=False,
                )
            replacement = None
            insertion_start = None
            if context_token is not None:
                replacement, insertion_start = _insert_text_at_context(
                    content,
                    context_token,
                    runner,
                )
            else:
                _write_at_verified_cursor(content, runner)
            insertion = _capture_text_insertion(
                content,
                insertion_start,
                runner,
            )
            message = "已写入当前选中位置"
            if replacement is not None and replacement.get("cursor_restored") is False:
                message += "，但无法恢复光标，请检查光标位置"
            return PermissionCommandResult(
                handled=True,
                message=message,
                speech_text=message,
                kind="accessibility",
                insertion=insertion,
            )

        if intent == "text.edit.repeat":
            content = _slot(intent_match, "content")
            if not isinstance(content, str) or not content:
                return PermissionCommandResult(
                    handled=True,
                    message="还没有可重复的口述内容",
                    speech_text="还没有可重复的口述内容",
                    kind="accessibility",
                    succeeded=False,
                )
            replacement = None
            insertion_start = None
            if context_token is not None:
                replacement, insertion_start = _insert_text_at_context(
                    content,
                    context_token,
                    runner,
                )
            else:
                _write_at_verified_cursor(content, runner)
            insertion = _capture_text_insertion(
                content,
                insertion_start,
                runner,
            )
            message = "已重复上次写入"
            if replacement is not None and replacement.get("cursor_restored") is False:
                message += "，但无法恢复光标，请检查光标位置"
            return PermissionCommandResult(
                handled=True,
                message=message,
                speech_text=message,
                kind="accessibility",
                insertion=insertion,
            )

        if intent == "text.edit.delete":
            unit = _slot(intent_match, "unit")
            if unit == "all" and not allow_delete_all:
                return PermissionCommandResult(
                    handled=True,
                    message="全部删除需要确认后执行",
                    speech_text="全部删除需要确认后执行",
                    kind="accessibility",
                    succeeded=False,
                )
            if unit == "word":
                return PermissionCommandResult(
                    handled=True,
                    message="暂不支持按词删除",
                    speech_text="暂不支持按词删除",
                    kind="accessibility",
                    succeeded=False,
                )
            count = _slot(intent_match, "count")
            if unit not in {"sentence", "paragraph", "char", "all"}:
                return PermissionCommandResult(
                    handled=True,
                    message="删除单位无效，未修改文本",
                    speech_text="删除单位无效，未修改文本",
                    kind="accessibility",
                    succeeded=False,
                )
            if type(count) is not int:
                return PermissionCommandResult(
                    handled=True,
                    message="删除数量无效，未修改文本",
                    speech_text="删除数量无效，未修改文本",
                    kind="accessibility",
                    succeeded=False,
                )
            current = read_text_context(runner=runner)
            if context_token is not None and current.context_token != context_token:
                raise PermissionUnavailable(
                    "accessibility",
                    "AX_TEXT_CONTEXT_CHANGED",
                    "光标或文本已变化，请重试",
                )
            edit_context = TextEditContext(
                text=current.text,
                selection_start=current.selection_start,
                selection_length=current.selection_length,
                context_token=current.context_token,
            )
            try:
                if unit == "sentence":
                    edited = delete_sentence(edit_context)
                elif unit == "paragraph":
                    edited = delete_paragraph(edit_context)
                elif unit == "char":
                    edited = delete_characters(edit_context, count)
                else:
                    edited = delete_all(edit_context)
            except ValueError:
                message = "当前文本上下文无效，未修改文本"
                return PermissionCommandResult(
                    handled=True,
                    message=message,
                    speech_text=message,
                    kind="accessibility",
                    succeeded=False,
                )
            if (
                edited.text == current.text
                and edited.selection_start == current.selection_start
                and edited.selection_length == current.selection_length
            ):
                message = (
                    "当前控件没有可删除的文本"
                    if unit == "all"
                    else "前面没有内容了"
                )
                return PermissionCommandResult(
                    handled=True,
                    message=message,
                    speech_text=message,
                    kind="accessibility",
                )
            replacement = replace_text_value(
                edited.text,
                context_token=current.context_token,
                selection_start=edited.selection_start,
                selection_length=edited.selection_length,
                runner=runner,
            )
            labels = {
                "sentence": "已删除上一句",
                "paragraph": "已删除上一段",
                "char": f"已删除 {count} 个字符",
                "all": "已删除当前控件全部文本",
            }
            message = labels[unit]
            if replacement.get("cursor_restored") is False:
                message += "，但无法恢复光标，请检查光标位置"
            return PermissionCommandResult(
                handled=True,
                message=message,
                speech_text=message,
                kind="accessibility",
            )

        if intent == "text.edit.undo":
            action = _slot(intent_match, "action")
            if action not in {"undo", "redo"}:
                return PermissionCommandResult(
                    handled=True,
                    message="文本历史动作无效",
                    speech_text="文本历史动作无效",
                    kind="accessibility",
                    succeeded=False,
                )
            if context_token is not None:
                current = read_text_context(runner=runner)
                if current.context_token != context_token:
                    raise PermissionUnavailable(
                        "accessibility",
                        "AX_TEXT_CONTEXT_CHANGED",
                        "光标或文本已变化，请重试",
                    )
            text_history(str(action), runner=runner)
            message = "已撤销上一步文本编辑" if action == "undo" else "已重做文本编辑"
            return PermissionCommandResult(
                handled=True,
                message=message,
                speech_text=message,
                kind="accessibility",
            )

        if intent == "window.tile":
            position = str(_slot(intent_match, "position") or "center")
            payload = arrange_front_window(position, runner=runner, record_undo=record_window_undo)
            snapshot = payload.get("undo_window")
            return PermissionCommandResult(
                handled=True,
                message="已调整当前窗口位置",
                speech_text="已调整当前窗口位置",
                kind="accessibility",
                window_undo_snapshot=snapshot if isinstance(snapshot, dict) else None,
            )

        if intent == "window.size":
            action = str(_slot(intent_match, "action") or "restore")
            payload = resize_front_window(action, runner=runner, record_undo=record_window_undo)
            snapshot = payload.get("undo_window")
            return PermissionCommandResult(
                handled=True,
                message="已调整当前窗口大小",
                speech_text="已调整当前窗口大小",
                kind="accessibility",
                window_undo_snapshot=snapshot if isinstance(snapshot, dict) else None,
            )

        if intent == "app.menu_invoke":
            menu_path = str(_slot(intent_match, "menu_path") or "")
            invoke_menu(menu_path, runner=runner)
            return PermissionCommandResult(
                handled=True,
                message="已调用指定菜单项",
                speech_text="已调用指定菜单项",
                kind="accessibility",
            )
    except PermissionUnavailable as exc:
        message = accessibility_message(exc, text_history=(intent == "text.edit.undo"))
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="accessibility",
            succeeded=False,
        )
    return PermissionCommandResult(handled=False)


def handle_automation_command(
    intent_match: object | None,
    *,
    runner: CommandRunner | None = None,
) -> PermissionCommandResult:
    if _intent_value(intent_match, "intent") != "app.switch":
        return PermissionCommandResult(handled=False)
    app_name = _slot(intent_match, "app")
    if not isinstance(app_name, str) or not app_name or app_name == "previous_window":
        return PermissionCommandResult(handled=False)

    from fastpath import resolve_app_path

    try:
        resolution = resolve_app_path(app_name)
    except RuntimeError:
        return PermissionCommandResult(
            handled=True,
            message="查找目标 App 失败，请稍后重试",
            speech_text="查找目标 App 失败，请稍后重试",
            kind="automation",
            succeeded=False,
        )
    if resolution.match_count > 1:
        message = f"找到多个 {app_name} 应用，暂未切换"
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="automation",
            succeeded=False,
        )

    if resolution.match_count == 0 or resolution.path is None:
        message = f"没有找到 {app_name}，可能未安装"
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="automation",
            succeeded=False,
        )
    try:
        receipt = activate_running_app(resolution.path, runner=runner)
    except PermissionUnavailable as exc:
        message = automation_message(exc)
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="automation",
            succeeded=False,
        )
    active = receipt.get("active") is True
    message = f"已切换到 {app_name}" if active else f"未能确认 {app_name} 已切到前台"
    return PermissionCommandResult(
        handled=True,
        message=message,
        speech_text=message,
        kind="automation",
        succeeded=active,
    )


def handle_screen_capture_command(
    intent_match: object | None,
    *,
    runner: CommandRunner | None = None,
    before_publish: Callable[[], str | None] | None = None,
) -> PermissionCommandResult:
    if _intent_value(intent_match, "intent") != "sys.screenshot":
        return PermissionCommandResult(handled=False)
    scope = _slot(intent_match, "scope")
    if scope not in {"window", "full", "selection"}:
        return PermissionCommandResult(handled=False)

    destination = str(_slot(intent_match, "destination") or "clipboard")
    if destination != "clipboard" and destination not in SCREENSHOT_DIRECTORIES:
        message = "截图保存位置只支持桌面、下载、文稿或剪贴板"
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="screen_capture",
            succeeded=False,
        )

    runner = runner or NativePermissionRunner()
    with TemporaryDirectory(prefix="dasheng-screen-", dir=PROJECT_ROOT) as temp_dir:
        output_path = Path(temp_dir) / "screenshot.png"
        scope_label = {
            "window": "当前窗口",
            "full": "整个屏幕",
            "selection": "屏幕选区",
        }[scope]
        try:
            if scope == "window":
                window = capture_window_info(runner=runner)
                label = str(window.get("title") or window.get("app") or scope_label)
                print(f"正在读取 {label}")
                announced = _capture_window_identity(window)
                capture = capture_window_image(
                    output_path, runner=runner, pid=announced[0], expected_window_id=announced[1],
                )
            else:
                print(f"正在读取 {scope_label}")
                capture_display_image(
                    output_path,
                    selection=scope == "selection",
                )

            if before_publish is not None and (reason := before_publish()) is not None:
                return PermissionCommandResult(
                    handled=True,
                    message="会话安全状态变化，已丢弃截图，未复制或保存",
                    kind="screen_capture",
                    succeeded=False,
                    safety_block_reason=reason,
                )

            if scope == "window":
                _require_announced_capture_window(announced, capture)
            if destination == "clipboard":
                copy_image_to_clipboard(output_path, runner=runner)
                message = f"已截取{scope_label}并复制到剪贴板"
            else:
                destination_dir = SCREENSHOT_DIRECTORIES[destination]
                if not destination_dir.is_dir():
                    raise RuntimeError("截图保存目录不存在")
                base_name = datetime.now().strftime(
                    "DaSheng Screenshot %Y-%m-%d %H-%M-%S"
                )
                target_path = destination_dir / f"{base_name}.png"
                suffix = 2
                while True:
                    try:
                        # 原子创建链接；同名目标（含符号链接）不会被替换。
                        os.link(output_path, target_path)
                        break
                    except FileExistsError:
                        target_path = destination_dir / f"{base_name}-{suffix}.png"
                        suffix += 1
                message = f"已截取{scope_label}并保存到 {target_path}"
        except ScreenshotCancelled:
            message = "已取消截图"
            return PermissionCommandResult(
                handled=True,
                message=message,
                speech_text=message,
                kind="screen_capture",
                succeeded=False,
            )
        except PermissionUnavailable as exc:
            message = screen_capture_message(exc)
            return PermissionCommandResult(
                handled=True,
                message=message,
                speech_text=message,
                kind="screen_capture",
                succeeded=False,
            )
        except (OSError, RuntimeError):
            message = "截图失败，请检查屏幕录制权限或保存位置后重试"
            return PermissionCommandResult(
                handled=True,
                message=message,
                speech_text=message,
                kind="screen_capture",
                succeeded=False,
            )
    return PermissionCommandResult(
        handled=True,
        message=message,
        speech_text=message,
        kind="screen_capture",
    )


def read_current_window_text(
    *,
    runner: CommandRunner | None = None,
) -> ScreenText:
    """读取当前窗口文字并只在返回前暴露脱敏结果。"""
    runner = runner or NativePermissionRunner()
    with TemporaryDirectory(prefix="dasheng-ocr-", dir=PROJECT_ROOT) as temp_dir:
        output_path = Path(temp_dir) / "window.png"
        window = capture_window_info(runner=runner)
        label = str(window.get("title") or window.get("app") or "当前窗口")
        print(f"正在读取 {label}")
        announced = _capture_window_identity(window)
        result = capture_window_ocr(
            output_path, runner=runner, pid=announced[0], expected_window_id=announced[1],
        )
        _require_announced_capture_window(announced, result)
        raw_text = result.get("text")
        if not isinstance(raw_text, str):
            raise RuntimeError("OCR 返回格式错误")

    redacted = redact_sensitive_text(raw_text).strip()
    return ScreenText(label=label, text=redacted)


def handle_vision_command(
    intent_match: object | None,
    *,
    runner: CommandRunner | None = None,
    before_publish: Callable[[], str | None] | None = None,
) -> PermissionCommandResult:
    if _intent_value(intent_match, "intent") != "screen.extract":
        return PermissionCommandResult(handled=False)
    if _slot(intent_match, "scope") != "window":
        return PermissionCommandResult(handled=False)
    if _slot(intent_match, "type") != "text":
        message = "当前只支持提取当前窗口的纯文本"
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="vision_ocr",
            succeeded=False,
        )

    try:
        screen = read_current_window_text(runner=runner)
    except PermissionUnavailable as exc:
        message = (
            vision_message(exc)
            if exc.permission == "vision"
            else screen_capture_message(exc)
        )
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="vision_ocr",
            succeeded=False,
        )
    except (OSError, RuntimeError):
        message = "读取当前窗口文字失败，请稍后重试"
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="vision_ocr",
            succeeded=False,
        )

    if before_publish is not None and (reason := before_publish()) is not None:
        return PermissionCommandResult(
            handled=True,
            message="会话安全状态变化，已丢弃屏幕文字",
            kind="vision_ocr",
            succeeded=False,
            safety_block_reason=reason,
        )

    if not screen.text:
        message = "当前窗口没有识别到文字"
        return PermissionCommandResult(
            handled=True,
            message=message,
            speech_text=message,
            kind="vision_ocr",
            succeeded=False,
        )
    preview = (
        screen.text
        if len(screen.text) <= 2000
        else f"{screen.text[:2000]}\n[内容已截断]"
    )
    message = f"当前窗口文字（已脱敏）：\n{preview}"
    return PermissionCommandResult(
        handled=True,
        message=message,
        speech_text=f"已提取当前窗口文字，共 {len(screen.text)} 个字符",
        kind="vision_ocr",
    )


class AmbiguousSensitiveText(RuntimeError):
    """明确的引号密码字段缺少结束符，无法安全发出。"""


_PASSWORD_LABEL = r"(?:password|passwd|pwd|密码|口令)"
_PASSWORD_FIELD = re.compile(
    rf"""
    (?P<prefix>(?: "{_PASSWORD_LABEL}" | '{_PASSWORD_LABEL}' | {_PASSWORD_LABEL})\s*[:=：]\s*)
    (?:
        (?P<straight>["'])
        (?: \\[^\r\n] | (?! (?P=straight)) [^\\\r\n] | \\(?=\r?$))*
        (?:(?P<straight_end>(?P=straight))|(?=\r?$))
        | (?P<curly_double>“) [^”\r\n]* (?:(?P<curly_double_end>”) | (?=\r?$))
        | (?P<curly_single>‘) [^’\r\n]* (?:(?P<curly_single_end>’) | (?=\r?$))
        | [^"'“‘\s,，;；][^\s,，;；]{{0,127}}
    )
    """,
    re.IGNORECASE | re.MULTILINE | re.VERBOSE,
)


REDACTIONS = (
    (
        re.compile(
            r"(?<!\d)[1-8]\d{5}(?:19|20)\d{2}"
            r"(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)"
        ),
        "[身份证号已脱敏]",
    ),
    (
        re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
        "[银行卡号已脱敏]",
    ),
    (
        re.compile(
            r"(?i)(?<![a-z0-9_])(?:sk-[a-z0-9_-]{12,}|"
            r"gh[pousr]_[a-z0-9_]{12,}|"
            r"AKIA[0-9A-Z]{16})(?![a-z0-9_])"
        ),
        "[密钥已脱敏]",
    ),
    (
        re.compile(
            r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?"
            r"-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
            re.DOTALL,
        ),
        "[私钥已脱敏]",
    ),
)


def redact_sensitive_text(text: str, *, reject_ambiguous: bool = False) -> str:
    """供终端或云端使用前脱敏密码、卡号、身份证和密钥。"""
    def replace_password(match: re.Match[str]) -> str:
        for quote in ("straight", "curly_double", "curly_single"):
            if opening := match[quote]:
                closing = match[f"{quote}_end"] or ""
                if not closing and reject_ambiguous:
                    raise AmbiguousSensitiveText
                # 未闭合仍保留这一事实，让 OCR 首轮遮盖后到云端也能拒绝。
                return f"{match['prefix']}{opening}[已脱敏]{closing}"
        return f"{match['prefix']}[已脱敏]"

    redacted = _PASSWORD_FIELD.sub(replace_password, text)
    for pattern, replacement in REDACTIONS:
        redacted = pattern.sub(replacement, redacted)
    return redacted
