"""Safari、Chrome 和 Terminal 的标签页菜单安全子集。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import re
import unicodedata

from permissions import (
    PermissionUnavailable,
    activate_default_browser,
    accessibility_message,
    frontmost_window_info,
    invoke_menu,
    navigate_tab,
    list_menu_titles,
    tab_close_target,
)


SUPPORTED_TAB_APPS = frozenset(
    {"Safari", "Safari浏览器", "Google Chrome", "Terminal", "终端"}
)
SUPPORTED_BROWSER_TAB_APPS = frozenset({"Safari", "Safari浏览器", "Google Chrome"})
FrontmostReader = Callable[[], dict[str, object]]
BrowserActivator = Callable[[], dict[str, object]]
MenuReader = Callable[..., tuple[str, ...]]
MenuInvoker = Callable[..., object]
TabNavigator = Callable[..., dict[str, object]]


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
            "close_others": "已关闭其他标签页",
        }
        if isinstance(action, str) and action in labels:
            return action, labels[action]
        return None
    if intent == "tab.navigate":
        if "index" in slots or "title" in slots:
            return "select", "已切换标签页"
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
        "close_others": (
            "close other tabs",
            "close other tab",
            "关闭其他标签页",
            "关闭其它标签页",
            "关闭其他标签",
            "关闭其它标签",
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
    default_browser_activator: BrowserActivator = activate_default_browser,
    menu_reader: MenuReader = list_menu_titles,
    invoker: MenuInvoker = invoke_menu,
    tab_target_reader: FrontmostReader = tab_close_target,
    tab_navigator: TabNavigator = navigate_tab,
) -> TabOutcome:
    action_pair = _tab_action(match)
    if action_pair is None:
        return TabOutcome(False, "当前只支持新建、关闭、恢复、下一个和上一个标签页")
    action, success_message = action_pair

    tab_window_id: int | None = None
    if action == "close_others":
        slots = getattr(match, "slots", {})
        expected_pid = slots.get("_target_pid")
        tab_window_id = slots.get("_target_window")
        if type(expected_pid) is not int or expected_pid <= 0 or type(tab_window_id) is not int or tab_window_id <= 0:
            return TabOutcome(False, "未确认原窗口，未关闭标签页。请从目标窗口重新发起。")
        try:
            current = tab_target_reader()
        except PermissionUnavailable as exc:
            return TabOutcome(False, exc.message)
        except (OSError, RuntimeError):
            return TabOutcome(False, "无法复核原窗口，未关闭标签页。请切回目标窗口后重新发起。")
        if (current.get("pid"), current.get("window_id")) != (expected_pid, tab_window_id):
            return TabOutcome(False, "目标窗口已变化，未关闭标签页。请切回原窗口后重新发起。")
    else:
        try:
            current = frontmost()
        except PermissionUnavailable as exc:
            return TabOutcome(False, accessibility_message(exc))
        except (OSError, RuntimeError):
            return TabOutcome(False, "读取当前 App 失败")

    app = current.get("app")
    pid = current.get("pid")
    if action == "select" and (
        not isinstance(app, str) or app not in SUPPORTED_BROWSER_TAB_APPS
    ):
        activation: dict[str, object] = {"active": False}
        for _ in range(2):
            try:
                activation = default_browser_activator()
            except PermissionUnavailable as exc:
                return TabOutcome(False, exc.message)
            except (OSError, RuntimeError):
                return TabOutcome(False, "切换到默认浏览器失败")
            if activation.get("active") is True:
                break
        if activation.get("active") is not True:
            return TabOutcome(False, "默认浏览器未切换到前台，未选择标签页")
        try:
            current = frontmost()
        except PermissionUnavailable as exc:
            return TabOutcome(False, accessibility_message(exc))
        except (OSError, RuntimeError):
            return TabOutcome(False, "确认默认浏览器前台状态失败")
        app = current.get("app")
        pid = current.get("pid")
        expected_pid = activation.get("pid")
        if (not isinstance(app, str) or app not in SUPPORTED_BROWSER_TAB_APPS
                or type(expected_pid) is not int or expected_pid <= 0 or pid != expected_pid):
            return TabOutcome(False, "默认浏览器未成为当前 App，未选择标签页")
    elif not isinstance(app, str) or app not in SUPPORTED_TAB_APPS:
        return TabOutcome(False, "当前 App 暂不支持标签页操作")
    if not isinstance(pid, int) or isinstance(pid, bool):
        return TabOutcome(False, "当前 App 没有有效 PID")

    if action == "select":
        slots = match.slots
        selector = {}
        if "index" in slots:
            index = slots["index"]
            if type(index) is not int or index < 1:
                return TabOutcome(False, "标签页序号无效")
            selector["index"] = index
        else:
            title = slots.get("title")
            if not isinstance(title, str) or not title.strip():
                return TabOutcome(False, "标签页标题无效")
            selector["title"] = title
        try:
            result = tab_navigator(pid=pid, **selector)
        except PermissionUnavailable as exc:
            return TabOutcome(
                False,
                exc.message if exc.code in {
                    "TAB_TARGET_CHANGED", "TAB_INDEX_OUT_OF_RANGE", "TAB_TITLE_NOT_FOUND",
                    "TAB_TITLE_AMBIGUOUS", "TAB_TITLE_INVALID", "TAB_DISABLED",
                } else accessibility_message(exc),
            )
        except (OSError, RuntimeError):
            return TabOutcome(False, "标签页切换失败")
        index, title, selected = (result.get(k) for k in ("index", "title", "already_selected"))
        if type(index) is not int or index < 1 or not isinstance(title, str) or type(selected) is not bool:
            return TabOutcome(False, "标签页信息无效")
        if "index" in selector and index != selector["index"]:
            return TabOutcome(False, "标签页信息无效")
        if "title" in selector and _normalize_menu_label(title) != _normalize_menu_label(selector["title"]):
            return TabOutcome(False, "标签页信息无效")
        verb = "已在" if selected else "已切换到"
        return TabOutcome(True, f"{verb}第 {index} 个标签页：{title}")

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
        if tab_window_id is None:
            invoker(matches[0], pid=pid)
        else:
            invoker(matches[0], pid=pid, tab_window_id=tab_window_id)
    except PermissionUnavailable as exc:
        return TabOutcome(False, exc.message if tab_window_id is not None else accessibility_message(exc))
    except (OSError, RuntimeError):
        return TabOutcome(False, "标签页操作失败")
    return TabOutcome(True, success_message)
