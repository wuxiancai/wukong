"""任务执行 deadline 的共享上下文。"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator
import time


_deadline: ContextVar[float | None] = ContextVar(
    "dasheng_operation_deadline",
    default=None,
)


@contextmanager
def task_deadline(deadline: float) -> Iterator[None]:
    token = _deadline.set(deadline)
    try:
        yield
    finally:
        _deadline.reset(token)


def effective_command_timeout(default_timeout: float) -> float:
    """把外部命令超时压缩到当前任务剩余时间，最小保留 50ms。"""
    deadline = _deadline.get()
    if deadline is None:
        return float(default_timeout)
    return max(0.05, min(float(default_timeout), deadline - time.monotonic()))


def operation_timed_out() -> bool:
    deadline = _deadline.get()
    return deadline is not None and time.monotonic() >= deadline
