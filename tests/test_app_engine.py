import json
from pathlib import Path

import pytest

import app_engine
from orchestration import (
    StepOutcome,
    TaskPlan,
    TaskStep,
    start_plan_session,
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


def test_engine_accepts_one_time_gui_confirmation_command(monkeypatch) -> None:
    monkeypatch.setattr(
        app_engine.permissions,
        "runtime_safety_state",
        lambda: app_engine.permissions.RuntimeSafetyState(
            screen_locked=False,
            secure_input=False,
        ),
    )
    command = app_engine.parse_command(
        '{"id":"confirm","type":"confirm_execution",'
        '"index":2,"token":"opaque-token"}'
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)

    assert engine._dispatch(command)
    queued = engine.commands.get_nowait()
    assert queued.command_type == "confirm_execution"
    assert queued.payload["index"] == 2
    assert queued.payload["token"] == "opaque-token"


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
        '{"type":"start_recording"}'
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
        {"text": "确认执行", "final": True},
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
        lambda progress, state, *, label: None,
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
        lambda text: Match(),
    )

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    result = engine._match_intent("现在几点了")

    assert result is not None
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
