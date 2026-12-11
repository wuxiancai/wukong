"""实际 App 入口测试：现有一次纠错和明确手工别名不应因入口而变。"""

from functools import partial
from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import Mock

import alias_store
import app_engine
import fastpath
import main
import models_gateway as gateway
import pytest
from test_models_gateway import clip, voice_engine


@pytest.fixture
def alias_turn(voice_engine, monkeypatch, tmp_path):
    engine = voice_engine
    state = engine._session_state
    state.silent_mode = True
    filename = tmp_path / "synthetic-aliases.json"
    monkeypatch.setattr(main, "resolve_alias", partial(alias_store.resolve_alias, path=filename))
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(fastpath, "read_system_appearance", lambda: "dark" if local_changes else "light")
    monkeypatch.setattr(main.action_audit, "append_completed_action", Mock())
    profile = "00000000-0000-0000-0000-000000000001"
    engine._asr_settings = gateway.Settings("local_repair", "fixture-asr", profile)
    engine._asr_connection = (profile, ("https://asr.example.invalid/v1", "fixture-key"))
    asr, local_changes, volume_changes = [], [], []
    monkeypatch.setattr(fastpath, "set_system_appearance", local_changes.append)
    monkeypatch.setattr(fastpath, "run_osascript", volume_changes.append)
    monkeypatch.setattr(fastpath, "read_current_volume", lambda: int(volume_changes[-1].split()[-1]))
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", Mock())

    def opener(request, *, timeout):
        asr.append(request.get_method())
        return BytesIO(b'{"text":"\xe9\x9f\xb3\xe9\x87\x8f\xe8\xb0\x83\xe5\x88\xb030%"}')

    monkeypatch.setattr(gateway, "build_opener", lambda *_a, **_k: SimpleNamespace(open=opener))
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))

    def turn(text, *, spoken):
        engine._cloud_capture_generation = engine._asr_epoch
        if spoken:
            monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: text)
        else:
            engine._pending_text = text
        assert main.run_voice_turn(state)
        return [fields["text"] for kind, fields in events if kind == "assistant_reply"]

    return SimpleNamespace(
        set_alias=partial(alias_store.save_alias, path=filename), turn=turn, asr=asr,
        appearance=local_changes, volume=volume_changes,
    )


@pytest.mark.parametrize("spoken", [False, True], ids=["hud", "audio"])
def test_high_confidence_correction_precedes_alias_lookup_and_prevents_wrong_cloud_action(alias_turn, spoken):
    t = alias_turn
    t.set_alias("打开暗黑模式", "调小五格")
    replies = t.turn("打开暗黑模式", spoken=spoken)
    assert (t.asr, t.volume, t.appearance) == ([], [], ["dark"])
    assert replies == ["已切换到深色模式"]


@pytest.mark.parametrize("spoken", [False, True], ids=["hud", "audio"])
def test_alias_for_the_canonical_phrase_remains_an_explicit_manual_override(alias_turn, spoken):
    t = alias_turn
    t.set_alias("打开深色模式", "音量调到20%")
    assert t.turn("打开暗黑模式", spoken=spoken) == ["音量 20%"]
    assert (t.asr, t.volume, t.appearance) == ([], ["set volume output volume 20"], [])


@pytest.mark.parametrize("spoken", [False, True], ids=["hud", "audio"])
def test_low_confidence_precedes_even_a_manually_defined_exact_alias(alias_turn, spoken):
    t = alias_turn
    t.set_alias("打开生声模式", "音量调到20%")
    replies = t.turn("打开生声模式", spoken=spoken)
    assert (t.asr, t.volume, t.appearance) == ([], [], [])
    assert len(replies) == 1 and "请再重复一次完整指令" in replies[0]


@pytest.mark.parametrize("spoken", [False, True], ids=["hud", "audio"])
def test_existing_configuration_can_explicitly_store_nominal_negation_as_alias(alias_turn, spoken):
    t = alias_turn
    t.set_alias("不要把音量调到30%", "音量调到20%")
    assert t.turn("不要把音量调到30%", spoken=spoken) == ["音量 20%"]
    assert (t.asr, t.volume, t.appearance) == ([], ["set volume output volume 20"], [])
