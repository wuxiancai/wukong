"""明确追问仅能使用同一普通问答的成功上下文。"""

from dataclasses import replace
from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import Mock

import app_engine
import llm_transport
import main
import models_gateway as gateway
import pytest
from test_models_gateway import clip, voice_engine

QUESTION = "请给我讲个故事"
SECOND_QUESTION = "请举个不同例子"
ANSWER = "SYNTHETIC_CLOUD_ANSWER"
LOCAL_ONLY = "SYNTHETIC_LOCAL_SCREEN_DO_NOT_SEND"
FOLLOWUP = "详细点"
NO_CONTEXT = "还没有可展开的上一轮问答"
_original_chat = main.chat_completion


@pytest.fixture
def question_turn(voice_engine, monkeypatch, tmp_path):
    engine = voice_engine
    state = engine._session_state
    state.silent_mode = True
    # 不访问 .env；通过现有 App 设置入口模拟真实授权变化。
    monkeypatch.setattr(main, "chat_completion", _original_chat)
    monkeypatch.setattr(main, "_cloud_consent_override", False)

    def enable(value):
        assert engine._dispatch(app_engine.EngineCommand("set_cloud_consent", None, {"value": value}))
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    config = main.LLMConfig("custom", "https://llm.example.invalid/v1", "fixture-model", "fixture-key")
    monkeypatch.setattr(main, "get_llm_config", lambda: control["config"])
    monkeypatch.setattr(main, "check_text_turn_current", engine._check_current_text_turn)
    monkeypatch.setattr(main.action_audit, "append_completed_action", Mock())
    monkeypatch.setattr(main, "speak_text", lambda *_a: pytest.fail("禁止真实声音"))
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "aggregate-usage.json"))
    profile = "00000000-0000-0000-0000-000000000001"
    engine._asr_settings = gateway.Settings("local_repair", "fixture-asr", profile)
    engine._asr_connection = (profile, ("https://asr.example.invalid/v1", "fixture-key"))
    payloads, asr, events = [], [], []
    control = {"response": ANSWER, "next_asr": None, "config": config}
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))

    def local_asr_open(request, *, timeout):
        asr.append(request.get_method())
        text = control["next_asr"]
        assert text is not None, "明确追问不应发录音"
        return BytesIO(json.dumps({"text": text}).encode())

    def text_open(request, *, timeout):
        payloads.append(json.loads(request.data))
        response = control["response"]
        if isinstance(response, Exception):
            raise response
        if callable(response):
            response = response()
        return BytesIO(json.dumps({"choices": [{"message": {"content": response}}]}).encode())

    monkeypatch.setattr(llm_transport, "build_opener", lambda *_a, **_k: SimpleNamespace(open=text_open))
    monkeypatch.setattr(gateway, "build_opener", lambda *_a, **_k: SimpleNamespace(open=local_asr_open))

    def turn(text, *, spoken=False):
        events.clear()
        engine._active_text_turn_epoch = engine._text_abort_epoch
        engine._cloud_capture_generation = engine._asr_epoch
        if spoken:
            monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: text)
        else:
            engine._pending_text = text
        assert main.run_voice_turn(state)
        return [f["text"] for k, f in events if k == "assistant_reply"]

    return SimpleNamespace(
        engine=engine, state=state, turn=turn, enable=enable, payloads=payloads,
        control=control, asr=asr,
    )


@pytest.mark.parametrize("end", ["network", "blocked", "not_authorized", "cancelled"])
def test_rejected_or_failed_question_never_uses_previous_local_reply(
    question_turn, monkeypatch, end,
):
    q = question_turn
    q.state.remember_reply(LOCAL_ONLY, from_screen=True)
    if end != "not_authorized":
        q.enable(True)
    if end == "network":
        q.control["response"] = TimeoutError("synthetic")
        q.turn(SECOND_QUESTION)
        monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    elif end == "blocked":
        redact = main._redact_payload
        with monkeypatch.context() as m:
            def block(value):
                if isinstance(value, str) and value == SECOND_QUESTION:
                    raise main.TextRedactionBlocked()
                return redact(value)
            m.setattr(main, "_redact_payload", block)
            q.turn(SECOND_QUESTION)
    elif end == "not_authorized":
        q.turn(SECOND_QUESTION)
        q.enable(True)
    else:
        def cancel():
            q.engine._dispatch(app_engine.EngineCommand("abort", None, {}))
            return ANSWER
        q.control["response"] = cancel
        with pytest.raises(main.TextTurnCancelled):
            q.turn(SECOND_QUESTION)
    q.control["response"] = ANSWER
    before = len(q.payloads)
    actual = q.turn(FOLLOWUP, spoken=True)
    assert len(q.payloads) == before
    assert actual == [NO_CONTEXT]
    assert q.asr == []
    assert all(LOCAL_ONLY not in str(body) for body in q.payloads)


def test_successful_approved_followup_consumes_only_the_actual_cloud_pair(question_turn):
    q = question_turn
    q.enable(True)
    q.state.remember_reply(LOCAL_ONLY, from_screen=True)
    assert q.turn(QUESTION) == [ANSWER]
    q.control["response"] = "SYNTHETIC_CLOUD_EXPANDED"
    assert q.turn(FOLLOWUP, spoken=True) == ["SYNTHETIC_CLOUD_EXPANDED"]
    assert q.asr == []
    assert len(q.payloads) == 2
    assert q.payloads[1]["messages"][1]["content"] == f"用户原问题：{QUESTION}\n你上一条回复：{ANSWER}"
    assert LOCAL_ONLY not in str(q.payloads)


def test_revoking_then_allowing_again_does_not_reuse_old_successful_question(question_turn):
    q = question_turn
    q.enable(True)
    assert q.turn(QUESTION) == [ANSWER]
    q.enable(False)
    q.enable(True)
    assert q.turn(FOLLOWUP, spoken=True) == [NO_CONTEXT]
    assert len(q.payloads) == 1 and q.asr == []


def test_followup_returned_by_asr_repair_cannot_send_previous_question_context(question_turn):
    q = question_turn
    q.enable(True)
    assert q.turn(QUESTION) == [ANSWER]
    q.control["next_asr"] = FOLLOWUP
    assert q.turn("这次本地没有识别出来", spoken=True) == [main.REPEAT_COMMAND_PROMPT]
    assert len(q.payloads) == 1 and q.asr == ["POST"]



def test_revoked_generation_just_before_detail_send_stops_old_context(
    question_turn, monkeypatch,
):
    q = question_turn
    q.enable(True)
    assert q.turn(QUESTION) == [ANSWER]
    original_open = llm_transport.build_opener

    def prepare(*args, **kwargs):
        q.enable(False)
        q.enable(True)
        return original_open(*args, **kwargs)

    monkeypatch.setattr(llm_transport, "build_opener", prepare)
    with pytest.raises(main.TextTurnCancelled):
        q.turn(FOLLOWUP, spoken=True)
    assert len(q.payloads) == 1 and q.asr == []



def test_only_the_immediate_successful_question_is_available_for_followup(question_turn, monkeypatch):
    q = question_turn
    q.enable(True)
    assert q.turn(QUESTION) == [ANSWER]
    monkeypatch.setattr(main, "query_current_time", lambda: LOCAL_ONLY)
    assert q.turn("现在几点了", spoken=True) == [LOCAL_ONLY]
    assert q.turn(FOLLOWUP, spoken=True) == [NO_CONTEXT]
    assert len(q.payloads) == 1 and q.asr == []


def test_followup_response_is_discarded_if_consent_changes_in_flight(question_turn):
    q = question_turn
    q.enable(True)
    assert q.turn(QUESTION) == [ANSWER]

    def revoked_after_send():
        q.enable(False)
        q.enable(True)
        return "SYNTHETIC_OLD_SCOPE_RESULT"

    q.control["response"] = revoked_after_send
    with pytest.raises(main.TextTurnCancelled):
        q.turn(FOLLOWUP, spoken=True)
    q.control["response"] = ANSWER
    assert q.turn(FOLLOWUP, spoken=True) == [NO_CONTEXT]
    assert len(q.payloads) == 2 and q.asr == []



@pytest.mark.parametrize(("name", "new_value"), [
    ("provider", "qwen"),
    ("base_url", "https://another.example.invalid/v1"),
    ("model", "changed-fixture-model"),
])
def test_no_followup_context_is_sent_after_text_connection_changes(question_turn, name, new_value):
    q = question_turn
    q.enable(True)
    assert q.turn(QUESTION) == [ANSWER]
    original = q.control["config"]
    q.control["config"] = replace(original, **{name: new_value})
    assert q.turn(FOLLOWUP, spoken=True) == [NO_CONTEXT]
    assert len(q.payloads) == 1 and q.asr == []

    # A prior result stays retired even when subsequently returning to the previous connection.
    q.control["config"] = original
    assert q.turn(FOLLOWUP, spoken=True) == [NO_CONTEXT]
    assert len(q.payloads) == 1 and q.asr == []

    # A new explicit ordinary conversation still uses the regular authorization/transport.
    q.control["config"] = replace(original, **{name: new_value})
    assert q.turn(SECOND_QUESTION) == [ANSWER]
    assert q.turn(FOLLOWUP, spoken=True) == [ANSWER]
    assert len(q.payloads) == 3
    assert SECOND_QUESTION in q.payloads[-1]["messages"][-1]["content"]
    assert QUESTION not in q.payloads[-1]["messages"][-1]["content"]
