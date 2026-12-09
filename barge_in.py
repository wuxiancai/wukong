"""本地实时关键词监测进程的 JSON 行协议。"""

from __future__ import annotations

import json
import os
import select
from pathlib import Path
from collections.abc import Callable
import signal
import subprocess
import tempfile
import time
from typing import TextIO


PROJECT_ROOT = Path(__file__).resolve().parent
BARGE_IN_APP = PROJECT_ROOT / ".build" / "DaShengBargeIn.app"
BARGE_IN_HELPER = BARGE_IN_APP
BARGE_IN_BUNDLE_ID = "com.dasheng.voice-agent.barge-in"


class BargeInError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def parse_message(line: str) -> dict[str, object]:
    try:
        message = json.loads(line)
    except json.JSONDecodeError as exc:
        raise BargeInError("INVALID_RESPONSE", "实时监听返回格式错误") from exc
    if not isinstance(message, dict):
        raise BargeInError("INVALID_RESPONSE", "实时监听返回格式错误")
    if message.get("ok") is not True:
        raise BargeInError(
            str(message.get("code") or "BARGE_IN_FAILED"),
            str(message.get("message") or "实时监听失败"),
        )
    return message


def _readline_with_timeout(stream: TextIO, timeout: float) -> str | None:
    ready, _, _ = select.select([stream], [], [], timeout)
    if not ready:
        return None
    line = stream.readline()
    return line if line else None


class BargeInMonitor:
    def __init__(
        self,
        helper: Path = BARGE_IN_HELPER,
        *,
        timeout: float = 20,
    ) -> None:
        self.helper = helper
        self.timeout = timeout
        self.process: subprocess.Popen[str] | None = None
        self._output_path: Path | None = None
        self._pid_path: Path | None = None
        self._message_index = 0
        self._helper_pid: int | None = None
        self.last_message: dict[str, object] | None = None

    def start(self) -> None:
        if not self.helper.exists():
            raise BargeInError("HELPER_NOT_BUILT", "实时监听适配器尚未构建")
        try:
            if self.helper.is_dir():
                build_dir = PROJECT_ROOT / ".build"
                build_dir.mkdir(parents=True, exist_ok=True)
                output_fd, output_name = tempfile.mkstemp(
                    prefix="barge-in-",
                    suffix=".jsonl",
                    dir=build_dir,
                )
                os.close(output_fd)
                os.chmod(output_name, 0o600)
                self._output_path = Path(output_name)
                pid_fd, pid_name = tempfile.mkstemp(
                    prefix="barge-in-",
                    suffix=".pid",
                    dir=build_dir,
                )
                os.close(pid_fd)
                self._pid_path = Path(pid_name)
                subprocess.run(
                    [
                        "/System/Library/Frameworks/CoreServices.framework/"
                        "Frameworks/LaunchServices.framework/Support/lsregister",
                        "-f",
                        str(self.helper),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                self.process = subprocess.Popen(
                    [
                        "/usr/bin/open",
                        "-W",
                        "-b",
                        BARGE_IN_BUNDLE_ID,
                        "-n",
                        "--args",
                        "--output",
                        str(self._output_path),
                        "--pid-file",
                        str(self._pid_path),
                        "--timeout",
                        str(self.timeout),
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                )
            else:
                self.process = subprocess.Popen(
                    [str(self.helper), "--timeout", str(self.timeout)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                )
        except OSError as exc:
            raise BargeInError("START_FAILED", "无法启动实时监听") from exc

    def wait_ready(
        self, timeout: float = 15, *, stop_requested: Callable[[], bool] | None = None
    ) -> bool:
        if self.process is None:
            raise BargeInError("NOT_STARTED", "实时监听尚未启动")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if stop_requested is not None and stop_requested():
                return False
            remaining = max(0.0, deadline - time.monotonic())
            message = self._next_message(min(0.05, remaining) if stop_requested is not None else remaining)
            if message is None:
                if self.process.poll() is not None:
                    break
                time.sleep(0.03)
                continue
            if message.get("status") == "ready":
                self._load_helper_pid()
                return True
        self.close()
        raise BargeInError("READY_TIMEOUT", "实时监听启动超时")

    def _load_helper_pid(self) -> None:
        if self._pid_path is None:
            return
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            try:
                raw = self._pid_path.read_text(encoding="utf-8").strip()
                if raw and (pid := int(raw)) > 1:
                    self._helper_pid = pid
                    return
            except (OSError, ValueError):
                pass
            time.sleep(0.03)

    def _next_message(self, timeout: float) -> dict[str, object] | None:
        if self._output_path is not None:
            deadline = time.monotonic() + timeout
            while True:
                try:
                    lines = self._output_path.read_text(
                        encoding="utf-8"
                    ).splitlines()
                except OSError:
                    lines = []
                if len(lines) > self._message_index:
                    line = lines[self._message_index]
                    self._message_index += 1
                    message = parse_message(line)
                    self.last_message = message
                    return message
                if time.monotonic() >= deadline:
                    return None
                time.sleep(0.03)
        if self.process is None or self.process.stdout is None:
            return None
        line = _readline_with_timeout(self.process.stdout, timeout)
        if line is None:
            return None
        message = parse_message(line)
        self.last_message = message
        return message

    def poll(self, timeout: float = 0.05) -> bool | None:
        message = self._next_message(timeout)
        if message is None:
            return None
        detected = message.get("detected")
        return detected is True

    def close(self) -> None:
        # 未到 ready 也可能已启动。先撤销启动凭据，再从已打开的文件取 PID，
        # 避免晚到的 LaunchServices 子进程在原回合结束后仍开启监听。
        if self._pid_path is not None:
            try:
                with self._pid_path.open(encoding="utf-8") as handle:
                    self._pid_path.unlink(missing_ok=True)
                    if (raw := handle.read().strip()) and (pid := int(raw)) > 1:
                        self._helper_pid = pid
            except (OSError, ValueError):
                pass
        pid = self._helper_pid
        process = self.process
        self.process = None
        if pid is not None:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        if process is not None and process.poll() is None:
            # 打包模式的 open -W 要等自己启动的监听 App 退出，而非只等启动器退出。
            if pid is None:
                process.terminate()
            try:
                process.wait(timeout=0.8)
            except subprocess.TimeoutExpired:
                if pid is not None:
                    try:
                        os.kill(pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                process.kill()
                process.wait(timeout=2)
        for path in (self._output_path, self._pid_path):
            if path is not None:
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
        self._output_path = None
        self._pid_path = None
        self._helper_pid = None
