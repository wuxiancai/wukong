"""当前窗口屏幕文字上的总结、解释和可溯源问答。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from permissions import (
    PermissionUnavailable,
    ScreenText,
    read_current_window_text,
    screen_capture_message,
    vision_message,
)


ScreenReader = Callable[[], ScreenText]
LLMAnswerer = Callable[[str, str], str]

MAX_CONTEXT_CHARS = 12_000
SYSTEM_PROMPT = (
    "你是屏幕内容理解器。只能依据用户提供的“屏幕文字”回答，"
    "禁止补充未出现的信息或猜测。找不到答案时必须只回答“没找到”。"
    "答案简洁、自然，适合直接朗读。"
)


class ScreenContextSendBlocked(RuntimeError):
    """发送前会话进入保护或状态不可判定。"""


@dataclass(frozen=True)
class ScreenContextResult:
    handled: bool
    message: str | None = None
    speech_text: str | None = None
    succeeded: bool = True
    kind: str | None = None


def _intent_value(match: object, name: str) -> object | None:
    return getattr(match, name, None)


def _slots(match: object) -> dict[str, object]:
    slots = _intent_value(match, "slots")
    return dict(slots) if isinstance(slots, dict) else {}


def _question(intent: str, slots: dict[str, object]) -> str | None:
    if intent == "screen.summarize":
        length = slots.get("length", "short")
        limit = 180 if length == "detail" else 80
        return f"请用不超过 {limit} 个中文字概括屏幕文字的主要内容。"
    if intent == "screen.explain":
        focus = slots.get("focus") or "当前屏幕内容"
        return f"请解释屏幕中的“{focus}”；如果屏幕文字没有相关内容，只回答“没找到”。"
    if intent == "screen.qa":
        question = slots.get("question")
        return question if isinstance(question, str) and question.strip() else None
    return None


def _render_user_prompt(screen_text: str, question: str) -> str:
    clipped = screen_text[:MAX_CONTEXT_CHARS]
    truncation_note = (
        "\n[屏幕文字过长，已截断]"
        if len(screen_text) > MAX_CONTEXT_CHARS
        else ""
    )
    return (
        f"屏幕文字：\n{clipped}{truncation_note}\n\n"
        f"任务：{question}"
    )


def handle_screen_context_command(
    intent_match: object,
    llm_answer: LLMAnswerer,
    *,
    screen_reader: ScreenReader | None = None,
    before_answer: Callable[[], str | None] | None = None,
) -> ScreenContextResult:
    intent = _intent_value(intent_match, "intent")
    if intent not in {"screen.summarize", "screen.explain", "screen.qa"}:
        return ScreenContextResult(handled=False)

    slots = _slots(intent_match)
    question = _question(str(intent), slots)
    if question is None:
        message = "没有确定要问屏幕的什么问题"
        return ScreenContextResult(
            handled=True,
            message=message,
            speech_text=message,
            succeeded=False,
            kind="screen_context",
        )

    reader = screen_reader or read_current_window_text
    try:
        screen = reader()
    except PermissionUnavailable as exc:
        message = (
            vision_message(exc)
            if exc.permission == "vision"
            else screen_capture_message(exc)
        )
        return ScreenContextResult(
            handled=True,
            message=message,
            speech_text=message,
            succeeded=False,
            kind="screen_context",
        )
    except (OSError, RuntimeError):
        message = "读取当前窗口文字失败，请稍后重试"
        return ScreenContextResult(
            handled=True,
            message=message,
            speech_text=message,
            succeeded=False,
            kind="screen_context",
        )

    # OCR 期间锁屏或进入安全输入时，丢弃本轮文字，不构造云端上下文。
    if before_answer is not None and before_answer() is not None:
        return ScreenContextResult(
            handled=True,
            message="已停止屏幕理解，未发送屏幕内容",
            succeeded=False,
            kind="screen_context",
        )

    if not screen.text:
        message = "没找到"
        return ScreenContextResult(
            handled=True,
            message=message,
            speech_text=message,
            succeeded=True,
            kind="screen_context",
        )

    try:
        answer = llm_answer(
            SYSTEM_PROMPT,
            _render_user_prompt(screen.text, question),
        ).strip()
    except ScreenContextSendBlocked:
        return ScreenContextResult(
            handled=True,
            message="已停止屏幕理解，未发送屏幕内容",
            succeeded=False,
            kind="screen_context",
        )
    except RuntimeError:
        message = "屏幕内容理解失败，请稍后重试"
        return ScreenContextResult(
            handled=True,
            message=message,
            speech_text=message,
            succeeded=False,
            kind="screen_context",
        )
    if not answer:
        message = "没找到"
        return ScreenContextResult(
            handled=True,
            message=message,
            speech_text=message,
            succeeded=True,
            kind="screen_context",
        )

    prefix = {
        "screen.summarize": "屏幕总结：",
        "screen.explain": "屏幕解释：",
        "screen.qa": "屏幕回答：",
    }[str(intent)]
    message = f"{prefix}{answer}"
    return ScreenContextResult(
        handled=True,
        message=message,
        speech_text=answer,
        succeeded=True,
        kind="screen_context",
    )
