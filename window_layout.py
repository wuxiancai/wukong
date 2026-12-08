"""两个已运行 App 的安全窗口布局子集。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from fastpath import AppResolution, resolve_app_path
from permissions import (
    PermissionUnavailable,
    activate_running_app,
    arrange_front_window,
    automation_message,
)


AppResolver = Callable[[str], AppResolution]
AppActivator = Callable[[Path], dict[str, object]]
WindowArranger = Callable[..., object]


@dataclass(frozen=True)
class LayoutOutcome:
    success: bool
    message: str


def _failure_with_progress(message: str, moved: list[str]) -> LayoutOutcome:
    if moved:
        return LayoutOutcome(False, f"{'，'.join(moved)}；{message}")
    return LayoutOutcome(False, message)


def _position_label(position: str) -> str:
    return {
        "left": "左侧",
        "right": "右侧",
        "top": "上方",
        "bottom": "下方",
    }[position]


def layout_running_apps(
    apps: Sequence[str],
    layout: str,
    *,
    resolver: AppResolver = resolve_app_path,
    activator: AppActivator = activate_running_app,
    arranger: WindowArranger = arrange_front_window,
) -> LayoutOutcome:
    positions = {
        "side_by_side": ("left", "right"),
        "stacked": ("top", "bottom"),
    }
    position_pair = positions.get(layout)
    if len(apps) != 2 or position_pair is None:
        return LayoutOutcome(
            False,
            "当前只支持两个已运行 App 的左右或上下布局",
        )
    if apps[0].casefold() == apps[1].casefold():
        return LayoutOutcome(False, "布局的两个 App 不能是同一个")

    moved: list[str] = []
    for app_name, position in zip(apps, position_pair, strict=True):
        try:
            resolution = resolver(app_name)
        except (OSError, RuntimeError):
            return _failure_with_progress(f"查找 {app_name} 失败", moved)
        if resolution.match_count > 1:
            return _failure_with_progress(f"找到多个 {app_name} 应用", moved)
        if resolution.match_count != 1 or resolution.path is None:
            return _failure_with_progress(f"没有找到 {app_name}", moved)

        try:
            activated = activator(resolution.path)
        except PermissionUnavailable as exc:
            message = (
                f"{app_name} 当前未运行，请先打开"
                if exc.code == "AUTOMATION_TARGET_NOT_RUNNING"
                else automation_message(exc)
            )
            return _failure_with_progress(message, moved)
        except (OSError, RuntimeError):
            return _failure_with_progress(f"激活 {app_name} 失败", moved)

        pid = activated.get("pid")
        if not isinstance(pid, int) or isinstance(pid, bool):
            return _failure_with_progress(f"激活 {app_name} 时没有取得 PID", moved)
        try:
            arranger(position, pid=pid)
        except PermissionUnavailable as exc:
            return _failure_with_progress(
                f"{app_name} 已激活，但无法放到"
                f"{_position_label(position)}：{automation_message(exc)}",
                moved,
            )
        except (OSError, RuntimeError):
            return _failure_with_progress(f"{app_name} 的窗口布局失败", moved)
        moved.append(f"{app_name} 已放到{_position_label(position)}")

    return LayoutOutcome(True, f"{moved[0]}，{moved[1]}")
