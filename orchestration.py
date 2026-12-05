"""多步任务计划的数据模型、发送器无关执行核心和失败报告。"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Callable, Mapping, Protocol, Sequence


MAX_STEPS = 5


@dataclass(frozen=True)
class TaskStep:
    index: int
    intent: str
    slots: Mapping[str, object]
    description: str
    risk: str = "R1"


@dataclass(frozen=True)
class TaskPlan:
    steps: tuple[TaskStep, ...]

    def __post_init__(self) -> None:
        if not 1 <= len(self.steps) <= MAX_STEPS:
            raise ValueError(f"任务计划必须包含 1–{MAX_STEPS} 步")
        expected = list(range(1, len(self.steps) + 1))
        actual = [step.index for step in self.steps]
        if actual != expected:
            raise ValueError("任务步骤序号必须从 1 连续递增")


@dataclass(frozen=True)
class StepOutcome:
    ok: bool
    validated: bool
    message: str
    data: Mapping[str, object] = field(default_factory=dict)
    retryable: bool = False

    @classmethod
    def success(
        cls,
        message: str,
        *,
        data: Mapping[str, object] | None = None,
    ) -> "StepOutcome":
        return cls(
            ok=True,
            validated=True,
            message=message,
            data=dict(data or {}),
        )

    @classmethod
    def failure(
        cls,
        message: str,
        *,
        retryable: bool = False,
        data: Mapping[str, object] | None = None,
    ) -> "StepOutcome":
        return cls(
            ok=False,
            validated=False,
            message=message,
            data=dict(data or {}),
            retryable=retryable,
        )


@dataclass(frozen=True)
class StepResult:
    step: TaskStep
    outcome: StepOutcome
    attempts: int


@dataclass(frozen=True)
class PlanExecutionReport:
    plan: TaskPlan
    success: bool
    message: str
    completed: tuple[StepResult, ...] = ()
    failed: StepResult | None = None
    remaining: tuple[TaskStep, ...] = ()


class StepExecutor(Protocol):
    def __call__(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome: ...


class StepRegistry:
    """按 Intent 名称分发步骤，未接入的步骤显式失败。"""

    def __init__(
        self,
        handlers: Mapping[
            str,
            Callable[[TaskStep, Mapping[str, object]], StepOutcome],
        ],
    ) -> None:
        self._handlers = dict(handlers)

    def __call__(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        handler = self._handlers.get(step.intent)
        if handler is None:
            return StepOutcome.failure(f"步骤类型 {step.intent} 尚未接入执行")
        return handler(step, shared)


def _render_success(plan: TaskPlan, completed: Sequence[StepResult]) -> str:
    return f"任务完成：{len(completed)}/{len(plan.steps)} 步全部通过校验"


def _render_failure(
    plan: TaskPlan,
    completed: Sequence[StepResult],
    failed: StepResult,
    remaining: Sequence[TaskStep],
) -> str:
    completed_text = (
        "；".join(
            f"{item.step.index}. {item.step.description}：{item.outcome.message}"
            for item in completed
        )
        or "无"
    )
    remaining_text = (
        "；".join(
            f"{step.index}. {step.description}"
            for step in remaining
        )
        or "无"
    )
    return (
        f"任务已停止：第 {failed.step.index} 步"
        f"“{failed.step.description}”失败，已重试 {failed.attempts - 1} 次。"
        f"原因：{failed.outcome.message}。"
        f"已完成：{completed_text}。"
        f"未执行：{remaining_text}。"
        f"任务总步数：{len(plan.steps)}。"
    )


def execute_plan(
    plan: TaskPlan,
    executor: StepExecutor,
    *,
    max_retries: int = 1,
) -> PlanExecutionReport:
    """顺序执行计划；仅可恢复失败重试，首次不可恢复失败立即停止。"""
    if max_retries < 0:
        raise ValueError("max_retries 不能为负数")

    shared: dict[str, object] = {}
    completed: list[StepResult] = []
    for position, step in enumerate(plan.steps):
        last: StepResult | None = None
        for attempt in range(1, max_retries + 2):
            try:
                outcome = executor(step, shared)
            except Exception:
                outcome = StepOutcome.failure(
                    "步骤执行出现未预期错误",
                    retryable=True,
                )
            if outcome.ok and not outcome.validated:
                outcome = StepOutcome.failure(
                    "步骤返回成功但结果未通过校验",
                    retryable=outcome.retryable,
                )
            last = StepResult(step=step, outcome=outcome, attempts=attempt)
            if outcome.ok and outcome.validated:
                shared.update(outcome.data)
                completed.append(last)
                break
            if not outcome.retryable:
                break

        assert last is not None
        if not (last.outcome.ok and last.outcome.validated):
            remaining = plan.steps[position + 1 :]
            return PlanExecutionReport(
                plan=plan,
                success=False,
                message=_render_failure(
                    plan,
                    completed,
                    last,
                    remaining,
                ),
                completed=tuple(completed),
                failed=last,
                remaining=remaining,
            )

    return PlanExecutionReport(
        plan=plan,
        success=True,
        message=_render_success(plan, completed),
        completed=tuple(completed),
    )
