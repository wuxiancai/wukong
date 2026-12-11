"""现有会话控制在 App 主动语音也能走已有本机入口。"""

from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import Mock

import app_engine
import fastpath
import models_gateway as gateway
import pytest
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize(("spoken", "initial_muted", "final_muted", "notice"), [
    ("恢复朗读", True, False, "已恢复语音朗读"),
    ("关闭静音模式", True, False, "已恢复语音朗读"),
    ("进入静音模式", False, True, "已进入静音模式"),
    ("别出声，只显示文字", False, True, "已进入静音模式"),
    ("刚才说什么", True, True, "合成上一条回答"),
])
def test_existing_session_phrase_routed_locally(
    voice_engine, monkeypatch, spoken, initial_muted, final_muted, notice,
):
    engine = voice_engine
    state = engine._session_state
    state.silent_mode = initial_muted
    state.last_reply = "合成上一条回答"
    profile = "00000000-0000-0000-0000-000000000001"
    engine._asr_settings = gateway.Settings("local_repair", "fixture-asr", profile)
    engine._asr_connection = (profile, ("https://asr.example.invalid/v1", "fixture-key"))
    engine._cloud_capture_generation = engine._asr_epoch
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: spoken)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))
    speech = Mock()
    monkeypatch.setattr(app_engine.main, "speak_text", speech)
    audit, system_write, usage = Mock(), Mock(), Mock()
    monkeypatch.setattr(app_engine.main.action_audit, "append_completed_action", audit)
    monkeypatch.setattr(fastpath, "run_osascript", system_write)
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", usage)
    transport = Mock(side_effect=lambda *_a, **_k: BytesIO(json.dumps({"text": "音量调到30%"}).encode()))
    monkeypatch.setattr(gateway, "build_opener", lambda *_a: SimpleNamespace(open=transport))

    assert app_engine.main.run_voice_turn(state)
    assert (transport.call_count, system_write.call_count) == (0, 0)
    usage.assert_not_called()
    assert state.silent_mode is final_muted
    assert [f["route"] for k, f in events if k == "asr_route"] == ["local"]
    assert len(replies := [f["text"] for k, f in events if k == "assistant_reply"]) == 1
    assert notice in replies[0]
    if final_muted:
        speech.assert_not_called()
    else:
        speech.assert_called_once_with(replies[0])
    assert state.pending_orchestration is None
    assert not any(kind == "confirmation_required" for kind, _ in events)


def test_cloud_result_does_not_gain_a_new_session_control(voice_engine, monkeypatch):
    engine = voice_engine
    state = engine._session_state
    state.silent_mode = True
    profile = "00000000-0000-0000-0000-000000000001"
    engine._asr_settings = gateway.Settings("local_repair", "fixture-asr", profile)
    engine._asr_connection = (profile, ("https://asr.example.invalid/v1", "fixture-key"))
    engine._cloud_capture_generation = engine._asr_epoch
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: "这次本地没有识别出来")
    monkeypatch.setattr(app_engine.main.action_audit, "append_completed_action", lambda **_k: pytest.fail("不执行"))
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", lambda *_a, **_k: None)
    transport = Mock(side_effect=lambda *_a, **_k: BytesIO(json.dumps({"text": "恢复朗读"}).encode()))
    monkeypatch.setattr(gateway, "build_opener", lambda *_a: SimpleNamespace(open=transport))

    assert app_engine.main.run_voice_turn(state)
    assert state.silent_mode
    assert [f["route"] for k, f in events if k == "asr_route"] == ["failed"]
    assert [f["text"] for k, f in events if k == "assistant_reply"] == [app_engine.main.REPEAT_COMMAND_PROMPT]
    assert [call.args[0].get_method() for call in transport.call_args_list] == ["POST"]



@pytest.mark.parametrize("spoken", ["恢复朗读？", "不要恢复朗读", "恢复朗读的软件怎么选"])
def test_new_session_routing_does_not_accept_question_or_negation(
    voice_engine, monkeypatch, spoken,
):
    engine = voice_engine
    state = engine._session_state
    state.silent_mode = True
    engine._asr_settings = gateway.Settings()
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: spoken)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))
    upload, speech = Mock(), Mock()
    monkeypatch.setattr(engine, "_cloud_transcribe", upload)
    monkeypatch.setattr(app_engine.main, "speak_text", speech)

    assert app_engine.main.run_voice_turn(state)
    assert state.silent_mode
    assert [f["route"] for k, f in events if k == "asr_route"] == ["failed"]
    upload.assert_not_called()
    speech.assert_not_called()
