"""本地实时关键词监测进程的 JSON 行协议。"""

from __future__ import annotations

import fcntl
import json
import os
import select
from pathlib import Path
from collections.abc import Callable
import subprocess
import tempfile
import time
from typing import TextIO


PROJECT_ROOT = Path(__file__).resolve().parent
BARGE_IN_APP = PROJECT_ROOT / ".build" / "DaShengBargeIn.app"
BARGE_IN_HELPER = BARGE_IN_APP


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
        self.last_message: dict[str, object] | None = None

    def start(self) -> None:
        executable = (
            self.helper / "Contents/MacOS/dasheng-barge-in"
            if self.helper.suffix == ".app" else self.helper
        )
        if (executable.parts[-4:] != ("DaShengBargeIn.app", "Contents", "MacOS", "dasheng-barge-in")
                or executable.is_symlink() or not executable.is_file() or not os.access(executable, os.X_OK)):
            raise BargeInError("HELPER_NOT_BUILT", "实时监听适配器尚未构建")
        try:
            build_dir = PROJECT_ROOT / ".build"
            build_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(prefix="barge-in-", suffix=".jsonl", dir=build_dir,
                                             delete=False) as output:
                self._output_path = Path(output.name)
            with tempfile.NamedTemporaryFile(prefix="barge-in-", suffix=".pid", dir=build_dir,
                                             delete=False) as ticket:
                self._pid_path = Path(ticket.name)
            # 隔离环境中的 LaunchServices 会丢掉 argv。直接启动签名包内的助手，
            # 才能握住同一子进程的 PID，并保证每轮传入撤销票据。
            self.process = subprocess.Popen(
                [
                    str(executable), "--authorized-only",
                    "--output", str(self._output_path),
                    "--pid-file", str(self._pid_path),
                    "--timeout", str(self.timeout),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                text=True,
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
                return True
        self.close()
        raise BargeInError("READY_TIMEOUT", "实时监听启动超时")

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

    @staticmethod
    def _stop_and_confirm_helper(process: subprocess.Popen[str]) -> bool:
        # 本轮直接子进程必须由 Popen 回收，不能把 zombie 当成仍在收音的进程。
        try:
            process.wait(timeout=0.35)
            return True
        except subprocess.TimeoutExpired:
            pass
        for stop, timeout in ((process.terminate, 0.8), (process.kill, 0.25)):
            if process.poll() is not None:
                return True
            try:
                stop()
                process.wait(timeout=timeout)
                return True
            except subprocess.TimeoutExpired:
                continue
        return process.poll() is not None

    def close(self) -> None:
        revoked = True
        process = self.process
        if self._pid_path is not None:
            try:
                with self._pid_path.open(encoding="utf-8") as handle:
                    # 与登记串行；撤票后不允许迟到的助手开始收音。
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self._pid_path.unlink()
                    raw = handle.read().strip()
                    if raw and (process is None or int(raw) != process.pid):
                        revoked = False
            except (OSError, ValueError):
                revoked = False
                # 就算登记竞争或验证失败，也先撤销路径，再等待已知子进程。
                try:
                    self._pid_path.unlink(missing_ok=True)
                except OSError:
                    pass
        confirmed = revoked
        try:
            if process is not None:
                confirmed = self._stop_and_confirm_helper(process) and confirmed
        except (OSError, subprocess.SubprocessError):
            confirmed = False
        finally:
            for path in (self._pid_path, self._output_path):
                if path is not None:
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        confirmed = False
            self.process = None
            self._output_path = None
            self._pid_path = None
        if not confirmed:
            raise BargeInError("RELEASE_UNCONFIRMED", "停词助手尚未确认退出，已暂停录音，请退出并重开大圣。")
