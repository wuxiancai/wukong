"""The acceptance wording enters the normal time / confirmed-last lock plan."""
from unittest.mock import Mock

import pytest

import app_engine
import main
import models_gateway as gateway
from intent_matcher import resolve_intent
from orchestration import (
    StepOutcome, build_multi_action_plan, continue_plan_session, describe_plan_preview, start_plan_session,
)
from test_models_gateway import clip, voice_engine

EXACT_PLAN = "先报时，再锁屏"
EXACT_NO_COMMA = "先报时再锁屏"


@pytest.mark.parametrize("utterance", [EXACT_PLAN, EXACT_NO_COMMA, "现在几点，然后锁屏"])
@pytest.mark.parametrize("end", ["confirm", "cancel", "expire"])
def test_exact_time_lock_plan_uses_same_r3_gate(utterance, end):
    matched = resolve_intent(utterance).match
    assert matched is not None and matched.intent == "agent.multi_action"
    assert gateway.command_disposition(utterance) is gateway.CommandDisposition.LOCAL
    plan = build_multi_action_plan(matched)
    steps = describe_plan_preview(plan)["steps"]
    assert [(s["intent"], s["risk"], s["requires_confirmation"]) for s in steps] == [
        ("sys.status.query", "R0", False), ("sys.power", "R3", True),
    ]
    assert plan.steps[0].slots["target"] == "time"
    assert plan.steps[1].slots["action"] == "lock"
    invoke = Mock(return_value=StepOutcome.success("合成结果"))
    first = start_plan_session(plan, invoke, clock=lambda: 1.0)
    assert [a.args[0].intent for a in invoke.call_args_list] == ["sys.status.query"]
    assert first.session.pending_kind == "confirm" and first.session.pending_step_index == 2
    if end == "expire":
        second_clock = first.session.confirmation_deadline + 1.0
    else:
        second_clock = 1.0
    last = continue_plan_session(
        first.session, "取消任务" if end == "cancel" else "确认执行", invoke,
        confirmation_source="voice", clock=lambda: second_clock,
    )
    assert last.session is None
    calls = [a.args[0].intent for a in invoke.call_args_list]
    if end == "confirm":
        assert last.success and calls == ["sys.status.query", "sys.power"]
    else:
        assert not last.success and calls == ["sys.status.query"]


@pytest.mark.parametrize("source", ["gui-text", "voice"])
def test_acceptance_wording_reaches_real_turn_pending_r3_confirmation(voice_engine, monkeypatch, source):
    engine = voice_engine
    engine._cloud_capture_generation = engine._asr_epoch
    engine._session_state.silent_mode = True
    if source == "gui-text":
        engine._pending_text = EXACT_PLAN
        engine._pending_confirmation_source = "gui"
    local = Mock(return_value=EXACT_PLAN)
    remote = Mock(return_value="现在几点，然后锁屏")
    invoke = Mock(return_value=StepOutcome.success("合成时间"))
    chat = Mock(return_value="合成的未知回覆")
    monkeypatch.setattr(main, "chat_completion", chat)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", local)
    monkeypatch.setattr(engine, "_cloud_transcribe", remote)
    monkeypatch.setattr(main, "ExistingActionExecutor", lambda **_k: invoke)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    assert main.run_voice_turn(engine._session_state)
    remote.assert_not_called()
    chat.assert_not_called()
    assert [a.args[0].intent for a in invoke.call_args_list] == ["sys.status.query"]
    session = engine._session_state.pending_orchestration
    assert session.pending_kind == "confirm" and session.pending_step_index == 2
    if source == "gui-text":
        local.assert_not_called()


@pytest.mark.parametrize("source", ["gui-text", "voice"])
@pytest.mark.parametrize("text", ["先报时，再别锁屏", "先报时再不要锁屏"])
def test_explicit_negated_compound_never_attempts_repair_or_starts_lock(voice_engine, monkeypatch, source, text):
    engine = voice_engine
    engine._cloud_capture_generation = engine._asr_epoch
    engine._session_state.silent_mode = True
    invoke = Mock(return_value=StepOutcome.success("不应有系统调用"))
    remote = Mock(return_value=EXACT_PLAN)
    chat = Mock(return_value="合成的未知回覆")
    monkeypatch.setattr(main, "chat_completion", chat)
    if source == "gui-text":
        engine._pending_text = text
        engine._pending_confirmation_source = "gui"
    monkeypatch.setattr(main, "ExistingActionExecutor", lambda **_k: invoke)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: text)
    monkeypatch.setattr(engine, "_cloud_transcribe", remote)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    assert main.run_voice_turn(engine._session_state)
    assert engine._session_state.pending_orchestration is None
    remote.assert_not_called()
    invoke.assert_not_called()
    chat.assert_not_called()


@pytest.mark.parametrize("text", [
    "再锁屏", "先报时", "怎么先报时再锁屏？", "我刚才先报时再锁屏了", "先报时，再锁屏，然后查电量",
])
def test_exact_alias_does_not_activate_through_suffix_or_substring(text):
    assert resolve_intent(text).match is None
