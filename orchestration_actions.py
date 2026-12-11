"""把现有安全单步入口适配成可校验的编排步骤。"""

from __future__ import annotations

from typing import Callable, Mapping

from alias_store import AliasError, save_alias, save_aliases
from fastpath import (
    AppOpenTarget,
    ClockReadError,
    apply_appearance_mode,
    handle_app_open,
    open_app_path,
    resolve_app_path,
    handle_file_find,
    handle_shortcut_list,
    handle_shortcut_run,
    handle_status_query,
    query_current_time,
    lock_screen,
    handle_volume_command,
    VolumeCommand,
    execute_volume_command,
    WIFI_CONTROL_DISABLED_MESSAGE,
    read_output_audio_state,
)
from intent_matcher import IntentMatch
from orchestration import StepOutcome, TaskStep
from permissions import (
    handle_accessibility_command,
    handle_automation_command,
    handle_screen_capture_command,
    handle_vision_command,
)
from tab_control import handle_tab_command
from window_layout import layout_running_apps
from file_trash import TrashIdentity, trash_target


StepHandler = Callable[[TaskStep, Mapping[str, object]], StepOutcome]


def _intent_match(step: TaskStep) -> IntentMatch:
    return IntentMatch(
        intent=step.intent,
        slots=dict(step.slots),
        rid="orchestration",
        risk=step.risk,
        path="orchestrated",
        confidence=1.0,
        reason="orchestration-step",
        source="orchestration",
    )


def _volume_text(step: TaskStep) -> str | None:
    if step.intent == "sys.volume.mute":
        return "静音" if step.slots.get("state") == "on" else "取消静音"
    return None


def _status_text(step: TaskStep) -> str | None:
    return {
        "date": "今天几号",
        "weekday": "今天星期几",
        "battery": "还剩多少电",
        "disk": "磁盘还剩多少空间",
        "ip": "本机 IP",
        "wifi_ssid": "我连的哪个 Wi-Fi",
        "volume": "当前音量多少",
        "cpu": "CPU 占用多少",
    }.get(str(step.slots.get("target")))


def _permission_outcome(
    result: object,
    *,
    success_data: Mapping[str, object] | None = None,
) -> StepOutcome:
    handled = bool(getattr(result, "handled", False))
    succeeded = bool(getattr(result, "succeeded", False))
    message = getattr(result, "message", None)
    if not handled or not succeeded or not isinstance(message, str):
        reason = getattr(result, "safety_block_reason", None)
        return StepOutcome.failure(
            message if isinstance(message, str) else "单步操作失败",
            data={"safety_block_reason": reason} if isinstance(reason, str) else None,
        )
    return StepOutcome.success(message, data=success_data)


class ExistingActionExecutor:
    """复用现有安全入口；测试可覆盖任意 Intent handler。"""

    def __init__(
        self,
        handlers: Mapping[str, StepHandler] | None = None,
        *,
        check_safety: Callable[[], str | None] | None = None,
    ) -> None:
        self._check_safety = check_safety
        self._handlers: dict[str, StepHandler] = {
            "sys.volume.set": self._volume,
            "sys.volume.relative": self._volume,
            "sys.volume.mute": self._volume,
            "sys.power": self._power,
            "sys.status.query": self._status,
            "sys.appearance.toggle": self._appearance,
            "app.open": self._app_open,
            "app.switch": self._app_switch,
            "tab.manage": self._tab_manage,
            "window.tile": self._accessibility,
            "window.size": self._accessibility,
            "window.layout_multi": self._window_layout,
            "file.trash": self._trash,
            "app.menu_invoke": self._accessibility,
            "text.dictate": self._accessibility,
            "text.read_aloud": self._accessibility,
            "text.edit.delete": self._accessibility,
            "text.edit.undo": self._accessibility,
            "text.edit.repeat": self._accessibility,
            "sys.screenshot": self._screen_capture,
            "screen.extract": self._vision_extract,
            "file.find": self._file_find,
            "shortcut.list": self._shortcut_list,
            "shortcut.run": self._shortcut_run,
            "custom.alias.create": self._custom_alias,
        }
        if handlers:
            self._handlers.update(handlers)

    def unsupported_reason(self, step: TaskStep) -> str | None:
        if step.intent == "sys.network.wifi":
            return WIFI_CONTROL_DISABLED_MESSAGE
        if step.intent not in self._handlers:
            return "该动作尚未接入执行"
        return None

    def __call__(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        reason = self.unsupported_reason(step)
        if reason:
            return StepOutcome.failure(reason)
        return self._handlers[step.intent](step, shared)

    def _volume(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        text = _volume_text(step)
        target_volume = None
        command = None
        relative = step.intent == "sys.volume.relative"
        direction = step.slots.get("direction")
        delta = step.slots.get("step", 10)
        if step.intent == "sys.volume.set":
            target_volume = step.slots.get("value")
            requested = step.slots.get("requested_value")
            if type(target_volume) is not int or not 0 <= target_volume <= 100:
                return StepOutcome.failure("绝对音量步骤参数无效")
            if requested is not None and (
                type(requested) is not int or not 0 <= requested <= 999
                or min(100, requested) != target_volume
            ):
                return StepOutcome.failure("绝对音量步骤的请求值与目标不一致")
            command = VolumeCommand(action="set", value=target_volume, requested_value=requested)
        elif relative:
            if direction not in {"up", "down"} or type(delta) is not int or not 1 <= delta <= 50:
                return StepOutcome.failure("音量步骤参数不完整")
        elif text is None:
            return StepOutcome.failure("音量步骤参数不完整")
        try:
            volume, muted = read_output_audio_state()
        except RuntimeError:
            return StepOutcome.failure("无法记录音量撤销状态")
        if relative:
            # 使用同一份初始读数计算目标和撤销值，不拼无法匹配的相对口令。
            target_volume = max(0, min(100, volume + (delta if direction == "up" else -delta)))
            if target_volume == volume:
                return StepOutcome.success(f"音量已经是 {volume}%")
            text = f"音量调到{target_volume}%"
        if command is not None:
            try:
                reply = execute_volume_command(command)
            except Exception:
                # 系统可能已应用设置；不要把未知结果交给编排的通用重试。
                return StepOutcome.failure("已尝试设置音量，但无法确认结果，未重试")
        else:
            assert text is not None
            reply = handle_volume_command(text)
        if not isinstance(reply, str):
            return StepOutcome.failure("音量步骤没有返回结果", retryable=command is None)
        if target_volume is not None or step.intent == "sys.volume.mute":
            try:
                actual_volume, actual_muted = read_output_audio_state()
            except Exception as exc:
                if command is None and not isinstance(exc, RuntimeError):
                    raise
                return StepOutcome.failure("已尝试设置，但无法读回音量状态")
            if target_volume is not None and actual_volume != target_volume:
                return StepOutcome.failure(f"读回音量为 {actual_volume}%，与目标不一致")
            if step.intent == "sys.volume.mute" and actual_muted != (step.slots.get("state") == "on"):
                return StepOutcome.failure("读回静音状态与目标不一致")
        return StepOutcome.success(
            reply,
            data={
                "reply": reply,
                "undo_snapshot": {
                    "kind": "volume",
                    "volume": volume,
                    "muted": muted,
                },
            },
        )

    def _power(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        if step.slots.get("action") != "lock":
            return StepOutcome.failure("当前只支持锁屏，不支持睡眠或关闭显示器")
        try:
            lock_screen()
        except (OSError, RuntimeError) as exc:
            return StepOutcome.failure(str(exc))
        message = "已发送锁屏快捷键；系统锁定状态需现场核对"
        return StepOutcome.success(message, data={"reply": message})

    def _appearance(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        mode = step.slots.get("mode")
        if mode not in ("dark", "light", "toggle"):
            return StepOutcome.failure("外观模式参数无效")
        try:
            reply, before = apply_appearance_mode(mode)
        except RuntimeError as exc:
            return StepOutcome.failure(str(exc))
        data: dict[str, object] = {"reply": reply}
        if before is not None:
            data["undo_snapshot"] = {"kind": "appearance", "mode": before}
        return StepOutcome.success(reply, data=data)

    def _status(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        is_time = step.slots.get("target") == "time"
        if is_time:
            try:
                reply = query_current_time()
            except ClockReadError as exc:
                return StepOutcome.failure(str(exc))
        else:
            text = _status_text(step)
            if text is None:
                return StepOutcome.failure("状态查询目标不支持")
            reply = handle_status_query(text)
        if not isinstance(reply, str):
            return StepOutcome.failure("状态查询没有返回结果", retryable=not is_time)
        return StepOutcome.success(reply, data={"reply": reply})

    def _app_open(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        app_name = step.slots.get("app")
        if app_name == "default_browser":
            return StepOutcome.failure("浏览器目标需要澄清")
        if not isinstance(app_name, str) or not app_name:
            return StepOutcome.failure("打开 App 步骤缺少应用名")
        if step.slots.get("_resume_exact_app") is True:
            try:
                resolution = resolve_app_path(app_name)
                if resolution.match_count != 1 or resolution.path is None:
                    return StepOutcome.failure("原 App 目标已变或不唯一，未打开任何应用")
                if self._check_safety and self._check_safety():
                    return StepOutcome.failure("安全状态发生变化，未打开应用")
                open_app_path(resolution.path)
            except RuntimeError:
                return StepOutcome.failure("未能复核或打开指定 App")
            return StepOutcome.success(f"已打开 {app_name}")
        reply = handle_app_open(AppOpenTarget(app_name, exact_only=step.slots.get("_exact_app_name") is True))
        if not isinstance(reply, str) or not reply.startswith("已打开"):
            return StepOutcome.failure(
                reply if isinstance(reply, str) else "打开 App 没有返回结果"
            )
        return StepOutcome.success(reply, data={"reply": reply, "app": app_name})

    def _app_switch(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        return _permission_outcome(handle_automation_command(_intent_match(step)))

    def _tab_manage(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        outcome = handle_tab_command(_intent_match(step))
        if outcome.success:
            return StepOutcome.success(outcome.message)
        return StepOutcome.failure(outcome.message)

    def _accessibility(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        track_window = step.intent in {"window.tile", "window.size"}
        result = handle_accessibility_command(
            "",
            _intent_match(step),
            allow_delete_all=True,
            record_window_undo=track_window,
            context_token=(
                step.slots.get("_context_token")
                if isinstance(step.slots.get("_context_token"), str)
                else None
            ),
        )
        data: dict[str, object] = {}
        snapshot = getattr(result, "window_undo_snapshot", None)
        keys = ("pid", "window_id", "x", "y", "width", "height")
        if track_window and isinstance(snapshot, dict) and all(
            type(snapshot.get(key)) is int for key in keys
        ) and snapshot["pid"] > 0 and snapshot["window_id"] > 0:
            data["undo_snapshot"] = {"kind": "window", **{key: snapshot[key] for key in keys}}
        speech_text = getattr(result, "speech_text", None)
        if step.intent == "text.read_aloud" and isinstance(speech_text, str):
            data["source_text"] = speech_text
        outcome = _permission_outcome(result, success_data=data)
        if track_window and outcome.ok and "undo_snapshot" not in data:
            return StepOutcome.success(f"{outcome.message}（该步骤不可安全撤销）", data=data)
        return outcome

    def _window_layout(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        apps = step.slots.get("apps")
        layout = step.slots.get("layout")
        if (
            not isinstance(apps, list)
            or not all(isinstance(app, str) for app in apps)
            or not isinstance(layout, str)
        ):
            return StepOutcome.failure("窗口布局步骤参数无效")
        outcome = layout_running_apps(apps, layout)
        if not outcome.success:
            return StepOutcome.failure(outcome.message)
        return StepOutcome.success(
            outcome.message,
            data={"reply": outcome.message, "apps": apps, "layout": layout},
        )

    def _trash(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        target = step.slots.get("target")
        if not isinstance(target, str) or not target:
            return StepOutcome.failure("废纸篓步骤缺少目标路径")
        identity = step.slots.get("_trash_identity")
        if not isinstance(identity, TrashIdentity):
            return StepOutcome.failure("无法核对原始废纸篓目标，未移动任何文件；请重新发起")
        outcome = trash_target(target, expected_identity=identity)
        if not outcome.success:
            return StepOutcome.failure(outcome.message)
        return StepOutcome.success(
            outcome.message,
            data={"reply": outcome.message},
        )

    def _screen_capture(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        return _permission_outcome(
            handle_screen_capture_command(
                _intent_match(step), before_publish=self._check_safety,
            )
        )

    def _vision_extract(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        result = handle_vision_command(
            _intent_match(step), before_publish=self._check_safety,
        )
        outcome = _permission_outcome(result)
        if not outcome.ok:
            return outcome
        message = outcome.message
        prefix = "当前窗口文字（已脱敏）：\n"
        text = message[len(prefix) :] if message.startswith(prefix) else message
        return StepOutcome.success(message, data={"source_text": text})

    def _file_find(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        query = step.slots.get("query")
        if not isinstance(query, str):
            return StepOutcome.failure("文件查找步骤缺少查询词")
        reply = handle_file_find(query)
        if not isinstance(reply, str):
            return StepOutcome.failure("文件查找没有返回结果", retryable=True)
        return StepOutcome.success(reply, data={"reply": reply})

    def _shortcut_list(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        reply = handle_shortcut_list("我有哪些快捷指令")
        if not isinstance(reply, str):
            return StepOutcome.failure("快捷指令列表没有返回结果", retryable=True)
        return StepOutcome.success(reply, data={"reply": reply})

    def _shortcut_run(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        original_text = step.slots.get("original_text")
        reply = handle_shortcut_run(
            _intent_match(step),
            text=original_text if isinstance(original_text, str) else None,
        )
        if not isinstance(reply, str) or not reply.startswith("已运行"):
            return StepOutcome.failure(
                reply if isinstance(reply, str) else "快捷指令没有返回结果"
            )
        return StepOutcome.success(reply, data={"reply": reply})

    def _custom_alias(
        self,
        step: TaskStep,
        shared: Mapping[str, object],
    ) -> StepOutcome:
        alias = step.slots.get("alias")
        aliases = step.slots.get("aliases")
        target = step.slots.get("target")
        if not isinstance(target, str):
            return StepOutcome.failure("语音别名参数不完整")
        if isinstance(aliases, list) and all(
            isinstance(item, str) for item in aliases
        ):
            try:
                saved_many = save_aliases(aliases, target)
            except AliasError as exc:
                return StepOutcome.failure(str(exc))
            alias_label = "、".join(saved_many.aliases)
            if saved_many.overwritten:
                message = (
                    f"已更新语音别名：{alias_label} → {saved_many.target}"
                    f"（覆盖 {saved_many.overwritten} 条）"
                )
            else:
                message = f"已记住语音别名：{alias_label} → {saved_many.target}"
            return StepOutcome.success(
                message,
                data={
                    "aliases": list(saved_many.aliases),
                    "target": saved_many.target,
                },
            )
        if not isinstance(alias, str):
            return StepOutcome.failure("语音别名参数不完整")
        try:
            saved = save_alias(alias, target)
        except AliasError as exc:
            return StepOutcome.failure(str(exc))
        if saved.overwritten:
            message = (
                f"已覆盖语音别名：{saved.alias} → {saved.target}"
            )
        else:
            message = f"已记住语音别名：{saved.alias} → {saved.target}"
        return StepOutcome.success(
            message,
            data={"alias": saved.alias, "target": saved.target},
        )
