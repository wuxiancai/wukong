"""DaSheng macOS 外壳的 Python headless engine。

SwiftUI 主进程通过 stdin/stdout 的 NDJSON 协议控制现有语音主链路。
本模块只适配输入输出、资源路径和执行事件，不复制意图与执行逻辑。
"""

from __future__ import annotations

import builtins
from contextlib import redirect_stdout
from dataclasses import dataclass, replace
from datetime import datetime
import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import sys
import threading
import time
from typing import Any, Callable, TextIO
from zoneinfo import ZoneInfo

import action_audit
import main
from llm_transport import TextTurnCancelled
import models_gateway
from offline_asr_prewarm import OfflineASRPrewarm
import barge_in
import fastpath
import permissions
import privacy_usage
from orchestration import (
    PlanDispatchCancelled, StepOutcome, TaskPlan, is_r3_lock, park_locked_plan, render_confirmation_summary,
)
import risk_audit
from screen_context import ScreenContextResult, uses_explicit_screen_selection


EVENT_STREAM: TextIO = sys.stdout
ERROR_STREAM: TextIO = sys.stderr
HUD_UNDO_WINDOW_NS = 10_000_000_000
_event_lock = threading.Lock()
_real_print = builtins.print
_original_record_audio = main.record_audio
_original_transcribe_audio = main.transcribe_audio
_original_respond = main.respond
_original_present_orchestration = main.present_orchestration
_original_present_screen_context_result = main.present_screen_context_result
_original_speak_text = main.speak_text
_original_match_intent = main.match_intent
_original_orchestration_executor = main.orchestration_executor
_original_existing_action_executor = main.ExistingActionExecutor
_original_permission_runner_class = permissions.NativePermissionRunner
_original_append_asr_observation = main.append_asr_observation
_original_continue_plan_session = main.continue_plan_session
ACCEPTANCE_EVENT_FIELDS = {
    "state": ("value",),
    "recording": ("active",),
    "confirmation_required": ("index", "risk", "timeout_seconds"),
    "confirmation_cancelled": ("index",),
    "confirmation_expired": ("index",),
    "action_started": ("index", "risk"),
    "action_finished": ("index", "risk", "status"),
    "safety_blocked": ("reason",),
    "safety_paused": ("reason",),
    "safety_resumed": (),
    "microphone_busy": (),
    "playback_stop_requested": (),
    "turn_timing": ("recording_ms", "asr_ms", "reply_ready_ms"),
    "asr_route": ("mode", "route"),
    "semantic_route": ("code", "active"),
    "asr_prewarm": ("phase", "elapsed_ms"),
}


def _hud_undo_uptime_ns() -> int | None:
    # 与 Swift 的 Darwin CLOCK_UPTIME_RAW 共用系统时钟和纳秒单位，跨进程可比较。
    try:
        return time.clock_gettime_ns(time.CLOCK_UPTIME_RAW)
    except (AttributeError, OSError, ValueError):
        return None


@dataclass(frozen=True)
class EngineCommand:
    command_type: str
    request_id: str | None
    payload: dict[str, Any]


class EngineAbort(RuntimeError):
    """当前录音或待执行操作被用户中止。"""


class RuntimeSafetyPause(EngineAbort):
    """锁屏或安全输入触发录音中止。"""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def parse_command(line: str) -> EngineCommand:
    """解析一行协议命令，拒绝空行和非对象 JSON。"""
    raw = json.loads(line)
    if not isinstance(raw, dict):
        raise ValueError("协议命令必须是 JSON 对象")
    command_type = raw.get("type")
    if not isinstance(command_type, str) or not command_type:
        raise ValueError("协议命令缺少 type")
    request_id = raw.get("id")
    if request_id is not None and not isinstance(request_id, str):
        raise ValueError("协议命令 id 必须是字符串")
    return EngineCommand(command_type=command_type, request_id=request_id, payload=raw)


def emit_event(event_type: str, **fields: Any) -> None:
    """向 Swift 主进程发送一行 JSON 事件。"""
    payload = {"type": event_type, **fields}
    line = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    with _event_lock:
        EVENT_STREAM.write(line + "\n")
        EVENT_STREAM.flush()
        _write_acceptance_event(event_type, fields)


def _write_acceptance_event(event_type: str, fields: dict[str, Any]) -> None:
    """可选记录不含转写、正文、参数值或确认 token 的验收状态事件。"""
    log_path = os.getenv("DASHENG_ACCEPTANCE_LOG", "").strip()
    allowed = ACCEPTANCE_EVENT_FIELDS.get(event_type)
    if not log_path or allowed is None:
        return
    safe_fields = {
        key: fields[key]
        for key in allowed
        if key in fields and isinstance(fields[key], (str, int, float, bool))
    }
    if event_type == "asr_route" and (
        safe_fields.get("mode") not in models_gateway.MODES
        or safe_fields.get("route") not in ("local", "cloud", "local_fallback", "failed")
    ):
        return
    if event_type == "asr_prewarm":
        if safe_fields.get("phase") not in ("started", "completed", "skipped", "cancelled", "timeout", "failed"):
            return
        if type(safe_fields.get("elapsed_ms")) not in {int, float}:
            safe_fields.pop("elapsed_ms", None)
    if event_type == "turn_timing":
        safe_fields = {
            key: value if type(value) in {int, float} else None
            for key in allowed
            for value in (fields.get(key),)
        }
    payload = {
        "timestamp_asia_shanghai": datetime.now(
            ZoneInfo("Asia/Shanghai")
        ).isoformat(timespec="milliseconds"),
        "type": event_type,
        **safe_fields,
    }
    try:
        descriptor = os.open(
            log_path,
            os.O_WRONLY | os.O_APPEND,
        )
        try:
            os.fchmod(descriptor, 0o600)
            os.write(
                descriptor,
                (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode(),
            )
        finally:
            os.close(descriptor)
    except OSError as error:
        _real_print(
            f"验收状态日志写入失败：{error}",
            file=ERROR_STREAM,
        )


def microphone_level(indata: Any) -> float:
    """把录音回调的 16-bit PCM 转换为 0–1 的界面电平。"""
    import numpy as np

    samples = indata.astype(np.float32, copy=False)
    rms = float(np.sqrt(np.mean(samples * samples))) / 32768.0
    return min(1.0, max(0.0, (rms - 0.0005) * 18.0))


def microphone_spectrum(
    indata: Any,
    sample_rate: int = main.SAMPLE_RATE,
) -> tuple[float, float, float]:
    """把 16-bit PCM 分为低频、中频和高频三个归一化强度。"""
    import numpy as np

    samples = indata.astype(np.float32, copy=False)
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    if samples.size < 8:
        return (0.0, 0.0, 0.0)

    window = np.hanning(samples.size)
    amplitude = (
        np.abs(np.fft.rfft(samples * window))
        * 2.0
        / (samples.size * 32768.0)
    )
    frequencies = np.fft.rfftfreq(samples.size, 1.0 / sample_rate)

    def band(low: float, high: float) -> float:
        mask = (frequencies >= low) & (frequencies < high)
        if not mask.any():
            return 0.0
        return min(1.0, float(amplitude[mask].max()) * 6.0)

    return (band(40, 250), band(250, 2000), band(2000, 8000))


def configure_resource_paths() -> None:
    """在 App 包内运行时，把现有模块的资源常量指向 Contents/Resources。"""
    raw_root = os.getenv("DASHENG_RESOURCE_ROOT", "").strip()
    if not raw_root:
        return
    root = Path(raw_root)
    configured_data_root = os.getenv("DASHENG_DATA_ROOT", "").strip()
    data_root = (
        Path(configured_data_root)
        if configured_data_root
        else Path.home() / "Library" / "Application Support" / "DaSheng"
    )
    temp_root = data_root / "tmp"
    temp_root.mkdir(parents=True, exist_ok=True, mode=0o700)
    main.PROJECT_ROOT = temp_root
    main.ENV_PATH = data_root / ".env"
    main.ASR_OBSERVATION_PATH = data_root / "asr_observations.jsonl"
    permissions.PROJECT_ROOT = temp_root
    barge_in.PROJECT_ROOT = temp_root
    main.MODEL_PATH = root / "models" / "whisper"
    main.WHISPER_CLI = root / "whisper" / "bin" / "whisper-cli"
    permissions.PERMISSION_HELPER = root / "helpers" / "dasheng-permissions"
    permissions.PERMISSION_SETTINGS_URL = (
        "x-apple.systempreferences:com.apple.preference.security?"
        "Privacy_Accessibility"
    )
    class AppPermissionRunner(_original_permission_runner_class):
        def __init__(
            self,
            helper: Path | None = None,
            *,
            timeout: float = 15,
        ) -> None:
            super().__init__(
                helper or permissions.PERMISSION_HELPER,
                timeout=timeout,
            )

    permissions.NativePermissionRunner = AppPermissionRunner
    barge_in.BARGE_IN_APP = root / "helpers" / "DaShengBargeIn.app"
    barge_in.BARGE_IN_HELPER = barge_in.BARGE_IN_APP


MICROPHONE_HANDOFF_SECONDS = 0.25


class HeadlessEngine:
    """把现有终端语音回合包装成可由 Swift 控制的协议进程。"""

    def __init__(
        self, *, speech_enabled: bool = True, speech_backend: Callable[..., bool] | None = None,
    ) -> None:
        self.speech_enabled = speech_enabled
        # 引擎负责保护和停播；后端只接收本机朗读请求。默认仍是 macOS say。
        self._speech_backend = speech_backend
        self.running = True
        self._dispatch_lock = threading.RLock()
        self._system_state = permissions.SystemStateManager(
            lambda: permissions.runtime_safety_state(),
        )
        self.commands: queue.Queue[EngineCommand] = queue.Queue()
        self._pending_text: str | None = None
        self._pending_alias_replay = False
        self._hud_undo_deadline_ns: int | None = None
        self._capture_pause_epoch = 0
        self._paused_until = 0.0
        self._worker: threading.Thread | None = None
        self._session_state = main.SessionState(
            on_undo_unavailable=lambda: emit_event("undo_unavailable"),
            app_alias_turn_aborted=self._turn_was_aborted,
            app_alias_offer_closed=self._close_app_alias_card,
        )
        self._turn_started = 0.0
        self._recording_ms: float | None = None
        self._asr_ms: float | None = None
        self._transcript_ready_at: float | None = None
        self._reply_ready_ms: float | None = None
        self._current_transcript = ""
        self._current_intent: dict[str, Any] | None = None
        self._active_confirmation_source = "unknown"
        self._risk_audit_ids: dict[int, str] = {}
        self._risk_audit_contexts: dict[int, dict[str, str]] = {}
        self._current_reply = ""
        self._current_history_eligible = True
        self._speech_rate = 1.0
        self._cloud_consent = False
        self._asr_settings_path = main.ENV_PATH.with_name("asr.json")
        self._asr_settings = models_gateway.read_settings(self._asr_settings_path)
        self._asr_epoch = 0
        self._semantic_settings_path = main.ENV_PATH.with_name("semantic.json")
        self._semantic_settings = models_gateway.read_semantic_settings(self._semantic_settings_path)
        self._semantic_connection: tuple[str, tuple[str, str]] | None = None
        self._semantic_epoch = 0
        self._semantic_capture_generation: int | None = None
        self._semantic_inflight: threading.Event | None = None
        self._semantic_catalog_id: str | None = None
        self._semantic_catalog: tuple[tuple[str, str], list[str]] | None = None
        self._semantic_probe: int | None = None
        self._asr_probe_running = False
        self._asr_prewarm: OfflineASRPrewarm | None = None
        self._asr_prewarm_thread: threading.Thread | None = None
        self._asr_catalog_id: str | None = None
        self._asr_catalog: tuple[tuple[str, str], list[str]] | None = None
        self._asr_connection: tuple[str, tuple[str, str]] | None = None
        self._cloud_recording = False
        self._command_audio = False
        self._cloud_capture_generation = 0
        self._text_abort_epoch = 0
        self._active_text_turn_epoch = 0
        main.set_cloud_consent(False)
        self._confirmation_speech_stop: threading.Event | None = None
        self._playback_stop: threading.Event | None = None
        self._listener_release_unconfirmed = False
        self._playback_recheck_until = 0.0
        self._quiet_gui_cancel = False
        self._pending_confirmation_source = "voice"
        self._pending_confirmation_token: str | None = None
        self._pending_confirmation_step_index: int | None = None
        self._safety_pause_reason: str | None = None
        self._safety_resume = threading.Event()

    def run(self) -> int:
        configure_resource_paths()
        self._asr_settings_path = main.ENV_PATH.with_name("asr.json")
        self._asr_settings = models_gateway.read_settings(self._asr_settings_path)
        self._semantic_settings_path = main.ENV_PATH.with_name("semantic.json")
        self._semantic_settings = models_gateway.read_semantic_settings(self._semantic_settings_path)
        self._install_adapters()
        self._emit_permission_status()
        emit_event("engine_ready", version=main.VERSION)
        self._emit_privacy_stats()
        self._worker = threading.Thread(
            target=self._voice_loop,
            name="dasheng-engine",
            daemon=True,
        )
        self._worker.start()
        self._start_asr_prewarm()

        try:
            for line in sys.stdin:
                if not line.strip():
                    continue
                try:
                    command = parse_command(line)
                except (json.JSONDecodeError, ValueError) as exc:
                    emit_event(
                        "error",
                        code="INVALID_COMMAND",
                        message=str(exc),
                    )
                    continue
                if not self._dispatch(command, user_recording=command.command_type == "start_recording"):
                    break
        finally:
            self.running = False
            self._cancel_asr_prewarm()
            self.commands.put(EngineCommand("shutdown", None, {}))
            if self._worker is not None:
                self._worker.join(timeout=3)
            if self._asr_prewarm_thread is not None:
                self._asr_prewarm_thread.join(timeout=1.5)
        return 0

    def _start_asr_prewarm(self) -> None:
        if os.getenv("DASHENG_ASR_PREWARM") != "1" or self._asr_settings.mode != "offline":
            return

        def can_start() -> bool:
            if (not self.running or self._asr_settings.mode != "offline"
                    or self._safety_pause_reason is not None or self._paused_until > time.monotonic()
                    or not self.commands.empty()):
                return False
            try:
                return self._probe_runtime_safety().safe
            except Exception:
                return False

        def command(audio: Path, output: Path) -> list[str]:
            main.ensure_transcription_ready(model_path=main.MODEL_PATH)
            return ["/usr/bin/nice", "-n", "10",
                    *main.build_whisper_command(audio, main.MODEL_PATH, output)]

        self._asr_prewarm = OfflineASRPrewarm(
            command, can_start, lambda **fields: emit_event("asr_prewarm", **fields),
        )
        self._asr_prewarm_thread = threading.Thread(target=self._asr_prewarm.run,
                                                   name="dasheng-asr-prewarm", daemon=True)
        self._asr_prewarm_thread.start()

    def _cancel_asr_prewarm(self) -> None:
        if self._asr_prewarm is not None:
            self._asr_prewarm.cancel()

    def _turn_was_aborted(self) -> bool:
        with self._dispatch_lock:
            return self._active_text_turn_epoch != self._text_abort_epoch

    def _check_current_text_turn(self) -> None:
        if self._turn_was_aborted():
            raise TextTurnCancelled()

    def _install_adapters(self) -> None:
        main.check_text_turn_current = self._check_current_text_turn
        main.runtime_safety_state = self._probe_runtime_safety
        main.locked_plan_can_run_locally = self._locked_plan_can_run_locally
        main.record_audio = self._record_audio
        main.transcribe_audio = self._transcribe_audio
        main.respond = self._respond
        main.present_orchestration = self._present_orchestration
        main.present_plan_started = self._present_plan_started
        main.present_screen_context_result = self._present_screen_context_result
        main.speak_text = self._speak_text
        main.match_intent = self._match_intent
        main.orchestration_executor = self._orchestration_executor
        main.continue_plan_session = self._continue_plan_session
        main.ExistingActionExecutor = self._existing_action_executor
        main.append_asr_observation = self._append_asr_observation
        builtins.print = self._silent_print

    def _matches_gui_confirmation(self, command: EngineCommand) -> bool:
        session = self._session_state.pending_orchestration
        index, token = command.payload.get("index"), command.payload.get("token")
        offer = self._session_state.pending_app_alias
        if type(index) is int and index == main.APP_ALIAS_CONFIRMATION_INDEX:
            return (session is None and not self._session_state.dictation_mode
                    and offer is not None and isinstance(token, str) and token == offer.token
                    and main.monotonic_app_alias_time() < offer.expires_at)
        return (
            session is not None
            and session.pending_kind == "confirm"
            and type(index) is int
            and session.pending_step_index == index
            and isinstance(token, str)
            and bool(token)
            and session.confirmation_token == token
            and session.confirmation_deadline is not None
            and time.monotonic() < session.confirmation_deadline
        )

    def _use_gui_confirmation(self, command: EngineCommand) -> bool:
        # 再次验证队列中的旧卡片不能作用到新的确认，也不交给 ASR。
        if command.payload.get("index") == main.APP_ALIAS_CONFIRMATION_INDEX:
            # 只消费同一个本机候选；按钮不是一段语音，不得送进转写或云。
            with self._dispatch_lock:
                if not self._matches_gui_confirmation(command):
                    return False
                offer = self._session_state.take_app_alias_offer()
            if offer is not None:
                state = self._session_state
                old_private, old_history = state.private_app_alias_reply, self._current_history_eligible
                cancelled = command.command_type == "cancel_confirmation"
                try:
                    reply = ("已取消，没有打开或记住应用。" if cancelled else
                             main._use_app_alias_offer(offer, state))
                    self._quiet_gui_cancel = cancelled
                    main._respond_app_alias(reply, state)
                finally:
                    self._quiet_gui_cancel = False
                    state.private_app_alias_reply = old_private
                    self._current_history_eligible = old_history
            return False
        if not self._matches_gui_confirmation(command):
            return False
        self._quiet_gui_cancel = command.command_type == "cancel_confirmation"
        self._pending_text = "取消任务" if self._quiet_gui_cancel else "确认执行"
        self._pending_alias_replay = False
        self._pending_confirmation_source = "gui"
        self._pending_confirmation_token = command.payload["token"]
        self._pending_confirmation_step_index = command.payload["index"]
        return True

    def _dispatch(
        self, command: EngineCommand, *, user_recording: bool = False,
        after_playback: bool = False,
    ) -> bool:
        if command.command_type in {"start_recording", "submit_text", "rerun_text", "configure_asr",
                                    "system_suspend", "shutdown", "pause_microphone", "abort"}:
            self._cancel_asr_prewarm()
        with self._dispatch_lock:
            if command.command_type in {"get_asr_settings", "configure_asr", "discover_asr_models",
                                        "restore_asr_connection", "discard_asr_catalog"}:
                return self._dispatch_asr_settings(command)
            if command.command_type in {"get_semantic_settings", "configure_semantic", "discover_semantic_models",
                                        "restore_semantic_connection", "discard_semantic_catalog"}:
                return self._dispatch_semantic_settings(command)
            if command.command_type == "start_recording":
                command = EngineCommand(
                    command.command_type, command.request_id,
                    {**command.payload, "_user_recording": user_recording,
                     "_after_playback": after_playback, "_playback_recheck_until": None},
                )
            if self._system_state.stop_reason == "lock_requested" and command.command_type != "shutdown":
                self._report_blocked_privacy_clear(command)
                return True
            return self._dispatch_active(command)

    def _dispatch_active(self, command: EngineCommand) -> bool:
        command_type = command.command_type
        if command_type == "system_suspend":
            self._asr_epoch += 1
            self._system_state.suspend()
            self._pause_for_safety("system_session_suspended")
            return True
        stop_reason = self._system_state.stop_reason
        # 解锁后的新录音按键可请求恢复；唤醒事件、旧队列和文字命令都不能代替本人操作。
        resume_for_recording = (
            stop_reason in {"system_session_suspended", "lock_resume_required"}
            and command_type == "start_recording"
            and command.payload.get("_user_recording") is True
        )
        if stop_reason is not None and not resume_for_recording and command_type not in {"resume_microphone", "shutdown"}:
            self._report_blocked_privacy_clear(command)
            return True
        if self._listener_release_unconfirmed and command_type in {"start_recording", "resume_microphone"}:
            emit_event("microphone_unavailable", code="listener_release_unconfirmed")
            emit_event("state", value="paused")
            return True
        if command_type == "start_recording" and time.monotonic() < self._paused_until:
            emit_event("microphone_paused", until=self._paused_until)
            return True
        if command_type == "start_recording" and command.payload.get("_user_recording") is True:
            # 停正在播放的声音与准许下次录音分开。录音仍须通过下方全部检查。
            stop = self._playback_stop
            if stop is not None and not stop.is_set():
                stop.set()
                emit_event("playback_stop_requested")
        if command_type in {"set_volume", "clear_privacy_usage"}:
            safety = self._read_runtime_safety()
            if safety is None or not safety.safe:
                self._pause_for_safety(safety.pause_reason if safety is not None else "state_check_failed")
                self._report_blocked_privacy_clear(command)
                return True
            if self._safety_pause_reason is not None:
                self._report_blocked_privacy_clear(command)
                return True
        if command_type == "expire_confirmation":
            session = self._session_state.pending_orchestration
            token = command.payload.get("token")
            offer = self._session_state.pending_app_alias
            if offer is not None and token == offer.token:
                if main.monotonic_app_alias_time() >= offer.expires_at:
                    self._session_state.take_app_alias_offer()
                return True
            if (
                session is None
                or session.pending_kind != "confirm"
                or not isinstance(token, str)
                or token != session.confirmation_token
            ):
                return True
            deadline = session.confirmation_deadline
            if deadline is None:
                return True
            remaining = deadline - time.monotonic()
            if remaining > 0:
                self._emit_confirmation_required(session, remaining)
                return True
            if self._confirmation_speech_stop is not None:
                self._confirmation_speech_stop.set()
            step = session.plan.steps[session.pending_step_index - 1]
            if step.risk in {"R2", "R3"}:
                self._append_risk_audit(
                    step,
                    session,
                    event="confirmation_resolved",
                    source="pending",
                    status="expired",
                    result="确认超时，待执行步骤未执行",
                )
            self._session_state.pending_orchestration = None
            emit_event(
                "action_finished",
                index=step.index,
                description=step.description,
                risk=step.risk,
                status="cancelled",
                token=token,
                message="确认超时，待执行步骤未执行",
            )
            emit_event(
                "confirmation_expired",
                index=step.index,
                token=token,
                message="确认超时，待执行步骤已自动取消",
            )
            emit_event("plan_stopped", token=token)
            return True

        if command_type in {
            "start_recording",
            "stop_recording",
            "submit_text",
            "rerun_text",
            "confirm_execution",
            "cancel_confirmation",
            "undo_execution",
            "abort",
        }:
            if command_type in {"confirm_execution", "cancel_confirmation"}:
                if not self._matches_gui_confirmation(command):
                    emit_event("error", code="INVALID_CONFIRMATION", message="确认卡已过期或变化，请重新发起。")
                    return True
            if command_type in {
                "start_recording",
                "submit_text",
                "rerun_text",
                "confirm_execution",
                "undo_execution",
            }:
                safety = (
                    self._read_runtime_safety(for_resume=True)
                    if resume_for_recording else self._read_runtime_safety()
                )
                if safety is None or not safety.safe:
                    reason = (
                        safety.pause_reason
                        if safety is not None
                        else "state_check_failed"
                    )
                    self._pause_for_safety(reason)
                    return True
                if self._safety_pause_reason is not None:
                    self._safety_pause_reason = None
                    self._safety_resume.set()
                    emit_event("safety_resumed")
            text = command.payload.get("text")
            if command_type in {"submit_text", "rerun_text"}:
                if not isinstance(text, str) or not text.strip():
                    emit_event(
                        "error",
                        code="INVALID_TEXT",
                        message=f"{command_type} 需要非空 text",
                    )
                    return True
                if command_type == "rerun_text":
                    self._session_state.pending_orchestration = None
                    self._session_state.take_app_alias_offer()
                self._pending_text = text.strip()
                self._pending_alias_replay = command_type == "rerun_text"
                self._pending_confirmation_source = "terminal"
            if command_type == "start_recording":
                # 播报已被本机停词打断时也要给设备状态留原有的刷新窗口，不信任客户端标志。
                stop_playback = self._playback_stop
                recent_release = None
                if command.payload.get("_user_recording") is True and self._playback_recheck_until:
                    if time.monotonic() < self._playback_recheck_until:
                        recent_release = self._playback_recheck_until
                    self._playback_recheck_until = 0.0
                handoff = (stop_playback is not None
                           or command.payload.get("_after_playback") is True
                           or recent_release is not None)
                payload = dict(command.payload, _after_playback=handoff,
                               _playback_recheck_until=recent_release)
                command = EngineCommand(command.command_type, command.request_id, payload)
                if handoff:
                    self.commands.put(command)
                    if stop_playback is not None:
                        stop_playback.set()
                    return True
            if command_type == "start_recording":
                try:
                    main.ensure_microphone_available()
                except permissions.MicrophoneBusy as exc:
                    emit_event("microphone_busy", message=str(exc))
                    emit_event("state", value="paused")
                    return True
                except RuntimeError as exc:
                    self._report_unavailable_microphone(exc)
                    return True
            if command_type == "abort":
                self._playback_recheck_until = 0.0
                self._asr_epoch += 1
                self._text_abort_epoch += 1
                self._invalidate_semantic()
                self._session_state.take_app_alias_offer()
                self._session_state.semantic_offer = None
                session = self._session_state.pending_orchestration
                if (
                    session is not None
                    and session.pending_kind == "confirm"
                    and session.pending_step_index is not None
                    and 1 <= session.pending_step_index <= len(session.plan.steps)
                ):
                    step = session.plan.steps[session.pending_step_index - 1]
                    emit_event(
                        "action_finished",
                        index=step.index,
                        description=step.description,
                        risk=step.risk,
                        status="cancelled",
                        token=session.confirmation_token,
                        message="已取消，待执行动作未执行",
                    )
                    emit_event(
                        "confirmation_cancelled",
                        index=step.index,
                        token=session.confirmation_token,
                        message="已取消待确认动作和原倒计时",
                    )
                    if step.risk in {"R2", "R3"}:
                        try:
                            self._append_risk_audit(
                                step,
                                session,
                                event="confirmation_resolved",
                                source=self._pending_confirmation_source,
                                status="cancelled",
                                result="中止命令已取消待执行动作",
                            )
                        except risk_audit.RiskAuditError as exc:
                            emit_event(
                                "error",
                                code="RISK_AUDIT_FAILED",
                                message=str(exc),
                            )
                self._session_state.pending_orchestration = None
                self._session_state.deferred_orchestration = None
                emit_event("state", value="idle")
            stop = self._confirmation_speech_stop
            if command_type == "abort":
                stop = self._playback_stop or stop
            self.commands.put(command)
            if stop is not None and command_type in {"confirm_execution", "cancel_confirmation", "abort"}:
                stop.set()
            return True

        if command_type == "set_muted":
            value = command.payload.get("value")
            if not isinstance(value, bool):
                emit_event(
                    "error",
                    code="INVALID_MUTE",
                    message="set_muted 需要布尔 value",
                )
                return True
            self._session_state.silent_mode = value
            emit_event("muted", active=value)
            return True

        if command_type == "pause_microphone":
            seconds = command.payload.get("seconds")
            if seconds is not None and (
                not isinstance(seconds, (int, float)) or seconds < 0
            ):
                emit_event(
                    "error",
                    code="INVALID_PAUSE",
                    message="pause_microphone 的 seconds 必须是非负数",
                )
                return True
            self._asr_epoch += 1
            self._capture_pause_epoch += 1
            self._playback_recheck_until = 0.0
            self._paused_until = (
                time.monotonic() + float(seconds)
                if isinstance(seconds, (int, float)) and seconds > 0
                else float("inf")
            )
            emit_event("microphone_paused", until=self._paused_until)
            return True

        if command_type == "resume_microphone":
            safety = (
                self._read_runtime_safety(for_resume=True)
                if self._system_state.stop_reason is not None else self._read_runtime_safety()
            )
            if safety is None or not safety.safe:
                reason = (
                    safety.pause_reason
                    if safety is not None
                    else "state_check_failed"
                )
                self._pause_for_safety(reason)
                return True
            self._paused_until = 0.0
            self._safety_pause_reason = None
            self._safety_resume.set()
            emit_event("microphone_paused", until=0.0)
            emit_event("safety_resumed")
            emit_event("state", value="idle")
            return True

        if command_type == "request_permission_status":
            self._emit_permission_status()
            return True

        if command_type == "get_audio_state":
            try:
                volume, muted = fastpath.read_output_audio_state()
                emit_event("audio_state", volume=volume, muted=muted)
            except Exception as exc:
                emit_event(
                    "error",
                    code="AUDIO_STATE_FAILED",
                    message=str(exc),
                )
            return True

        if command_type in {"get_privacy_stats", "clear_privacy_usage"}:
            if command_type == "clear_privacy_usage":
                try:
                    privacy_usage.clear()
                except OSError:
                    emit_event("privacy_clear_result", id=command.request_id, value="failed")
                    return True
                emit_event("privacy_clear_result", id=command.request_id, value="cleared")
            try:
                self._emit_privacy_stats()
            except OSError as exc:
                emit_event(
                    "error",
                    code="PRIVACY_STATS_FAILED",
                    message=f"隐私统计不可用：{exc}",
                )
            return True

        if command_type == "set_volume":
            volume = command.payload.get("volume")
            if not isinstance(volume, int) or not 0 <= volume <= 100:
                emit_event(
                    "error",
                    code="INVALID_VOLUME",
                    message="set_volume 需要 0–100 的整数 volume",
                )
                return True
            try:
                _, muted = fastpath.read_output_audio_state()
            except Exception as exc:
                emit_event("error", code="SET_VOLUME_FAILED", message=str(exc))
                return True

            action_id = action_audit.new_action_id()

            def audit(event: str, status: str, result_code: str) -> None:
                action_audit.append_event(
                    action_id=action_id, step_index=1, attempt=1, intent="sys.volume.set",
                    risk="R1", event=event, status=status, result_code=result_code, source="settings_slider",
                )

            try:
                audit("action_started", "dispatched", "pending")
            except action_audit.ActionAuditError:
                emit_event("error", code="SET_VOLUME_AUDIT_FAILED", message="音量审计记录失败，未执行")
                return True
            error: Exception | None = None
            try:
                fastpath.restore_output_audio_state(volume, muted)
            except Exception as exc:
                error = exc
            try:
                status, result = ("failed", "failed") if error is not None else ("succeeded", "ok")
                audit("action_finished", status, result)
            except action_audit.ActionAuditError:
                emit_event("error", code="SET_VOLUME_AUDIT_FAILED",
                           message="音量操作可能已执行，但审计结果写入失败")
                return True

            if error is not None:
                emit_event("error", code="SET_VOLUME_FAILED", message=str(error))
            else:
                emit_event("audio_state", volume=volume, muted=muted)
            return True

        if command_type == "set_speech_rate":
            rate = command.payload.get("rate")
            if not isinstance(rate, (int, float)) or not 0.8 <= float(rate) <= 1.6:
                emit_event(
                    "error",
                    code="INVALID_RATE",
                    message="set_speech_rate 需要 0.8–1.6",
                )
                return True
            self._speech_rate = float(rate)
            emit_event("speech_rate", rate=self._speech_rate)
            return True

        if command_type == "set_cloud_consent":
            value = command.payload.get("value")
            if not isinstance(value, bool):
                emit_event(
                    "error",
                    code="INVALID_CLOUD_CONSENT",
                    message="set_cloud_consent 需要布尔 value",
                )
                return True
            self._cloud_consent = value
            main.set_cloud_consent(value)
            emit_event("cloud_consent", active=value)
            return True

        if command_type == "shutdown":
            self.running = False
            stop = self._playback_stop
            if stop is not None:
                stop.set()
            return False

        emit_event(
            "error",
            code="UNKNOWN_COMMAND",
            message=f"未知命令：{command_type}",
        )
        return True

    @staticmethod
    def _report_blocked_privacy_clear(command: EngineCommand) -> None:
        if command.command_type == "clear_privacy_usage":
            emit_event("privacy_clear_result", id=command.request_id, value="blocked")

    def _emit_privacy_stats(self) -> None:
        stats = privacy_usage.summary()
        emit_event(
            "privacy_stats",
            privacy_total=stats["total"],
            privacy_days=stats["days"],
            privacy_categories=stats["categories"],
            privacy_bytes=stats["file_bytes"],
            privacy_action_audit_bytes=stats["action_audit_bytes"],
            privacy_risk_audit_bytes=stats["risk_audit_bytes"],
        )

    def _emit_permission_status(self) -> None:
        try:
            status = permissions.permission_status()
        except Exception as exc:
            emit_event(
                "permission_status",
                ok=False,
                message=str(exc),
            )
            return
        emit_event("permission_status", ok=True, permissions=status)

    def _locked_plan_can_run_locally(self) -> bool:
        try:
            state = permissions.runtime_safety_state()
        except Exception:
            return False
        # 休眠或会话切出本身不足以放行，只认可当前明确锁定且不在安全输入。
        return (self.running and self._system_state.stop_reason != "lock_requested"
                and state.screen_locked is True and not state.secure_input)

    def _probe_runtime_safety(self) -> permissions.RuntimeSafetyState:
        return self._system_state.read()

    def _read_runtime_safety(
        self, *, for_resume: bool = False,
    ) -> permissions.RuntimeSafetyState | None:
        try:
            if for_resume:
                return self._system_state.read(resume=True)
            return self._probe_runtime_safety()
        except Exception as exc:
            emit_event(
                "error",
                code="SAFETY_CHECK_FAILED",
                message=f"无法读取运行时安全状态：{exc}",
            )
            return None

    def _pause_for_safety(self, reason: str) -> None:
        self._cancel_asr_prewarm()
        stop_reason = self._system_state.stop_reason
        if stop_reason in {"system_session_suspended", "lock_resume_required"}:
            reason = stop_reason
        if reason == "lock_resume_required":
            message = "语音引擎仍在运行。解锁后按 Option + 空格即可开始新的录音。"
        elif reason == "system_session_suspended":
            message = "系统睡眠或会话切出，语音输入已暂停。返回桌面后按 Option + 空格继续。"
        elif reason == "screen_locked":
            message = "屏幕已锁定，已拒绝新的语音指令"
        elif reason == "secure_input":
            message = "检测到安全输入，已暂停麦克风与听写"
        else:
            message = "无法确认锁屏和安全输入状态，已暂停语音输入"
        with self._dispatch_lock:
            self._playback_recheck_until = 0.0
            self._session_state.take_app_alias_offer()
            self._session_state.semantic_offer = None
            changed = self._safety_pause_reason != reason
            if changed:
                self._asr_epoch += 1
            if reason in {
                "screen_locked", "screen_lock_unknown", "state_check_failed",
                "system_session_suspended", "lock_resume_required",
            }:
                waiting = self._session_state.pending_orchestration
                if waiting is not None and waiting.pending_kind == "confirm":
                    self._session_state.deferred_orchestration = park_locked_plan(waiting, reason).session
                self._discard_pending_commands()
            if changed:
                self._safety_resume.clear()
                self._safety_pause_reason = reason
                emit_event("safety_blocked", reason=reason, message=message)
                emit_event("state", value="paused")

    def _voice_loop(self) -> None:
        with redirect_stdout(ERROR_STREAM):
            while self.running:
                if (self._safety_pause_reason is None and not self._listener_release_unconfirmed
                        and time.monotonic() >= self._paused_until):
                    emit_event("state", value="idle")
                with self._dispatch_lock:
                    self._active_text_turn_epoch = self._text_abort_epoch
                try:
                    keep_running = main.run_voice_turn(self._session_state)
                    self._emit_turn_completed()
                except RuntimeSafetyPause as exc:
                    self._pause_for_safety(exc.reason)
                    keep_running = True
                except (EngineAbort, TextTurnCancelled):
                    emit_event("aborted")
                    emit_event("state", value="paused" if time.monotonic() < self._paused_until else "idle")
                    keep_running = True
                except Exception as exc:
                    if not self.running:
                        break
                    emit_event(
                        "error",
                        code="ENGINE_ERROR",
                        message=str(exc),
                    )
                    if self._system_state.stop_reason is None:
                        emit_event("state", value="idle")
                    keep_running = True
                finally:
                    with self._dispatch_lock:
                        if self._system_state.finish_lock_request():
                            self._pause_for_safety("lock_resume_required")
                if not keep_running:
                    break
        emit_event("engine_stopped")

    def _use_hud_undo(self, command: EngineCommand) -> None:
        # Validate/consume on the action worker so a queued click can't select a newer record.
        state = self._session_state
        with self._dispatch_lock:
            record = state.last_undo
            now_ns = _hud_undo_uptime_ns()
            deadline_ns = self._hud_undo_deadline_ns
            if (record is None or command.payload.get("token") != record.hud_token
                    or now_ns is None or deadline_ns is None or now_ns >= deadline_ns):
                self._publish_reply("撤销入口已过期或变更，未执行撤销。")
                return
            if state.pending_orchestration is not None:
                self._publish_reply("请先结束当前确认或选择，再撤销。")
                return
            self._hud_undo_deadline_ns = None
            emit_event("undo_unavailable")
        main.perform_recent_undo(state, expected_hud_token=record.hud_token)

    @staticmethod
    def _report_unavailable_microphone(error: RuntimeError) -> None:
        # 单次启动失败不是录音状态，也不把原生探针的内部细节传给界面。
        code = "no_device" if (
            isinstance(error, permissions.PermissionUnavailable)
            and error.code == "MICROPHONE_DEVICE_NOT_FOUND"
        ) else "unknown"
        emit_event("microphone_unavailable", code=code)

    def _record_audio(self, output_path: Path) -> Path:
        self._cloud_recording = False
        self._semantic_capture_generation = None
        self._command_audio = False
        self._turn_started = time.monotonic()
        self._recording_ms = None
        self._asr_ms = None
        self._transcript_ready_at = None
        self._reply_ready_ms = None
        self._current_transcript = ""
        self._current_intent = None
        self._current_reply = ""
        self._current_history_eligible = True
        self._quiet_gui_cancel = False
        while self.running:
            safety = self._read_runtime_safety()
            if safety is None or not safety.safe:
                reason = (
                    safety.pause_reason
                    if safety is not None
                    else "state_check_failed"
                )
                self._pause_for_safety(reason)
                self._safety_resume.wait(timeout=0.25)
                continue
            if self._safety_pause_reason is not None:
                emit_event("state", value="paused")
            capture_pause_epoch = self._capture_pause_epoch
            if time.monotonic() < self._paused_until:
                time.sleep(0.1)
                continue
            try:
                command = self.commands.get(timeout=0.2)
            except queue.Empty:
                offer = self._session_state.semantic_offer
                if offer is not None and time.monotonic() >= offer.expires_at:
                    # 没有新录音。交给同一确认入口消耗过期候选，并按静音设置提示重说。
                    self._pending_text = ""
                    return output_path
                continue
            if command.command_type in {"submit_text", "rerun_text"}:
                text = command.payload.get("text")
                if isinstance(text, str) and text.strip():
                    self._pending_text = text.strip()
                    if command.command_type == "rerun_text":
                        self._session_state.take_app_alias_offer()
                    self._pending_alias_replay = command.command_type == "rerun_text"
                    self._pending_confirmation_source = "terminal"
                    return output_path
                continue
            if command.command_type == "undo_execution":
                self._use_hud_undo(command)
                continue
            if command.command_type in {"confirm_execution", "cancel_confirmation"}:
                if self._use_gui_confirmation(command):
                    return output_path
                continue
            if command.command_type == "start_recording":
                if self._listener_release_unconfirmed:
                    continue
                # 自有监听退出后，Core Audio 的设备状态可能稍晚刷新。
                after_playback = command.payload.get("_after_playback") is True
                now = time.monotonic()
                recent_release = command.payload.get("_playback_recheck_until")
                deadline = (recent_release if recent_release is not None else
                            now + (MICROPHONE_HANDOFF_SECONDS if after_playback else 0.0))
                while True:
                    try:
                        main.ensure_microphone_available()
                        available = True
                        break
                    except permissions.MicrophoneBusy as exc:
                        remaining = deadline - time.monotonic()
                        if not self.running or remaining <= 0:
                            emit_event("microphone_busy", message=str(exc))
                            emit_event("state", value="paused")
                            available = False
                            break
                        time.sleep(min(0.05, remaining))
                    except RuntimeError as exc:
                        self._report_unavailable_microphone(exc)
                        available = False
                        break
                if not available:
                    continue
                if after_playback:
                    safety = self._read_runtime_safety()
                    if safety is None or not safety.safe:
                        self._pause_for_safety(
                            safety.pause_reason if safety is not None else "state_check_failed"
                        )
                        continue
                self._pending_confirmation_source = "voice"
                self._cloud_recording = command.payload.get("_user_recording") is True
                self._cloud_capture_generation = self._asr_epoch
                self._semantic_capture_generation = self._semantic_epoch
                break
            if command.command_type == "abort":
                raise EngineAbort("操作已取消")
            if command.command_type == "shutdown":
                raise RuntimeError("引擎已停止")

        if not self.running:
            raise RuntimeError("引擎已停止")

        audio_chunks: queue.Queue[Any] = queue.Queue()
        import numpy as np

        last_audio_level_emit = [0.0]

        def callback(indata: Any, frames: int, time_info: object, status: Any) -> None:
            if status:
                emit_event("recording_status", message=str(status))
            audio_chunks.put(indata.copy())
            now = time.monotonic()
            if now - last_audio_level_emit[0] >= 0.06:
                emit_event(
                    "audio_level",
                    level=round(microphone_level(indata), 3),
                )
                bass, mid, high = microphone_spectrum(indata)
                emit_event(
                    "audio_spectrum",
                    bass=round(bass, 3),
                    mid=round(mid, 3),
                    high=round(high, 3),
                )
                last_audio_level_emit[0] = now

        device = main.resolve_input_device(query_devices=main.sd.query_devices)
        stream_options = {
            "samplerate": main.SAMPLE_RATE,
            "channels": main.CHANNELS,
            "dtype": "int16",
            "callback": callback,
        }
        if device.index is not None:
            stream_options["device"] = device.index

        # 即使用户立即恢复，也必须丢弃暂停前的录音，不能转写旧音频。
        def require_current_capture() -> None:
            if capture_pause_epoch != self._capture_pause_epoch:
                raise EngineAbort("麦克风已暂停，本段录音已丢弃")

        def require_safe_capture() -> None:
            require_current_capture()
            safety = self._read_runtime_safety()
            if safety is None or not safety.safe:
                reason = safety.pause_reason if safety is not None else "state_check_failed"
                raise RuntimeSafetyPause(reason)
            require_current_capture()

        # 设备解析和队列等待可能跨越锁屏或安全输入，开流前再查。
        require_safe_capture()
        capture_started = False
        try:
            with main.sd.InputStream(**stream_options):
                capture_started = True
                emit_event(
                    "recording", active=True,
                    continues_plan=self._session_state.pending_orchestration is not None,
                )
                emit_event("state", value="listening")
                emit_event("audio_level", level=0.0)
                emit_event("audio_spectrum", bass=0.0, mid=0.0, high=0.0)
                next_safety_check = time.monotonic() + 0.25
                while self.running:
                    require_current_capture()
                    if time.monotonic() >= next_safety_check:
                        safety = self._read_runtime_safety()
                        if safety is None or not safety.safe:
                            reason = (
                                safety.pause_reason
                                if safety is not None
                                else "state_check_failed"
                            )
                            raise RuntimeSafetyPause(reason)
                        next_safety_check = time.monotonic() + 0.25
                    try:
                        command = self.commands.get(timeout=0.1)
                    except queue.Empty:
                        continue
                    require_current_capture()
                    if command.command_type in {"confirm_execution", "cancel_confirmation"}:
                        if self._use_gui_confirmation(command):
                            return output_path
                        continue
                    if command.command_type in {"stop_recording", "shutdown"}:
                        break
                    if command.command_type == "abort":
                        raise EngineAbort("录音已取消")
        finally:
            if capture_started:
                emit_event("recording", active=False)
                emit_event("audio_level", level=0.0)
                emit_event("audio_spectrum", bass=0.0, mid=0.0, high=0.0)

        chunks: list[Any] = []
        while True:
            try:
                chunks.append(audio_chunks.get_nowait())
            except queue.Empty:
                break
        if not chunks:
            raise RuntimeError("没有收到麦克风音频数据")

        import wave

        audio = np.concatenate(chunks, axis=0)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        # 快速停止可能早于首次录音轮询；不把已受保护的片段写给转写。
        require_safe_capture()
        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(main.CHANNELS)
            wav_file.setsampwidth(2)
            wav_file.setframerate(main.SAMPLE_RATE)
            wav_file.writeframes(audio.tobytes())
        require_current_capture()
        recording_seconds = len(audio) / main.SAMPLE_RATE
        self._recording_ms = round(recording_seconds * 1000, 3)
        emit_event("recording_complete", duration=recording_seconds)
        return output_path

    def _emit_asr_settings(self, code: str | None = None) -> None:
        emit_event("asr_settings", value=self._asr_settings.mode,
                   text=self._asr_settings.model, token=self._asr_settings.profile, code=code, active=self._asr_probe_running)

    def _dispatch_asr_settings(self, command: EngineCommand) -> bool:
        if command.command_type == "get_asr_settings":
            self._emit_asr_settings()
            return True
        if command.command_type == "discover_asr_models":
            self._asr_catalog = None
            self._asr_catalog_id = command.request_id
            endpoint, key = command.payload.get("endpoint"), command.payload.get("apiKey")
            error = models_gateway.connection_error(endpoint, key)
            if not command.request_id or error:
                emit_event("asr_catalog", id=command.request_id, code=error or "configuration")
            elif blocked := self._asr_settings_block(catalog=True):
                emit_event("asr_catalog", id=command.request_id, code=blocked)
            else:
                threading.Thread(target=self._finish_asr_discovery,
                    args=(command.request_id, (endpoint, key)), daemon=True).start()
            return True
        if command.command_type == "discard_asr_catalog":
            catalog = command.payload.get("token")
            if catalog and catalog == self._asr_catalog_id:
                self._asr_catalog_id = None
                self._asr_catalog = None
                if self._asr_probe_running:
                    self._asr_epoch += 1
            return True
        if command.command_type == "restore_asr_connection":
            profile = command.payload.get("token")
            endpoint, key = command.payload.get("endpoint"), command.payload.get("apiKey")
            if models_gateway.valid_profile(profile) and profile == self._asr_settings.profile:
                if models_gateway.valid_connection(endpoint, key):
                    self._asr_connection = (profile, (endpoint, key))
                else:
                    self._emit_asr_settings("keychain")
            return True

        mode, model = command.payload.get("text"), command.payload.get("token")
        profile = command.payload.get("profile", "")
        if mode == "offline":
            profile = self._asr_settings.profile
        if not models_gateway.valid_settings(mode, model, profile):
            self._emit_asr_settings("configuration")
            return True
        settings = models_gateway.Settings(mode, model, profile)
        if mode == "offline":
            self._asr_epoch += 1
            self._asr_catalog_id = None
            self._asr_catalog = None
            self._asr_settings = settings  # 即使落盘失败，本进程也立即停止上传。
            try:
                models_gateway.write_settings(self._asr_settings_path, settings)
            except OSError:
                self._emit_asr_settings("storage")
            else:
                self._emit_asr_settings("applied")
            return True
        if self._asr_probe_running:
            self._emit_asr_settings("testing")
            return True
        if blocked := self._asr_settings_block():
            self._emit_asr_settings(blocked)
            return True
        connection = None
        catalog = self._asr_catalog
        if catalog and command.payload.get("catalog") == self._asr_catalog_id and model in catalog[1]:
            connection = catalog[0]
        if not profile or connection is None:
            self._emit_asr_settings("configuration")
            return True
        self._asr_epoch += 1
        self._asr_probe_running = True
        self._emit_asr_settings("testing")
        threading.Thread(target=self._finish_asr_probe, args=(settings, self._asr_epoch, connection),
                         daemon=True).start()
        return True

    def _finish_asr_discovery(self, request_id: str, connection: tuple[str, str]) -> None:
        def current() -> bool:
            return request_id == self._asr_catalog_id

        if not current():
            return
        try:
            if blocked := self._asr_settings_block(catalog=True):
                raise models_gateway.CloudASRError(blocked)
            if not current():
                return
            models, code = models_gateway.discover_models(*connection, may_request=current)
        except models_gateway.CloudASRError as exc:
            models, code = [], str(exc)
        with self._dispatch_lock:
            if request_id != self._asr_catalog_id:
                return
            if models:
                self._asr_catalog = (connection, models)
            emit_event("asr_catalog", id=request_id, code=code, models=models)

    def _asr_settings_block(self, *, catalog: bool = False) -> str | None:
        # 手动 GET 仅查询目录，不读取按键或开启麦克风。密钥框本身会触发安全输入。
        if not self.running:
            return "unavailable"
        state = self._read_runtime_safety()
        if state is None:
            return "state_check_failed"
        if state.screen_locked is True:
            return "screen_locked"
        if self._system_state.stop_reason or self._safety_pause_reason not in {None, "secure_input"}:
            return "asr_session_paused"
        if state.screen_locked is None:
            return "screen_lock_unknown"
        if state.secure_input and not catalog:
            return "secure_input"
        return None

    def _cloud_asr_safe(self) -> bool:
        state = self._read_runtime_safety()
        return self.running and state is not None and state.safe and self._safety_pause_reason is None

    def _cloud_transcribe(self, path: Path, model: str, *, synthetic: bool = False,
                          may_send: Callable[[], bool] | None = None) -> str:
        if self._asr_settings.profile:
            if not self._asr_connection or self._asr_connection[0] != self._asr_settings.profile:
                raise models_gateway.CloudASRError("keychain")
            return models_gateway.transcribe_cloud(path, model, *self._asr_connection[1], synthetic=synthetic, may_send=may_send)
        try:
            values = models_gateway.credentials(main.ENV_PATH)
        except (OSError, UnicodeError):
            raise models_gateway.CloudASRError("configuration") from None
        return models_gateway.transcribe_cloud(path, model, *values, synthetic=synthetic, may_send=may_send)

    def _test_cloud_asr(self, model: str, epoch: int, connection: tuple[str, str] | None = None) -> bool:
        # 不录麦克风；只上传固定的本机合成短句，且测试结果不进入指令系统。
        if epoch != self._asr_epoch:
            return False
        with tempfile.TemporaryDirectory(prefix="dasheng-asr-demo-") as directory:
            source = Path(directory) / "sample.aiff"
            audio = Path(directory) / "sample.wav"
            try:
                for command in (
                    ["/usr/bin/say", "-v", main.SAY_VOICE, "-o", str(source), "大圣语音识别测试"],
                    ["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(source), str(audio)],
                ):
                    subprocess.run(command, check=True, capture_output=True, timeout=8)
            except (OSError, subprocess.SubprocessError):
                raise models_gateway.CloudASRError("sample") from None
            if epoch != self._asr_epoch:
                return False
            if blocked := self._asr_settings_block():
                raise models_gateway.CloudASRError(blocked)
            if epoch != self._asr_epoch:
                return False

            def may_send() -> bool:
                return (epoch == self._asr_epoch
                        and self._asr_settings_block() is None
                        and epoch == self._asr_epoch)

            if connection is not None:
                return bool(models_gateway.transcribe_cloud(
                    audio, model, *connection, synthetic=True, may_send=may_send,
                ).strip())
            return bool(self._cloud_transcribe(audio, model, synthetic=True, may_send=may_send).strip())

    def _finish_asr_probe(self, settings: models_gateway.Settings, epoch: int,
                          connection: tuple[str, str] | None = None) -> None:
        try:
            tested = (self._test_cloud_asr(settings.model, epoch, connection) if connection
                      else self._test_cloud_asr(settings.model, epoch))
            code = "applied" if tested else "unavailable"
        except models_gateway.CloudASRError as exc:
            code = str(exc)
        with self._dispatch_lock:
            self._asr_probe_running = False
            if epoch != self._asr_epoch:
                self._emit_asr_settings()
                return
            if code == "applied":
                if blocked := self._asr_settings_block():
                    code = blocked
                else:
                    try:
                        models_gateway.write_settings(self._asr_settings_path, settings)
                    except OSError:
                        code = "storage"
                    else:
                        self._asr_settings = settings
                        if settings.profile and connection is not None:
                            self._asr_connection = (settings.profile, connection)
                        self._asr_epoch += 1
            self._emit_asr_settings(code)

    def _voice_command_disposition(self, text: str) -> models_gateway.CommandDisposition:
        disposition = models_gateway.CommandDisposition
        if not text.strip():
            return disposition.NO_MATCH
        # 这些现有本地入口不全在 Top 50 意图库中；判断阶段不能执行它们。
        if text.strip("。！？，.!?, ") in {"继续任务", "取消暂停任务"}:
            return disposition.LOCAL
        correction = main.correct_command_text(text)
        # 最终入口先采用可靠转写修正，才查手工别名；原始错词不得抢先改写复识判定。
        alias_input = correction.canonical_text if correction.confidence in {"exact", "high"} else text
        try:
            alias = main.resolve_alias(alias_input)
        except main.AliasError:
            alias = None
        if alias is not None:
            text = alias
        classified = models_gateway.command_disposition(text)
        if classified is disposition.LOCAL and main.is_detail_followup(text):
            # 复识仅修复控制转写，不允许自行发起使用历史上下文的文字问答。
            return disposition.LOCAL_INPUT
        if classified is not disposition.NO_MATCH:
            return classified
        if main.is_local_app_alias_input(text):
            return disposition.LOCAL_INPUT
        if (not text.rstrip().endswith(("?", "？"))
                and main.session_command_action(text) in {"mute", "unmute", "repeat"}):
            return disposition.LOCAL_INPUT
        read = main.read_aloud_action(text)
        if read in {"clipboard", "previous"} or (
            read in {"all", "cancel"} and self._session_state.pending_read_text is not None
        ):
            return disposition.LOCAL
        return disposition.NO_MATCH

    def _emit_semantic_settings(self, code: str | None = None, *, request_id: str | None = None) -> None:
        settings = self._semantic_settings
        emit_event("semantic_settings", id=request_id, value="enabled" if settings.enabled else "disabled",
                   text=settings.model, token=settings.profile, endpoint=settings.endpoint,
                   thinking=settings.thinking, thinking_control=settings.thinking_control,
                   active=self._semantic_probe == self._semantic_epoch, code=code)

    def _disable_semantic(self) -> bool:
        self._invalidate_semantic()
        self._semantic_connection = None
        self._semantic_settings = replace(self._semantic_settings, enabled=False)
        try:
            models_gateway.write_semantic_settings(self._semantic_settings_path, self._semantic_settings)
        except OSError:
            return False
        return True

    def _dispatch_semantic_settings(self, command: EngineCommand) -> bool:
        op = command.command_type
        payload = command.payload
        if op == "get_semantic_settings":
            self._emit_semantic_settings()
        elif op == "restore_semantic_connection":
            profile, endpoint = payload.get("token"), payload.get("endpoint")
            key = payload.get("apiKey")
            settings = self._semantic_settings
            if (settings.enabled and payload.get("value") is True and profile == settings.profile
                    and endpoint == settings.endpoint and models_gateway.valid_connection(endpoint, key)):
                connection = (profile, (endpoint, key))
                if connection != self._semantic_connection:
                    # 恢复仅校验已保存的精确授权。换凭据必须先走新的目录和合成样句。
                    if self._semantic_connection is not None:
                        self._emit_semantic_settings("configuration")
                        return True
                    self._invalidate_semantic()
                    self._semantic_connection = connection
                self._emit_semantic_settings("restored")
        elif op == "discard_semantic_catalog":
            if payload.get("token") and payload["token"] == self._semantic_catalog_id:
                self._semantic_catalog_id = None
                self._semantic_catalog = None
                if self._semantic_probe == self._semantic_epoch:
                    self._invalidate_semantic()
                    self._emit_semantic_settings("discarded")
        elif op == "discover_semantic_models":
            self._semantic_catalog = None
            self._semantic_catalog_id = command.request_id
            endpoint, key = payload.get("endpoint"), payload.get("apiKey")
            error = models_gateway.connection_error(endpoint, key)
            if not command.request_id or error:
                emit_event("semantic_catalog", id=command.request_id, code=error or "configuration")
            elif blocked := self._asr_settings_block(catalog=True):
                emit_event("semantic_catalog", id=command.request_id, code=blocked)
            else:
                threading.Thread(target=self._finish_semantic_discovery,
                                 args=(command.request_id, (models_gateway.provider_base_url(endpoint), key)),
                                 daemon=True).start()
        elif payload.get("value") is False:
            self._semantic_catalog_id = None
            self._semantic_catalog = None
            self._emit_semantic_settings("applied" if self._disable_semantic() else "storage",
                                         request_id=command.request_id)
        else:
            if payload.get("value") is not True:
                self._emit_semantic_settings("configuration")
                return True
            # 更换是收回旧同意；即使新目标配置无效或屏幕正锁定，也不能留下旧授权。
            persisted = self._disable_semantic()
            emit_event("semantic_consent_ack", id=command.request_id, value="retired")
            if not persisted:
                self._emit_semantic_settings("storage")
                return True
            if self._semantic_probe is not None:
                self._emit_semantic_settings("discarded")
                return True
            catalog = self._semantic_catalog
            model, profile = payload.get("token"), payload.get("profile")
            if (payload.get("consent") is not True
                    or payload.get("noTraining") is not True or not catalog
                    or payload.get("catalog") != self._semantic_catalog_id or model not in catalog[1]
                    or not models_gateway.valid_profile(profile) or profile == self._semantic_settings.profile):
                self._emit_semantic_settings("configuration")
                return True
            connection = catalog[0]
            settings = models_gateway.SemanticSettings(
                True, model, profile, payload.get("thinking"), payload.get("thinkingControl"), connection[0],
            )
            if not models_gateway.valid_semantic_settings(settings):
                self._emit_semantic_settings(
                    "thinking_unsupported" if settings.thinking is False and settings.thinking_control == "provider_default"
                    else "configuration"
                )
                return True
            if blocked := self._asr_settings_block():
                self._emit_semantic_settings(blocked)
                return True
            # 新配置只在样句严格通过后保存。
            self._semantic_probe = self._semantic_epoch
            self._emit_semantic_settings("testing")
            threading.Thread(target=self._finish_semantic_probe,
                             args=(settings, connection, self._semantic_epoch, self._semantic_catalog_id),
                             daemon=True).start()
        return True

    def _finish_semantic_discovery(self, request_id: str, connection: tuple[str, str]) -> None:
        def current() -> bool:
            return (request_id == self._semantic_catalog_id and self._asr_settings_block(catalog=True) is None
                    and request_id == self._semantic_catalog_id)

        if not current():
            return
        try:
            models, code = models_gateway.discover_models(*connection, may_request=current)
        except models_gateway.CloudASRError as exc:
            models, code = [], str(exc)
        with self._dispatch_lock:
            if request_id != self._semantic_catalog_id:
                return
            if models and current():
                self._semantic_catalog = (connection, models)
            elif models:
                models, code = [], "discarded"
            emit_event("semantic_catalog", id=request_id, code=code, models=models)

    def _finish_semantic_probe(self, settings: models_gateway.SemanticSettings,
                               connection: tuple[str, str], epoch: int, catalog_id: str | None) -> None:
        def current() -> bool:
            return (epoch == self._semantic_epoch and catalog_id == self._semantic_catalog_id
                    and self._asr_settings_block() is None and epoch == self._semantic_epoch
                    and catalog_id == self._semantic_catalog_id)

        try:
            match = models_gateway.propose_semantic_intent(
                models_gateway.SEMANTIC_PROBE_TEXT, settings.model, *connection,
                thinking=settings.thinking, thinking_control=settings.thinking_control,
                may_send=current, synthetic=True,
            )
            code = "applied" if match else "invalid_response"
        except models_gateway.CloudASRError as exc:
            code = str(exc)
        except Exception:
            code = "invalid_response"  # 不泄露密钥、地址或服务端回显。
        with self._dispatch_lock:
            self._semantic_probe = None
            if not current():
                if epoch == self._semantic_epoch:
                    self._emit_semantic_settings("discarded")
                return
            if code == "applied":
                try:
                    models_gateway.write_semantic_settings(self._semantic_settings_path, settings)
                except OSError:
                    code = "storage"
                else:
                    self._semantic_settings = settings
                    self._semantic_connection = (settings.profile, connection)
                    self._invalidate_semantic()
            self._emit_semantic_settings(code)

    def _invalidate_semantic(self) -> None:
        self._semantic_epoch += 1
        if self._semantic_inflight is not None:
            self._semantic_inflight.set()

    def _semantic_current(self, settings: models_gateway.SemanticSettings,
                          connection: tuple[str, tuple[str, str]] | None, epoch: int | None, *,
                          confirming: bool = False) -> bool:
        state = self._session_state

        def still_current() -> bool:
            active_input = self._cloud_recording or (confirming and state.confirmation_source == "terminal"
                                                     and not state.app_alias_text_replayed)
            return (self.running and active_input and epoch == self._semantic_epoch
                    and self._cloud_capture_generation == self._asr_epoch
                    and settings.enabled and self._semantic_settings == settings
                    and connection is not None and connection == self._semantic_connection
                    and connection[0] == settings.profile and connection[1][0] == settings.endpoint
                    and not state.dictation_mode and state.pending_orchestration is None
                    and state.deferred_orchestration is None and state.pending_read_text is None
                    and state.pending_app_alias is None and time.monotonic() >= self._paused_until
                    and self._text_abort_epoch == self._active_text_turn_epoch)

        return still_current() and self._cloud_asr_safe() and still_current()

    def _semantic_voice_proposal(self, text: str, settings: models_gateway.SemanticSettings,
                                 connection: tuple[str, tuple[str, str]], epoch: int | None
                                 ) -> main.PendingSemanticIntent | None:
        timeout = models_gateway.SEMANTIC_TIMEOUT
        deadline = time.monotonic() + timeout
        finished = threading.Event()
        results: list[tuple[Any, str]] = []

        def current() -> bool:
            return time.monotonic() < deadline and self._semantic_current(settings, connection, epoch)

        def worker() -> None:
            match, code = None, "no_match"
            try:
                match = models_gateway.propose_semantic_intent(
                    text, settings.model, *connection[1], thinking=settings.thinking,
                    thinking_control=settings.thinking_control, may_send=current,
                )
            except models_gateway.CloudASRError as exc:
                code = str(exc)
            except Exception:
                code = "invalid_response"  # 不把 HTTP 文本、URL 或凭据交给通用错误日志。
            finally:
                results.append((match, code))
                with self._dispatch_lock:
                    self._semantic_inflight = None
                finished.set()

        with self._dispatch_lock:
            if self._semantic_inflight is not None or not current():
                return None
            self._semantic_inflight = finished
            threading.Thread(target=worker, name="dasheng-semantic", daemon=True).start()
        # 超时/取消不排队，不加入旧 HTTP 线程。悬挂线程最多一个，并且不能提交执行。
        if not finished.wait(timeout) or not current() or not results:
            emit_event("semantic_route", code="discarded", active=False)
            return None
        match, code = results[0]
        emit_event("semantic_route", code="proposal" if match is not None else code, active=match is not None)
        if match is None:
            return None

        # 网络截止时间仅约束取回候选；本地确认另用既有确认时限及原授权代际。
        confirm_until = time.monotonic() + main.confirmation_timeout_seconds()
        capture_epoch = self._asr_epoch

        def check_current() -> None:
            state = self._session_state
            if (time.monotonic() >= confirm_until or capture_epoch != self._asr_epoch
                    or state.app_alias_text_replayed or not self._semantic_current(settings, connection, epoch,
                                                                                   confirming=True)
                    or capture_epoch != self._asr_epoch or time.monotonic() >= confirm_until):
                raise TextTurnCancelled()

        slot, commands = models_gateway.SEMANTIC_COMMANDS[match.intent]
        return main.PendingSemanticIntent(text, match, commands[match.slots[slot]], check_current, confirm_until)

    def _route_asr(self, path: Path, model_path: Path, *, preserve_format: bool = False) -> str:
        state = self._session_state

        def local() -> str:
            try:
                if preserve_format and state.dictation_mode and (
                    state.pending_orchestration is None or state.pending_orchestration.pending_kind != "confirm"
                ):
                    return _original_transcribe_audio(path, model_path=model_path, preserve_format=True)
                return _original_transcribe_audio(path, model_path=model_path)
            except main.UnclearSpeech:
                return ""

        self._command_audio = True
        settings = self._asr_settings
        epoch = self._cloud_capture_generation
        # 听写和待确认本地处理，但也必须遵守该次采集的取消代际。
        if (state.dictation_mode or state.pending_orchestration is not None or state.pending_app_alias is not None
                or state.semantic_offer is not None):
            text = local()
            with self._dispatch_lock:
                if epoch != self._asr_epoch:
                    raise EngineAbort("语音转写已取消")
                emit_event("asr_route", mode=settings.mode, route="local" if text else "failed")
            return text
        connection = self._asr_connection
        attempted = False
        semantic = self._semantic_settings
        semantic_connection = self._semantic_connection
        semantic_epoch = self._semantic_capture_generation

        def take_semantic(text: str) -> bool:
            return (models_gateway.semantic_text_eligible(text)
                    and not main.correct_command_text(text).requires_confirmation
                    and self._semantic_current(semantic, semantic_connection, semantic_epoch))

        def may_upload() -> bool:
            return (self._cloud_recording and epoch == self._asr_epoch
                    and (not settings.profile or connection is not None)
                    and not state.dictation_mode and state.pending_orchestration is None
                    and state.deferred_orchestration is None and state.pending_read_text is None
                    and self._cloud_asr_safe() and epoch == self._asr_epoch
                    and self._asr_settings == settings and self._asr_connection == connection)

        def cloud(clip: Path) -> str:
            nonlocal attempted
            if not may_upload():
                raise models_gateway.CloudASRError("unavailable")
            attempted = True
            return self._cloud_transcribe(clip, settings.model, may_send=may_upload)

        try:
            result = models_gateway.route(path, mode=settings.mode, local=local, cloud=cloud,
                                          may_upload=may_upload, classify=self._voice_command_disposition,
                                          take_semantic=take_semantic)
        except Exception:
            emit_event("asr_route", mode=settings.mode, route="failed")
            raise
        if epoch != self._asr_epoch or (attempted and not may_upload()):
            raise EngineAbort("语音转写已取消")
        route = (
            "local" if result.protected and not attempted else
            "failed" if not result.text else
            "local_fallback" if attempted and result.notice else
            "cloud" if attempted else "local"
        )
        emit_event("asr_route", mode=settings.mode, route=route)
        if result.notice and result.notice != "unrecognized":
            with self._dispatch_lock:
                if result.notice == "quota" and epoch == self._asr_epoch:
                    self._dispatch_asr_settings(EngineCommand(
                        "configure_asr", None, {"text": "offline", "token": settings.model},
                    ))
                self._emit_asr_settings(result.notice)
                emit_event("asr_fallback", code=result.notice, active=bool(result.text))
        if result.semantic_pending and semantic_connection is not None:
            self._current_history_eligible = False
            state.pending_semantic = self._semantic_voice_proposal(
                result.text, semantic, semantic_connection, semantic_epoch,
            )
            if state.pending_semantic is None:
                raise main.UnclearSpeech(main.REPEAT_COMMAND_PROMPT)
        if not result.text:
            raise main.UnclearSpeech(main.REPEAT_COMMAND_PROMPT)
        return result.text

    def _transcribe_audio(
        self,
        audio_path: Path,
        *,
        model_path: Path | None = None,
        preserve_format: bool = False,
    ) -> str:
        if self._session_state.dictation_mode:
            # 口述隐私看本轮模式，不看正文最终被分到哪个意图。
            self._current_history_eligible = False
        emit_event("transcribing", active=True)
        emit_event("state", value="thinking")
        try:
            if self._pending_text is not None:
                transcript = self._pending_text
                self._pending_text = None
            else:
                started = time.monotonic()
                transcript = self._route_asr(
                    audio_path, model_path or main.MODEL_PATH, preserve_format=preserve_format,
                )
                self._asr_ms = round((time.monotonic() - started) * 1000, 3)
            self._transcript_ready_at = time.monotonic()
        finally:
            emit_event("transcribing", active=False)
        emit_event(
            "transcript", text=transcript, final=True,
            continues_plan=self._session_state.pending_orchestration is not None,
        )
        self._current_transcript = transcript
        self._session_state.app_alias_text_replayed = self._pending_alias_replay
        self._pending_alias_replay = False
        self._session_state.confirmation_source = (
            self._pending_confirmation_source
        )
        self._active_confirmation_source = self._pending_confirmation_source
        self._session_state.confirmation_token = (
            self._pending_confirmation_token
        )
        self._session_state.confirmation_step_index = (
            self._pending_confirmation_step_index
        )
        self._pending_confirmation_source = "voice"
        self._pending_confirmation_token = None
        self._pending_confirmation_step_index = None
        return transcript

    def _publish_reply(self, text: str, *, display_only: bool = False) -> None:
        if self._transcript_ready_at is not None and self._reply_ready_ms is None:
            self._reply_ready_ms = round((time.monotonic() - self._transcript_ready_at) * 1000, 3)
        if not display_only:
            self._current_reply = text
        emit_event("assistant_reply", text=text)

    def _present_screen_context_result(self, result: ScreenContextResult, state: main.SessionState) -> None:
        text = result.message or result.speech_text
        if text is not None:
            # 瞬时 HUD 事件与 turn_completed 历史回执分开，不把屏幕正文复制进去。
            self._publish_reply(text, display_only=True)
        _original_present_screen_context_result(result, state, terminal_output=False)

    def _respond(
        self,
        text: str,
        state: main.SessionState,
        *,
        speaking_label: str,
        remember: bool = True,
    ) -> None:
        private = state.private_app_alias_reply
        if private:
            self._current_history_eligible = False
        self._publish_reply(text, display_only=private)
        with self._dispatch_lock:
            offer = state.pending_app_alias if private else None
            if offer is not None and not self._turn_was_aborted():
                self._confirmation_speech_stop = threading.Event()
                emit_event(
                    "confirmation_required", index=main.APP_ALIAS_CONFIRMATION_INDEX, risk="R1",
                    token=offer.token, message=text + " 可点确认，也可说「是的」。",
                    timeout_seconds=round(max(0.0, offer.expires_at - main.monotonic_app_alias_time()), 3),
                )
        try:
            _original_respond(
                text,
                state,
                speaking_label=speaking_label,
                remember=remember,
            )
        finally:
            if offer is not None:
                self._confirmation_speech_stop = None

    def _close_app_alias_card(self, offer: main.AppAliasOffer) -> None:
        if self._confirmation_speech_stop is not None:
            self._confirmation_speech_stop.set()
        emit_event("app_alias_confirmation_closed", token=offer.token)

    @staticmethod
    def _emit_plan(
        plan: TaskPlan,
        *,
        label: str,
        waiting: bool = False,
        pending_kind: str | None = None,
        pending_step_index: int | None = None,
    ) -> None:
        emit_event(
            "plan",
            label=label,
            steps=[
                {"index": step.index, "description": step.description, "risk": step.risk}
                for step in plan.steps
            ],
            waiting=waiting,
            pending_kind=pending_kind,
            pending_step_index=pending_step_index,
        )

    def _present_plan_started(self, plan: TaskPlan) -> None:
        with self._dispatch_lock:
            if not self._turn_was_aborted():
                self._emit_plan(plan, label="命中多步编排")

    def _present_orchestration(
        self,
        progress: main.OrchestrationProgress,
        state: main.SessionState,
        *,
        label: str,
    ) -> None:
        with self._dispatch_lock:
            if self._turn_was_aborted():
                # 已分派动作的回执由执行器单独交付；旧编排不能再发布整轮结果或确认卡。
                emit_event("plan_stopped")
                raise EngineAbort("操作已取消")
            pending = progress.session
            if (main.locked_plan_can_run_locally is not None
                    and pending is not None and pending.pending_kind == "confirm"
                    and (blocked := main.runtime_safety_block_reason())):
                progress = park_locked_plan(pending, blocked)
            if progress.contains_screen_text:
                self._current_history_eligible = False
            self._publish_reply(progress.message)
            if progress.safety_block_reason is not None:
                self._pause_for_safety(progress.safety_block_reason)
            main.store_orchestration_progress(progress, state)
            session = progress.session
            if session is not None and session.pending_kind == "confirm":
                self._confirmation_speech_stop = threading.Event()
            if session is not None:
                self._emit_plan(
                    session.plan,
                    label=label,
                    waiting=progress.waiting,
                    pending_kind=session.pending_kind,
                    pending_step_index=session.pending_step_index,
                )
                if session.pending_kind == "confirm":
                    if session.pending_step_index is not None:
                        step = session.plan.steps[session.pending_step_index - 1]
                        if step.risk in {"R2", "R3"}:
                            self._risk_audit_ids[step.index] = risk_audit.new_audit_id()
                            self._risk_audit_contexts.pop(step.index, None)
                            self._risk_context(step, session)
                            self._append_risk_audit(
                                step,
                                session,
                                event="confirmation_requested",
                                source="pending",
                                status="waiting_confirmation",
                                result="待产品负责人确认",
                            )
                    remaining = max(
                        0.0,
                        session.confirmation_deadline - time.monotonic()
                        if session.confirmation_deadline is not None
                        else 0.0,
                    )
                    self._emit_confirmation_required(session, remaining)
            elif not progress.success:
                emit_event("plan_stopped")
            record = state.last_undo
            now_ns = (_hud_undo_uptime_ns()
                      if record is not None and progress.safety_block_reason is None else None)
            if record is not None and now_ns is not None:
                self._hud_undo_deadline_ns = now_ns + HUD_UNDO_WINDOW_NS
                emit_event(
                    "undo_available", label=record.label, token=record.hud_token,
                    undo_deadline_uptime_ns=self._hud_undo_deadline_ns,
                )
            else:
                self._hud_undo_deadline_ns = None
                emit_event("undo_unavailable")
        try:
            _original_present_orchestration(progress, state, label=label, state_is_current=True)
        finally:
            self._confirmation_speech_stop = None

    @staticmethod
    def _emit_confirmation_required(session: Any, remaining: float) -> None:
        if session.pending_step_index is None:
            return
        step = session.plan.steps[session.pending_step_index - 1]
        emit_event(
            "confirmation_required",
            index=session.pending_step_index,
            risk=step.risk,
            token=session.confirmation_token,
            summary=render_confirmation_summary(step, session.completed),
            timeout_seconds=round(max(0.0, remaining), 3),
            message=(
                f"{step.description}，风险 {step.risk}；"
                f"{render_confirmation_summary(step, session.completed)}。"
                "请在倒计时结束前点击下方“确认执行”或“取消任务”。"
            ),
        )

    def _speak_text(self, text: str, **kwargs: Any) -> None:
        if self._quiet_gui_cancel:
            return
        with self._dispatch_lock:
            if self._listener_release_unconfirmed or self._system_state.stop_reason is not None or (
                main.locked_plan_can_run_locally is not None and main.runtime_safety_block_reason() is not None
            ):
                return
            stop = self._confirmation_speech_stop or threading.Event()
            self._playback_stop = stop
            self._playback_recheck_until = 0.0
            capture_epoch = self._capture_pause_epoch
            confirmation_prompt = (self._confirmation_speech_stop is not None
                                   and self._session_state.pending_orchestration is not None)
        listener_started = False

        def mark_listener_started() -> None:
            nonlocal listener_started
            listener_started = True

        kwargs["stop_requested"] = stop.is_set
        kwargs["on_listener_started"] = mark_listener_started
        emit_event("state", value="speaking")
        interrupted = False
        completed = False
        try:
            if self.speech_enabled:
                speak = self._speech_backend if self._speech_backend is not None else _original_speak_text
                interrupted = speak(
                    text,
                    barge_in_helper=barge_in.BARGE_IN_HELPER,
                    rate=self._speech_rate,
                    **kwargs,
                ) is True
                completed = True
        except barge_in.BargeInError as exc:
            if exc.code != "RELEASE_UNCONFIRMED":
                raise
            with self._dispatch_lock:
                self._listener_release_unconfirmed = True
                emit_event("microphone_unavailable", code="listener_release_unconfirmed")
                emit_event("state", value="paused")
            return
        finally:
            with self._dispatch_lock:
                self._playback_stop = None
                # 播报的旧收尾不能盖掉已经发布的暂停或锁定状态。
                if (self._system_state.stop_reason is None
                        and self._safety_pause_reason is None
                        and not self._listener_release_unconfirmed
                        and time.monotonic() >= self._paused_until):
                    if (listener_started and completed and not interrupted and not stop.is_set()
                            and not confirmation_prompt and capture_epoch == self._capture_pause_epoch):
                        self._playback_recheck_until = time.monotonic() + MICROPHONE_HANDOFF_SECONDS
                    emit_event("state", value="idle")

        with self._dispatch_lock:
            if not interrupted or stop.is_set():
                return
            session = self._session_state.pending_orchestration
            if (
                session is not None
                and session.pending_kind == "confirm"
                and session.pending_step_index is not None
                and 1 <= session.pending_step_index <= len(session.plan.steps)
            ):
                step = session.plan.steps[session.pending_step_index - 1]
                token = session.confirmation_token
                self._session_state.pending_orchestration = None
                emit_event(
                    "confirmation_cancelled",
                    index=step.index,
                    token=token,
                    message="播报已打断，待确认任务和原倒计时已取消",
                )
                if token:
                    emit_event("plan_stopped", token=token)
        # “停”只结束朗读；随后走本机麦克风交接，不把该词当成确认或授权。
        self._dispatch(EngineCommand("start_recording", None, {}), after_playback=True)

    def _match_intent(
        self,
        text: str,
        context: dict[str, object] | None = None,
    ) -> Any:
        match = _original_match_intent(text, context)
        if match is not None:
            if uses_explicit_screen_selection(match):
                self._current_history_eligible = False
            self._current_intent = {
                "intent": match.intent,
                "rid": match.rid,
                "risk": match.risk,
                "path": match.path,
            }
            emit_event("intent", intent=self._current_intent)
        return match

    def _quiesce_before_lock(self, step: Any) -> None:
        if not is_r3_lock(step):
            return
        # 先与设置/指令通道串行收口，再发出锁屏。失败也不能用系统状态猜测后自动恢复。
        self._cancel_asr_prewarm()
        with self._dispatch_lock:
            self._system_state.request_lock()
            self._discard_pending_commands()

    def _discard_pending_commands(self) -> None:
        # 调用方持有 _dispatch_lock；不保留锁屏前的指令或确认。
        self._playback_recheck_until = 0.0
        self._pending_text = None
        self._pending_alias_replay = False
        self._pending_confirmation_source = "voice"
        self._pending_confirmation_token = None
        self._pending_confirmation_step_index = None
        self._session_state.pending_orchestration = None
        self._session_state.take_app_alias_offer()
        self._session_state.semantic_offer = None
        self._session_state.last_undo = None
        for stop in (self._confirmation_speech_stop, self._playback_stop):
            if stop is not None:
                stop.set()
        while True:
            try:
                self.commands.get_nowait()
            except queue.Empty:
                break

    def _existing_action_executor(
        self, *, check_safety: Callable[[], str | None] | None = None,
    ) -> Any:
        return EventingExecutor(
            _original_existing_action_executor(check_safety=check_safety),
            audit_context=lambda step: self._risk_context(step),
            before_action=self._quiesce_before_lock,
            plan_cancelled=self._turn_was_aborted,
        )

    def _orchestration_executor(self, session: Any) -> Any:
        executor = _original_orchestration_executor(session)
        # 主流程的工厂已被适配；续跑换用会话审计上下文，而不是叠两层。
        if isinstance(executor, EventingExecutor):
            executor = executor.inner
        return EventingExecutor(
            executor,
            audit_context=lambda step: self._risk_context(step, session),
            before_action=self._quiesce_before_lock,
            plan_cancelled=self._turn_was_aborted,
        )

    def _risk_context(self, step: Any, session: Any | None = None) -> dict[str, Any]:
        audit_id = self._risk_audit_ids.setdefault(step.index, risk_audit.new_audit_id())
        context = self._risk_audit_contexts.get(step.index)
        if context is None:
            completed = session.completed if session is not None else ()
            context = {
                "transcript": self._current_transcript,
                "normalized_transcript": main.normalize_asr_text(
                    self._current_transcript
                ),
                "intent": step.intent,
                "key_parameters": render_confirmation_summary(step, completed),
            }
            self._risk_audit_contexts[step.index] = context
        return {
            **context,
            "audit_id": audit_id,
            "confirmation_source": self._active_confirmation_source,
        }

    def _append_risk_audit(
        self,
        step: Any,
        session: Any | None,
        *,
        event: str,
        source: str,
        status: str,
        result: str = "",
        confirmation_transcript: str = "",
    ) -> None:
        context = self._risk_context(step, session)
        risk_audit.append_event(
            event=event,
            audit_id=context["audit_id"],
            step_index=step.index,
            transcript=context["transcript"],
            normalized_transcript=context["normalized_transcript"],
            intent=context["intent"],
            risk=step.risk,
            key_parameters=context["key_parameters"],
            confirmation_source=source,
            status=status,
            result=result,
            confirmation_transcript=confirmation_transcript,
        )

    def _continue_plan_session(
        self,
        session: Any,
        text: str,
        executor: Any,
        **options: Any,
    ) -> Any:
        step = (
            session.plan.steps[session.pending_step_index - 1]
            if session.pending_step_index is not None
            else None
        )
        source = options.get("confirmation_source", "unknown")
        previous_source = self._active_confirmation_source
        was_confirmation = session.pending_kind == "confirm"
        self._active_confirmation_source = (
            source if isinstance(source, str) else "unknown"
        )
        if step is not None and was_confirmation and step.risk in {"R2", "R3"}:
            self._append_risk_audit(
                step,
                session,
                event="confirmation_response_received",
                source=self._active_confirmation_source,
                status="response_received",
                result="确认判定前记录",
                confirmation_transcript=self._current_transcript or text,
            )
        try:
            progress = _original_continue_plan_session(
                session,
                text,
                executor,
                **options,
            )
            if step is not None and was_confirmation and step.risk in {"R2", "R3"}:
                accepted = any(
                    item.step.index == step.index for item in progress.completed
                )
                self._append_risk_audit(
                    step,
                    session,
                    event="confirmation_resolved",
                    source=self._active_confirmation_source,
                    status="accepted" if accepted else "rejected_or_cancelled",
                    result=progress.message,
                    confirmation_transcript=self._current_transcript or text,
                )
            return progress
        finally:
            self._active_confirmation_source = previous_source

    def _emit_turn_completed(self) -> None:
        if not self._current_transcript and not self._current_reply:
            return
        private_replay = self._session_state.turn_replays_screen_reply
        private_app_alias = self._session_state.private_app_alias_reply
        history_eligible = self._current_history_eligible and not private_replay and not (
            isinstance(self._current_intent, dict)
            and self._current_intent.get("intent") == "text.dictate"
        )
        emit_event(
            "turn_completed",
            transcript="" if private_app_alias else self._current_transcript,
            reply="" if private_replay or private_app_alias else self._current_reply,
            intent=self._current_intent,
            duration=max(0.0, time.monotonic() - self._turn_started),
            history_eligible=history_eligible,
        )
        emit_event(
            "turn_timing",
            recording_ms=self._recording_ms,
            asr_ms=self._asr_ms,
            reply_ready_ms=self._reply_ready_ms,
        )

    def _append_asr_observation(
        self,
        raw_transcript: str,
        correction: Any,
        match: Any,
        *,
        path: Path | None = None,
    ) -> bool:
        if self._command_audio:
            return False  # 路由诊断已有枚举事件，另存转写正文会泄露用户语音内容。
        return _original_append_asr_observation(
            raw_transcript,
            correction,
            match,
            path=path or main.ASR_OBSERVATION_PATH,
        )

    def _silent_print(self, *args: Any, **kwargs: Any) -> None:
        if not self._command_audio and os.getenv("DASHENG_ENGINE_DEBUG", "").strip() == "1":
            _real_print(*args, file=ERROR_STREAM, **kwargs)


class EventingExecutor:
    """包装执行器；R2/R3 先持久化审计起始记录，再进入动作。"""

    def __init__(
        self, inner: Any, audit_context: Any | None = None, *,
        before_action: Any | None = None,
        plan_cancelled: Callable[[], bool] | None = None,
    ) -> None:
        self.inner = inner
        self.audit_context = audit_context
        self.before_action = before_action
        self.plan_cancelled = plan_cancelled

    def unsupported_reason(self, step: Any) -> str | None:
        check = getattr(self.inner, "unsupported_reason", None)
        return check(step) if callable(check) else None

    def _audit(self, step: Any, *, event: str, status: str, result: str = "") -> None:
        if step.risk not in {"R2", "R3"}:
            return
        context = self.audit_context(step) if self.audit_context else {}
        risk_audit.append_event(
            event=event,
            audit_id=context.get("audit_id") or risk_audit.new_audit_id(),
            step_index=step.index,
            transcript=context.get("transcript", ""),
            normalized_transcript=context.get("normalized_transcript", ""),
            intent=context.get("intent", step.intent),
            risk=step.risk,
            key_parameters=context.get(
                "key_parameters",
                render_confirmation_summary(step),
            ),
            confirmation_source=context.get("confirmation_source", "unknown"),
            status=status,
            result=result,
        )

    def _finish_audit(self, step: Any, status: str, result: str) -> StepOutcome | None:
        try:
            self._audit(step, event="action_finished", status=status, result=result)
        except risk_audit.RiskAuditError:
            # 动作已经分派，不能把补写审计失败当成可以重试的执行失败。
            message = "动作可能已执行，但审计结果写入失败；请检查本机存储权限"
            emit_event("action_finished", index=step.index, description=step.description,
                       status="failure", message=message)
            return StepOutcome.failure(message, retryable=False)
        return None

    def __call__(self, step: Any, shared: Any) -> Any:
        if self.plan_cancelled is not None and self.plan_cancelled():
            raise PlanDispatchCancelled()
        self._audit(step, event="action_started", status="running")
        if self.plan_cancelled is not None and self.plan_cancelled():
            self._audit(step, event="action_finished", status="cancelled", result="未分派该步骤")
            raise PlanDispatchCancelled()
        emit_event(
            "action_started",
            index=step.index,
            description=step.description,
            risk=step.risk,
            status="running",
        )
        try:
            if self.before_action is not None:
                self.before_action(step)
            outcome = self.inner(step, shared)
        except Exception:
            failure = self._finish_audit(step, "failure", "执行抛出异常")
            if failure is not None:
                return failure
            raise
        status = "success" if outcome.ok and outcome.validated else "failure"
        failure = self._finish_audit(step, status, outcome.message)
        if failure is not None:
            return failure
        emit_event(
            "action_finished",
            index=step.index,
            description=step.description,
            status=status,
            message=outcome.message,
        )
        return outcome


def main_entry() -> int:
    speech_enabled = os.getenv("DASHENG_ENGINE_DISABLE_SPEECH", "") != "1"
    return HeadlessEngine(speech_enabled=speech_enabled).run()


if __name__ == "__main__":
    raise SystemExit(main_entry())
