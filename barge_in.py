"""本地实时关键词监测进程的 JSON 行协议。"""

from __future__ import annotations

import ctypes
import fcntl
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
                self.process = subprocess.Popen(
                    [
                        "/usr/bin/open",
                        "-W",
                        "-g",
                        "-n",
                        "-a",
                        str(self.helper),
                        "--args",
                        "--authorized-only",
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
                    [str(self.helper), "--authorized-only", "--timeout", str(self.timeout)],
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

    def _stop_and_confirm_helper(self, pid: int) -> bool:
        def alive() -> bool:
            try:
                os.kill(pid, 0)
                return True
            except ProcessLookupError:
                return False
            except OSError:
                return True  # 无法核对不是已退出。

        expected = (self.helper / "Contents/MacOS/dasheng-barge-in").resolve()

        def is_our_helper() -> bool:
            # 使用本机进程映像路径；隔离环境不允许执行带提权位的 ps。
            try:
                proc_pidpath = ctypes.CDLL("/usr/lib/libSystem.B.dylib").proc_pidpath
                proc_pidpath.argtypes = (ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)
                proc_pidpath.restype = ctypes.c_int
                buffer = ctypes.create_string_buffer(4096)
                if proc_pidpath(pid, buffer, len(buffer)) <= 0:
                    return False
                return Path(os.fsdecode(buffer.value)).resolve() == expected
            except (AttributeError, OSError):
                return False

        # 撤票后让已授权的同一助手先正常关闭输入流，再兜底发信号。
        grace = time.monotonic() + 0.35
        while alive():
            remaining = grace - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.025, remaining))
        else:
            return True

        for stop_signal, wait in ((signal.SIGTERM, 0.8), (signal.SIGKILL, 0.25)):
            if not alive():
                return True
            if not is_our_helper():
                return not alive()  # 不向不匹配或无法识别的进程发信号。
            try:
                os.kill(pid, stop_signal)
            except ProcessLookupError:
                return True
            except OSError:
                return False
            deadline = time.monotonic() + wait
            while alive():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(0.025, remaining))
        return not alive()

    def close(self) -> None:
        revoked = True
        if self._pid_path is not None:
            try:
                with self._pid_path.open(encoding="utf-8") as handle:
                    # 与助手登记 PID 串行，只锁极短的文件操作，不等声卡。
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self._pid_path.unlink()
                    raw = handle.read().strip()
                    if raw:
                        pid = int(raw)
                        if pid <= 1:
                            raise ValueError("invalid helper PID")
                        self._helper_pid = pid
            except (OSError, ValueError):
                revoked = False
        pid = self._helper_pid
        process = self.process
        self.process = None
        confirmed = revoked
        try:
            if pid is not None:
                confirmed = self._stop_and_confirm_helper(pid) and confirmed
            if process is not None and process.poll() is None:
                # open -W 不是独立助手的退出回执；无票的命令行助手则是直接子进程。
                try:
                    if pid is None or not confirmed:
                        process.terminate()
                    process.wait(timeout=0.8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=0.25)
                except ProcessLookupError:
                    pass
        except (OSError, subprocess.SubprocessError):
            confirmed = False
        finally:
            for path in (self._pid_path, self._output_path):
                if path is not None:
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        confirmed = False
            self._output_path = None
            self._pid_path = None
            self._helper_pid = None
        if not confirmed:
            raise BargeInError("RELEASE_UNCONFIRMED", "停词助手尚未确认退出，已暂停录音，请退出并重开大圣。")
