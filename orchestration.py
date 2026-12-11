"""多步任务计划的数据模型、发送器无关执行核心和失败报告。"""

from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass, field, replace
import math
import os
import secrets
import time
from typing import Callable, Mapping, Protocol, Sequence

import action_audit
from operation_timeout import operation_timed_out, task_deadline


MAX_STEPS = 5
CONFIRMATION_TIMEOUT_SECONDS = 30.0
TASK_TIMEOUT_SECONDS = 30.0
TASK_TIMEOUT_ENV = "DASHENG_TASK_TIMEOUT_SECONDS"
CONFIRMATION_TIMEOUT_ENV = "DASHENG_CONFIRMATION_TIMEOUT_SECONDS"
RISK_ORDER = {"R0": 0, "R1": 1, "R2": 2, "R3": 3}
HIGH_RISK_INTENTS = frozenset(
    {
        "app.quit",
        "sys.power",
        "shell.run",
        "file.organize",
        "file.trash",
        "shortcut.run",
        "agent.cross_app_transfer",
        "cross_app.deliver",
        "custom.alias.create",
    }
)


def _positive_timeout_env(name: str, default: float) -> float:
    raw_value = os.getenv(name, "").strip()
    if not raw_value:
        return default
    try:
        value = float(raw_value)
    except ValueError:
        return default
    return value if math.isfinite(value) and value > 0 else default


def task_timeout_seconds() -> float:
    return _positive_timeout_env(TASK_TIMEOUT_ENV, TASK_TIMEOUT_SECONDS)


def confirmation_timeout_seconds() -> float:
    return _positive_timeout_env(
        CONFIRMATION_TIMEOUT_ENV,
        CONFIRMATION_TIMEOUT_SECONDS,
    )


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


@dataclass(frozen=True)
class ClarificationOption:
    label: str
    value: str
    slot_name: str = "app"


@dataclass
class OrchestrationSession:
    plan: TaskPlan
    completed: list[StepResult] = field(default_factory=list)
    cursor: int = 0
    shared: dict[str, object] = field(default_factory=dict)
    pending_kind: str | None = None
    pending_step_index: int | None = None
    pending_options: tuple[ClarificationOption, ...] = ()
    clarification_used: bool = False
    review_after_lock: bool = False
    approved_step_index: int | None = None
    confirmation_token: str | None = None
    confirmation_step_index: int | None = None
    confirmation_deadline: float | None = None
    undo_snapshots: list[Mapping[str, object]] = field(default_factory=list)


@dataclass(frozen=True)
class OrchestrationProgress:
    message: str
    speech_text: str
    session: OrchestrationSession | None
    waiting: bool = False
    success: bool = False
    undo_snapshots: tuple[Mapping[str, object], ...] = ()
    completed: tuple[StepResult, ...] = ()
    lock_attempted: bool = False
    safety_block_reason: str | None = None
    contains_screen_text: bool = False


def _contains_screen_text(completed: Sequence[StepResult]) -> bool:
    # 根据步骤的实际来源判断，不能用回复正文里的关键词推测。
    return any(
        item.step.intent == "screen.extract" and bool(item.outcome.data.get("source_text"))
        for item in completed
    )


class PlanDispatchCancelled(RuntimeError):
    """A stop was observed before this step was handed to the action adapter."""


def _plan_cancelled(executor: StepExecutor) -> bool:
    check = vars(executor).get("plan_cancelled") if hasattr(executor, "__dict__") else None
    return callable(check) and check()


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


def _step_risk(
    intent: str,
    slots: Mapping[str, object] | None = None,
) -> str:
    if (
        intent == "text.edit.delete"
        and isinstance(slots, Mapping)
        and slots.get("unit") == "all"
    ):
        return "R2"
    if intent in {"app.quit", "sys.power", "shell.run", "file.trash"}:
        return "R3"
    if intent in HIGH_RISK_INTENTS:
        return "R2"
    if intent in {
        "sys.status.query",
        "screen.extract",
        "screen.qa",
        "screen.summarize",
        "screen.explain",
        "text.read_aloud",
    }:
        return "R0"
    return "R1"


def _requires_confirmation(step: TaskStep) -> bool:
    return step.risk in {"R2", "R3"} or step.intent in HIGH_RISK_INTENTS


def is_r3_lock(step: TaskStep) -> bool:
    return (
        step.risk == "R3"
        and step.intent == "sys.power"
        and step.slots.get("action") == "lock"
    )


def _effective_step_risk(step: TaskStep) -> str:
    stored = step.risk if step.risk in RISK_ORDER else "R1"
    inferred = _step_risk(step.intent, step.slots)
    return max((stored, inferred), key=RISK_ORDER.__getitem__)


def _normalize_plan_risk(plan: TaskPlan) -> TaskPlan:
    return TaskPlan(
        tuple(
            replace(step, risk=_effective_step_risk(step))
            for step in plan.steps
        )
    )


PARAMETER_LABELS = {
    "action": "动作",
    "value": "数值",
    "state": "状态",
    "app": "App",
    "name": "名称",
    "destination": "目标",
    "target": "目标",
    "alias": "口令",
    "rule": "规则",
    "pattern": "匹配",
    "location": "位置",
    "mode": "方式",
}
PRIVATE_PARAMETER_KEYS = frozenset(
    {"original_text", "source_text", "transformed_text"}
)
PARAMETER_VALUE_LABELS = {
    "lock": "锁屏",
    "sleep": "睡眠",
    "display_off": "关闭显示器",
    "on": "开启",
    "off": "关闭",
    "dark": "深色",
    "light": "浅色",
}


def render_confirmation_summary(
    step: TaskStep,
    completed: Sequence[StepResult] = (),
) -> str:
    """只复述确认所需的关键参数，排除正文和内部字段。"""
    rendered: list[str] = []
    for key, value in step.slots.items():
        if key in PRIVATE_PARAMETER_KEYS or key.startswith("_"):
            continue
        if value is None or isinstance(value, (dict, list, tuple, set)):
            continue
        text = str(value).strip()
        if not text:
            continue
        label = PARAMETER_LABELS.get(key, key)
        text = PARAMETER_VALUE_LABELS.get(text, text)
        rendered.append(f"{label}={text}")
    if not rendered:
        summary = "无额外参数"
    else:
        summary = "；".join(rendered)
    if is_r3_lock(step):
        prior_volume = next(
            (
                item
                for item in reversed(completed)
                if item.step.intent == "sys.volume.set"
                and type(item.step.slots.get("value")) is int
                and 0 <= item.step.slots["value"] <= 100
            ),
            None,
        )
        if prior_volume is not None:
            summary = f"{summary}；前序已执行音量={prior_volume.step.slots['value']}%"
    return summary if len(summary) <= 240 else summary[:237] + "..."


def _describe_step(intent: str, slots: Mapping[str, object]) -> str:
    if intent == "cross_app.read_source":
        return f"读取{slots.get('source', '来源文本')}"
    if intent == "cross_app.transform":
        return f"变换文本（{slots.get('transform', 'none')}）"
    if intent == "cross_app.deliver":
        return f"写入{slots.get('destination', '目标 App')}当前焦点（不发送）"
    from intent_matcher import INTENT_CATALOG

    meta = INTENT_CATALOG.get(intent)
    label = meta.name if meta is not None else intent
    target = slots.get("app") or slots.get("target") or slots.get("mode")
    return f"{label}（{target}）" if target else label


def build_multi_action_plan(intent_match: object) -> TaskPlan:
    """从现有 intent_matcher 槽位确定性生成计划，不调用 LLM。"""
    if getattr(intent_match, "intent", None) != "agent.multi_action":
        raise ValueError("不是多动作意图")
    slots = getattr(intent_match, "slots", None)
    ambiguous_unit = slots.get("_ambiguous_absolute_volume_unit_step") if isinstance(slots, Mapping) else None
    if type(ambiguous_unit) is int:
        raise ValueError(f"第 {ambiguous_unit} 段的「百分点」不能当作绝对音量，计划未执行。请重新说明是调到多少，还是调低多少")
    missing_target = slots.get("_missing_volume_target") if isinstance(slots, Mapping) else None
    if type(missing_target) is int:
        raise ValueError(f"第 {missing_target} 段未指定调整目标；请明确说明，例如「音量调大 5%」，再重说整条指令")
    unrecognized = slots.get("_unrecognized_plan_part") if isinstance(slots, Mapping) else None
    if type(unrecognized) is int:
        raise ValueError(f"第 {unrecognized} 段无法识别，请重说整条指令")
    raw_steps = slots.get("steps") if isinstance(slots, Mapping) else None
    if not isinstance(raw_steps, list) or len(raw_steps) < 2:
        raise ValueError("多动作计划至少需要 2 个已识别步骤")
    if len(raw_steps) > MAX_STEPS:
        raise ValueError(f"多动作最多支持 {MAX_STEPS} 步")

    steps: list[TaskStep] = []
    for index, raw in enumerate(raw_steps, start=1):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {index} 步格式无效")
        intent = raw.get("intent")
        step_slots = raw.get("slots", {})
        if not isinstance(intent, str) or not intent:
            raise ValueError(f"第 {index} 步缺少 Intent")
        if not isinstance(step_slots, Mapping):
            raise ValueError(f"第 {index} 步槽位格式无效")
        safe_slots = dict(step_slots)
        steps.append(
            TaskStep(
                index=index,
                intent=intent,
                slots=safe_slots,
                description=_describe_step(intent, safe_slots),
                risk=_step_risk(intent, safe_slots),
            )
        )
    return TaskPlan(tuple(steps))


def build_cross_app_plan(intent_match: object) -> TaskPlan:
    if getattr(intent_match, "intent", None) != "agent.cross_app_transfer":
        raise ValueError("不是跨 App 搬运意图")
    slots = getattr(intent_match, "slots", None)
    if not isinstance(slots, Mapping):
        raise ValueError("跨 App 搬运槽位无效")
    source = str(slots.get("source") or slots.get("source_before") or "选中内容")
    destination = str(
        slots.get("destination") or slots.get("destination_before") or "文档"
    )
    transform = str(slots.get("transform") or "none")
    mode = str(slots.get("mode") or "new")
    if mode == "replace":
        raise ValueError("跨 App 搬运不支持替换原内容")
    placement = slots.get("requested_placement")
    if placement == "new_item":
        raise ValueError("不能自动新建一条，请在目标 App 手动新建并放好光标，再发普通搬运指令")
    if placement == "end" or mode == "append":
        raise ValueError("不能确认目标末尾，请在目标 App 手动把光标放到末尾，再发普通搬运指令")

    steps = [
        TaskStep(
            index=1,
            intent="cross_app.read_source",
            slots={"source": source},
            description=f"读取{source}",
            risk="R0",
        )
    ]
    if transform != "none":
        transform_name = {
            "summarize": "总结",
            "translate": "翻译",
            "format": "整理",
        }.get(transform, transform)
        steps.append(
            TaskStep(
                index=len(steps) + 1,
                intent="cross_app.transform",
                slots={"transform": transform},
                description=f"{transform_name}文本",
                risk="R1",
            )
        )
    steps.append(
        TaskStep(
            index=len(steps) + 1,
            intent="cross_app.deliver",
            slots={
                "destination": destination,
                "mode": mode,
            },
            description=f"写入{destination}当前焦点（不发送）",
            risk="R2",
        )
    )
    return TaskPlan(tuple(steps))


def render_plan(plan: TaskPlan) -> str:
    rendered = "；".join(
        f"{step.index}. {step.description}" for step in plan.steps
    )
    return f"任务计划（{len(plan.steps)} 步）：{rendered}"


def _render_options(options: Sequence[ClarificationOption]) -> str:
    return "\n".join(
        f"{index}. {option.label}"
        for index, option in enumerate(options, start=1)
    )


def _render_waiting(
    session: OrchestrationSession,
    question: str,
) -> OrchestrationProgress:
    options = _render_options(session.pending_options)
    message = f"{question}\n{options}"
    if session.pending_kind == "clarify" and options:
        message += "\n请说本次显示的选项编号或完整名称。"
    return OrchestrationProgress(
        message=message,
        speech_text=message,
        session=session,
        waiting=True,
        undo_snapshots=tuple(session.undo_snapshots),
        contains_screen_text=_contains_screen_text(session.completed),
    )


def _execute_step_with_retry(
    step: TaskStep,
    executor: StepExecutor,
    shared: Mapping[str, object],
    *,
    max_retries: int,
    deadline: float | None = None,
    timeout_seconds: float | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> StepResult:
    last: StepResult | None = None
    for attempt in range(1, max_retries + 2):
        if _plan_cancelled(executor):
            if last is not None:
                return last
            return StepResult(
                step, StepOutcome.failure("已取消，未分派该步骤", retryable=False), 0,
            )
        if deadline is not None and clock() >= deadline:
            timeout_label = (
                f"超过 {timeout_seconds:g} 秒"
                if timeout_seconds is not None
                else "超过任务时限"
            )
            return StepResult(
                step=step,
                outcome=StepOutcome.failure(
                    f"任务超时：步骤{timeout_label}，未继续执行",
                    retryable=False,
                ),
                attempts=attempt,
            )
        action_id: str | None = None
        if step.risk in action_audit.LOW_RISK_LEVELS:
            action_id = action_audit.new_action_id()
            try:
                action_audit.append_event(
                    action_id=action_id,
                    step_index=step.index,
                    attempt=attempt,
                    intent=step.intent,
                    risk=step.risk,
                    event="action_started",
                    status="dispatched",
                    result_code="pending",
                    source="orchestration",
                )
            except action_audit.ActionAuditError as exc:
                return StepResult(
                    step=step,
                    outcome=StepOutcome.failure(
                        str(exc),
                        retryable=False,
                    ),
                    attempts=attempt,
                )
        wall_deadline = deadline if clock is time.monotonic else None
        deadline_context = (
            task_deadline(wall_deadline)
            if wall_deadline is not None
            else nullcontext()
        )
        context_timed_out = False
        cancelled_before_dispatch = False
        with deadline_context:
            try:
                if _plan_cancelled(executor):
                    raise PlanDispatchCancelled()
                outcome = executor(step, shared)
            except PlanDispatchCancelled:
                cancelled_before_dispatch = True
                outcome = StepOutcome.failure("已取消，未分派该步骤", retryable=False)
            except Exception:
                outcome = StepOutcome.failure(
                    "步骤执行出现未预期错误",
                    retryable=True,
                )
            context_timed_out = operation_timed_out()
        if not cancelled_before_dispatch and (context_timed_out or (
            deadline is not None and clock() >= deadline
        )):
            timeout_label = (
                f"超过 {timeout_seconds:g} 秒"
                if timeout_seconds is not None
                else "超过任务时限"
            )
            outcome = StepOutcome.failure(
                f"任务超时：步骤{timeout_label}，已停止后续步骤",
                retryable=False,
                data=outcome.data,
            )
        if outcome.ok and not outcome.validated:
            outcome = StepOutcome.failure(
                "步骤返回成功但结果未通过校验",
                retryable=outcome.retryable,
            )
        if action_id is not None:
            if cancelled_before_dispatch:
                audit_status = "cancelled"
                result_code = "not_dispatched"
            elif context_timed_out or (
                deadline is not None and clock() >= deadline
            ):
                audit_status = "timed_out"
                result_code = "timeout"
            elif outcome.ok and outcome.validated:
                audit_status = "succeeded"
                result_code = "ok"
            elif outcome.retryable:
                audit_status = "failed"
                result_code = "retryable_failure"
            else:
                audit_status = "failed"
                result_code = "failed"
            try:
                action_audit.append_event(
                    action_id=action_id,
                    step_index=step.index,
                    attempt=attempt,
                    intent=step.intent,
                    risk=step.risk,
                    event="action_finished",
                    status=audit_status,
                    result_code=result_code,
                    source="orchestration",
                )
            except action_audit.ActionAuditError:
                outcome = StepOutcome.failure(
                    "动作可能已执行，但审计结果写入失败；请检查本机存储权限",
                    retryable=False,
                )
        last = StepResult(step=step, outcome=outcome, attempts=attempt)
        if outcome.ok and outcome.validated:
            return last
        if not outcome.retryable:
            return last
    assert last is not None
    return last


def is_local_background_step(step: TaskStep) -> bool:
    return step.intent in {"file.find", "sys.status.query"}


def _has_recheckable_target(step: TaskStep) -> bool:
    if step.intent in {"app.open", "app.switch"}:
        app = step.slots.get("app")
        return isinstance(app, str) and bool(app.strip()) and app not in {"default_browser", "previous_window"}
    if step.intent == "tab.manage" and step.slots.get("action") == "close_others":
        return all(type(step.slots.get(key)) is int and step.slots[key] > 0
                   for key in ("_target_pid", "_target_window"))
    if step.intent in {"text.edit.delete", "text.edit.repeat", "text.dictate"}:
        token = step.slots.get("_context_token")
        return isinstance(token, str) and bool(token)
    return step.intent in {"sys.volume.set", "sys.volume.relative", "sys.volume.mute",
                           "sys.appearance.toggle"} or is_r3_lock(step)


def park_locked_plan(session: OrchestrationSession, reason: str | None = None) -> OrchestrationProgress:
    # 仅保存结构化游标与结果，不继承确认或撤销授权。
    saved = replace(session, completed=list(session.completed), shared=dict(session.shared),
                    pending_kind="locked", pending_step_index=None, pending_options=(),
                    approved_step_index=None, confirmation_token=None,
                    confirmation_step_index=None, confirmation_deadline=None,
                    undo_snapshots=[], review_after_lock=True)
    step = saved.plan.steps[saved.cursor]
    detail = (
        "安全状态恢复后，说「继续任务」复核剩余步骤。"
        if reason else "无法重新核对这个步骤的原目标。可说「取消暂停任务」，再单独发出尚未完成的明确指令。"
    )
    return OrchestrationProgress(
        message=f"任务已保留：已完成 {saved.cursor} 步，停在第 {step.index} 步「{step.description}」。{detail}",
        speech_text=detail, session=saved, waiting=True, safety_block_reason=reason,
        completed=tuple(saved.completed),
        contains_screen_text=_contains_screen_text(saved.completed),
    )


def resume_locked_plan(session: OrchestrationSession, executor: StepExecutor) -> OrchestrationProgress:
    if session.pending_kind != "locked":
        raise ValueError("当前没有暂停的任务")
    return _advance_session(replace(session, pending_kind=None), executor,
                            max_retries=0, timeout_seconds=task_timeout_seconds(), clock=time.monotonic)


def _advance_session(
    session: OrchestrationSession,
    executor: StepExecutor,
    *,
    max_retries: int,
    timeout_seconds: float,
    clock: Callable[[], float] = time.monotonic,
) -> OrchestrationProgress:
    deadline = clock() + timeout_seconds
    while session.cursor < len(session.plan.steps):
        if _plan_cancelled(executor):
            return _cancelled_running_plan(session)
        step = session.plan.steps[session.cursor]
        if is_r3_lock(step) and step.index != len(session.plan.steps):
            return _stop_session(
                session,
                "锁屏必须是计划最后一步，后续步骤已取消",
            )
        lock_gate = vars(executor).get("locked_plan_gate") if hasattr(executor, "__dict__") else None
        if callable(lock_gate) and (blocked := lock_gate(step)):
            return park_locked_plan(session, blocked)
        review = session.review_after_lock and not is_local_background_step(step)
        if review and not _has_recheckable_target(step):
            return park_locked_plan(session)
        if (review or _requires_confirmation(step)) and session.approved_step_index != step.index:
            session.pending_kind = "confirm"
            session.pending_step_index = step.index
            session.confirmation_step_index = step.index
            session.confirmation_token = secrets.token_urlsafe(24)
            session.pending_options = (
                ClarificationOption("确认执行", "confirm"),
                ClarificationOption("取消任务", "cancel"),
            )
            if session.confirmation_deadline is None:
                session.confirmation_deadline = (
                    clock() + confirmation_timeout_seconds()
                )
            summary = render_confirmation_summary(step, session.completed)
            if review:
                instruction = "这是解锁后的新确认。请复核目标和参数，再点击 HUD 的「确认执行」。"
            elif is_r3_lock(step):
                instruction = (
                    "R3 锁屏可通过实时语音明确说“确认执行”或点击 HUD 按钮确认；"
                    "终端文本不算语音确认。"
                )
            elif step.risk == "R3":
                instruction = (
                    "R3 必须在 HUD 中点击“确认执行”，语音确认无效。"
                )
            else:
                instruction = "请明确回复“确认执行”或在 HUD 中确认。"
            return _render_waiting(
                session,
                (
                    f"第 {step.index} 步“{step.description}”"
                    f"{'需要再次确认' if review else '属于高风险操作'}，风险：{step.risk}。"
                    f"关键参数：{summary}。{instruction}"
                ),
            )

        execution_step = (
            replace(step, slots={**step.slots, "_resume_exact_app": True})
            if review and step.intent == "app.open" else step
        )
        result = _execute_step_with_retry(
            execution_step,
            executor,
            session.shared,
            max_retries=0 if session.review_after_lock else max_retries,
            deadline=deadline,
            timeout_seconds=timeout_seconds,
            clock=clock,
        )
        session.approved_step_index = None
        session.confirmation_token = None
        session.confirmation_step_index = None
        if not (result.outcome.ok and result.outcome.validated):
            completed = tuple(session.completed)
            remaining = session.plan.steps[session.cursor + 1 :]
            session.pending_kind = None
            session.pending_step_index = None
            session.pending_options = ()
            blocked = result.outcome.data.get("safety_block_reason")
            safety_reason = blocked if isinstance(blocked, str) else None
            if safety_reason and result.outcome.data.get("defer_before_execution") is True:
                return park_locked_plan(session, safety_reason)
            return OrchestrationProgress(
                message=_render_failure(
                    session.plan,
                    completed,
                    result,
                    remaining,
                ),
                speech_text="任务失败，已停止",
                session=None,
                undo_snapshots=tuple(session.undo_snapshots) if safety_reason is None else (),
                lock_attempted=is_r3_lock(step) and safety_reason is None,
                safety_block_reason=safety_reason,
                contains_screen_text=_contains_screen_text(completed),
            )
        undo_snapshot = result.outcome.data.get("undo_snapshot")
        if isinstance(undo_snapshot, Mapping):
            session.undo_snapshots.append(dict(undo_snapshot))
        session.shared.update(result.outcome.data)
        session.completed.append(result)
        session.cursor += 1

    if _plan_cancelled(executor):
        return _cancelled_running_plan(session)
    return OrchestrationProgress(
        message=_render_success(session.plan, session.completed),
        speech_text="任务全部完成",
        session=None,
        success=True,
        undo_snapshots=tuple(session.undo_snapshots),
        completed=tuple(session.completed),
        contains_screen_text=_contains_screen_text(session.completed),
    )


def _lock_order_error(plan: TaskPlan) -> str | None:
    if any(is_r3_lock(step) for step in plan.steps[:-1]):
        return "锁屏必须是计划最后一步"
    return None


def describe_plan_preview(plan: TaskPlan) -> dict[str, object]:
    """静态描述已有计划；不创建会话、令牌或执行器。"""
    plan = _normalize_plan_risk(plan)
    if reason := _lock_order_error(plan):
        raise ValueError(reason)
    return {
        "status": "preview",
        "executed": False,
        "steps": [
            {
                "index": step.index,
                "intent": step.intent,
                "description": step.description,
                "risk": step.risk,
                "parameters": render_confirmation_summary(step),
                "requires_confirmation": _requires_confirmation(step),
            }
            for step in plan.steps
        ],
    }


def start_plan_session(
    plan: TaskPlan,
    executor: StepExecutor,
    *,
    max_retries: int = 1,
    timeout_seconds: float | None = None,
    clock: Callable[[], float] = time.monotonic,
    on_plan_started: Callable[[TaskPlan], None] | None = None,
) -> OrchestrationProgress:
    if timeout_seconds is None:
        timeout_seconds = task_timeout_seconds()
    if timeout_seconds <= 0:
        raise ValueError("任务超时必须大于 0")
    plan = _normalize_plan_risk(plan)
    session = OrchestrationSession(plan=plan)
    if reason := _lock_order_error(plan):
        return _stop_session(session, reason)
    if on_plan_started is not None:
        on_plan_started(plan)
    document_step = next(
        (
            step
            for step in plan.steps
            if step.intent == "cross_app.deliver"
            and step.slots.get("destination") in {"文档", "当前文档"}
        ),
        None,
    )
    if document_step is not None:
        session.pending_kind = "clarify"
        session.pending_step_index = document_step.index
        session.pending_options = (
            ClarificationOption("TextEdit", "TextEdit", "destination"),
            ClarificationOption("备忘录", "Notes", "destination"),
            ClarificationOption("取消任务", "cancel", "destination"),
        )
        plan_text = render_plan(plan)
        question = "目标文档用哪个 App？"
        waiting = _render_waiting(session, question)
        return replace(
            waiting,
            message=f"{plan_text}\n{waiting.message}",
            speech_text=question,
        )

    browser_step = next(
        (
            step
            for step in plan.steps
            if step.intent == "app.open"
            and step.slots.get("app") == "default_browser"
        ),
        None,
    )
    if browser_step is not None:
        session.pending_kind = "clarify"
        session.pending_step_index = browser_step.index
        session.pending_options = (
            ClarificationOption("Google Chrome", "Google Chrome"),
            ClarificationOption("Safari", "Safari"),
            ClarificationOption("取消任务", "cancel"),
        )
        plan_text = render_plan(plan)
        question = "你说的浏览器是哪个？"
        waiting = _render_waiting(session, question)
        return replace(
            waiting,
            message=f"{plan_text}\n{waiting.message}",
            speech_text=question,
        )

    plan_text = render_plan(plan)
    progress = _advance_session(
        session,
        executor,
        max_retries=max_retries,
        timeout_seconds=timeout_seconds,
        clock=clock,
    )
    if not progress.message.startswith("任务计划"):
        progress = replace(
            progress,
            message=f"{plan_text}\n{progress.message}",
        )
    return progress


def _match_option(
    text: str,
    options: Sequence[ClarificationOption],
) -> ClarificationOption | None:
    normalized = text.strip().casefold().rstrip("。.!！").rstrip()
    if not normalized:
        return None
    if normalized in {str(index) for index in range(1, len(options) + 1)}:
        return options[int(normalized) - 1]
    # 普通澄清也不从否定、并列选项或片段猜一个目标。
    matches = [option for option in options if normalized == option.label.strip().casefold()]
    return matches[0] if len(matches) == 1 else None


def _stop_session(
    session: OrchestrationSession,
    message: str,
) -> OrchestrationProgress:
    session.confirmation_token = None
    session.confirmation_step_index = None
    session.confirmation_deadline = None
    completed = (
        "；".join(
            f"{item.step.index}. {item.step.description}"
            for item in session.completed
        )
        or "无"
    )
    return OrchestrationProgress(
        message=f"{message}。已完成：{completed}；未执行步骤已取消。",
        speech_text=message,
        session=None,
        undo_snapshots=tuple(session.undo_snapshots),
        contains_screen_text=_contains_screen_text(session.completed),
    )


def _cancelled_running_plan(session: OrchestrationSession) -> OrchestrationProgress:
    return replace(
        _stop_session(session, "已停止任务，未分派后续步骤"),
        completed=tuple(session.completed),
    )


def continue_plan_session(
    session: OrchestrationSession,
    text: str,
    executor: StepExecutor,
    *,
    max_retries: int = 1,
    confirmation_source: str = "voice",
    confirmation_token: str | None = None,
    confirmation_step_index: int | None = None,
    timeout_seconds: float | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> OrchestrationProgress:
    if timeout_seconds is None:
        timeout_seconds = task_timeout_seconds()
    if timeout_seconds <= 0:
        raise ValueError("任务超时必须大于 0")
    if session.pending_kind is None:
        raise ValueError("当前没有等待用户输入的编排")
    if (
        session.pending_kind == "confirm"
        and session.confirmation_deadline is not None
        and clock() >= session.confirmation_deadline
    ):
        return _stop_session(session, "确认已超时，任务已自动取消，未执行待确认步骤")
    normalized = text.strip().casefold()
    if session.pending_kind == "confirm":
        # 只忽略句末的陈述标点；确认不能借用序号、部分字符串或疑问。
        normalized = normalized.rstrip("。.!！").rstrip()
    if normalized in {
        "停",
        "停下",
        "停止",
        "取消",
        "不用做了",
        "别做了",
        "stop",
        "cancel",
    }:
        return _stop_session(session, "已停止任务，未执行后续步骤")
    if session.pending_kind == "confirm":
        if normalized == "取消任务":
            return _stop_session(session, "任务已取消")
        if normalized != "确认执行":
            return _stop_session(session, "确认不明确，未执行待确认步骤。如仍需要，请重新发起任务")
        if session.pending_step_index is None:
            return _stop_session(session, "高风险步骤状态无效，任务已停止")
        target = session.plan.steps[session.pending_step_index - 1]
        is_voice_lock_confirmation = (
            is_r3_lock(target) and confirmation_source == "voice"
        )
        is_valid_gui_confirmation = (
            confirmation_source == "gui"
            and bool(confirmation_token)
            and confirmation_token == session.confirmation_token
            and (
                confirmation_step_index is None
                or confirmation_step_index == target.index
            )
        )
        if (session.review_after_lock or confirmation_source == "gui") and not is_valid_gui_confirmation:
            return _render_waiting(session, "请核对当前确认卡上的目标，再点击「确认执行」。")
        if target.risk == "R3" and not (
            is_voice_lock_confirmation or is_valid_gui_confirmation
        ):
            summary = render_confirmation_summary(target, session.completed)
            instruction = (
                "锁屏 R3 只接受实时语音明确确认或当前 HUD 按钮确认；"
                "终端文本无效。"
                if is_r3_lock(target)
                else "语音确认无效。"
            )
            policy = (
                "R3 锁屏确认未通过。"
                if is_r3_lock(target)
                else "R3 高风险操作只接受当前 HUD 确认卡片的一次性按钮确认。"
            )
            return _render_waiting(
                session,
                (
                    f"{policy}当前步骤：{target.index}，风险：R3，关键参数：{summary}。"
                    f"{instruction}任务仍在等待确认。"
                ),
            )
        session.approved_step_index = session.pending_step_index
        session.confirmation_token = None
        session.confirmation_step_index = None
        session.confirmation_deadline = None
        session.pending_kind = None
        session.pending_step_index = None
        session.pending_options = ()
        return _advance_session(
            session,
            executor,
            max_retries=max_retries,
            timeout_seconds=timeout_seconds,
            clock=clock,
        )

    if session.pending_kind == "clarify":
        option = _match_option(text, session.pending_options)
        if option is None:
            return _stop_session(session, "没有获得有效选择，任务已停止")
        if option.value == "cancel":
            return _stop_session(session, "任务已取消")
        if session.clarification_used or session.pending_step_index is None:
            return _stop_session(session, "澄清次数已达上限，任务已停止")
        step_index = session.pending_step_index
        updated_steps = list(session.plan.steps)
        target = updated_steps[step_index - 1]
        updated_steps[step_index - 1] = replace(
            target,
            slots={**target.slots, option.slot_name: option.value},
            description=_describe_step(
                target.intent,
                {**target.slots, option.slot_name: option.value},
            ),
        )
        session.plan = TaskPlan(tuple(updated_steps))
        session.clarification_used = True
        session.pending_kind = None
        session.pending_step_index = None
        session.pending_options = ()
        session.confirmation_token = None
        session.confirmation_step_index = None
        return _advance_session(
            session,
            executor,
            max_retries=max_retries,
            timeout_seconds=timeout_seconds,
            clock=clock,
        )

    return _stop_session(session, "待处理状态无效，任务已停止")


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
        result = _execute_step_with_retry(
            step,
            executor,
            shared,
            max_retries=max_retries,
        )
        if not (result.outcome.ok and result.outcome.validated):
            remaining = plan.steps[position + 1 :]
            return PlanExecutionReport(
                plan=plan,
                success=False,
                message=_render_failure(
                    plan,
                    completed,
                    result,
                    remaining,
                ),
                completed=tuple(completed),
                failed=result,
                remaining=remaining,
            )
        shared.update(result.outcome.data)
        completed.append(result)

    return PlanExecutionReport(
        plan=plan,
        success=True,
        message=_render_success(plan, completed),
        completed=tuple(completed),
    )
