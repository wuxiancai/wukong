#!/usr/bin/env python3
"""只读探测运行中 Top 20 App 的 SP-08 C1/C5/C6。"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from permissions import (  # noqa: E402
    PermissionUnavailable,
    accessibility_capabilities,
    focused_element_info,
    frontmost_window_info,
    list_menu_titles,
    permission_status,
)


@dataclass(frozen=True)
class AppSpec:
    name: str
    process_name: str


@dataclass(frozen=True)
class RunningApp:
    name: str
    pid: int


TOP20_APPS: tuple[AppSpec, ...] = (
    AppSpec("Safari", "Safari"),
    AppSpec("Google Chrome", "Google Chrome"),
    AppSpec("Arc", "Arc"),
    AppSpec("Microsoft Edge", "Microsoft Edge"),
    AppSpec("Visual Studio Code", "Code"),
    AppSpec("Xcode", "Xcode"),
    AppSpec("Terminal", "Terminal"),
    AppSpec("iTerm2", "iTerm2"),
    AppSpec("Notes", "Notes"),
    AppSpec("Mail", "Mail"),
    AppSpec("Slack", "Slack"),
    AppSpec("WeChat", "WeChat"),
    AppSpec("Lark", "Lark"),
    AppSpec("Figma", "Figma"),
    AppSpec("Music", "Music"),
    AppSpec("Finder", "Finder"),
    AppSpec("Preview", "Preview"),
    AppSpec("Reminders", "Reminders"),
    AppSpec("Numbers", "Numbers"),
    AppSpec("TextEdit", "TextEdit"),
)

WindowProbe = Callable[..., dict[str, object]]
MenuProbe = Callable[..., Sequence[str]]
FocusedProbe = Callable[..., dict[str, object]]
CapabilityProbe = Callable[..., dict[str, object]]
StatusProbe = Callable[[], dict[str, object]]


def _first_pid(process_name: str) -> int | None:
    try:
        completed = subprocess.run(
            ["/usr/bin/pgrep", "-x", process_name],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    if completed.returncode != 0:
        return None
    for line in completed.stdout.splitlines():
        value = line.strip()
        if value.isdigit():
            return int(value)
    return None


def discover_running_apps(
    *,
    pid_lookup: Callable[[str], int | None] = _first_pid,
) -> tuple[RunningApp, ...]:
    running: list[RunningApp] = []
    for app in TOP20_APPS:
        pid = pid_lookup(app.process_name)
        if pid is not None:
            running.append(RunningApp(app.name, pid))
    return tuple(running)


def _c1_window_probe(
    pid: int,
    *,
    window_info: WindowProbe,
) -> dict[str, object]:
    try:
        result = window_info(pid=pid)
    except PermissionUnavailable as exc:
        return {"status": "error", "code": exc.code}
    except (OSError, RuntimeError, ValueError):
        return {"status": "error", "code": "WINDOW_PROBE_FAILED"}
    windows = result.get("windows")
    if not isinstance(windows, list):
        return {"status": "error", "code": "INVALID_WINDOW_RESPONSE"}
    return {
        "status": "ok" if windows else "no_windows",
        "window_count": len(windows),
    }


def _c5_menu_probe(
    pid: int,
    *,
    menu_info: MenuProbe,
) -> dict[str, object]:
    try:
        titles = menu_info(pid=pid)
    except PermissionUnavailable as exc:
        return {"status": "error", "code": exc.code}
    except (OSError, RuntimeError, ValueError):
        return {"status": "error", "code": "MENU_PROBE_FAILED"}
    if not isinstance(titles, (list, tuple)):
        return {"status": "error", "code": "INVALID_MENU_RESPONSE"}
    return {
        "status": "ok" if titles else "no_menu",
        "menu_title_count": len(titles),
    }


def _c6_focused_probe(
    pid: int,
    *,
    focused_info: FocusedProbe,
) -> dict[str, object]:
    try:
        result = focused_info(pid=pid)
    except PermissionUnavailable as exc:
        return {"status": "error", "code": exc.code}
    except (OSError, RuntimeError, ValueError):
        return {"status": "error", "code": "FOCUSED_PROBE_FAILED"}
    role = result.get("role")
    subrole = result.get("subrole")
    if not isinstance(role, str) or not isinstance(subrole, str):
        return {"status": "error", "code": "INVALID_FOCUSED_RESPONSE"}
    return {
        "status": "ok" if role else "no_focused_element",
        "role": role,
        "subrole": subrole,
    }


def _c2_c3_c4_capability_probe(
    pid: int,
    *,
    capability_info: CapabilityProbe,
) -> dict[str, object]:
    try:
        result = capability_info(pid=pid)
    except PermissionUnavailable as exc:
        return {"status": "error", "code": exc.code}
    except (OSError, RuntimeError, ValueError):
        return {"status": "error", "code": "CAPABILITY_PROBE_FAILED"}
    keys = (
        "c2_frame_writable",
        "c3_selected_text_readable",
        "c4_selected_text_writable",
    )
    if not all(isinstance(result.get(key), bool) for key in keys):
        return {"status": "error", "code": "INVALID_CAPABILITY_RESPONSE"}
    return {
        "status": "ok",
        **{key: result[key] for key in keys},
    }


def probe_running_apps(
    *,
    status_checker: StatusProbe = permission_status,
    running_apps: Sequence[RunningApp] | None = None,
    window_info: WindowProbe = frontmost_window_info,
    menu_info: MenuProbe = list_menu_titles,
    focused_info: FocusedProbe = focused_element_info,
    capability_info: CapabilityProbe = accessibility_capabilities,
) -> dict[str, object]:
    try:
        status = status_checker()
    except (PermissionUnavailable, OSError, RuntimeError):
        return {
            "schema_version": 1,
            "probe": "sp08_readonly",
            "status": "skipped",
            "reason": "permission_probe_failed",
            "apps": [],
        }
    if status.get("accessibility") is not True:
        return {
            "schema_version": 1,
            "probe": "sp08_readonly",
            "status": "skipped",
            "reason": "accessibility_permission_missing",
            "apps": [],
        }

    discovered = (
        tuple(running_apps)
        if running_apps is not None
        else discover_running_apps()
    )
    apps: list[dict[str, object]] = []
    for app in discovered:
        apps.append(
            {
                "app": app.name,
                "pid": app.pid,
                "c1": _c1_window_probe(app.pid, window_info=window_info),
                "c2_c3_c4": _c2_c3_c4_capability_probe(
                    app.pid,
                    capability_info=capability_info,
                ),
                "c5": _c5_menu_probe(app.pid, menu_info=menu_info),
                "c6": _c6_focused_probe(app.pid, focused_info=focused_info),
            }
        )
    return {
        "schema_version": 1,
        "probe": "sp08_readonly",
        "status": "ok",
        "app_count": len(apps),
        "apps": apps,
    }


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="只读探测运行中 Top 20 App 的 C1/C5/C6",
    )
    parser.parse_args(argv)
    report = probe_running_apps()
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
