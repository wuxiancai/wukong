"""合成主动语音：已确定的计划缺目标不交由云端改写。"""

from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import Mock

import app_engine
import fastpath
from intent_matcher import match_intent
import models_gateway as gateway
import orchestration_actions
import pytest
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize("native", [False, True], ids=["generic", "qwen"])
@pytest.mark.parametrize(("local_text", "repair_text", "expected_posts", "expected_part"), [
    ("音量调到40%，然后降低30%，然后锁屏", "把音量调到30%", 0, 2),
    ("降低百分之三十，然后现在几点", "把音量调到30%", 0, 1),
    ("这次本地没有识别出来", "音量调到40%，然后降低30%，然后锁屏", 1, 2),
    ("调小五格，然后现在几点", "调小五格，然后现在几点", 1, None),
    ("降低30个百分点，然后现在几点", "降低30个百分点，然后现在几点", 1, None),
    ("打开 Safari，然后听不清", "打开 Safari，然后听不清", 1, None),
])
def test_explicit_targetless_percent_plan_stops_before_dispatch(
    voice_engine, monkeypatch, native, local_text, repair_text, expected_posts, expected_part,
):
    engine = voice_engine
    main = app_engine.main
    profile = "00000000-0000-0000-0000-000000000001"
    endpoint = gateway.QIANWEN_NATIVE_BASE if native else "https://example.invalid/v1"
    engine._asr_settings = gateway.Settings("local_repair", gateway.MODELS[0] if native else "fixture-asr", profile)
    engine._asr_connection = (profile, (endpoint, "fixture-key"))
    engine._cloud_capture_generation = engine._asr_epoch
    engine._session_state.silent_mode = True
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_args, **_kwargs: local_text)
    events = []
    write = Mock()
    snapshot = Mock(return_value=(65, False))
    lock = Mock()
    chat = Mock()
    audit = Mock()
    usage = Mock()
    input_stream = Mock(side_effect=AssertionError("禁止真实麦克风"))
    monkeypatch.setattr(fastpath, "run_osascript", write)
    monkeypatch.setattr(orchestration_actions, "read_output_audio_state", snapshot)
    monkeypatch.setattr(orchestration_actions, "lock_screen", lock)
    monkeypatch.setattr(main, "chat_completion", chat)
    monkeypatch.setattr(main, "present_plan_started", Mock())
    monkeypatch.setattr(main.action_audit, "append_completed_action", audit)
    monkeypatch.setattr(main.sd, "InputStream", input_stream)
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", usage)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kwargs: events.append((kind, kwargs)))
    fixture_reply = {"output": {"text": repair_text}} if native else {"text": repair_text}
    transport = Mock(side_effect=lambda req, **_kwargs: BytesIO(json.dumps(fixture_reply).encode()))
    monkeypatch.setattr(gateway, "build_opener", lambda *_args: SimpleNamespace(open=transport))

    assert main.run_voice_turn(engine._session_state)

    attempts = [call.args[0].get_method() for call in transport.call_args_list]
    # 独立呈现旧版补写，生产测试的音量命令只会到达写入替身。
    writes = [call.args[0] for call in write.call_args_list]
    assert (attempts, writes) == (["POST"] * expected_posts, [])
    assert usage.call_count == expected_posts
    expected_route = ("local" if expected_posts == 0 else "cloud") if expected_part is not None else "failed"
    assert [fields["route"] for kind, fields in events if kind == "asr_route"] == [expected_route]
    main.present_plan_started.assert_not_called()
    for spy in (snapshot, lock, chat, audit, input_stream):
        spy.assert_not_called()
    assert not any(kind in {"plan", "confirmation_required"} for kind, _ in events)
    assert engine._session_state.pending_orchestration is None
    replies = [fields["text"] for kind, fields in events if kind == "assistant_reply"]
    if expected_part is None:
        assert replies == [main.REPEAT_COMMAND_PROMPT]
    else:
        assert len(replies) == 1 and f"第 {expected_part} 段未指定调整目标" in replies[0]


def test_missing_percent_plan_does_not_become_an_actionable_match():
    text = "音量调到40%，然后降低30%，然后锁屏"
    match = match_intent(text)
    assert match is not None and match.slots["_missing_volume_target"] == 2
    assert match.slots["_missing_relative_percent_target"] == 2
    assert gateway.command_disposition(text) is gateway.CommandDisposition.CLARIFY
    assert not gateway.recognized_command(text)
    assert gateway.recognized_command("音量调到40%，然后把音量降低百分之三十，然后现在几点")
