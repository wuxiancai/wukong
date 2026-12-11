import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import alias_store
import app_engine
import fastpath
import main
import models_gateway as gateway
import permissions


APPEARANCE = "请帮我把系统外观换为深色"
NIGHT_SHIFT = "请帮我把夜览功能开启。"
CLOCK = "请帮我报告下本机时钟"
ENDPOINT = "https://semantic.invalid/v1"


@pytest.fixture
def voice(monkeypatch, tmp_path):
    import action_audit

    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setattr(alias_store, "DEFAULT_ALIAS_PATH", tmp_path / "private" / "aliases.json")
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    profile = "aa7cc0c6-6b11-4616-bcf1-b7b6ec35d26f"
    engine._semantic_settings = gateway.SemanticSettings(True, "fixture", profile, False, "reasoning_effort", ENDPOINT)
    engine._semantic_connection = (profile, (ENDPOINT, "fixture-key"))
    engine._asr_settings = gateway.Settings("local_repair", "fixture-asr")
    safe = permissions.RuntimeSafetyState(False, False)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: safe)
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: safe)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    q_and_a = Mock(side_effect=AssertionError("No cloud question answering"))
    cloud_asr = Mock(side_effect=AssertionError("No cloud voice retry"))
    monkeypatch.setattr(main, "chat_completion", q_and_a)
    monkeypatch.setattr(engine, "_cloud_transcribe", cloud_asr)
    replies, posts, writes, clock_reads = [], [], [], []

    def read_clock():
        clock_reads.append("read")
        return "现在是 09:41"

    monkeypatch.setattr(main, "query_current_time", read_clock)
    mode = ["light"]
    can_read_back = [True]
    current = [10.0]
    monkeypatch.setattr(app_engine.time, "monotonic", lambda: current[0])
    monkeypatch.setattr(main, "respond", lambda text, *_, **__: replies.append(text))
    monkeypatch.setattr(fastpath, "read_system_appearance", lambda: mode[0])

    def write_appearance(target):
        writes.append(target)
        if can_read_back[0]:
            mode[0] = target

    monkeypatch.setattr(fastpath, "set_system_appearance", write_appearance)
    shortcut = Mock()
    monkeypatch.setenv("DASHENG_NIGHT_SHIFT_ON_SHORTCUT", "fixture-night-shift")
    monkeypatch.setattr(fastpath, "list_shortcut_names", lambda **_: ["fixture-night-shift"])
    monkeypatch.setattr(fastpath, "run_shortcut", shortcut)

    def fake_record(path):
        engine._cloud_recording = True
        engine._cloud_capture_generation = engine._asr_epoch
        engine._semantic_capture_generation = engine._semantic_epoch
        return path

    monkeypatch.setattr(main, "record_audio", fake_record)

    def send(request, *, timeout):
        transcript = json.loads(request.data)["messages"][1]["content"]
        posts.append(transcript)
        if transcript == APPEARANCE:
            candidate = {"intent": "sys.appearance.toggle", "state": "dark"}
        elif transcript == NIGHT_SHIFT.rstrip("。"):
            candidate = {"intent": "sys.nightshift.set", "state": "on"}
        elif transcript == CLOCK:
            candidate = {"intent": "sys.status.query", "state": "time"}
        else:
            pytest.fail("No unrelated or confirmation text may reach the server")
        response = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(candidate)}}]}
        return BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(gateway, "build_opener", lambda *_: SimpleNamespace(open=send))

    def turn(text):
        monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_, **__: text)
        assert main.run_voice_turn(engine._session_state)

    yield SimpleNamespace(turn=turn, posts=posts, replies=replies, writes=writes, start=current,
                          engine=engine, shortcut=shortcut, mode=mode, can_read_back=can_read_back,
                          clock_reads=clock_reads)
    assert not q_and_a.called and not cloud_asr.called


def test_cloud_appearance_proposes_then_confirms_verifies_and_replays_locally(voice):
    voice.turn(APPEARANCE)
    assert voice.posts == [APPEARANCE]
    assert voice.writes == [] and alias_store.resolve_alias(APPEARANCE) is None
    assert "深色" in voice.replies[-1] and "确认" in voice.replies[-1]
    voice.turn("yes。")
    assert voice.writes == ["dark"]
    assert alias_store.resolve_alias(APPEARANCE) == "打开深色模式"
    assert "已在本机记住" in voice.replies[-1]
    voice.mode[0] = "light"
    voice.turn(APPEARANCE)
    assert voice.writes == ["dark", "dark"] and voice.posts == [APPEARANCE]


@pytest.mark.parametrize("bad_answer", ["不是", "是吗？", "是的，然后关闭夜览", "不确定"])
def test_non_affirmative_invalidates_offer_and_cannot_be_replayed(voice, bad_answer):
    voice.turn(APPEARANCE)
    voice.turn(bad_answer)
    voice.turn("是")
    assert voice.writes == [] and voice.posts == [APPEARANCE]
    assert alias_store.resolve_alias(APPEARANCE) is None


@pytest.mark.parametrize("failure", ["expired", "abort", "revoke", "lock", "readback"])
def test_expired_cancelled_revoked_unsafe_or_unverified_offers_do_not_learn(voice, failure):
    voice.turn(APPEARANCE)
    if failure == "expired":
        voice.start[0] += 600
    if failure == "abort":
        voice.engine._dispatch(app_engine.EngineCommand("abort", None, {}))
    if failure == "revoke":
        voice.engine._dispatch(app_engine.EngineCommand("configure_semantic", None, {"value": False}))
    if failure == "lock":
        voice.engine._read_runtime_safety = lambda: permissions.RuntimeSafetyState(True, False)
    if failure == "readback":
        voice.can_read_back[0] = False
    voice.turn("正确")
    assert voice.writes == (["dark"] if failure == "readback" else [])
    assert alias_store.resolve_alias(APPEARANCE) is None and voice.posts == [APPEARANCE]


def test_night_shift_requires_confirmation_without_learning_or_faking_readback(voice):
    voice.turn(NIGHT_SHIFT)
    assert not voice.shortcut.called
    assert "确认" in voice.replies[-1] and "夜览" in voice.replies[-1]
    voice.turn("是的")
    voice.shortcut.assert_called_once()
    assert alias_store.resolve_alias(NIGHT_SHIFT) is None
    assert "未记住" in voice.replies[-1] and "核实" in voice.replies[-1]

def test_already_at_target_has_no_new_verified_effect_to_learn(voice):
    voice.mode[0] = "dark"
    voice.turn(APPEARANCE)
    voice.turn("正确")
    assert voice.writes == [] and alias_store.resolve_alias(APPEARANCE) is None
    assert "已经是深色" in voice.replies[-1] and "未记住" in voice.replies[-1]


def test_expiry_while_verifying_runtime_safety_cannot_execute(voice):
    voice.turn(APPEARANCE)

    def costs_the_rest_of_the_confirmation_window():
        voice.start[0] += main.confirmation_timeout_seconds() + 1
        return permissions.RuntimeSafetyState(False, False)

    voice.engine._read_runtime_safety = costs_the_rest_of_the_confirmation_window
    voice.turn("是的")
    assert not voice.writes and alias_store.resolve_alias(APPEARANCE) is None
    assert voice.replies[-1] == main.REPEAT_COMMAND_PROMPT


def test_revoke_after_write_before_readback_cannot_learn(voice, monkeypatch):
    voice.turn(APPEARANCE)

    def revoke_and_readback():
        if voice.writes:
            voice.engine._dispatch(app_engine.EngineCommand("configure_semantic", None, {"value": False}))
        return voice.mode[0]

    monkeypatch.setattr(fastpath, "read_system_appearance", revoke_and_readback)
    voice.turn("是")
    assert voice.writes == ["dark"]
    assert alias_store.resolve_alias(APPEARANCE) is None
    assert "没有记住" in voice.replies[-1]


def test_new_clock_phrase_can_be_confirmed_learned_used_without_cloud_and_deleted(voice):
    voice.turn(CLOCK)
    assert voice.posts == [CLOCK] and voice.clock_reads == []
    assert "现在几点" in voice.replies[-1] and "确认" in voice.replies[-1]
    voice.turn("YES.")
    assert voice.clock_reads == ["read"] and alias_store.resolve_alias(CLOCK) == "现在几点"
    voice.engine._dispatch(app_engine.EngineCommand("configure_semantic", None, {"value": False}))
    voice.turn(CLOCK + "。")
    assert voice.clock_reads == ["read", "read"] and voice.posts == [CLOCK]
    voice.turn(f"忘记命令说法「{CLOCK}」")
    assert alias_store.resolve_alias(CLOCK) is None
