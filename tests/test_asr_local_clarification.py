"""合成 App 语音回合：本机已知缺目标时不尝试音频出站。"""

from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import Mock

import app_engine
import fastpath
import models_gateway as gateway
import pytest
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize("native", [False, True], ids=["generic", "qwen"])
@pytest.mark.parametrize(("local_text", "repair_text", "expected_posts", "expected_write", "expected_route"), [
    ("降低百分之三十", "把音量调到30%", 0, None, "local"),
    ("降低30%", "把音量调到30%", 0, None, "local"),
    ("降低３０％", "把音量调到30%", 0, None, "local"),
    ("把音量降低百分之三十", "把音量调到30%", 0, 35, "local"),
    ("再小一点", "把音量调到30%", 0, 55, "local"),
    ("这次本地没有识别出来", "把音量调到30%", 1, 30, "cloud"),
    ("这次本地没有识别出来", "降低30%", 1, None, "cloud"),
    ("调小五格", "调小五格", 1, None, "failed"),
])
def test_r007_clarifies_without_upload_or_cloud_guess(
    voice_engine, monkeypatch, native, local_text, repair_text, expected_posts, expected_write, expected_route,
):
    engine = voice_engine
    main = app_engine.main
    profile = "00000000-0000-0000-0000-000000000001"
    endpoint = gateway.QIANWEN_NATIVE_BASE if native else "https://example.invalid/v1"
    engine._asr_settings = gateway.Settings("local_repair", gateway.MODELS[0] if native else "fixture-asr", profile)
    engine._asr_connection = (profile, (endpoint, "fixture-key"))
    engine._cloud_capture_generation = engine._asr_epoch
    engine._session_state.silent_mode = True
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_kw: local_text)
    write = Mock()
    # 初值与写后回读分别反映同一个替身设备。
    def read_volume():
        return int(write.call_args.args[0].split()[-1]) if write.called else 65
    monkeypatch.setattr(fastpath, "read_current_volume", read_volume)
    chat = Mock()
    microphone = Mock(side_effect=AssertionError("禁止真实麦克风"))
    audit = Mock()
    usage = Mock()
    events = []
    monkeypatch.setattr(fastpath, "run_osascript", write)
    monkeypatch.setattr(main, "chat_completion", chat)
    monkeypatch.setattr(main.sd, "InputStream", microphone)
    monkeypatch.setattr(main.action_audit, "append_completed_action", audit)
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", usage)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kwargs: events.append((kind, kwargs)))

    # 只替换发送边界之后的网络请求；采集世代/配置/授权与 POST 组包都用真实路径。
    result = {"output": {"text": repair_text}} if native else {"text": repair_text}
    transport = Mock(side_effect=lambda req, **_kwargs: BytesIO(json.dumps(result).encode()))
    monkeypatch.setattr(gateway, "build_opener", lambda *_args: SimpleNamespace(open=transport))

    assert main.run_voice_turn(engine._session_state)
    requests = [record.args[0].get_method() for record in transport.call_args_list]
    writes = [record.args[0] for record in write.call_args_list]
    # 若旧版以复识补写对象，这里会同时显示 POST 与实际分派的替身写。
    assert (requests, writes) == (
        ["POST"] * expected_posts,
        [] if expected_write is None else [f"set volume output volume {expected_write}"],
    )
    assert usage.call_count == expected_posts
    assert [fields["route"] for kind, fields in events if kind == "asr_route"] == [expected_route]
    chat.assert_not_called()
    microphone.assert_not_called()
    assert engine._session_state.pending_orchestration is None
    assert not any(kind in {"plan", "confirmation_required"} for kind, _ in events)

    replies = [fields["text"] for kind, fields in events if kind == "assistant_reply"]
    if expected_write is None:
        message = main.REPEAT_COMMAND_PROMPT if expected_route == "failed" else "请说清要调整什么，例如「音量调小 5%」。"
        assert replies == [message]
        audit.assert_not_called()
    else:
        assert replies == [f"音量 {expected_write}%"]
        assert audit.call_count == 1


def test_r007_local_clarification_is_not_an_actionable_match():
    assert gateway.command_disposition("降低30%") is gateway.CommandDisposition.CLARIFY
    assert not gateway.recognized_command("降低30%")
    assert gateway.recognized_command("把音量降低30%")
    assert gateway.command_disposition("调小五格") is gateway.CommandDisposition.NO_MATCH
