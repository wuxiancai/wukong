"""系统权限独立探针；输出 JSON 供验证报告引用。"""

from __future__ import annotations

import argparse
import difflib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from typing import TypeVar


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from permissions import (
    NativePermissionRunner,
    activate_running_app,
    automation_status,
    capture_window_image,
    capture_window_info,
    capture_window_ocr,
    invoke_menu,
    permission_status,
    read_focused_value,
    read_selected_text,
    write_selected_text,
)


AX_FIXTURE = ROOT / ".build" / "dasheng-ax-fixture"
FINDER_APP = Path("/System/Library/CoreServices/Finder.app")
T = TypeVar("T")


def wait_for_file(path: Path, timeout: float = 5) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.is_file() and path.read_text(encoding="utf-8").strip():
            return
        time.sleep(0.05)
    raise RuntimeError(f"等待文件超时：{path}")


def measure(
    action: Callable[[], T],
    rounds: int = 10,
) -> tuple[T | None, dict[str, object]]:
    samples: list[float] = []
    value: T | None = None
    for _ in range(rounds):
        started = time.perf_counter()
        value = action()
        samples.append((time.perf_counter() - started) * 1000)
    ordered = sorted(samples)
    p50_index = math.ceil(0.50 * len(ordered)) - 1
    p95_index = math.ceil(0.95 * len(ordered)) - 1
    return value, {
        "rounds": rounds,
        "p50_ms": round(ordered[p50_index], 2),
        "p95_ms": round(ordered[p95_index], 2),
        "max_ms": round(ordered[-1], 2),
    }


def run_accessibility_spike() -> dict[str, object]:
    if not AX_FIXTURE.is_file():
        raise RuntimeError("Accessibility 夹具未构建，请先运行 make build-permissions")

    runner = NativePermissionRunner()
    status = permission_status(runner)
    with tempfile.TemporaryDirectory(prefix="dasheng-ax-spike-") as temp_dir:
        temp = Path(temp_dir)
        pid_path = temp / "pid"
        event_path = temp / "event"
        process = subprocess.Popen(
            [
                str(AX_FIXTURE),
                "--pid-file",
                str(pid_path),
                "--event-file",
                str(event_path),
                "--hold-seconds",
                "60",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            wait_for_file(pid_path)
            pid = int(pid_path.read_text(encoding="utf-8").strip())

            windows, window_read_timing = measure(
                lambda: runner.run(["ax-windows", "--pid", str(pid)])
            )
            first_window = windows["windows"][0]

            selected_before, selected_read_timing = measure(
                lambda: read_selected_text(runner=runner, pid=pid)
            )

            test_text = "DaSheng AX 写入成功"
            _, selected_write_timing = measure(
                lambda: write_selected_text(test_text, runner=runner, pid=pid)
            )
            value_after = read_focused_value(runner=runner, pid=pid)

            arranged, window_write_timing = measure(
                lambda: runner.run(
                    [
                        "ax-arrange-window",
                        "--position",
                        "left",
                        "--pid",
                        str(pid),
                    ]
                )
            )
            windows_after = runner.run(["ax-windows", "--pid", str(pid)])
            second_window = windows_after["windows"][0]
            target_window = arranged["target"]
            window_matches_target = all(
                second_window[key] == target_window[key]
                for key in ("x", "y", "width", "height")
            )

            _, menu_timing = measure(
                lambda: invoke_menu(
                    "dasheng-ax-fixture/Test Action",
                    runner=runner,
                    pid=pid,
                )
            )
            wait_for_file(event_path)

            fullscreen_started = time.perf_counter()
            runner.run(["ax-resize-window", "--action", "fullscreen", "--pid", str(pid)])
            time.sleep(0.8)
            fullscreen_state = runner.run(["ax-windows", "--pid", str(pid)])["windows"][0]
            runner.run(["ax-resize-window", "--action", "restore", "--pid", str(pid)])
            time.sleep(0.8)
            restored_state = runner.run(["ax-windows", "--pid", str(pid)])["windows"][0]
            fullscreen_cycle_ms = (time.perf_counter() - fullscreen_started) * 1000

            return {
                "ok": True,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
                "status": status,
                "fixture_pid": pid,
                "window_before": first_window,
                "window_target": target_window,
                "window_after": second_window,
                "window_matches_target": window_matches_target,
                "selected_before_length": len(selected_before),
                "selected_write_present": test_text in value_after,
                "timings_ms": {
                    "window_read": window_read_timing,
                    "window_write": window_write_timing,
                    "selected_read": selected_read_timing,
                    "selected_write": selected_write_timing,
                    "menu_invoke": menu_timing,
                },
                "menu_event_recorded": event_path.is_file(),
                "fullscreen_entered": fullscreen_state["fullscreen"],
                "fullscreen_restored": not restored_state["fullscreen"],
                "fullscreen_cycle_ms": round(fullscreen_cycle_ms, 2),
            }
        finally:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)


def run_automation_spike(*, prompt: bool) -> dict[str, object]:
    runner = NativePermissionRunner()
    frontmost_before = runner.run(["automation-frontmost"])
    status = automation_status(FINDER_APP, runner=runner)
    result: dict[str, object] = {
        "ok": True,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "target_app": str(FINDER_APP),
        "preflight": status,
        "frontmost_before": frontmost_before,
    }
    permission = status.get("permission")
    if permission != "allowed" and not prompt:
        result["activation_attempted"] = False
        result["next_action"] = "需要用户在场时使用 --prompt 触发系统授权"
        return result

    started = time.perf_counter()
    activated = activate_running_app(FINDER_APP, runner=runner, prompt=prompt)
    elapsed_ms = (time.perf_counter() - started) * 1000
    time.sleep(0.2)
    frontmost_after = runner.run(["automation-frontmost"])
    result.update(
        {
            "activation_attempted": True,
            "activated": activated,
            "frontmost_after": frontmost_after,
            "activation_ms": round(elapsed_ms, 2),
            "frontmost_changed": (
                frontmost_after.get("bundle_id")
                != frontmost_before.get("bundle_id")
            ),
        }
    )
    return result


def run_screen_capture_spike() -> dict[str, object]:
    if not AX_FIXTURE.is_file():
        raise RuntimeError("窗口夹具未构建，请先运行 make build-permissions")

    runner = NativePermissionRunner()
    temp_handle = tempfile.TemporaryDirectory(prefix="dasheng-screen-spike-")
    temp = Path(temp_handle.name)
    process: subprocess.Popen[str] | None = None
    try:
        pid_path = temp / "pid"
        event_path = temp / "event"
        output_paths: list[Path] = []
        process = subprocess.Popen(
            [
                str(AX_FIXTURE),
                "--pid-file",
                str(pid_path),
                "--event-file",
                str(event_path),
                "--hold-seconds",
                "60",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        wait_for_file(pid_path)
        pid = int(pid_path.read_text(encoding="utf-8").strip())

        info_started = time.perf_counter()
        window = capture_window_info(runner=runner, pid=pid)
        info_ms = (time.perf_counter() - info_started) * 1000
        label = str(window.get("title") or window.get("app") or "当前窗口")
        print(f"正在读取 {label}", file=sys.stderr)

        samples: list[float] = []
        captures: list[dict[str, object]] = []
        for index in range(5):
            output_path = temp / f"window-{index}.png"
            started = time.perf_counter()
            captured = capture_window_image(
                output_path,
                runner=runner,
                pid=pid,
            )
            samples.append((time.perf_counter() - started) * 1000)
            output_paths.append(output_path)
            captures.append(captured)

        ordered = sorted(samples)
        last_output = output_paths[-1]
        png_signature = last_output.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        pasteboard_name = f"com.dasheng.permission-spike.screen.{pid}"
        clipboard_copy = runner.run(
            [
                "screen-copy-image",
                "--input",
                str(last_output),
                "--pasteboard",
                pasteboard_name,
            ]
        )
        runner.run(["screen-release-pasteboard", "--name", pasteboard_name])
        result: dict[str, object] = {
            "ok": True,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "status": runner.run(["status"]),
            "fixture_pid": pid,
            "window": window,
            "info_ms": round(info_ms, 2),
            "captures": captures,
            "capture_timing_ms": {
                "rounds": len(samples),
                "p50_ms": round(ordered[2], 2),
                "p95_ms": round(ordered[-1], 2),
                "max_ms": round(ordered[-1], 2),
            },
            "output_bytes": last_output.stat().st_size,
            "png_signature": png_signature,
            "clipboard_copy": clipboard_copy,
        }
    finally:
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
        temp_handle.cleanup()
    result["temp_deleted"] = not temp.exists()
    return result


def run_vision_ocr_spike() -> dict[str, object]:
    if not AX_FIXTURE.is_file():
        raise RuntimeError("窗口夹具未构建，请先运行 make build-permissions")

    expected_lines = [
        "DaSheng OCR 2026",
        "屏幕文字识别测试",
        "Accessibility fixture selected text",
    ]
    runner = NativePermissionRunner()
    temp_handle = tempfile.TemporaryDirectory(prefix="dasheng-vision-spike-")
    temp = Path(temp_handle.name)
    process: subprocess.Popen[str] | None = None
    try:
        pid_path = temp / "pid"
        event_path = temp / "event"
        process = subprocess.Popen(
            [
                str(AX_FIXTURE),
                "--pid-file",
                str(pid_path),
                "--event-file",
                str(event_path),
                "--hold-seconds",
                "60",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        wait_for_file(pid_path)
        pid = int(pid_path.read_text(encoding="utf-8").strip())
        window = capture_window_info(runner=runner, pid=pid)
        label = str(window.get("title") or window.get("app") or "当前窗口")
        print(f"正在读取 {label}", file=sys.stderr)

        samples: list[float] = []
        results: list[dict[str, object]] = []
        for index in range(3):
            output_path = temp / f"window-{index}.png"
            started = time.perf_counter()
            result = capture_window_ocr(
                output_path,
                runner=runner,
                pid=pid,
            )
            samples.append((time.perf_counter() - started) * 1000)
            results.append(result)

        raw_text = str(results[-1].get("text") or "")
        recognized_lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        line_scores = []
        for expected in expected_lines:
            line_scores.append(
                max(
                    (
                        difflib.SequenceMatcher(
                            None,
                            expected.casefold(),
                            actual.casefold(),
                        ).ratio()
                        for actual in recognized_lines
                    ),
                    default=0.0,
                )
            )
        ordered = sorted(samples)
        result = {
            "ok": True,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "window": window,
            "expected_lines": expected_lines,
            "recognized_text": raw_text,
            "recognized_lines": recognized_lines,
            "required_line_scores": [round(score, 4) for score in line_scores],
            "content_accuracy": round(sum(line_scores) / len(line_scores), 4),
            "ocr_timing_ms": {
                "rounds": len(samples),
                "p50_ms": round(ordered[1], 2),
                "p95_ms": round(ordered[-1], 2),
                "max_ms": round(ordered[-1], 2),
            },
            "native_capture_ms": [
                result.get("capture_ms") for result in results
            ],
            "native_ocr_ms": [result.get("ocr_ms") for result in results],
        }
    finally:
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
        temp_handle.cleanup()
    result["temp_deleted"] = not temp.exists()
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "permission",
        choices=["accessibility", "automation", "screen-capture", "vision-ocr"],
    )
    parser.add_argument("--prompt", action="store_true")
    args = parser.parse_args()
    if args.permission == "accessibility":
        print(json.dumps(run_accessibility_spike(), ensure_ascii=False, indent=2))
    elif args.permission == "automation":
        print(
            json.dumps(
                run_automation_spike(prompt=args.prompt),
                ensure_ascii=False,
                indent=2,
            )
        )
    elif args.permission == "screen-capture":
        print(json.dumps(run_screen_capture_spike(), ensure_ascii=False, indent=2))
    elif args.permission == "vision-ocr":
        print(json.dumps(run_vision_ocr_spike(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
