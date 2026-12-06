import json

import pytest

import app_engine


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
