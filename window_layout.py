"""安全多 App 布局；四宫格可自动打开明确指定的 App。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from time import monotonic, sleep

from fastpath import AppResolution, open_app_path, resolve_app_path
from operation_timeout import effective_command_timeout, operation_timed_out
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
        "left_third": "左栏",
        "middle_third": "中栏",
        "right_third": "右栏",
        "tl": "左上格",
        "tr": "右上格",
        "bl": "左下格",
        "br": "右下格",
    }[position]


def layout_running_apps(
    apps: Sequence[str],
    layout: str,
    *,
    resolver: AppResolver = resolve_app_path,
    activator: AppActivator = activate_running_app,
    arranger: WindowArranger = arrange_front_window,
    launcher: Callable[[Path], None] = open_app_path,
) -> LayoutOutcome:
    positions = {
        "side_by_side": ("left", "right"),
        "stacked": ("top", "bottom"),
        "three_columns": ("left_third", "middle_third", "right_third"),
        "grid_2x2": ("tl", "tr", "bl", "br"),
    }
    position_pair = positions.get(layout)
    if position_pair is None or len(apps) != len(position_pair):
        return LayoutOutcome(
            False,
            "当前只支持两个已运行 App 的左右或上下布局，"
            "三个已运行 App 的三栏布局，或四个明确指定 App 的 2×2 布局",
        )
    if len({app.casefold() for app in apps}) != len(apps):
        return LayoutOutcome(False, "布局的 App 不能是同一个或重复")

    moved: list[str] = []
    can_launch = layout == "grid_2x2"

    def resolve(app_name: str) -> Path:
        try:
            resolution = resolver(app_name)
        except (OSError, RuntimeError) as exc:
            raise ValueError(f"查找 {app_name} 失败") from exc
        if resolution.match_count > 1:
            raise ValueError(f"找到多个 {app_name} 应用")
        if resolution.match_count != 1 or resolution.path is None:
            raise ValueError(f"没有找到 {app_name}")
        return resolution.path

    # 自动启动前先解析整组，避免因后面的名字不明而误开或移动前面的 App。
    grid_paths: list[Path] = []
    if can_launch:
        try:
            grid_paths = [resolve(name) for name in apps]
        except ValueError as exc:
            return LayoutOutcome(False, str(exc))
        if len({path.resolve() for path in grid_paths}) != len(apps):
            return LayoutOutcome(False, "布局的 App 不能是同一个或重复")

    for index, (app_name, position) in enumerate(zip(apps, position_pair, strict=True)):
        try:
            path = grid_paths[index] if can_launch else resolve(app_name)
        except ValueError as exc:
            return _failure_with_progress(str(exc), moved)

        pid = None
        deadline = None
        while True:
            if operation_timed_out():
                return _failure_with_progress(f"窗口布局等待超时，未完成 {app_name}", moved)
            if deadline is not None and monotonic() >= deadline:
                return _failure_with_progress(f"{app_name} 启动后未等到可摆放的窗口", moved)
            try:
                if pid is None:
                    candidate = activator(path).get("pid")
                    if not isinstance(candidate, int) or isinstance(candidate, bool) or candidate <= 0:
                        return _failure_with_progress(f"激活 {app_name} 时没有取得 PID", moved)
                    pid = candidate
                arranger(position, pid=pid)
                break
            except PermissionUnavailable as exc:
                waiting_for_app = pid is None and exc.code == "AUTOMATION_TARGET_NOT_RUNNING"
                waiting_for_window = pid is not None and exc.code == "WINDOW_NOT_FOUND"
                if not can_launch or not (waiting_for_app or waiting_for_window):
                    if waiting_for_app:
                        message = f"{app_name} 当前未运行，请先打开"
                    elif pid is None:
                        message = f"{app_name}：{automation_message(exc)}"
                    else:
                        message = f"{app_name} 无法放到{_position_label(position)}：{exc.message}"
                    return _failure_with_progress(message, moved)
                if deadline is None:
                    try:
                        launcher(path)
                    except (OSError, RuntimeError):
                        return _failure_with_progress(f"打开 {app_name} 失败", moved)
                    deadline = monotonic() + effective_command_timeout(6)
                    pid = None
                remaining = deadline - monotonic()
                if remaining <= 0:
                    return _failure_with_progress(f"{app_name} 启动后未等到可摆放的窗口", moved)
                sleep(min(0.25, remaining))
            except (OSError, RuntimeError):
                message = f"激活 {app_name} 失败" if pid is None else f"{app_name} 的窗口布局失败"
                return _failure_with_progress(message, moved)

        moved.append(f"{app_name} 已放到{_position_label(position)}")

    return LayoutOutcome(True, "，".join(moved))
