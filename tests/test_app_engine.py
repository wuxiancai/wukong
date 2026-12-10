import io
import json
import os
from pathlib import Path

import pytest

import app_engine
import privacy_usage
from orchestration import (
    StepOutcome,
    TaskPlan,
    TaskStep,
    start_plan_session,
)


@pytest.fixture(autouse=True)
def isolate_risk_audit_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv(
        "DASHENG_RISK_AUDIT_PATH",
        str(tmp_path / "app-support" / "audit.jsonl"),
    )
    monkeypatch.setenv(
        "DASHENG_PRIVACY_USAGE_PATH",
        str(tmp_path / "app-support" / "privacy-usage.json"),
    )


def test_parse_command_accepts_object_with_type_and_id() -> None:
    command = app_engine.parse_command(
        '{"id":"c1","type":"submit_text","text":"现在几点"}'
    )

    assert command.command_type == "submit_text"
    assert command.request_id == "c1"
    assert command.payload["text"] == "现在几点"


def test_parse_command_accepts_abort() -> None:
    command = app_engine.parse_command(
        '{"id":"stop","type":"abort"}'
    )

    assert command.command_type == "abort"


def test_offline_privacy_diagnostics_and_clear_stay_local(monkeypatch, tmp_path) -> None:
    import socket

    def unexpected_network(*_args, **_kwargs):
        pytest.fail("纯离线诊断和统计不应尝试联网")

    for target, name in (
        (socket, "getaddrinfo"),
        (socket, "create_connection"),
        (socket.socket, "connect"),
        (socket.socket, "connect_ex"),
    ):
        monkeypatch.setattr(target, name, unexpected_network)
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setattr(app_engine.main, "_cloud_consent_override", False)
    events: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    privacy_usage.record_cloud_request("conversation")
    action_path = Path(os.environ["DASHENG_ACTION_AUDIT_PATH"])
    risk_path = Path(os.environ["DASHENG_RISK_AUDIT_PATH"])
    action_path.write_text("action", encoding="utf-8")
    risk_path.write_text("risk-audit", encoding="utf-8")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(
        engine, "_read_runtime_safety", lambda: app_engine.permissions.RuntimeSafetyState(False, False),
    )

    assert engine._dispatch(app_engine.EngineCommand("get_asr_settings", None, {}))
    assert events[-1][0] == "asr_settings"
    assert events[-1][1]["value"] == "offline"
    assert engine._dispatch(
        app_engine.EngineCommand("get_privacy_stats", None, {})
    )
    stats = events[-1][1]
    assert events[-1][0] == "privacy_stats"
    assert stats["privacy_total"] == 1
    assert stats["privacy_categories"] == {"conversation": 1}
    assert stats["privacy_action_audit_bytes"] == 6
    assert stats["privacy_risk_audit_bytes"] == 10

    assert engine._dispatch(
        app_engine.EngineCommand("clear_privacy_usage", None, {})
    )
    assert events[-1][0] == "privacy_stats"
    assert events[-1][1]["privacy_total"] == 0


@pytest.mark.parametrize("mode", ["clear", "failed", "locked", "lock_requested", "secure", "unknown", "refresh"])
def test_local_privacy_clear_acknowledges_only_that_request(monkeypatch, mode):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    events, clears = [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(
        engine, "_read_runtime_safety",
        lambda: app_engine.permissions.RuntimeSafetyState(
            None if mode == "unknown" else mode == "locked", mode == "secure",
        ),
    )
    monkeypatch.setattr(engine, "_emit_privacy_stats", lambda: events.append(("privacy_stats", {})))

    def clear():
        clears.append("clear")
        if mode == "failed":
            raise PermissionError("synthetic filesystem refusal")

    monkeypatch.setattr(privacy_usage, "clear", clear)
    if mode == "lock_requested":
        engine._system_state.request_lock()
    kind = "get_privacy_stats" if mode == "refresh" else "clear_privacy_usage"
    assert engine._dispatch(app_engine.EngineCommand(kind, "request-fixture", {}))
    acks = [fields for event, fields in events if event == "privacy_clear_result"]
    if mode == "refresh":
        assert acks == [] and clears == []
    else:
        expected = {"clear": "cleared", "failed": "failed",
                    "locked": "blocked", "lock_requested": "blocked",
                    "secure": "blocked", "unknown": "blocked"}[mode]
        assert acks == [{"id": "request-fixture", "value": expected}]
        assert clears == (["clear"] if mode in {"clear", "failed"} else [])
    assert any(event == "privacy_stats" for event, _ in events) == (mode in {"clear", "refresh"})


def test_acceptance_event_log_excludes_transcripts_parameters_and_tokens(
    tmp_path, monkeypatch
) -> None:
    from io import StringIO

    log_path = tmp_path / "engine-events.jsonl"
    log_path.touch(mode=0o600)
    output = StringIO()
    monkeypatch.setenv("DASHENG_ACCEPTANCE_LOG", str(log_path))
    monkeypatch.setattr(app_engine, "EVENT_STREAM", output)

    app_engine.emit_event(
        "confirmation_required",
        index=2,
        risk="R3",
        timeout_seconds=15,
        summary="volume=30%",
        token="secret-token",
        message="private utterance",
    )

    logged = log_path.read_text()
    assert '"risk":"R3"' in logged
    assert '"timeout_seconds":15' in logged
    assert "volume=30%" not in logged
    assert "secret-token" not in logged
    assert "private utterance" not in logged


@pytest.mark.parametrize("muted", [False, True])
@pytest.mark.parametrize("transcript", ["现在几点，然后锁屏", "现在几点,人后锁屏", "现在极点,然后锁屏"])
def test_app_voice_turn_reaches_r3_card_through_real_executor_adapter(monkeypatch, tmp_path, transcript, muted) -> None:
    import orchestration_actions

    main = app_engine.main
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    spoken = []
    monkeypatch.setattr(app_engine, "_original_speak_text", lambda text, **_: spoken.append(text))
    monkeypatch.setattr(app_engine.fastpath, "restore_output_audio_state", lambda *_: pytest.fail("大圣静音不能写系统音量"))
    assert engine._dispatch(app_engine.EngineCommand("set_muted", None, {"value": muted}))
    for name, value in (
        ("PROJECT_ROOT", tmp_path),
        ("runtime_safety_state", lambda: app_engine.permissions.RuntimeSafetyState(False, False)),
        ("record_audio", lambda path: path),
        ("transcribe_audio", lambda _path: transcript),
        ("chat_completion", lambda *_args, **_kwargs: pytest.fail("本地锁屏命令不能上云")),
        ("ExistingActionExecutor", engine._existing_action_executor),
        ("speak_text", engine._speak_text),
        ("append_asr_observation", lambda *_args, **_kwargs: False),
        ("present_orchestration", engine._present_orchestration),
    ):
        monkeypatch.setattr(main, name, value)
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "action.jsonl"))
    monkeypatch.setattr(orchestration_actions, "lock_screen", lambda: pytest.fail("不可在确认前锁屏"))
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))

    assert main.run_voice_turn(engine._session_state)
    assert any(kind == "confirmation_required" and fields["index"] == 2 and fields["risk"] == "R3"
               for kind, fields in events)
    assert engine._session_state.pending_orchestration is not None
    assert any(kind == "assistant_reply" for kind, _ in events)
    assert bool(spoken) is not muted


def test_app_continue_plan_wraps_existing_executor_only_once(monkeypatch) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine.main, "ExistingActionExecutor", engine._existing_action_executor)
    plan = TaskPlan((TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3"),))
    waiting = start_plan_session(plan, lambda *_: pytest.fail("不可在确认前锁屏"))
    assert waiting.session is not None

    executor = engine._orchestration_executor(waiting.session)
    assert isinstance(executor, app_engine.EventingExecutor)
    assert not isinstance(executor.inner, app_engine.EventingExecutor)


def test_r3_lock_confirmation_event_includes_completed_volume_context(monkeypatch) -> None:
    progress = start_plan_session(
        TaskPlan(
            (
                TaskStep(1, "sys.volume.set", {"value": 30}, "音量调到30%"),
                TaskStep(2, "sys.power", {"action": "lock"}, "锁屏", "R3"),
            )
        ),
        lambda step, shared: StepOutcome.success("已设置"),
    )
    events: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )

    app_engine.HeadlessEngine._emit_confirmation_required(
        progress.session,
        15,
    )

    event_type, event = events[0]
    assert event_type == "confirmation_required"
    assert "风险 R3" in event["message"]
    assert "动作=锁屏" in event["summary"]
    assert "前序已执行音量=30%" in event["summary"]
    assert "前序已执行音量=30%" in event["message"]


def test_risk_audit_write_failure_prevents_high_risk_executor(monkeypatch) -> None:
    calls: list[int] = []

    def fail_audit(**fields) -> None:
        raise app_engine.risk_audit.RiskAuditError("fixture")

    monkeypatch.setattr(app_engine.risk_audit, "append_event", fail_audit)
    executor = app_engine.EventingExecutor(
        lambda step, shared: calls.append(step.index)
    )

    with pytest.raises(app_engine.risk_audit.RiskAuditError):
        executor(TaskStep(1, "app.quit", {"app": "Notes"}, "退出 Notes", "R3"), {})

    assert calls == []


@pytest.mark.parametrize("inner_fails", [False, True])
def test_risk_finish_audit_failure_never_retries_action(monkeypatch, inner_fails) -> None:
    from orchestration import StepOutcome, execute_plan

    calls = []
    ui_events = []

    def audit(**fields):
        if fields["event"] == "action_finished":
            raise app_engine.risk_audit.RiskAuditError("fixture")

    def action(step, _shared):
        calls.append(step.index)
        if inner_fails:
            raise RuntimeError("fixture after dispatch")
        return StepOutcome.success("模拟成功")

    monkeypatch.setattr(app_engine.risk_audit, "append_event", audit)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: ui_events.append((kind, fields)))
    plan = TaskPlan((
        TaskStep(1, "shortcut.run", {"name": "测试快捷指令"}, "运行快捷指令", "R2"),
        TaskStep(2, "shortcut.run", {"name": "后续测试"}, "运行后续快捷指令", "R2"),
    ))
    report = execute_plan(plan, app_engine.EventingExecutor(action), max_retries=2)
    assert not report.success
    assert "动作可能已执行，但审计结果写入失败" in report.message
    assert calls == [1]
    assert [event["status"] for kind, event in ui_events if kind == "action_finished"] == ["failure"]


def test_engine_accepts_one_time_gui_confirmation_command(monkeypatch) -> None:
    monkeypatch.setattr(
        app_engine.permissions,
        "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    waiting = start_plan_session(
        TaskPlan((TaskStep(1, "tab.manage", {"action": "close_others"}, "关闭其他标签页", "R2"),)),
        lambda step, shared: StepOutcome.success("不应执行"),
    )
    engine._session_state.pending_orchestration = waiting.session
    command = app_engine.EngineCommand("confirm_execution", "confirm", {
        "index": 1, "token": waiting.session.confirmation_token,
    })

    assert engine._dispatch(command)
    queued = engine.commands.get_nowait()
    assert queued.command_type == "confirm_execution"
    assert queued.payload["index"] == 1
    assert queued.payload["token"] == waiting.session.confirmation_token


def test_rerun_command_clears_pending_orchestration(monkeypatch) -> None:
    monkeypatch.setattr(
        app_engine.permissions,
        "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    waiting = start_plan_session(
        TaskPlan(
            (
                TaskStep(
                    1,
                    "sys.power",
                    {"action": "lock"},
                    "锁屏",
                    "R3",
                ),
            )
        ),
        lambda step, shared: StepOutcome.success("不应执行"),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._session_state.pending_orchestration = waiting.session
    command = app_engine.parse_command(
        '{"id":"rerun","type":"rerun_text","text":"音量调到30%，锁屏"}'
    )

    assert engine._dispatch(command)

    assert engine._session_state.pending_orchestration is None
    assert engine._pending_text == "音量调到30%，锁屏"
    assert engine._pending_confirmation_source == "terminal"
    assert engine.commands.get_nowait() == command


def test_submit_text_keeps_pending_orchestration(monkeypatch) -> None:
    monkeypatch.setattr(
        app_engine.permissions,
        "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    waiting = start_plan_session(
        TaskPlan(
            (
                TaskStep(
                    1,
                    "sys.power",
                    {"action": "lock"},
                    "锁屏",
                    "R3",
                ),
            )
        ),
        lambda step, shared: StepOutcome.success("不应执行"),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._session_state.pending_orchestration = waiting.session

    assert engine._dispatch(
        app_engine.parse_command(
            '{"type":"submit_text","text":"确认执行"}'
        )
    )

    assert engine._session_state.pending_orchestration is waiting.session


def test_queued_rerun_text_starts_next_turn_without_recording(monkeypatch) -> None:
    monkeypatch.setattr(
        app_engine.permissions,
        "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    command = app_engine.parse_command(
        '{"type":"rerun_text","text":"音量调到30%，锁屏"}'
    )

    assert engine._dispatch(command)
    output = engine._record_audio(Path("unused.wav"))

    assert output == Path("unused.wav")
    assert engine._pending_text == "音量调到30%，锁屏"
    assert engine._pending_confirmation_source == "terminal"


def test_engine_rejects_recording_command_while_screen_locked(monkeypatch) -> None:
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    monkeypatch.setattr(
        app_engine.permissions,
        "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=True,
            secure_input=False,
        ),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)

    assert engine._dispatch(app_engine.parse_command(
        '{"type":"start_recording"}'
    ))

    assert engine.commands.empty()
    assert events == [
        (
            "safety_blocked",
            {
                "reason": "screen_locked",
                "message": "屏幕已锁定，已拒绝新的语音指令",
            },
        ),
        ("state", {"value": "paused"}),
    ]


def test_engine_rejects_text_submission_during_secure_input(monkeypatch) -> None:
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    monkeypatch.setattr(
        app_engine.permissions,
        "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=True,
        ),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)

    assert engine._dispatch(app_engine.parse_command(
        '{"type":"submit_text","text":"打开终端"}'
    ))

    assert engine.commands.empty()
    assert events[0] == (
        "safety_blocked",
        {
            "reason": "secure_input",
            "message": "检测到安全输入，已暂停麦克风与听写",
        },
    )


def test_dispatch_rejects_start_recording_when_microphone_is_busy(
    monkeypatch,
) -> None:
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    monkeypatch.setattr(
        app_engine.permissions,
        "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    monkeypatch.setattr(
        app_engine.main,
        "ensure_microphone_available",
        lambda: (_ for _ in ()).throw(
            app_engine.permissions.MicrophoneBusy("测试麦克风")
        ),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)

    assert engine._dispatch(app_engine.parse_command(
        '{"type":"start_recording","_after_playback":true}'
    ))

    assert engine.commands.empty()
    assert events == [
        (
            "microphone_busy",
            {"message": "麦克风正在被其他 App 使用（测试麦克风），请稍后重试"},
        ),
        ("state", {"value": "paused"}),
    ]


def test_busy_microphone_rejects_queued_start_and_never_opens_input(
    monkeypatch,
    tmp_path: Path,
) -> None:
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine.commands.put(app_engine.parse_command(
        '{"type":"start_recording"}'
    ))

    def busy() -> None:
        engine.running = False
        raise app_engine.permissions.MicrophoneBusy("测试麦克风")

    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", busy)
    monkeypatch.setattr(
        app_engine.main.sd,
        "InputStream",
        lambda **kwargs: pytest.fail("占用时必须拒绝打开 InputStream"),
    )

    with pytest.raises(RuntimeError, match="引擎已停止"):
        engine._record_audio(tmp_path / "unused.wav")

    assert engine.commands.empty()
    assert events == [
        (
            "microphone_busy",
            {"message": "麦克风正在被其他 App 使用（测试麦克风），请稍后重试"},
        ),
        ("state", {"value": "paused"}),
    ]


@pytest.mark.parametrize("cause", ["no_system_default", "bad_probe"])
def test_failed_microphone_probe_does_not_terminate_app_command_loop(monkeypatch, tmp_path, cause):
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    safety = app_engine.permissions.RuntimeSafetyState(False, False)
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: safety)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(app_engine, "configure_resource_paths", lambda: None)
    monkeypatch.setattr(engine, "_install_adapters", lambda: None)
    monkeypatch.setattr(engine, "_emit_permission_status", lambda: None)
    monkeypatch.setattr(engine, "_emit_privacy_stats", lambda: None)
    monkeypatch.setattr(engine, "_start_asr_prewarm", lambda: None)

    calls = []

    class Worker:
        def __init__(self, **kwargs):
            pass

        def start(self):
            pass

        def join(self, timeout):
            pass

    class Runner:
        def run(self, arguments):
            assert arguments == ["microphone-occupancy"]
            calls.append(arguments)
            if len(calls) == 1:
                if cause == "no_system_default":
                    raise app_engine.permissions.PermissionUnavailable(
                        "system", "MICROPHONE_DEVICE_NOT_FOUND", "找不到默认麦克风设备",
                    )
                return {"busy": "false", "device_name": "无效夹具"}
            return {"busy": False, "device_name": "合成麦克风"}

    monkeypatch.setattr(app_engine.threading, "Thread", Worker)
    monkeypatch.setattr(app_engine.main, "microphone_occupancy",
                        lambda: app_engine.permissions.microphone_occupancy(Runner()))
    monkeypatch.setattr(app_engine.main.sd, "InputStream", lambda **kwargs: pytest.fail("禁止打开任何真实音频流"))
    monkeypatch.setattr(app_engine.sys, "stdin", io.StringIO(
        '{"type":"start_recording","id":"missing"}\n'
        '{"type":"set_muted","value":true}\n'
        '{"type":"start_recording","id":"explicit-retry"}\n'
    ))
    assert engine.run() == 0
    assert len(calls) == 2
    assert engine._session_state.silent_mode is True
    assert engine.commands.get_nowait().request_id == "explicit-retry"
    failure = next(fields for kind, fields in events if kind == "microphone_unavailable")
    assert failure["code"] == ("no_device" if cause == "no_system_default" else "unknown")
    assert set(failure) == {"code"}
    assert ("muted", {"active": True}) in events
    assert not any(kind == "recording" for kind, _ in events)


def test_queued_microphone_probe_failure_consumes_only_failed_start(monkeypatch, tmp_path):
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))

    def fail_probe():
        raise RuntimeError("合成探针故障不应送给 HUD")

    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", fail_probe)
    monkeypatch.setattr(app_engine.main.sd, "InputStream", lambda **kwargs: pytest.fail("无麦时不能开流"))
    engine.commands.put(app_engine.EngineCommand("start_recording", "queued", {}))
    engine.commands.put(app_engine.EngineCommand("submit_text", "text", {"text": "现在几点"}))
    path = tmp_path / "unused.wav"
    assert engine._record_audio(path) == path
    assert engine._transcribe_audio(path) == "现在几点"
    assert not path.exists()
    assert ("microphone_unavailable", {"code": "unknown"}) in events
    assert not any(kind == "recording" for kind, _ in events)


def test_engine_passes_gui_confirmation_source_to_current_turn(monkeypatch) -> None:
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._pending_text = "确认执行"
    engine._pending_confirmation_source = "gui"
    engine._pending_confirmation_token = "opaque-token"
    engine._pending_confirmation_step_index = 2

    transcript = engine._transcribe_audio(Path("unused.wav"))

    assert transcript == "确认执行"
    assert engine._session_state.confirmation_source == "gui"
    assert engine._session_state.confirmation_token == "opaque-token"
    assert engine._session_state.confirmation_step_index == 2
    assert events[-1] == (
        "transcript",
        {"text": "确认执行", "final": True, "continues_plan": False},
    )


def test_confirmation_event_exposes_risk_summary_and_token(monkeypatch) -> None:
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    monkeypatch.setattr(
        app_engine,
        "_original_present_orchestration",
        lambda progress, state, *, label, state_is_current: None,
    )
    waiting = start_plan_session(
        TaskPlan(
            (
                TaskStep(
                    1,
                    "sys.power",
                    {"action": "lock"},
                    "锁屏",
                    "R3",
                ),
            )
        ),
        lambda step, shared: StepOutcome.success("不应执行"),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)

    engine._present_orchestration(
        waiting,
        app_engine.main.SessionState(),
        label="测试确认",
    )

    confirmation = next(
        fields
        for event_type, fields in events
        if event_type == "confirmation_required"
    )
    assert confirmation["index"] == 1
    assert confirmation["risk"] == "R3"
    assert confirmation["summary"] == "动作=锁屏"
    assert confirmation["token"] == waiting.session.confirmation_token
    assert 0 < confirmation["timeout_seconds"] <= 30
    assert "倒计时" in confirmation["message"]
    assert "30秒" not in confirmation["message"]
    assert len(confirmation["message"]) <= 80
    audit_path = Path(os.environ["DASHENG_RISK_AUDIT_PATH"])
    audit = json.loads(audit_path.read_text().splitlines()[0])
    assert audit["event"] == "confirmation_requested"
    assert audit["confirmation_source"] == "pending"
    assert audit["risk"] == "R3"


def test_confirmation_message_uses_actual_remaining_time_without_fixed_seconds(monkeypatch) -> None:
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **fields: events.append((name, fields)))
    waiting = start_plan_session(
        TaskPlan((TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3"),)),
        lambda *_: pytest.fail("只呈现卡片，不应执行"),
    )
    for remaining in (11.25, 42.5):
        app_engine.HeadlessEngine._emit_confirmation_required(waiting.session, remaining)
        name, fields = events[-1]
        assert name == "confirmation_required"
        assert fields["timeout_seconds"] == remaining
        assert fields["token"] == waiting.session.confirmation_token
        assert "倒计时" in fields["message"]
        assert "30秒" not in fields["message"]


def test_terminal_r3_confirmation_is_audited_but_does_not_execute(monkeypatch) -> None:
    monkeypatch.setattr(
        app_engine,
        "_original_present_orchestration",
        lambda progress, state, *, label, state_is_current: None,
    )
    calls: list[int] = []
    waiting = start_plan_session(
        TaskPlan((TaskStep(1, "app.quit", {"app": "Notes"}, "退出 Notes", "R3"),)),
        lambda step, shared: calls.append(step.index) or StepOutcome.success("执行"),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._current_transcript = "退出 Notes"
    engine._present_orchestration(
        waiting,
        app_engine.main.SessionState(),
        label="测试确认",
    )

    progress = engine._continue_plan_session(
        waiting.session,
        "确认执行",
        lambda step, shared: calls.append(step.index) or StepOutcome.success("执行"),
        confirmation_source="terminal",
    )

    audit_path = Path(os.environ["DASHENG_RISK_AUDIT_PATH"])
    events = [json.loads(line) for line in audit_path.read_text().splitlines()]
    response = next(item for item in events if item["event"] == "confirmation_response_received")
    assert response["confirmation_source"] == "terminal"
    assert any(item["event"] == "confirmation_resolved" for item in events)
    assert not progress.success
    assert calls == []


def test_abort_pending_confirmation_cancels_without_execution(monkeypatch) -> None:
    events: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    calls: list[int] = []
    waiting = start_plan_session(
        TaskPlan(
            (
                TaskStep(
                    1,
                    "app.quit",
                    {"app": "Notes"},
                    "退出 Notes",
                    "R2",
                ),
            )
        ),
        lambda step, shared: calls.append(step.index)
        or StepOutcome.success("不应执行"),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._session_state.pending_orchestration = waiting.session

    assert engine._dispatch(
        app_engine.EngineCommand("abort", None, {})
    )

    assert engine._session_state.pending_orchestration is None
    assert calls == []
    cancelled = next(
        fields
        for event_type, fields in events
        if event_type == "confirmation_cancelled"
    )
    assert cancelled["index"] == 1
    assert cancelled["token"] == waiting.session.confirmation_token
    finished = next(
        fields
        for event_type, fields in events
        if event_type == "action_finished"
    )
    assert finished["status"] == "cancelled"
    audit_path = Path(os.environ["DASHENG_RISK_AUDIT_PATH"])
    audit = [
        json.loads(line)
        for line in audit_path.read_text().splitlines()
    ]
    assert any(
        item["event"] == "confirmation_resolved"
        and item["status"] == "cancelled"
        for item in audit
    )


def test_expire_confirmation_command_clears_only_the_matching_expired_session(
    monkeypatch,
) -> None:
    import time

    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    progress = start_plan_session(
        TaskPlan((TaskStep(1, "app.quit", {"app": "Notes"}, "退出备忘录", "R3"),)),
        lambda step, shared: StepOutcome.success("不应执行"),
    )
    session = progress.session
    session.confirmation_deadline = time.monotonic() - 0.01
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._session_state.pending_orchestration = session

    assert engine._dispatch(
        app_engine.parse_command(
            '{"type":"expire_confirmation","token":"'
            + session.confirmation_token
            + '"}'
        )
    )

    assert engine._session_state.pending_orchestration is None
    assert any(kind == "confirmation_expired" for kind, _ in events)
    assert any(
        kind == "plan_stopped" and fields["token"] == session.confirmation_token
        for kind, fields in events
    )
    assert any(
        kind == "action_finished" and fields["status"] == "cancelled"
        and fields["token"] == session.confirmation_token
        for kind, fields in events
    )


@pytest.mark.parametrize(("command_type", "response"), [
    ("confirm_execution", "确认执行"),
    ("cancel_confirmation", "取消任务"),
])
def test_hud_decision_interrupts_prompt_and_reaches_worker(monkeypatch, command_type, response):
    engine = app_engine.HeadlessEngine()
    waiting = start_plan_session(
        TaskPlan((TaskStep(1, "tab.manage", {"action": "close_others"}, "关闭其他标签页", "R2"),)),
        lambda step, shared: StepOutcome.success("不应执行"),
    )
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(app_engine, "emit_event", lambda *args, **kwargs: None)

    def old_prompt(text, *, stop_requested, **kwargs):
        token = waiting.session.confirmation_token
        assert not stop_requested()
        engine._dispatch(app_engine.EngineCommand(command_type, None, {"index": 1, "token": "stale"}))
        assert not stop_requested() and engine.commands.empty()
        engine._dispatch(app_engine.EngineCommand(command_type, None, {"index": 1, "token": token}))
        assert stop_requested()
        return False

    monkeypatch.setattr(app_engine, "_original_speak_text", old_prompt)
    monkeypatch.setattr(app_engine, "_original_present_orchestration",
                        lambda progress, state, *, label, state_is_current: engine._speak_text("确认提示"))
    engine._present_orchestration(waiting, engine._session_state, label="确认")
    assert engine._record_audio(Path("must-not-record.wav")) == Path("must-not-record.wav")
    assert engine._transcribe_audio(Path("must-not-record.wav")) == response
    assert engine._session_state.confirmation_source == "gui"
    assert engine.commands.empty()


@pytest.mark.parametrize("occupancy_case", ["free", "settling", "external"])
@pytest.mark.parametrize("trigger", ["hotkey", "stop_word"])
def test_result_speech_hands_off_before_microphone_probe(
    monkeypatch, tmp_path, occupancy_case, trigger,
):
    engine = app_engine.HeadlessEngine()
    calls = []
    now = [0.0]
    occupied_by_us = False
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(app_engine.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(app_engine.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))

    def emit(kind, **_data):
        if kind == "microphone_busy":
            engine.running = False

    monkeypatch.setattr(app_engine, "emit_event", emit)

    def occupancy():
        calls.append("probe")
        assert not occupied_by_us, "不要把本应用自己的监听误报为其他应用"
        if occupancy_case == "external":
            assert calls.count("probe") <= 6, "不能在交接刷新窗口过期后继续重试"
            raise app_engine.permissions.MicrophoneBusy("外部录音 App")
        if occupancy_case == "settling" and calls.count("probe") == 1:
            raise app_engine.permissions.MicrophoneBusy("Core Audio 状态尚未更新")

    def speak(text, *, stop_requested, **kwargs):
        nonlocal occupied_by_us
        occupied_by_us = True
        if trigger == "hotkey":
            engine._dispatch(app_engine.EngineCommand("start_recording", None, {}), user_recording=True)
            assert stop_requested()
        assert not calls
        occupied_by_us = False
        calls.append("released")
        return trigger == "stop_word"

    class InputReached(Exception):
        pass

    def open_input(**kwargs):
        calls.append("open")
        raise InputReached

    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", occupancy)
    monkeypatch.setattr(app_engine.main, "resolve_input_device", lambda **kwargs: type("Device", (), {"index": None})())
    monkeypatch.setattr(app_engine.main.sd, "InputStream", open_input)
    monkeypatch.setattr(app_engine, "_original_speak_text", speak)
    engine._speak_text("确认执行后的结果播报")
    assert not engine.commands.empty(), "先完成交接，再在录音 worker 检查占用"
    with pytest.raises(RuntimeError if occupancy_case == "external" else InputReached):
        engine._record_audio(tmp_path / "unused.wav")
    expected = ["released", "probe"]
    if occupancy_case == "settling":
        expected.append("probe")
    if occupancy_case == "external":
        expected.extend(["probe"] * 5)
        assert now[0] == pytest.approx(0.25)
    if occupancy_case != "external":
        expected.append("open")
    assert calls == expected
    if occupancy_case != "external":
        assert engine._cloud_recording is (trigger == "hotkey")


def test_engine_passes_speech_rate_to_say_backend(monkeypatch) -> None:
    captured = {}

    def fake_speak(text: str, **kwargs: object) -> None:
        captured["text"] = text
        captured.update(kwargs)

    monkeypatch.setattr(app_engine, "_original_speak_text", fake_speak)
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    engine._speech_rate = 1.3

    engine._speak_text("测试语速")

    assert captured["text"] == "测试语速"
    assert captured["rate"] == 1.3
    assert captured["barge_in_helper"] == app_engine.barge_in.BARGE_IN_HELPER


def test_interrupted_pending_r3_prompt_cancels_action_and_starts_live_recording(
    monkeypatch,
) -> None:
    progress = start_plan_session(
        TaskPlan((TaskStep(1, "app.quit", {"app": "Notes"}, "退出备忘录", "R3"),)),
        lambda step, shared: StepOutcome.success("不应执行"),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    engine._session_state.pending_orchestration = progress.session
    monkeypatch.setattr(app_engine, "_original_speak_text", lambda *args, **kwargs: True)
    monkeypatch.setattr(
        engine,
        "_read_runtime_safety",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: None)
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )

    engine._speak_text("确认卡片播报")

    command = engine.commands.get_nowait()
    assert command.command_type == "start_recording"
    assert engine._session_state.pending_orchestration is None
    cancelled = next(item for item in events if item[0] == "confirmation_cancelled")
    assert cancelled[1]["index"] == 1
    assert cancelled[1]["message"] == "播报已打断，待确认任务和原倒计时已取消"


def test_spoken_stop_cancels_unstarted_steps_after_pending_confirmation(monkeypatch):
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    events = []
    executed = []

    def dispatch(step, _):
        executed.append(step.index)
        return StepOutcome.success("合成已完成")

    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(app_engine, "_original_present_orchestration", lambda *_a, **_k: None)
    monkeypatch.setattr(app_engine, "_original_speak_text", lambda *_a, **_k: True)
    monkeypatch.setattr(app_engine.main, "runtime_safety_block_reason", lambda: None)
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: None)
    monkeypatch.setattr(
        engine, "_read_runtime_safety",
        lambda **_: app_engine.permissions.RuntimeSafetyState(False, False),
    )
    progress = start_plan_session(TaskPlan((
        TaskStep(1, "sys.status.query", {"target": "time"}, "先读时间", "R0"),
        TaskStep(2, "shortcut.run", {"name": "合成"}, "待确认动作", "R2"),
        TaskStep(3, "sys.status.query", {"target": "date"}, "尚未开始", "R0"),
    )), dispatch)
    token = progress.session.confirmation_token
    engine._present_orchestration(progress, engine._session_state, label="合成计划")
    engine._speak_text("合成确认播报")

    assert token and executed == [1]
    assert engine._session_state.pending_orchestration is None
    assert [fields["token"] for kind, fields in events if kind == "confirmation_cancelled"] == [token]
    assert [fields["token"] for kind, fields in events if kind == "plan_stopped"] == [token]
    command = engine.commands.get_nowait()
    assert command.command_type == "start_recording"
    assert command.payload["_after_playback"] is True
    assert command.payload["_user_recording"] is False


def test_interrupted_speech_starts_next_recording_without_active_confirmation(
    monkeypatch,
) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    monkeypatch.setattr(app_engine, "_original_speak_text", lambda *args, **kwargs: True)
    monkeypatch.setattr(app_engine, "emit_event", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        engine,
        "_read_runtime_safety",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: None)

    engine._speak_text("普通回答")

    command = engine.commands.get_nowait()
    assert command.command_type == "start_recording"
    assert engine._session_state.pending_orchestration is None


def test_interrupted_confirmation_after_deadline_cancels_and_starts_next_recording(
    monkeypatch,
) -> None:
    import time

    progress = start_plan_session(
        TaskPlan((TaskStep(1, "app.quit", {"app": "Notes"}, "退出备忘录", "R3"),)),
        lambda step, shared: StepOutcome.success("不应执行"),
    )
    progress.session.confirmation_deadline = time.monotonic() - 0.01
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    engine._session_state.pending_orchestration = progress.session
    monkeypatch.setattr(app_engine, "_original_speak_text", lambda *args, **kwargs: True)
    monkeypatch.setattr(app_engine, "emit_event", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        engine,
        "_read_runtime_safety",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: None)

    engine._speak_text("确认卡片播报")

    command = engine.commands.get_nowait()
    assert command.command_type == "start_recording"
    assert engine._session_state.pending_orchestration is None


def test_engine_updates_cloud_consent(monkeypatch) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine.main, "set_cloud_consent", lambda value: None)

    assert engine._dispatch(
        app_engine.parse_command(
            '{"type":"set_cloud_consent","value":true}'
        )
    )

    assert engine._cloud_consent is True


@pytest.mark.parametrize(
    "line",
    [
        "[]",
        "{}",
        '{"id":"c1"}',
        '{"id":1,"type":"start_recording"}',
    ],
)
def test_parse_command_rejects_invalid_objects(line: str) -> None:
    with pytest.raises(ValueError):
        app_engine.parse_command(line)


def test_emit_event_writes_compact_json_line(monkeypatch) -> None:
    output = []

    class Stream:
        def write(self, value: str) -> None:
            output.append(value)

        def flush(self) -> None:
            return None

    monkeypatch.setattr(app_engine, "EVENT_STREAM", Stream())

    app_engine.emit_event("transcript", text="开个终端", final=True)

    assert json.loads(output[0]) == {
        "type": "transcript",
        "text": "开个终端",
        "final": True,
    }
    assert output[0].endswith("\n")


def test_configure_resource_paths_uses_app_root(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("DASHENG_RESOURCE_ROOT", str(tmp_path))
    monkeypatch.setenv("DASHENG_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setattr(
        app_engine.permissions,
        "NativePermissionRunner",
        app_engine.permissions.NativePermissionRunner,
    )
    for module, attribute in [
        (app_engine.main, "PROJECT_ROOT"),
        (app_engine.main, "ENV_PATH"),
        (app_engine.main, "ASR_OBSERVATION_PATH"),
        (app_engine.main, "MODEL_PATH"),
        (app_engine.main, "WHISPER_CLI"),
        (app_engine.permissions, "PROJECT_ROOT"),
        (app_engine.permissions, "PERMISSION_HELPER"),
        (app_engine.barge_in, "PROJECT_ROOT"),
        (app_engine.barge_in, "BARGE_IN_APP"),
        (app_engine.barge_in, "BARGE_IN_HELPER"),
    ]:
        monkeypatch.setattr(module, attribute, getattr(module, attribute))

    app_engine.configure_resource_paths()

    assert app_engine.main.MODEL_PATH == tmp_path / "models" / "whisper"
    assert (
        app_engine.main.WHISPER_CLI
        == tmp_path / "whisper" / "bin" / "whisper-cli"
    )
    assert app_engine.main.PROJECT_ROOT.name == "tmp"
    assert app_engine.main.PROJECT_ROOT.parent == tmp_path / "data"
    assert app_engine.main.ASR_OBSERVATION_PATH.name == "asr_observations.jsonl"
    assert (
        app_engine.permissions.PERMISSION_HELPER
        == tmp_path / "helpers" / "dasheng-permissions"
    )
    assert (
        app_engine.barge_in.BARGE_IN_HELPER
        == tmp_path / "helpers" / "DaShengBargeIn.app"
    )


def test_eventing_executor_emits_started_and_finished(monkeypatch) -> None:
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )

    class Step:
        index = 1
        description = "打开终端"
        risk = "R1"

    class Outcome:
        ok = True
        validated = True
        message = "已打开"

    executor = app_engine.EventingExecutor(lambda step, shared: Outcome())
    result = executor(Step(), {})

    assert result.message == "已打开"
    assert events == [
        (
            "action_started",
            {
                "index": 1,
                "description": "打开终端",
                "risk": "R1",
                "status": "running",
            },
        ),
        (
            "action_finished",
            {
                "index": 1,
                "description": "打开终端",
                "status": "success",
                "message": "已打开",
            },
        ),
    ]


def test_match_intent_event_uses_nested_payload(monkeypatch) -> None:
    events = []
    contexts = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )

    class Match:
        intent = "sys.status.query"
        rid = "R025"
        risk = "R0"
        path = "fast"

    monkeypatch.setattr(
        app_engine,
        "_original_match_intent",
        lambda text, context=None: (
            contexts.append(context) or Match()
        ),
    )

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    result = engine._match_intent("现在几点了", {"mode": "dictate"})

    assert result is not None
    assert contexts == [{"mode": "dictate"}]
    assert events == [
        (
            "intent",
            {
                "intent": {
                    "intent": "sys.status.query",
                    "rid": "R025",
                    "risk": "R0",
                    "path": "fast",
                }
            },
        )
    ]


@pytest.mark.parametrize("enabled", [True, False])
def test_speech_state_and_process_exit_do_not_offer_an_audio_timing_observation(monkeypatch, tmp_path, enabled):
    trace = []
    say = tmp_path / "synthetic-say"
    say.touch(mode=0o700)

    class Input:
        def write(self, text):
            trace.append(("stdin", text))

        def close(self):
            trace.append(("stdin_closed", None))

    class Child:
        stdin = Input()
        stdout = io.StringIO()
        stderr = io.StringIO()
        returncode = 0

        def poll(self):
            return self.returncode

        def wait(self):
            trace.append(("process_exit", self.returncode))
            return self.returncode

    def fake_popen(command, **options):
        assert command == [str(say), "-v", app_engine.main.SAY_VOICE, "-f", "-"]
        assert options["stdin"] == app_engine.subprocess.PIPE
        trace.append(("process_start", None))
        return Child()

    real_backend = app_engine.main.speak_text

    def backend(text, *, barge_in_helper, **kwargs):
        return real_backend(text, say_command=say, barge_in_helper=None, **kwargs)

    monkeypatch.setattr(app_engine.main.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(app_engine, "_original_speak_text", backend)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: trace.append((kind, fields)))
    engine = app_engine.HeadlessEngine(speech_enabled=enabled)
    engine._speak_text("纯合成朗读正文")

    expected = [("state", {"value": "speaking"})]
    if enabled:
        expected.extend([
            ("process_start", None), ("stdin", "纯合成朗读正文"),
            ("stdin_closed", None), ("process_exit", 0),
        ])
    assert trace == expected + [("state", {"value": "idle"})]


def test_headless_reply_uses_either_injected_speech_backend_without_bypassing_safety(monkeypatch):
    monkeypatch.setattr(app_engine, "_original_speak_text", lambda *_a, **_kw: pytest.fail("must not use system say"))
    monkeypatch.setattr(app_engine.main, "locked_plan_can_run_locally", lambda *_a: False)
    monkeypatch.setattr(app_engine.main, "runtime_safety_block_reason", lambda: None)
    captured = []
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **data: events.append((kind, data)))

    def expect_common(name, text, *, rate, stop_requested, **_options):
        assert callable(stop_requested) and stop_requested() is False
        captured.append((name, text, rate))
        return False

    def function_stub(text, **options):
        return expect_common("fixture-function", text, **options)

    class ObjectStub:
        def __call__(self, text, **options):
            return expect_common("fixture-object", text, **options)

    for count, (name, backend) in enumerate(
        (("fixture-function", function_stub), ("fixture-object", ObjectStub())), start=1,
    ):
        events.clear()
        client = app_engine.HeadlessEngine(speech_backend=backend)
        client._speech_rate = 1.2
        monkeypatch.setattr(app_engine.main, "speak_text", client._speak_text)
        client._respond("合成回复", client._session_state, speaking_label="")
        assert ("assistant_reply", {"text": "合成回复"}) in events
        assert captured[-1] == (name, "合成回复", 1.2)

        client._system_state.request_lock()
        client._speak_text("不得送到朗读后端")
        assert len(captured) == count
        assert client._playback_stop is None


@pytest.mark.parametrize("end", ["ordinary", "error", "manual_pause", "screen_locked", "secure_input", "system_suspend"])
def test_playback_completion_cannot_overwrite_an_active_microphone_pause(monkeypatch, end):
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **values: events.append((kind, values)))
    monkeypatch.setattr(app_engine.main, "locked_plan_can_run_locally", lambda *_a: False)
    monkeypatch.setattr(app_engine.main, "runtime_safety_block_reason", lambda: None)

    def fake_playback(_text, **_runtime):
        if end == "error":
            raise RuntimeError("synthetic playback failure")
        if end == "manual_pause":
            assert client._dispatch(app_engine.EngineCommand("pause_microphone", None, {"seconds": 900}))
        elif end == "system_suspend":
            assert client._dispatch(app_engine.EngineCommand("system_suspend", None, {}))
        elif end != "ordinary":
            client._pause_for_safety(end)
        return False

    client = app_engine.HeadlessEngine(speech_backend=fake_playback)
    if end == "error":
        with pytest.raises(RuntimeError, match="synthetic playback failure"):
            client._speak_text("合成播报")
    else:
        client._speak_text("合成播报")
    assert client._playback_stop is None
    states = [values["value"] for kind, values in events if kind == "state"]
    if end in {"ordinary", "error"}:
        assert states == ["speaking", "idle"]
    elif end == "manual_pause":
        assert states == ["speaking"]
        assert any(kind == "microphone_paused" for kind, _ in events)
    else:
        assert states == ["speaking", "paused"]
        assert any(kind == "safety_blocked" for kind, _ in events)


@pytest.mark.parametrize("kind", ["dictation", "confirmation"])
@pytest.mark.parametrize("aborted", [False, True])
def test_abort_discards_late_local_dictation_or_confirmation_before_delivery(monkeypatch, tmp_path, kind, aborted):
    main = app_engine.main
    safe = app_engine.permissions.RuntimeSafetyState(False, False)
    events, writes, executed = [], [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **fields: events.append((name, fields)))
    monkeypatch.setattr(main, "runtime_safety_state", lambda: safe)
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "fixture-no-env")
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "respond", lambda *_a, **_k: None)
    monkeypatch.setattr(main, "resolve_alias", lambda _text: None)
    monkeypatch.setattr(main, "_audit_structured_action", lambda *_a, **_k: None)
    monkeypatch.setattr(main, "should_record_asr_observation", lambda *_a: False)
    monkeypatch.setattr(main, "read_text_context", lambda: app_engine.permissions.TextSelectionContext(
        role="AXTextArea", text="synthetic target", selection_start=0,
        selection_length=0, context_token="fixture",
    ))

    def write(_text, match, **_options):
        if match is None or match.intent != "text.dictate":
            return app_engine.permissions.PermissionCommandResult(handled=False)
        writes.append(match.slots["content"])
        return app_engine.permissions.PermissionCommandResult(True, "合成写入", None, kind="accessibility")

    def execute(step, _shared):
        executed.append(step.intent)
        return StepOutcome.success("合成执行")

    monkeypatch.setattr(main, "handle_accessibility_command", write)
    monkeypatch.setattr(main, "orchestration_executor", lambda _session: execute)
    monkeypatch.setattr(main, "present_orchestration", lambda *_a, **_k: None)
    monkeypatch.setattr(main, "handle_volume_command", lambda _text: executed.append("volume") or "合成音量")
    client = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(main, "transcribe_audio", client._transcribe_audio)
    monkeypatch.setattr(client, "_cloud_transcribe", lambda *_a, **_k: pytest.fail("不得上云"))
    state = client._session_state
    state.silent_mode = True
    state.dictation_mode = kind == "dictation"
    if kind == "confirmation":
        state.pending_orchestration = start_plan_session(
            TaskPlan((TaskStep(1, "shortcut.run", {"name": "合成"}, "测试确认", "R2"),)),
            lambda *_a: pytest.fail("未确认不得执行"),
        ).session
        assert state.pending_orchestration is not None

    def local_transcribe(*_a, **_options):
        assert _options.get("preserve_format", False) is (kind == "dictation")
        if aborted:
            assert client._dispatch(app_engine.EngineCommand("abort", None, {}))
        if kind == "dictation":
            return "合成听写正文"
        return "音量调到30%" if aborted else "确认执行"

    monkeypatch.setattr(app_engine, "_original_transcribe_audio", local_transcribe)
    if aborted:
        cancel = None
        try:
            main.run_voice_turn(state)
        except app_engine.EngineAbort as exc:
            cancel = exc
        assert (writes, executed) == ([], [])
        assert not any(name == "transcript" for name, _ in events)
        assert cancel is not None and "转写已取消" in str(cancel)
    else:
        assert main.run_voice_turn(state)
        assert writes == (["合成听写正文"] if kind == "dictation" else [])
        assert executed == ([] if kind == "dictation" else ["shortcut.run"])


def test_dictation_mode_entry_closes_old_clarification_in_hud_only(monkeypatch) -> None:
    main = app_engine.main
    client = app_engine.HeadlessEngine(speech_enabled=False)
    ready = start_plan_session(
        TaskPlan((TaskStep(1, "app.open", {"app": "default_browser"}, "打开浏览器", "R1"),)),
        lambda *_args: pytest.fail("不得执行旧计划"),
    )
    state = client._session_state
    state.silent_mode = True
    state.pending_orchestration = ready.session
    state.deferred_orchestration = deferred = object()
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "transcribe_audio", lambda _path: "口述模式")
    monkeypatch.setattr(main, "resolve_alias", lambda _text: None)
    monkeypatch.setattr(main, "_audit_structured_action", lambda *_args: None)
    monkeypatch.setattr(main, "should_record_asr_observation", lambda *_a: False)
    monkeypatch.setattr(main, "present_orchestration", client._present_orchestration)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **fields: events.append((name, fields)))

    assert main.run_voice_turn(state)
    assert state.dictation_mode and state.pending_orchestration is None
    assert state.deferred_orchestration is deferred
    assert [name for name, _ in events if name in {
        "plan_stopped", "plan", "action_started", "confirmation_required",
    }] == ["plan_stopped"]
    assert any(name == "assistant_reply" and "继续请重新发起" in fields["text"]
               for name, fields in events)


@pytest.mark.parametrize("dictation", [True, False])
def test_history_uses_dictation_turn_provenance_even_when_blocked(monkeypatch, tmp_path, dictation):
    main = app_engine.main
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    state = engine._session_state
    state.dictation_mode = dictation
    state.silent_mode = True
    fake_body = "合成笔记提到 sudo 测试标记"
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **fields: events.append((name, fields)))
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: fake_body)
    monkeypatch.setattr(engine, "_cloud_transcribe", lambda *_a, **_k: pytest.fail("不得上传"))
    monkeypatch.setattr(main, "match_intent", engine._match_intent)
    monkeypatch.setattr(main, "respond", engine._respond)
    monkeypatch.setattr(main, "resolve_alias", lambda _text: None)
    monkeypatch.setattr(main, "should_record_asr_observation", lambda *_a: False)
    monkeypatch.setattr(main, "read_text_context", lambda: app_engine.permissions.TextSelectionContext(
        role="AXTextArea", text="合成控件", selection_start=0, selection_length=0, context_token="fixture",
    ))

    def reject_writing(_text, intent, **_kwargs):
        assert intent.intent == "blocked"
        return main.PermissionCommandResult(handled=False)

    monkeypatch.setattr(main, "handle_accessibility_command", reject_writing)
    assert main.run_voice_turn(state)
    engine._emit_turn_completed()
    record = next(fields for name, fields in events if name == "turn_completed")
    assert record["intent"]["intent"] == "blocked"
    assert "已拒绝执行" in record["reply"]
    assert record["history_eligible"] is (not dictation)

    if dictation:
        # 同一个引擎退出口述后，下一次普通回合仍可写入本机历史。
        state.dictation_mode = False
        monkeypatch.setattr(engine, "_read_runtime_safety",
                            lambda: app_engine.permissions.RuntimeSafetyState(False, False))
        engine.commands.put(app_engine.EngineCommand("submit_text", None, {"text": "现在几点"}))
        output = tmp_path / "never-opened.wav"
        assert engine._record_audio(output) == output
        monkeypatch.setattr(main, "handle_accessibility_command",
                            lambda *_a, **_k: main.PermissionCommandResult(handled=False))
        monkeypatch.setattr(main, "handle_status_query", lambda _text: "合成报时")
        events.clear()
        assert main.run_voice_turn(state)
        engine._emit_turn_completed()
        record = next(fields for name, fields in events if name == "turn_completed")
        assert record["history_eligible"] is True
        assert record["reply"] == "合成报时"


def test_dictation_turn_is_not_history_eligible(monkeypatch) -> None:
    events = []
    monkeypatch.setattr(
        app_engine,
        "emit_event",
        lambda event_type, **fields: events.append((event_type, fields)),
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._current_transcript = "私密正文"
    engine._current_reply = "已写入"
    engine._current_intent = {
        "intent": "text.dictate",
        "rid": "R027",
        "risk": "R1",
        "path": "fast",
    }

    engine._emit_turn_completed()

    assert events[0][0] == "turn_completed"
    assert events[0][1]["history_eligible"] is False


@pytest.mark.parametrize("outcome", ["failed", "cancelled", "success", "ordinary"])
def test_screen_text_plan_is_not_history_eligible(monkeypatch, outcome):
    from dataclasses import replace

    import orchestration as plans
    import orchestration_actions as actions

    body = "synthetic screen-only body"
    calls = []
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(app_engine, "_original_present_orchestration", lambda *_a, **_kw: None)
    monkeypatch.setattr(app_engine.main, "runtime_safety_block_reason", lambda: None)

    def screen(**_kwargs):
        calls.append("screen")
        return app_engine.permissions.ScreenText("合成窗口", body)

    monkeypatch.setattr(app_engine.permissions, "read_current_window_text", screen)
    monkeypatch.setattr(actions, "handle_status_query", lambda _text: None if outcome == "failed" else "本机状态正常")
    executor = actions.ExistingActionExecutor(check_safety=lambda: None)
    ocr = TaskStep(1, "screen.extract", {"scope": "window", "type": "text"}, "提取窗口文字", "R1")
    status = TaskStep(2, "sys.status.query", {"target": "time"}, "查询本机时间", "R0")
    quit_app = TaskStep(2, "app.quit", {"app": "Notes"}, "退出备忘录", "R3")
    client = app_engine.HeadlessEngine(speech_enabled=False)
    client._current_transcript = "合成命令"
    client._current_intent = {"intent": "agent.multi_action"}
    steps = [ocr, quit_app if outcome == "cancelled" else status] if outcome != "ordinary" else [replace(status, index=1)]
    progress = start_plan_session(TaskPlan(tuple(steps)), executor, max_retries=0)
    if outcome == "cancelled":
        assert progress.session is not None and progress.session.pending_kind == "confirm"
        progress = plans.continue_plan_session(
            progress.session, "取消任务", lambda *_: pytest.fail("不得执行已取消的动作"),
        )
        assert "已取消" in progress.message
    client._present_orchestration(progress, client._session_state, label="合成")
    client._emit_turn_completed()
    assert calls == (["screen"] if outcome != "ordinary" else [])
    if outcome == "failed":
        assert not progress.success
        assert body in next(fields["text"] for name, fields in events if name == "assistant_reply")
    elif outcome in {"success", "ordinary"}:
        assert progress.success
    assert next(fields["history_eligible"] for name, fields in events if name == "turn_completed") is (outcome == "ordinary")


def test_microphone_level_normalizes_pcm() -> None:
    import numpy as np

    silence = np.zeros((256, 1), dtype=np.int16)
    quiet = np.full((256, 1), 64, dtype=np.int16)
    loud = np.full((256, 1), 6553, dtype=np.int16)

    assert app_engine.microphone_level(silence) == 0
    assert 0 < app_engine.microphone_level(quiet) < 0.1
    assert app_engine.microphone_level(loud) > 0.5


def test_microphone_spectrum_separates_voice_bands() -> None:
    import numpy as np

    sample_rate = 16_000
    time_axis = np.arange(512, dtype=np.float32) / sample_rate

    def tone(frequency: float) -> np.ndarray:
        samples = np.sin(2 * np.pi * frequency * time_axis) * 6553
        return samples.astype(np.int16).reshape(-1, 1)

    assert app_engine.microphone_spectrum(tone(120))[0] > 0.5
    assert app_engine.microphone_spectrum(tone(700))[1] > 0.5
    assert app_engine.microphone_spectrum(tone(3000))[2] > 0.5


@pytest.mark.parametrize("lock_fails", [False, True])
def test_own_lock_rejects_queued_and_non_voice_commands_before_system_call(monkeypatch, lock_fails) -> None:
    import orchestration_actions

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    writes: list[tuple[int, bool]] = []
    monkeypatch.setattr(app_engine.fastpath, "read_output_audio_state", lambda: (30, False))
    monkeypatch.setattr(app_engine.fastpath, "restore_output_audio_state", lambda volume, muted: writes.append((volume, muted)))

    step = TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3")
    executor = engine._existing_action_executor()
    waiting = start_plan_session(TaskPlan((step,)), executor)
    assert waiting.waiting
    engine._session_state.pending_orchestration = waiting.session
    engine._dispatch(app_engine.EngineCommand("submit_text", "queued", {"text": "音量调到80%"}))
    assert not engine.commands.empty()
    lock_calls: list[tuple[bool, str | None]] = []

    def lock_screen():
        lock_calls.append((engine.commands.empty(), engine._pending_text))
        # 不依赖系统锁态：在系统调用尚未返回时，设置通道也不能继续改音量。
        engine._dispatch(app_engine.EngineCommand("set_volume", "during", {"volume": 81}))
        if lock_fails:
            raise RuntimeError("系统调用结果不确定")

    monkeypatch.setattr(orchestration_actions, "lock_screen", lock_screen)
    progress = engine._continue_plan_session(waiting.session, "确认执行", executor, confirmation_source="voice")
    assert lock_calls == [(True, None)]
    assert progress.success is not lock_fails
    engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))
    engine._dispatch(app_engine.EngineCommand("set_volume", "after", {"volume": 82}))
    engine._dispatch(app_engine.EngineCommand("rerun_text", None, {"text": "音量调到83%"}))
    assert writes == []
    assert engine.commands.empty()
    assert engine._pending_text is None
    assert engine._dispatch(app_engine.EngineCommand("shutdown", None, {})) is False


@pytest.mark.parametrize("reporting_fails", [False, True])
def test_voice_loop_keeps_engine_running_after_own_lock(monkeypatch, reporting_fails) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    events = []
    turns = []
    resume_attempts = []
    monkeypatch.setattr(app_engine, "emit_event", lambda event, **kw: events.append((event, kw)))

    screen = app_engine.permissions.RuntimeSafetyState(None, False)
    engine._system_state = app_engine.permissions.SystemStateManager(lambda: screen)

    def run_voice_turn(_):
        turns.append("turn")
        if len(turns) > 1:
            resume_attempts.append(engine._system_state.stop_reason)
            engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))
            resume_attempts.append(engine._system_state.stop_reason)
            return False
        engine._quiesce_before_lock(TaskStep(2, "sys.power", {"action": "lock"}, "锁屏", "R3"))
        if reporting_fails:
            raise RuntimeError("模拟锁屏请求后的结果记录失败")
        return True

    monkeypatch.setattr(app_engine.main, "run_voice_turn", run_voice_turn)
    engine._voice_loop()

    assert turns == ["turn", "turn"]
    assert resume_attempts == ["lock_resume_required", "lock_resume_required"]
    assert engine.commands.empty()
    assert ("engine_stopped", {"reason": "lock_requested"}) not in events
    assert any(event == "safety_blocked" and kw["reason"] == "lock_resume_required" for event, kw in events)
    screen = app_engine.permissions.RuntimeSafetyState(False, True)
    engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))
    assert engine._system_state.stop_reason == "lock_resume_required"
    screen = app_engine.permissions.RuntimeSafetyState(False, False)
    engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))
    assert engine._system_state.stop_reason is None
    engine._dispatch(app_engine.EngineCommand("submit_text", None, {"text": "新指令"}))
    assert engine.commands.get_nowait().payload == {"text": "新指令"}


@pytest.mark.parametrize("result", ["success", "retryable", "before_r3", "before_dispatch", "fresh_turn", "wait_for_r3"])
def test_app_plan_declares_all_steps_and_honors_stop_or_confirmation(monkeypatch, result):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._session_state.silent_mode = True
    main = app_engine.main
    calls, events, audit = [], [], []
    original = main.run_voice_turn
    turns = 0

    def run_once(state):
        nonlocal turns
        turns += 1
        try:
            return original(state)
        finally:
            if result != "fresh_turn" or turns == 2:
                engine.running = False

    def local_action(step, _shared):
        calls.append(step.index)
        if len(calls) == 1 and result != "wait_for_r3":
            engine._dispatch(app_engine.EngineCommand("abort", None, {}))
        if result == "retryable":
            return StepOutcome.failure("合成动作失败", retryable=True)
        return StepOutcome.success("合成在途动作完成")

    def append_audit(**fields):
        audit.append(fields)
        if result == "before_dispatch" and len(audit) == 1:
            engine._dispatch(app_engine.EngineCommand("abort", None, {}))

    # 经过真实语音回合、真实 App 执行包装与停止协议，仅以替身代替系统动作。
    transcript = (
        "静音、锁屏"
        if result in {"before_r3", "wait_for_r3"} else "现在几点，音量调到30%，静音"
    )
    def synthetic_input(path):
        engine._pending_text = transcript
        return path

    monkeypatch.setattr(main, "run_voice_turn", run_once)
    monkeypatch.setattr(main, "record_audio", synthetic_input)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(main, "append_asr_observation", lambda *_a, **_k: None)
    monkeypatch.setattr(main, "resolve_alias", lambda *_a, **_k: None)
    monkeypatch.setattr(main, "runtime_safety_block_reason", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "respond", engine._respond)
    monkeypatch.setattr(main, "check_text_turn_current", engine._check_current_text_turn)
    monkeypatch.setattr(main, "ExistingActionExecutor", engine._existing_action_executor)
    monkeypatch.setattr(main, "present_orchestration", engine._present_orchestration)
    monkeypatch.setattr(main, "present_plan_started", engine._present_plan_started)
    monkeypatch.setattr(app_engine, "_original_existing_action_executor", lambda **_: local_action)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))
    monkeypatch.setattr(main.action_audit, "append_event", append_audit)

    engine._voice_loop()

    cards = [(n, fields) for n, (kind, fields) in enumerate(events) if kind == "plan"]
    assert len(cards) == (2 if result in {"fresh_turn", "wait_for_r3"} else 1)
    first, card = cards[0]
    assert [step["index"] for step in card["steps"]] == (
        [1, 2] if result in {"before_r3", "wait_for_r3"} else [1, 2, 3]
    )
    assert not card["waiting"] and card["pending_step_index"] is None
    assert any(
        kind == "transcript" and not fields["continues_plan"]
        for kind, fields in events[:first]
    )
    assert all(n > first for n, (kind, _) in enumerate(events) if kind.startswith("action_"))
    if result == "fresh_turn":
        assert [step["risk"] for step in cards[1][1]["steps"]] == ["R0", "R1", "R1"]
        old_stop = next(n for n, (kind, _) in enumerate(events) if kind == "plan_stopped")
        assert first < old_stop < cards[1][0]
    if result == "wait_for_r3":
        assert calls == [1]
        _n, waiting_card = cards[1]
        assert waiting_card["steps"] == card["steps"]
        assert waiting_card["waiting"] and waiting_card["pending_step_index"] == 2
        pending = engine._session_state.pending_orchestration
        assert pending is not None and pending.pending_kind == "confirm"
        required = [fields for kind, fields in events if kind == "confirmation_required"]
        assert len(required) == 1 and required[0]["token"] == pending.confirmation_token
        assert required[0]["risk"] == "R3"
        return
    if result == "fresh_turn":
        assert calls == [1, 1, 2, 3]
        replies = [fields["text"] for kind, fields in events if kind == "assistant_reply"]
        assert len(replies) == 1 and "任务完成" in replies[0]
        assert [kind for kind, _ in events].count("plan_stopped") == 1
        return
    assert calls == ([] if result == "before_dispatch" else [1]), events
    assert engine._session_state.pending_orchestration is None
    assert not any(kind in {"assistant_reply", "confirmation_required", "turn_completed"} for kind, _ in events)
    assert [(kw["index"], kw["status"]) for kind, kw in events if kind == "action_finished"] == (
        [] if result == "before_dispatch" else [(1, "failure" if result == "retryable" else "success")]
    )
    if result == "before_dispatch":
        assert audit[-1]["status"] == "cancelled"
        assert audit[-1]["result_code"] == "not_dispatched"
    assert "plan_stopped" in [kind for kind, _ in events]
    assert [(item["step_index"], item["event"]) for item in audit] == [
        (1, "action_started"), (1, "action_finished"),
    ]


def test_external_suspend_allows_started_read_only_action_to_return_but_never_runs_next_step(monkeypatch) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._system_state = app_engine.permissions.SystemStateManager(
        lambda: app_engine.permissions.RuntimeSafetyState(False, False)
    )
    monkeypatch.setattr(app_engine.main, "runtime_safety_state", engine._probe_runtime_safety)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda event, **kw: events.append((event, kw)))
    completed = []

    def read_local(step, _):
        assert step.intent == "file.find"
        engine._dispatch(app_engine.EngineCommand("system_suspend", None, {}))
        completed.append(step.intent)
        return StepOutcome.success("本地查找已完成")

    plan = TaskPlan((
        TaskStep(1, "file.find", {"query": "test"}, "查找文件", "R0"),
        TaskStep(2, "app.open", {"app": "TextEdit"}, "打开文本编辑", "R1"),
    ))
    progress = start_plan_session(plan, app_engine.main.runtime_guarded_executor(read_local))
    assert completed == ["file.find"]
    assert progress.safety_block_reason == "screen_lock_unknown"
    assert not progress.success
    assert engine.running
    assert not any(event == "engine_stopped" for event, _ in events)


@pytest.mark.parametrize("locked", [True, None])
def test_lock_or_unknown_blocks_setting_writes_and_drops_queued_commands(monkeypatch, locked) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        engine, "_read_runtime_safety",
        lambda: app_engine.permissions.RuntimeSafetyState(locked, False),
    )
    writes = []
    monkeypatch.setattr(app_engine.fastpath, "read_output_audio_state", lambda: (30, False))
    monkeypatch.setattr(app_engine.fastpath, "restore_output_audio_state", lambda *_: writes.append("volume"))
    monkeypatch.setattr(app_engine.privacy_usage, "clear", lambda: writes.append("privacy"))
    engine._pending_text = "旧请求"
    engine.commands.put(app_engine.EngineCommand("submit_text", "queued", {"text": "旧请求"}))
    engine.commands.put(app_engine.EngineCommand("start_recording", "queued", {}))

    engine._dispatch(app_engine.EngineCommand("set_volume", None, {"volume": 75}))
    engine._dispatch(app_engine.EngineCommand("clear_privacy_usage", None, {}))

    assert writes == []
    assert engine._pending_text is None
    assert engine.commands.empty()
    assert engine._safety_pause_reason == ("screen_locked" if locked else "screen_lock_unknown")


def test_plan_safety_block_propagates_to_app_and_discards_queued_request(monkeypatch) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda event, **kw: events.append((event, kw)))
    monkeypatch.setattr(app_engine.main, "speak_text", lambda _: pytest.fail("unsafe reply must not be spoken"))
    monkeypatch.setattr(
        app_engine.main, "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(None, False),
    )
    step = TaskStep(1, "sys.volume", {"value": 40}, "调整音量", "R1")
    executor = app_engine.main.runtime_guarded_executor(
        lambda *_: pytest.fail("unsafe step must not be called")
    )
    progress = start_plan_session(TaskPlan((step,)), executor)
    engine.commands.put(app_engine.EngineCommand("submit_text", None, {"text": "旧指令"}))
    engine._present_orchestration(progress, engine._session_state, label="锁屏门禁回归")

    assert any(event == "safety_blocked" and kw["reason"] == "screen_lock_unknown" for event, kw in events)
    assert engine.commands.empty()
    assert engine._session_state.pending_orchestration is None


def test_system_suspend_is_one_way_until_explicit_safe_resume(monkeypatch) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda event, **kw: events.append((event, kw)))
    safe = app_engine.permissions.RuntimeSafetyState(False, False)
    unsafe = app_engine.permissions.RuntimeSafetyState(None, False)
    state = [safe]
    monkeypatch.setattr(app_engine.permissions, "runtime_safety_state", lambda: state[0])
    writes = []
    monkeypatch.setattr(app_engine.fastpath, "read_output_audio_state", lambda: (30, False))
    monkeypatch.setattr(
        app_engine.fastpath, "restore_output_audio_state",
        lambda volume, _: writes.append(volume),
    )
    engine._pending_text = "旧请求"
    engine.commands.put(app_engine.EngineCommand("submit_text", None, {"text": "旧请求"}))

    engine._dispatch(app_engine.EngineCommand("system_suspend", None, {}))
    assert engine._pending_text is None
    assert engine.commands.empty()
    assert engine._read_runtime_safety().safe is False
    engine._dispatch(app_engine.EngineCommand("set_volume", None, {"volume": 68}))
    engine._dispatch(app_engine.EngineCommand("submit_text", None, {"text": "不能重新排队"}))
    assert not writes and engine.commands.empty()

    # 唤醒或一次可读状态不能自动解除暂停；正常状态的显式恢复才允许。
    state[0] = unsafe
    engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))
    assert engine._read_runtime_safety().safe is False
    state[0] = safe
    assert engine._read_runtime_safety().safe is False
    engine._dispatch(app_engine.EngineCommand("resume_microphone", None, {}))
    assert engine._read_runtime_safety().safe is True
    engine._dispatch(app_engine.EngineCommand("set_volume", None, {"volume": 69}))
    assert writes == [69]
    assert any(event == "safety_blocked" and kw["reason"] == "system_session_suspended"
               for event, kw in events)


def test_suspension_invalidates_safety_sample_already_in_flight(monkeypatch) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_args, **_kwargs: None)

    def sample():
        engine._dispatch(app_engine.EngineCommand("system_suspend", None, {}))
        return app_engine.permissions.RuntimeSafetyState(False, False)

    monkeypatch.setattr(app_engine.permissions, "runtime_safety_state", sample)
    assert not engine._probe_runtime_safety().safe


def test_own_lock_revokes_shared_safety_before_os_call(monkeypatch) -> None:
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        app_engine.permissions, "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(False, False),
    )
    monkeypatch.setattr(
        app_engine, "_original_speak_text",
        lambda *_args, **_kwargs: pytest.fail("锁屏请求后不能开始播报"),
    )
    engine._quiesce_before_lock(TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3"))

    assert not engine._probe_runtime_safety().safe
    engine._speak_text("不应再播报")


def test_turn_timing_measures_real_stage_boundaries_without_repeating_text(tmp_path, monkeypatch):
    import io
    from types import SimpleNamespace

    log = tmp_path / "engine-events.jsonl"
    log.touch()
    wire = io.StringIO()
    clock = [100.0]
    monkeypatch.setenv("DASHENG_ACCEPTANCE_LOG", str(log))
    monkeypatch.setattr(app_engine, "EVENT_STREAM", wire)
    monkeypatch.setattr(app_engine, "time", SimpleNamespace(monotonic=lambda: clock[0]))

    def transcribe(*_args, **_kwargs):
        clock[0] += 0.25
        return "搜网页 private-utterance"

    monkeypatch.setattr(app_engine, "_original_transcribe_audio", transcribe)
    monkeypatch.setattr(app_engine, "_original_respond", lambda *_args, **_kwargs: None)
    client = app_engine.HeadlessEngine(speech_enabled=False)
    client._turn_started = clock[0]
    client._transcribe_audio(tmp_path / "unused.wav")
    clock[0] += 0.5
    client._respond("private-answer", client._session_state, speaking_label="")
    client._emit_turn_completed()

    timing = next(row for line in wire.getvalue().splitlines()
                  if (row := json.loads(line))["type"] == "turn_timing")
    assert timing == {"type": "turn_timing", "recording_ms": None, "asr_ms": 250.0, "reply_ready_ms": 500.0}
    stored = next(row for line in log.read_text().splitlines()
                  if (row := json.loads(line))["type"] == "turn_timing")
    assert {k: stored[k] for k in timing} == timing
    assert "private-" not in log.read_text()


def test_text_injection_has_no_recording_or_asr_measurement(monkeypatch, tmp_path):
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    client = app_engine.HeadlessEngine(speech_enabled=False)
    client._pending_text = "现在几点"
    client._transcribe_audio(tmp_path / "unused.wav")
    client._emit_turn_completed()

    _, timing = next(pair for pair in events if pair[0] == "turn_timing")
    assert timing == {"recording_ms": None, "asr_ms": None, "reply_ready_ms": None}


@pytest.mark.parametrize(("mode", "routing", "asr_ms"), [
    ("local", "local", 250.0),
    ("repair", "cloud", 1000.0),
    ("failed", "failed", None),
])
def test_asr_final_timing_distinguishes_local_repair_and_missing_success(tmp_path, monkeypatch, mode, routing, asr_ms):
    from types import SimpleNamespace

    log = tmp_path / "engine-events.jsonl"
    log.touch()
    wire = io.StringIO()
    clock = [100.0]
    monkeypatch.setenv("DASHENG_ACCEPTANCE_LOG", str(log))
    monkeypatch.setattr(app_engine, "EVENT_STREAM", wire)
    monkeypatch.setattr(app_engine, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    client = app_engine.HeadlessEngine(speech_enabled=False)
    client._asr_settings = app_engine.models_gateway.Settings("local_repair", "synthetic", "")
    client._cloud_recording = True
    monkeypatch.setattr(client, "_cloud_asr_safe", lambda: True)
    monkeypatch.setattr(app_engine.main, "resolve_alias", lambda *_a, **_k: None)
    cloud_calls = []

    def transcribe_local(*_a, **_k):
        clock[0] += 0.25
        return "现在几点" if mode == "local" else "合成非命令片段"

    def fake_repair(_path, _model, *, may_send):
        assert may_send()
        cloud_calls.append("synthetic")
        clock[0] += 0.75
        if mode == "failed":
            raise app_engine.models_gateway.CloudASRError("timeout")
        return "现在几点"

    monkeypatch.setattr(app_engine, "_original_transcribe_audio", transcribe_local)
    monkeypatch.setattr(client, "_cloud_transcribe", fake_repair)
    client._turn_started = clock[0]
    clock[0] += 10.0  # 模拟手动采音/WAV 准备，不属于 ASR 阶段。
    if mode == "failed":
        with pytest.raises(app_engine.main.UnclearSpeech):
            client._transcribe_audio(tmp_path / "synthetic-not-opened.wav")
    else:
        assert client._transcribe_audio(tmp_path / "synthetic-not-opened.wav") == "现在几点"
    client._publish_reply("仅用于测试的结果")
    client._emit_turn_completed()

    events = [json.loads(line) for line in log.read_text().splitlines()]
    assert [event["route"] for event in events if event["type"] == "asr_route"] == [routing]
    assert [event["asr_ms"] for event in events if event["type"] == "turn_timing"] == [asr_ms]
    assert len(cloud_calls) == (mode != "local")
    assert all("text" not in event and "transcript" not in event and "reply" not in event for event in events)


def test_transcript_describes_actual_plan_continuation(tmp_path, monkeypatch):
    events = []
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    step = TaskStep(1, "app.quit", {"app": "Notes"}, "退出备忘录", "R3")
    session = start_plan_session(TaskPlan((step,)), lambda *_: pytest.fail("不得执行")).session
    assert session is not None

    for pending in (session, None):
        engine._session_state.pending_orchestration = pending
        engine._pending_text = "确认执行"
        engine._transcribe_audio(tmp_path / "unused.wav")
        transcript = next(fields for kind, fields in reversed(events) if kind == "transcript")
        assert transcript["continues_plan"] is (pending is not None)


def test_orchestration_end_emits_stop_only_for_unsuccessful_terminal_result(monkeypatch):
    events = []
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(app_engine, "_original_present_orchestration", lambda *_a, **_kw: None)
    ready = start_plan_session(
        TaskPlan((TaskStep(1, "app.quit", {"app": "Notes"}, "退出备忘录", "R3"),)),
        lambda *_: pytest.fail("不得执行"),
    )
    monkeypatch.setattr(engine, "_risk_context", lambda *_: {})
    monkeypatch.setattr(engine, "_append_risk_audit", lambda *_a, **_kw: None)
    engine._present_orchestration(ready, engine._session_state, label="测试")
    for success in (True, False):
        engine._present_orchestration(
            app_engine.main.OrchestrationProgress("结果", "结果", None, success=success),
            engine._session_state, label="测试",
        )
    assert [kind for kind, _ in events if kind == "plan_stopped"] == ["plan_stopped"]


def test_discarding_stale_volume_undo_notifies_native_hud_only_when_empty(monkeypatch):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    state = engine._session_state
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    appearance = {"kind": "appearance", "mode": "dark"}
    volume = {"kind": "volume", "volume": 25}

    state.last_undo = app_engine.main.UndoRecord("旧计划", (appearance, volume))
    state.discard_volume_undo()
    assert state.last_undo.snapshots == (appearance,)
    assert not events

    state.last_undo = app_engine.main.UndoRecord("旧计划", (volume,))
    state.discard_volume_undo()
    state.discard_volume_undo()
    assert state.last_undo is None
    assert events == [("undo_unavailable", {})]


def test_hud_undo_is_bound_to_rendered_record_at_queue_consumption(monkeypatch, tmp_path):
    import undo

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    engine.running = True
    safe = app_engine.permissions.RuntimeSafetyState(False, False)
    events, restored = [], []
    clock = [100.0]
    monkeypatch.setattr(app_engine.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(app_engine, "_hud_undo_uptime_ns", lambda: round(clock[0] * 1_000_000_000), raising=False)
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: safe)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: safe)
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "append_asr_observation", lambda *_: None)
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(undo, "_restore_snapshot", restored.append)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))

    def offer(snapshot):
        engine._present_orchestration(
            main.OrchestrationProgress("合成", "", None, undo_snapshots=(snapshot,)),
            state, label="合成",
        )
        kind, event = events[-1]
        assert kind == "undo_available"
        assert event["undo_deadline_uptime_ns"] == round((clock[0] + 10) * 1_000_000_000)
        return event["token"]

    def click(token=None):
        payload = {"text": "撤销刚才的操作"}  # Must not be used as a fallback.
        if token is not None:
            payload["token"] = token
        assert engine._dispatch(app_engine.EngineCommand("undo_execution", None, payload))

    def consume():
        engine.commands.put(app_engine.EngineCommand("abort", None, {}))
        with pytest.raises(app_engine.EngineAbort):
            engine._record_audio(tmp_path / "unused.wav")

    def rejections():
        return [
            fields["text"] for kind, fields in events
            if kind == "assistant_reply" and "未执行撤销" in fields["text"]
        ]

    a = {"kind": "volume", "volume": 10, "muted": False}
    b = {"kind": "volume", "volume": 20, "muted": False}
    token_a = offer(a)
    click(token_a)
    token_b = offer(b)
    assert token_a != token_b
    consume()
    assert restored == [] and state.last_undo.snapshots == (b,)
    assert len(rejections()) == 1

    click()
    click("not-issued-by-this-engine")
    clock[0] += 9.99
    click(token_b)
    click(token_b)
    consume()
    assert restored == [b] and state.last_undo is None
    assert len(rejections()) == 4

    token_a = offer(a)
    clock[0] += 10.0
    click(token_a)
    consume()
    assert restored == [b] and state.last_undo.snapshots == (a,)
    assert len(rejections()) == 5

    # A fresh spoken instruction is not the expiring HUD button.
    clock[0] += 60.0
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "transcribe_audio", lambda _: "撤销刚才的操作")
    assert main.run_voice_turn(state)
    assert restored == [b, a] and state.last_undo is None


def test_hud_undo_without_shared_clock_does_not_offer_or_redeem(monkeypatch):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    main = app_engine.main
    state = engine._session_state
    events = []
    clock = [1]
    monkeypatch.setattr(app_engine, "_hud_undo_uptime_ns", lambda: clock[0])
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(app_engine, "_original_present_orchestration", lambda *_a, **_kw: None)
    monkeypatch.setattr(main, "perform_recent_undo", lambda *_a, **_kw: pytest.fail("不得撤销"))
    progress = main.OrchestrationProgress(
        "合成", "", None, undo_snapshots=({"kind": "volume", "volume": 10},),
    )
    engine._present_orchestration(progress, state, label="合成")
    token = events[-1][1]["token"]
    clock[0] = None
    engine._use_hud_undo(app_engine.EngineCommand("undo_execution", None, {"token": token}))
    assert state.last_undo is not None
    assert events[-1][0] == "assistant_reply"
    assert "未执行撤销" in events[-1][1]["text"]

    engine._present_orchestration(progress, state, label="合成")
    assert events[-1] == ("undo_unavailable", {})
    assert state.last_undo is not None  # Still available to the unchanged voice route.


def test_new_plan_without_undo_snapshot_clears_previous_undo(monkeypatch):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    state = engine._session_state
    state.silent_mode = True
    state.last_undo = app_engine.main.UndoRecord("旧计划", ({"kind": "volume", "volume": 25},))
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))

    engine._present_orchestration(
        app_engine.main.OrchestrationProgress("查询完成", "查询完成", None, success=True),
        state, label="新计划",
    )

    assert state.last_undo is None
    assert [kind for kind, _ in events if kind.startswith("undo_")] == ["undo_unavailable"]


@pytest.mark.parametrize("stop_reason", ["system_session_suspended", "lock_resume_required"])
def test_first_fresh_recording_after_unlock_resumes_same_engine(monkeypatch, stop_reason):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    events, microphone_checks = [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **info: events.append((kind, info)))
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: microphone_checks.append(True))
    state = [app_engine.permissions.RuntimeSafetyState(True, False)]
    monkeypatch.setattr(app_engine.permissions, "runtime_safety_state", lambda: state[0])
    engine.commands.put(app_engine.EngineCommand("submit_text", "old", {"text": "旧指令"}))
    if stop_reason == "system_session_suspended":
        engine._dispatch(app_engine.EngineCommand("system_suspend", None, {}))
    else:
        engine._quiesce_before_lock(TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3"))
        engine._dispatch(app_engine.EngineCommand("start_recording", "during-lock", {}), user_recording=True)
        assert engine.commands.empty()
        assert engine._system_state.finish_lock_request()
        engine._pause_for_safety(stop_reason)

    def start(id, trusted=True):
        engine._dispatch(app_engine.EngineCommand("start_recording", id, {"_user_recording": True}),
                         user_recording=trusted)

    for protected in (app_engine.permissions.RuntimeSafetyState(True, False),
                      app_engine.permissions.RuntimeSafetyState(None, False),
                      app_engine.permissions.RuntimeSafetyState(False, True)):
        state[0] = protected
        start("blocked")
        assert engine._system_state.stop_reason == stop_reason
        assert engine.commands.empty()
    state[0] = app_engine.permissions.RuntimeSafetyState(False, False)
    start("untrusted", trusted=False)
    assert engine._system_state.stop_reason == stop_reason
    assert engine.commands.empty() and not microphone_checks
    start("fresh")
    assert engine.running and engine._system_state.stop_reason is None
    assert engine._safety_pause_reason is None
    assert engine.commands.get_nowait().request_id == "fresh"
    assert engine.commands.empty() and len(microphone_checks) == 1
    assert [kind for kind, _ in events].count("safety_resumed") == 1


def test_recording_after_unlock_does_not_override_manual_pause(monkeypatch):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_, **__: None)
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: pytest.fail("must not use mic"))
    monkeypatch.setattr(app_engine.permissions, "runtime_safety_state",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    engine._dispatch(app_engine.EngineCommand("pause_microphone", None, {"seconds": 900}))
    pause = engine._paused_until
    engine._dispatch(app_engine.EngineCommand("system_suspend", None, {}))
    engine._dispatch(app_engine.EngineCommand("start_recording", "fresh", {}), user_recording=True)
    assert engine._paused_until == pause
    assert engine.commands.empty()


@pytest.mark.parametrize("scenario", ["success", "write_error", "read_error", "audit_start", "audit_finish", "locked"])
def test_settings_system_volume_persists_r1_audit_without_repeating_write(monkeypatch, tmp_path, scenario):
    import action_audit

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(scenario == "locked", False))
    monkeypatch.setattr(engine, "_pause_for_safety", lambda *_: None)
    events, writes, attempts = [], [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))

    def read():
        if scenario == "read_error":
            raise RuntimeError("fixture read failed")
        return 31, True

    def write(volume, muted):
        writes.append((volume, muted))
        assert [item["event"] for item in attempts] == ["action_started"]
        if scenario == "write_error":
            raise RuntimeError("fixture write failed")

    path = tmp_path / "synthetic-action-audit.jsonl"
    append = action_audit.append_event

    def audit(**record):
        attempts.append(record)
        if ((scenario == "audit_start" and record["event"] == "action_started")
                or (scenario == "audit_finish" and record["event"] == "action_finished")):
            raise action_audit.ActionAuditError("fixture audit failed")
        append(**record, path=path)

    monkeypatch.setattr(app_engine.fastpath, "read_output_audio_state", read)
    monkeypatch.setattr(app_engine.fastpath, "restore_output_audio_state", write)
    monkeypatch.setattr(action_audit, "append_event", audit)
    command = app_engine.EngineCommand("set_volume", "fixture-slider", {"volume": 64})
    assert engine._dispatch(command)
    writes_expected = scenario in {"success", "write_error", "audit_finish"}
    assert writes == ([(64, True)] if writes_expected else [])
    records = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    if scenario in {"success", "write_error", "audit_finish"}:
        expected = ["action_started"] if scenario == "audit_finish" else ["action_started", "action_finished"]
        assert [item["event"] for item in records] == expected
        assert len({item["action_id"] for item in records}) == 1
        assert all((item["intent"], item["risk"], item["source"]) ==
                   ("sys.volume.set", "R1", "settings_slider") for item in records)
        assert all(not ({"transcript", "volume", "muted"} & item.keys()) for item in records)
    else:
        assert records == []
    if scenario in {"success", "write_error"}:
        assert records[-1]["status"] == ("succeeded" if scenario == "success" else "failed")
    if scenario == "success":
        assert ("audio_state", {"volume": 64, "muted": True}) in events
    else:
        assert all(kind != "audio_state" for kind, _ in events)
    if scenario in {"audit_start", "audit_finish"}:
        errors = [fields for kind, fields in events if kind == "error"]
        assert len(errors) == 1 and "审计" in errors[0]["message"]
        assert ("未执行" if scenario == "audit_start" else "可能已执行") in errors[0]["message"]


@pytest.mark.parametrize("phase", ["after_device_selection", "at_stop"])
@pytest.mark.parametrize("session_state", ["safe", "locked", "secure", "unknown"])
def test_recording_rechecks_session_before_open_and_before_wav_delivery(
    monkeypatch, tmp_path, phase, session_state,
):
    import numpy as np
    from types import SimpleNamespace

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    state_type = app_engine.permissions.RuntimeSafetyState
    safe = state_type(False, False)
    changed = {
        "safe": safe,
        "locked": state_type(True, False),
        "secure": state_type(False, True),
        "unknown": state_type(None, False),
    }[session_state]
    sampled_state = safe
    switch_at_boundary = True
    events, audio_stream = [], []
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: sampled_state)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(app_engine.time, "monotonic", lambda: 1.0)
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: None)

    def resolve(**_):
        nonlocal sampled_state
        if switch_at_boundary and phase == "after_device_selection":
            sampled_state = changed
        return SimpleNamespace(index=None)

    class SyntheticStream:
        def __init__(self, *, callback, **_):
            audio_stream.append("constructed")
            self.callback = callback

        def __enter__(self):
            nonlocal sampled_state
            audio_stream.append("started")
            self.callback(np.zeros((100, 1), dtype=np.int16), 100, None, None)
            if switch_at_boundary and phase == "at_stop":
                sampled_state = changed
            engine.commands.put(app_engine.EngineCommand("stop_recording", None, {}))
            return self

        def __exit__(self, *_):
            audio_stream.append("closed")

    monkeypatch.setattr(app_engine.main, "resolve_input_device", resolve)
    monkeypatch.setattr(app_engine.main.sd, "InputStream", SyntheticStream)
    assert engine._dispatch(app_engine.EngineCommand("start_recording", "fixture", {}), user_recording=True)
    output = tmp_path / "synthetic-audio.wav"

    if session_state == "safe":
        assert engine._record_audio(output) == output
        assert output.read_bytes().startswith(b"RIFF")
        assert any(kind == "recording_complete" for kind, _ in events)
    else:
        with pytest.raises(app_engine.RuntimeSafetyPause) as blocked:
            engine._record_audio(output)
        assert blocked.value.reason == changed.pause_reason
        assert not output.exists()
        assert not any(kind == "recording_complete" for kind, _ in events)
    if phase == "after_device_selection" and session_state != "safe":
        assert not audio_stream
        assert not any(kind == "recording" for kind, _ in events)
    else:
        assert audio_stream == ["constructed", "started", "closed"]
        assert any(kind == "recording" and not fields["active"] for kind, fields in events)

    if phase == "after_device_selection" and session_state == "secure":
        engine._pause_for_safety("secure_input")
        sampled_state = safe
        switch_at_boundary = False
        assert engine._dispatch(app_engine.EngineCommand("start_recording", "explicit-retry", {}), user_recording=True)
        assert engine._record_audio(output) == output
        assert output.read_bytes().startswith(b"RIFF")
        assert audio_stream == ["constructed", "started", "closed"]
        assert any(kind == "safety_resumed" for kind, _ in events)


@pytest.mark.parametrize("phrase,eligible", [
    ("总结选中内容", False), ("解释选中的这段", False),
    ("这页里提到的截止时间是哪天", True),
])
def test_explicit_screen_selection_does_not_store_reply_in_history(monkeypatch, phrase, eligible):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    assert engine._match_intent(phrase) is not None
    for reply in ("合成回答可能复述选区", "已经停止，未发送"):
        engine._current_reply = reply
        engine._emit_turn_completed()
        event = [fields for kind, fields in events if kind == "turn_completed"][-1]
        assert event["history_eligible"] is eligible


def test_screen_reply_replays_without_history_even_after_multiple_repeats(monkeypatch, tmp_path):
    main = app_engine.main
    import screen_context
    from permissions import RuntimeSafetyState, ScreenText

    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "no-config")
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    state = engine._session_state
    state.silent_mode = True
    events, spoken = [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **values: events.append((name, values)))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "speak_text", spoken.append)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(main, "match_intent", engine._match_intent)
    monkeypatch.setattr(main, "respond", engine._respond)
    monkeypatch.setattr(main, "append_asr_observation", lambda *_a, **_kw: None)
    monkeypatch.setattr(main, "resolve_alias", lambda _text: None)
    monkeypatch.setattr(screen_context, "read_current_window_text", lambda: ScreenText("fixture", "FAKE-WINDOW"))
    monkeypatch.setattr(screen_context, "read_bound_selected_text", lambda: ("FAKE-SELECTION", "binding"))
    monkeypatch.setattr(main, "chat_from_system_prompt",
                        lambda _system, user, **kw: (kw["before_send_check"](), user.splitlines()[1])[1])
    monkeypatch.setattr(main, "chat_completion", lambda *_a, **_kw: "普通回答")

    def turn(phrase):
        engine._current_history_eligible = True
        engine._current_reply = ""
        engine._pending_text = phrase
        assert main.run_voice_turn(state)
        engine._emit_turn_completed()
        return [value for kind, value in events if kind == "turn_completed"][-1]

    for phrase, mark in (("这个报错是什么意思", "FAKE-WINDOW"), ("总结选中内容", "FAKE-SELECTION")):
        turn(phrase)
        for repeat in ("再说一遍", "刚才说什么", "读一下上一条回复"):
            before = len(events)
            state.silent_mode = repeat != "读一下上一条回复"
            event = turn(repeat)
            state.silent_mode = True
            assert event["history_eligible"] is False
            assert mark not in event["reply"]
            assert state.last_reply_from_screen
            assert mark in state.last_reply
            if repeat != "读一下上一条回复":
                assert any(kind == "assistant_reply" and mark in value["text"]
                           for kind, value in events[before:])
            else:
                assert mark in spoken[-1]

    ordinary = turn("你好，今天想聊天")
    assert ordinary["history_eligible"]
    assert state.last_reply == "普通回答" and not state.last_reply_from_screen
    replay = turn("再说一遍")
    assert replay["reply"] == "普通回答" and replay["history_eligible"]
    audit = (tmp_path / "audit.jsonl").read_text()
    assert "screen.explain" in audit and "session.control" in audit
    assert "FAKE-WINDOW" not in audit and "FAKE-SELECTION" not in audit


@pytest.mark.parametrize("silent", [True, False])
@pytest.mark.parametrize("phrase,label", [("这个报错是什么意思", "屏幕解释"), ("总结选中内容", "屏幕总结")])
def test_screen_answer_reaches_app_display_independently_of_speech_and_history(
    monkeypatch, tmp_path, silent, phrase, label,
):
    import screen_context
    from permissions import RuntimeSafetyState, ScreenText

    main = app_engine.main
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "no-config")
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    spoken, events = [], []
    engine = app_engine.HeadlessEngine(speech_backend=lambda text, **_kw: spoken.append(text) or False)
    state = engine._session_state
    state.silent_mode = silent
    marker = "SYNTHETIC-FIRST-ANSWER"
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **fields: events.append((name, fields)))
    monkeypatch.setattr(main, "runtime_safety_state", lambda: RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(main, "match_intent", engine._match_intent)
    monkeypatch.setattr(main, "speak_text", engine._speak_text)
    monkeypatch.setattr(main, "respond", engine._respond)
    attach = getattr(engine, "_present_screen_context_result", None)
    if attach is not None:
        monkeypatch.setattr(main, "present_screen_context_result", attach)
    monkeypatch.setattr(main, "append_asr_observation", lambda *_a, **_kw: None)
    monkeypatch.setattr(main, "resolve_alias", lambda _text: None)
    monkeypatch.setattr(screen_context, "read_current_window_text", lambda: ScreenText("fixture", "FAKE-WINDOW"))
    monkeypatch.setattr(screen_context, "read_bound_selected_text", lambda: ("FAKE-SELECTION", "bound"))
    monkeypatch.setattr(main, "chat_from_system_prompt",
                        lambda _system, _user, **kw: (kw["before_send_check"](), marker)[1])

    engine._pending_text = phrase
    assert main.run_voice_turn(state)
    engine._emit_turn_completed()
    assert spoken == ([] if silent else [marker])
    assert marker in state.last_reply
    displayed = [fields["text"] for kind, fields in events if kind == "assistant_reply"]
    assert displayed == [f"{label}：{marker}"]
    completed = [fields for kind, fields in events if kind == "turn_completed"][-1]
    assert marker not in completed["reply"]
    assert marker not in (tmp_path / "audit.jsonl").read_text()


@pytest.mark.parametrize("mode", ["settles", "persistent", "expired", "no_listener", "muted", "locked", "forged"])
def test_hotkey_just_after_natural_playback_only_rechecks_recent_listener(monkeypatch, tmp_path, mode):
    now = [10.0]
    calls = []
    events = []
    safe = app_engine.permissions.RuntimeSafetyState(False, False)
    monkeypatch.setattr(app_engine.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(app_engine.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))
    monkeypatch.setattr(app_engine.main, "runtime_safety_block_reason", lambda: None)

    def speech(_text, **options):
        if mode not in {"no_listener", "forged"}:
            options.get("on_listener_started", lambda: None)()
        return False

    engine = app_engine.HeadlessEngine(speech_enabled=mode != "muted", speech_backend=speech)
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: safe)

    def emit(kind, **fields):
        events.append((kind, fields))
        if kind == "microphone_busy":
            engine.running = False

    def occupancy():
        calls.append("probe")
        if mode != "settles" or calls.count("probe") == 1:
            raise app_engine.permissions.MicrophoneBusy("默认输入设备报忙")

    class InputReached(Exception):
        pass

    def open_input(**_options):
        calls.append("open")
        raise InputReached

    monkeypatch.setattr(app_engine, "emit_event", emit)
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", occupancy)
    monkeypatch.setattr(app_engine.main, "resolve_input_device", lambda **_kw: type("Device", (), {"index": None})())
    monkeypatch.setattr(app_engine.main.sd, "InputStream", open_input)
    engine._speak_text("合成报时")
    assert events[-1] == ("state", {"value": "idle"})
    assert engine._playback_stop is None
    now[0] += 0.30 if mode == "expired" else 0.04
    if mode == "locked":
        monkeypatch.setattr(engine, "_read_runtime_safety",
                            lambda: app_engine.permissions.RuntimeSafetyState(True, False))
    payload = {"_playback_recheck_until": 99, "_after_playback": True} if mode == "forged" else {}
    engine._dispatch(app_engine.EngineCommand("start_recording", None, payload), user_recording=True)

    if mode == "locked":
        assert calls == []
        assert engine.commands.empty()
        assert any(kind == "safety_blocked" for kind, _ in events)
    elif mode in {"settles", "persistent"}:
        assert calls == [], "交给已有 worker，别在空闲界面下提前报忙"
        with pytest.raises(InputReached if mode == "settles" else RuntimeError):
            engine._record_audio(tmp_path / "must-not-write.wav")
        if mode == "settles":
            assert calls == ["probe", "probe", "open"]
            assert not any(kind == "microphone_busy" for kind, _ in events)
        else:
            assert "open" not in calls
            assert 2 <= len(calls) <= 7
            assert now[0] == pytest.approx(10.25)
            assert any(kind == "microphone_busy" for kind, _ in events)
    else:
        assert calls == ["probe"]
        assert engine.commands.empty()
        assert any(kind == "microphone_busy" for kind, _ in events)


@pytest.mark.parametrize("safe_to_record", [True, False])
def test_record_key_stops_current_speech_before_slow_safety_probe(monkeypatch, safe_to_record):
    monkeypatch.setattr(app_engine.main, "runtime_safety_block_reason", lambda: None)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_args, **_kwargs: None)
    engine = app_engine.HeadlessEngine()
    seen = []

    def say(_text, *, stop_requested, **_kwargs):
        def check(*, for_resume=False):
            seen.append(stop_requested())
            return app_engine.permissions.RuntimeSafetyState(not safe_to_record, False)

        monkeypatch.setattr(engine, "_read_runtime_safety", check)
        engine._dispatch(app_engine.EngineCommand("start_recording", None, {}), user_recording=True)
        assert stop_requested()
        return False

    monkeypatch.setattr(app_engine, "_original_speak_text", say)
    engine._speak_text("合成报时")
    assert seen == [True], "停止正在播放的声音不能等待录音许可查询"
    assert engine.commands.empty() is (not safe_to_record)
