"""跨 App 搬运的安全执行子集：读取、变换、激活、写入和回读。"""

from __future__ import annotations

from typing import Callable, Mapping

from fastpath import AppResolution, resolve_app_path
from llm_transport import CloudConsentRequired, TextEgressBlocked, TextRedactionBlocked, TextTurnCancelled
from orchestration import StepOutcome, TaskStep
from permissions import (
    PermissionUnavailable,
    ScreenText,
    accessibility_message,
    activate_running_app,
    automation_message,
    read_current_window_text,
    read_selected_text,
    write_selected_text,
)


LLMTransform = Callable[[str, str], str]
SelectionReader = Callable[[], str]
WindowReader = Callable[[], ScreenText]
AppResolver = Callable[[str], AppResolution]

DESTINATION_APPS = {
    "备忘录": "Notes",
    "Notes": "Notes",
    "微信": "WeChat",
    "WeChat": "WeChat",
    "numbers": "Numbers",
    "Numbers": "Numbers",
    "提醒事项": "Reminders",
    "Reminders": "Reminders",
    "TextEdit": "TextEdit",
    "当前文档": "TextEdit",
}


class CrossAppActionExecutor:
    def __init__(
        self,
        llm_transform: LLMTransform,
        *,
        selection_reader: SelectionReader = read_selected_text,
        window_reader: WindowReader = read_current_window_text,
        app_resolver: AppResolver = resolve_app_path,
        check_safety: Callable[[], str | None] | None = None,
    ) -> None:
        self._llm_transform = llm_transform
        self._selection_reader = selection_reader
        self._window_reader = window_reader
        self._app_resolver = app_resolver
        self._check_safety = check_safety

    def __call__(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        if step.intent == "cross_app.read_source":
            return self._read_source(step, shared)
        if step.intent == "cross_app.transform":
            return self._transform(step, shared)
        if step.intent == "cross_app.deliver":
            return self._deliver(step, shared)
        return StepOutcome.failure(f"跨 App 步骤 {step.intent} 不支持")

    def _read_source(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        source = str(step.slots.get("source") or "选中内容")
        try:
            if "选中" in source or "这段" in source:
                selected = self._selection_reader().strip()
                if self._check_safety is not None and (reason := self._check_safety()) is not None:
                    message = "会话安全状态变化，已丢弃跨 App 来源"
                    if not selected:
                        message += "；尚未读取窗口"
                    return StepOutcome.failure(message, data={"safety_block_reason": reason})
                if selected:
                    return StepOutcome.success(
                        f"已读取选中文本，共 {len(selected)} 个字符",
                        data={"source_text": selected, "source_label": "选中文本"},
                    )
                if "选中" in source:
                    return StepOutcome.failure("请先选中需要搬运的文字；尚未读取窗口")
            screen = self._window_reader()
            if self._check_safety is not None and (reason := self._check_safety()) is not None:
                return StepOutcome.failure(
                    "会话安全状态变化，已丢弃跨 App 来源",
                    data={"safety_block_reason": reason},
                )
        except PermissionUnavailable as exc:
            message = (
                accessibility_message(exc)
                if exc.permission == "accessibility"
                else str(exc.message)
            )
            return StepOutcome.failure(message)
        except (OSError, RuntimeError):
            if "选中" in source:
                return StepOutcome.failure("无法读取选中的文字，请重新选中后再试")
            return StepOutcome.failure("读取来源文本失败", retryable=True)

        if not screen.text.strip():
            return StepOutcome.failure("来源中没有可搬运的文字")
        return StepOutcome.success(
            f"已读取 {screen.label}，共 {len(screen.text)} 个字符",
            data={
                "source_text": screen.text,
                "source_label": screen.label,
            },
        )

    def _transform(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        source = shared.get("source_text")
        if not isinstance(source, str) or not source.strip():
            return StepOutcome.failure("没有可用于变换的来源文本")
        transform = str(step.slots.get("transform") or "none")
        if transform == "none":
            return StepOutcome.success(
                "无需变换",
                data={"transformed_text": source},
            )

        instruction = {
            "summarize": "用简洁中文总结下面的文本，保持原意，不添加新信息。",
            "translate": "把下面的文本翻译成自然英文，不添加新信息。",
            "format": "把下面的文本整理成清晰、可粘贴的结构，不添加新信息。",
        }.get(transform)
        if instruction is None:
            return StepOutcome.failure(f"不支持文本变换：{transform}")
        system = (
            "你是文本变换器。只处理用户提供的文本，禁止补充原文没有的信息。"
            "输出适合直接粘贴的纯文本。"
        )
        try:
            transformed = self._llm_transform(
                system,
                f"任务：{instruction}\n\n原文：\n{source}",
            ).strip()
        except TextTurnCancelled:
            return StepOutcome.failure("已取消跨 App 文本变换，未继续交付")
        except TextRedactionBlocked:
            return StepOutcome.failure("来源内容无法安全脱敏，未发送")
        except TextEgressBlocked as exc:
            return StepOutcome.failure(
                "已停止跨 App 文本变换，未发送来源内容",
                data={"safety_block_reason": exc.reason},
            )
        except CloudConsentRequired:
            return StepOutcome.failure("云端问答未开启，未发送来源内容")
        except RuntimeError:
            return StepOutcome.failure("文本变换失败", retryable=True)
        if not transformed:
            return StepOutcome.failure("文本变换返回空结果")
        return StepOutcome.success(
            f"文本变换完成，共 {len(transformed)} 个字符",
            data={"transformed_text": transformed},
        )

    def _deliver(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        content = shared.get("transformed_text") or shared.get("source_text")
        if not isinstance(content, str) or not content.strip():
            return StepOutcome.failure("没有可写入目标 App 的内容")
        destination = str(step.slots.get("destination") or "")
        app_name = DESTINATION_APPS.get(destination)
        if app_name is None:
            return StepOutcome.failure(f"不支持目标 App：{destination}")

        resolution = self._app_resolver(app_name)
        if resolution.match_count != 1 or resolution.path is None:
            if resolution.match_count > 1:
                return StepOutcome.failure(f"找到多个 {app_name} 应用")
            return StepOutcome.failure(f"没有找到 {app_name}，可能未安装")
        try:
            activated = activate_running_app(resolution.path)
        except PermissionUnavailable as exc:
            message = (
                automation_message(exc)
                if exc.permission == "automation"
                else accessibility_message(exc)
            )
            return StepOutcome.failure(message)
        except (OSError, RuntimeError):
            return StepOutcome.failure("激活目标 App 失败", retryable=True)
        pid = activated.get("pid")
        if type(pid) is not int or not 1 <= pid <= 2**31 - 1:
            return StepOutcome.failure("目标 App 激活结果缺少有效 PID，未写入")

        if self._check_safety is not None and (reason := self._check_safety()) is not None:
            return StepOutcome.failure(
                "会话安全状态变化，尚未写入目标 App",
                data={"safety_block_reason": reason},
            )

        if activated.get("active") is not True:
            return StepOutcome.failure("未确认目标 App 已在前台；没有写入")

        uncertain = "无法确认写入结果，已停止重试；请检查目标 App"
        try:
            result = write_selected_text(content, pid=pid, insertion_only=True)
            if result.get("verified") is not True:
                return StepOutcome.failure(uncertain)
        except PermissionUnavailable as exc:
            if exc.code == "AX_TEXT_INSERTION_REQUIRED":
                return StepOutcome.failure("未写入：请把光标放到目标 App 的插入位置，不要选中文字")
            if exc.code == "AX_TEXT_FOCUS_CHANGED":
                return StepOutcome.failure("目标 App 或光标已变化，未写入")
            return StepOutcome.failure(uncertain)
        except Exception:
            # 一旦尝试写入，即使回执异常也可能已修改内容，不能再写一遍。
            return StepOutcome.failure(uncertain)
        return StepOutcome.success(
            f"已将内容写入 {destination} 当前焦点，未发送",
            data={"delivered": True, "destination": destination},
        )
