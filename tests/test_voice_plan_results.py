"""用合成语音文字覆盖真实 App 编排至本机朗读的边界。"""

from datetime import datetime

import pytest

import app_engine
import fastpath
import main
import orchestration_actions
from permissions import RuntimeSafetyState


UTTERANCE = "今天几号 然后今天星期几 然后现在几点"


def run_plan(monkeypatch, tmp_path, utterance, *, source="voice", silent=False, mode="normal"):
    spoken, events, queries = [], [], []
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "actions.jsonl"))
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    engine._speech_backend = lambda text, **_kwargs: spoken.append(text)
    state = engine._session_state
    state.silent_mode = silent
    safe = RuntimeSafetyState(False, False)
    moment = datetime(2026, 12, 11, 8, 39)

    def query(text):
        queries.append(text)
        if mode == "failure" and text == "现在几点":
            return None
        if text == "本机 IP":
            return "SYNTHETIC-LOCAL-ADDRESS"
        return fastpath.handle_status_query(text, now=moment)

    def no_network(*_args, **_kwargs):
        pytest.fail("本机合成查询不应调用云问答")

    monkeypatch.setattr(orchestration_actions, "handle_status_query", query)
    monkeypatch.setattr(app_engine, "emit_event", lambda event, **values: events.append((event, values)))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: safe)
    monkeypatch.setattr(main, "runtime_safety_block_reason",
                        lambda: "secure_input" if mode == "protected" and len(queries) == 3 else None)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(engine, "_route_asr", lambda *_args, **_kwargs: utterance)
    monkeypatch.setattr(main, "locked_plan_can_run_locally", engine._locked_plan_can_run_locally)
    monkeypatch.setattr(main, "ExistingActionExecutor", engine._existing_action_executor)
    monkeypatch.setattr(main, "present_plan_started", engine._present_plan_started)
    monkeypatch.setattr(main, "present_orchestration", engine._present_orchestration)
    monkeypatch.setattr(main, "speak_text", engine._speak_text)
    monkeypatch.setattr(main, "append_asr_observation", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(main, "resolve_alias", lambda _text: None)
    monkeypatch.setattr(main, "chat_completion", no_network)
    if source == "terminal":
        engine._pending_text = utterance
        engine._pending_confirmation_source = source

    assert main.run_voice_turn(state)
    return spoken, events, queries


def test_voice_calendar_time_plan_speaks_each_result_in_order(monkeypatch, tmp_path):
    spoken, events, _queries = run_plan(monkeypatch, tmp_path, UTTERANCE)
    assert spoken == ["今天是 12月11日。今天是 12月11日，星期五。现在是 08:39。"]
    replies = [value for event, value in events if event == "assistant_reply"]
    assert len(replies) == 1
    assert "任务完成：3/3 步全部通过校验" in replies[0]["text"]


@pytest.mark.parametrize("weekday_query", ["今天星期几", "今天周几"])
def test_weekday_plan_step_is_not_reconstructed_as_date(monkeypatch, tmp_path, weekday_query):
    _spoken, _events, queries = run_plan(
        monkeypatch, tmp_path, f"今天几号 然后{weekday_query} 然后现在几点"
    )
    assert queries == ["今天几号", "今天星期几", "现在几点"]


@pytest.mark.parametrize(("source", "silent", "mode", "utterance", "expected"), [
    ("voice", True, "normal", UTTERANCE, []),
    ("voice", False, "protected", UTTERANCE, []),
    ("terminal", False, "normal", UTTERANCE, ["任务全部完成"]),
    ("voice", False, "failure", UTTERANCE, ["任务失败，已停止"]),
    ("voice", False, "normal", "今天几号 然后本机IP", ["任务全部完成"]),
])
def test_calendar_readout_does_not_expand_to_other_boundaries(
    monkeypatch, tmp_path, source, silent, mode, utterance, expected
):
    spoken, _events, _queries = run_plan(
        monkeypatch, tmp_path, utterance, source=source, silent=silent, mode=mode
    )
    assert spoken == expected
