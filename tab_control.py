"""Safari、Chrome 和 Terminal 的标签页菜单安全子集。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import re
import unicodedata

from permissions import (
    PermissionUnavailable,
    accessibility_message,
    frontmost_window_info,
    invoke_menu,
    list_menu_titles,
)


SUPPORTED_TAB_APPS = frozenset({"Safari", "Google Chrome", "Terminal"})
FrontmostReader = Callable[[], dict[str, object]]
MenuReader = Callable[..., tuple[str, ...]]
MenuInvoker = Callable[..., object]


@dataclass(frozen=True)
class TabOutcome:
    success: bool
    message: str


def _normalize_menu_label(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return re.sub(r"[\s…&]+", "", normalized)


def _menu_last_component(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def _tab_action(match: object) -> tuple[str, str] | None:
    intent = getattr(match, "intent", None)
    slots = getattr(match, "slots", {})
    if not isinstance(slots, dict):
        return None
    if intent == "tab.manage":
        action = slots.get("action")
        labels = {
            "new": "已新建标签页",
            "close": "已关闭当前标签页",
            "reopen": "已恢复最近关闭的标签页",
        }
        if isinstance(action, str) and action in labels:
            return action, labels[action]
        return None
    if intent == "tab.navigate":
        if "index" in slots or "title" in slots:
            return None
        direction = slots.get("direction")
        if direction == "next":
            return "next", "已切换到下一个标签页"
        if direction == "prev":
            return "prev", "已切换到上一个标签页"
    return None


def _candidate_labels(action: str) -> frozenset[str]:
    candidates = {
        "new": ("new tab", "新建标签页", "新建标签", "新标签页"),
        "close": ("close tab", "关闭标签页", "关闭标签", "关闭当前标签页"),
        "reopen": (
            "reopen closed tab",
            "reopen last closed tab",
            "重新打开关闭的标签页",
            "恢复关闭的标签页",
            "恢复刚才关闭的标签页",
        ),
        "next": ("next tab", "show next tab", "下一个标签页", "下一标签页"),
        "prev": (
            "previous tab",
            "show previous tab",
            "上一个标签页",
            "上一标签页",
        ),
    }[action]
    return frozenset(_normalize_menu_label(label) for label in candidates)


def handle_tab_command(
    match: object,
    *,
    frontmost: FrontmostReader = frontmost_window_info,
    menu_reader: MenuReader = list_menu_titles,
    invoker: MenuInvoker = invoke_menu,
) -> TabOutcome:
    action_pair = _tab_action(match)
    if action_pair is None:
        return TabOutcome(False, "当前只支持新建、关闭、恢复、下一个和上一个标签页")
    action, success_message = action_pair

    try:
        current = frontmost()
    except PermissionUnavailable as exc:
        return TabOutcome(False, accessibility_message(exc))
    except (OSError, RuntimeError):
        return TabOutcome(False, "读取当前 App 失败")

    app = current.get("app")
    pid = current.get("pid")
    if not isinstance(app, str) or app not in SUPPORTED_TAB_APPS:
        return TabOutcome(False, "当前 App 暂不支持标签页操作")
    if not isinstance(pid, int) or isinstance(pid, bool):
        return TabOutcome(False, "当前 App 没有有效 PID")

    try:
        menu_paths = menu_reader(pid=pid)
    except PermissionUnavailable as exc:
        return TabOutcome(False, accessibility_message(exc))
    except (OSError, RuntimeError):
        return TabOutcome(False, "读取当前 App 菜单失败")

    wanted = _candidate_labels(action)
    matches = [
        path
        for path in menu_paths
        if _normalize_menu_label(_menu_last_component(path)) in wanted
    ]
    if not matches:
        return TabOutcome(False, "当前 App 没有找到可用的标签页菜单项")
    if len(matches) > 1:
        return TabOutcome(False, "当前 App 找到多个标签页菜单项，未执行")

    try:
        invoker(matches[0], pid=pid)
    except PermissionUnavailable as exc:
        return TabOutcome(False, accessibility_message(exc))
    except (OSError, RuntimeError):
        return TabOutcome(False, "标签页操作失败")
    return TabOutcome(True, success_message)
