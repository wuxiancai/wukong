"""验收版可选的一次性静音预热，不与录音线程串行。"""

from collections.abc import Callable
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import wave


class OfflineASRPrewarm:
    def __init__(self, command: Callable[[Path, Path], list[str]], can_start: Callable[[], bool],
                 report: Callable[..., None], *, idle_seconds: float = 2.0) -> None:
        self._command = command
        self._can_start = can_start
        self._report = report
        self._idle_seconds = idle_seconds
        self._cancelled = threading.Event()
        self._used = False

    def cancel(self) -> None:
        # 热键路径只发信号，不等 Whisper 退出。
        self._cancelled.set()

    @staticmethod
    def _stop(process: subprocess.Popen) -> None:
        try:
            process.terminate()
            process.wait(timeout=0.3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=1)

    def _run_child(self, command: list[str]) -> str:
        if self._cancelled.is_set():
            return "cancelled"
        child = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        limit = time.monotonic() + 15
        while True:
            if self._cancelled.is_set():
                self._stop(child)
                return "cancelled"
            if time.monotonic() >= limit:
                self._stop(child)
                return "timeout"
            try:
                code = child.wait(timeout=0.05)
                return "completed" if code == 0 else "failed"
            except subprocess.TimeoutExpired:
                continue

    def run(self) -> None:
        if self._used:
            return
        self._used = True
        if self._cancelled.wait(self._idle_seconds):
            self._report(phase="cancelled")
            return
        if not self._can_start():
            self._report(phase="skipped")
            return
        started = time.monotonic()
        try:
            with tempfile.TemporaryDirectory(prefix="dasheng-asr-prewarm-") as directory:
                path = Path(directory)
                wav = path / "silence.wav"
                with wave.open(str(wav), "wb") as audio:
                    audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                    audio.writeframes(bytes(64000))  # 2 秒静音帧，不访问录音设备。
                if not self._can_start() or self._cancelled.is_set():
                    self._report(phase="cancelled" if self._cancelled.is_set() else "skipped")
                    return
                command = self._command(wav, path / "discard")
                self._report(phase="started")
                outcome = self._run_child(command)
        except (OSError, RuntimeError, subprocess.SubprocessError):
            outcome = "failed"
        self._report(phase=outcome, elapsed_ms=round((time.monotonic() - started) * 1000, 2))
