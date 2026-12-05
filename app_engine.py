"""DaSheng macOS 外壳的 Python headless engine。

SwiftUI 主进程通过 stdin/stdout 的 NDJSON 协议控制现有语音主链路。
本模块只适配输入输出、资源路径和执行事件，不复制意图与执行逻辑。
"""

from __future__ import annotations

import builtins
from contextlib import redirect_stdout
from dataclasses import dataclass
import json
import os
from pathlib import Path
import queue
import sys
import threading
import time
from typing import Any, TextIO

import main
import barge_in
import permissions


EVENT_STREAM: TextIO = sys.stdout
ERROR_STREAM: TextIO = sys.stderr
_event_lock = threading.Lock()
_real_print = builtins.print
_original_record_audio = main.record_audio
_original_transcribe_audio = main.transcribe_audio
_original_respond = main.respond
_original_present_orchestration = main.present_orchestration
_original_speak_text = main.speak_text


@dataclass(frozen=True)
class EngineCommand:
    command_type: str
    request_id: str | None
    payload: dict[str, Any]


class EngineAbort(RuntimeError):
    """当前录音或待执行操作被用户中止。"""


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


def configure_resource_paths() -> None:
    """在 App 包内运行时，把现有模块的资源常量指向 Contents/Resources。"""
    raw_root = os.getenv("DASHENG_RESOURCE_ROOT", "").strip()
    if not raw_root:
        return
    root = Path(raw_root)
    main.MODEL_PATH = root / "models" / "whisper"
    main.WHISPER_CLI = root / "whisper" / "bin" / "whisper-cli"
    permissions.PERMISSION_HELPER = root / "helpers" / "dasheng-permissions"
    permissions.PERMISSION_SETTINGS_URL = (
        "x-apple.systempreferences:com.apple.preference.security?"
        "Privacy_Accessibility"
    )
    barge_in.BARGE_IN_APP = root / "helpers" / "DaShengBargeIn.app"
    barge_in.BARGE_IN_HELPER = barge_in.BARGE_IN_APP


class HeadlessEngine:
    """把现有终端语音回合包装成可由 Swift 控制的协议进程。"""

    def __init__(self, *, speech_enabled: bool = True) -> None:
        self.speech_enabled = speech_enabled
        self.running = True
        self.commands: queue.Queue[EngineCommand] = queue.Queue()
        self._pending_text: str | None = None
        self._paused_until = 0.0
        self._worker: threading.Thread | None = None
        self._session_state = main.SessionState()

    def run(self) -> int:
        configure_resource_paths()
        self._install_adapters()
        self._emit_permission_status()
        emit_event("engine_ready", version=main.VERSION)
        self._worker = threading.Thread(
            target=self._voice_loop,
            name="dasheng-engine",
            daemon=True,
        )
        self._worker.start()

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
                if not self._dispatch(command):
                    break
        finally:
            self.running = False
            self.commands.put(EngineCommand("shutdown", None, {}))
            if self._worker is not None:
                self._worker.join(timeout=3)
        return 0

    def _install_adapters(self) -> None:
        main.record_audio = self._record_audio
        main.transcribe_audio = self._transcribe_audio
        main.respond = self._respond
        main.present_orchestration = self._present_orchestration
        main.speak_text = self._speak_text
        builtins.print = self._silent_print

    def _dispatch(self, command: EngineCommand) -> bool:
        command_type = command.command_type
        if command_type in {
            "start_recording",
            "stop_recording",
            "submit_text",
            "abort",
        }:
            text = command.payload.get("text")
            if command_type == "submit_text":
                if not isinstance(text, str) or not text.strip():
                    emit_event(
                        "error",
                        code="INVALID_TEXT",
                        message="submit_text 需要非空 text",
                    )
                    return True
                self._pending_text = text.strip()
            if command_type == "abort":
                self._session_state.pending_orchestration = None
                emit_event("state", value="idle")
            self.commands.put(command)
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
            emit_event("muted", value=value)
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
            self._paused_until = (
                time.monotonic() + float(seconds)
                if isinstance(seconds, (int, float)) and seconds > 0
                else float("inf")
            )
            emit_event("microphone_paused", until=self._paused_until)
            return True

        if command_type == "resume_microphone":
            self._paused_until = 0.0
            emit_event("microphone_paused", until=0.0)
            return True

        if command_type == "request_permission_status":
            self._emit_permission_status()
            return True

        if command_type == "shutdown":
            self.running = False
            return False

        emit_event(
            "error",
            code="UNKNOWN_COMMAND",
            message=f"未知命令：{command_type}",
        )
        return True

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

    def _voice_loop(self) -> None:
        with redirect_stdout(ERROR_STREAM):
            while self.running:
                emit_event("state", value="idle")
                try:
                    keep_running = main.run_voice_turn(self._session_state)
                except EngineAbort:
                    emit_event("aborted")
                    emit_event("state", value="idle")
                    keep_running = True
                except Exception as exc:
                    if not self.running:
                        break
                    emit_event(
                        "error",
                        code="ENGINE_ERROR",
                        message=str(exc),
                    )
                    emit_event("state", value="idle")
                    keep_running = True
                if not keep_running:
                    break
        emit_event("engine_stopped")

    def _record_audio(self, output_path: Path) -> Path:
        while self.running:
            if time.monotonic() < self._paused_until:
                time.sleep(0.1)
                continue
            try:
                command = self.commands.get(timeout=0.2)
            except queue.Empty:
                continue
            if command.command_type == "submit_text":
                text = command.payload.get("text")
                if isinstance(text, str) and text.strip():
                    self._pending_text = text.strip()
                    return output_path
                continue
            if command.command_type == "start_recording":
                break
            if command.command_type == "abort":
                raise EngineAbort("操作已取消")
            if command.command_type == "shutdown":
                raise RuntimeError("引擎已停止")

        if not self.running:
            raise RuntimeError("引擎已停止")

        emit_event("recording", active=True)
        emit_event("state", value="listening")
        audio_chunks: queue.Queue[Any] = queue.Queue()

        def callback(indata: Any, frames: int, time_info: object, status: Any) -> None:
            if status:
                emit_event("recording_status", message=str(status))
            audio_chunks.put(indata.copy())

        with main.sd.InputStream(
            samplerate=main.SAMPLE_RATE,
            channels=main.CHANNELS,
            dtype="int16",
            callback=callback,
        ):
            while self.running:
                try:
                    command = self.commands.get(timeout=0.1)
                except queue.Empty:
                    continue
                if command.command_type in {"stop_recording", "shutdown"}:
                    break
                if command.command_type == "abort":
                    emit_event("recording", active=False)
                    raise EngineAbort("录音已取消")

        chunks: list[Any] = []
        while True:
            try:
                chunks.append(audio_chunks.get_nowait())
            except queue.Empty:
                break
        emit_event("recording", active=False)
        if not chunks:
            raise RuntimeError("没有收到麦克风音频数据")

        import numpy as np
        import wave

        audio = np.concatenate(chunks, axis=0)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(main.CHANNELS)
            wav_file.setsampwidth(2)
            wav_file.setframerate(main.SAMPLE_RATE)
            wav_file.writeframes(audio.tobytes())
        emit_event(
            "recording_complete",
            duration=len(audio) / main.SAMPLE_RATE,
        )
        return output_path

    def _transcribe_audio(
        self,
        audio_path: Path,
        *,
        model_path: Path | None = None,
    ) -> str:
        emit_event("transcribing", active=True)
        emit_event("state", value="thinking")
        try:
            if self._pending_text is not None:
                transcript = self._pending_text
                self._pending_text = None
            else:
                transcript = _original_transcribe_audio(
                    audio_path,
                    model_path=model_path or main.MODEL_PATH,
                )
        finally:
            emit_event("transcribing", active=False)
        emit_event("transcript", text=transcript, final=True)
        return transcript

    def _respond(
        self,
        text: str,
        state: main.SessionState,
        *,
        speaking_label: str,
        remember: bool = True,
    ) -> None:
        emit_event("assistant_reply", text=text)
        _original_respond(
            text,
            state,
            speaking_label=speaking_label,
            remember=remember,
        )

    def _present_orchestration(
        self,
        progress: main.OrchestrationProgress,
        state: main.SessionState,
        *,
        label: str,
    ) -> None:
        emit_event("assistant_reply", text=progress.message)
        session = progress.session
        if session is not None:
            steps = [
                {
                    "index": step.index,
                    "description": step.description,
                    "risk": step.risk,
                }
                for step in session.plan.steps
            ]
            emit_event(
                "plan",
                label=label,
                steps=steps,
                waiting=progress.waiting,
                pending_kind=session.pending_kind,
                pending_step_index=session.pending_step_index,
            )
            if session.pending_kind == "confirm":
                emit_event(
                    "confirmation_required",
                    index=session.pending_step_index,
                    message=progress.message,
                )
        _original_present_orchestration(progress, state, label=label)

    def _speak_text(self, text: str, **kwargs: Any) -> None:
        emit_event("state", value="speaking")
        try:
            if self.speech_enabled:
                _original_speak_text(
                    text,
                    barge_in_helper=barge_in.BARGE_IN_HELPER,
                    **kwargs,
                )
        finally:
            emit_event("state", value="idle")

    @staticmethod
    def _silent_print(*args: Any, **kwargs: Any) -> None:
        if os.getenv("DASHENG_ENGINE_DEBUG", "").strip() == "1":
            _real_print(*args, file=ERROR_STREAM, **kwargs)


def main_entry() -> int:
    speech_enabled = os.getenv("DASHENG_ENGINE_DISABLE_SPEECH", "") != "1"
    return HeadlessEngine(speech_enabled=speech_enabled).run()


if __name__ == "__main__":
    raise SystemExit(main_entry())
