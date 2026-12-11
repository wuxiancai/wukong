"""分开已支持的网页搜索和本机 Wi-Fi 状态，不启动真实浏览器。"""

from io import BytesIO
import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from unittest.mock import Mock

import app_engine
import fastpath
import models_gateway as gateway
import pytest
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize(("utterance", "kind"), [
    ("在网页上搜索无线网络状态", "web"),
    ("在网页上搜索 无线网络状态", "web"),
    ("查询无线网络状态", "local"),
    ("查询无限网络状态", "local"),
    ("不要在网页上搜索无线网络状态", "unknown"),
    ("如何在网页上搜索无线网络状态？", "unknown"),
    ("在网页上搜索", "unknown"),
])
def test_explicit_web_search_preserves_intent_without_audio_or_text_cloud(voice_engine, monkeypatch, utterance, kind):
    engine = voice_engine
    main = app_engine.main
    engine._session_state.silent_mode = True
    profile = "00000000-0000-0000-0000-000000000001"
    engine._asr_settings = gateway.Settings("local_repair", "fixture-asr", profile)
    engine._asr_connection = (profile, ("https://asr.example.invalid/v1", "fixture-key"))
    engine._cloud_capture_generation = engine._asr_epoch
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: utterance)
    transport = Mock(side_effect=lambda *_a, **_k: BytesIO(json.dumps({"text": "不可匹配的合成句"}).encode()))
    monkeypatch.setattr(gateway, "build_opener", lambda *_a: SimpleNamespace(open=transport))
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", Mock())
    monkeypatch.setattr(main.action_audit, "append_completed_action", Mock())
    read, browser = Mock(return_value="合成本机 Wi-Fi 状态"), Mock()
    monkeypatch.setattr(fastpath, "query_wifi_ssid", read)
    monkeypatch.setattr(fastpath, "open_browser_url", browser)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))

    assert main.run_voice_turn(engine._session_state)
    replies = [fields["text"] for tag, fields in events if tag == "assistant_reply"]
    if kind == "web":
        assert (transport.call_count, browser.call_count, read.call_count) == (0, 1, 0)
        target = urlsplit(browser.call_args.args[0])
        assert target.scheme == "https" and parse_qs(target.query)["q"] == ["wifi状态"]
        assert len(replies) == 1 and "搜索" in replies[0]
    elif kind == "local":
        assert (transport.call_count, browser.call_count, read.call_count) == (0, 0, 1)
        assert replies == ["合成本机 Wi-Fi 状态"]
    else:
        assert (transport.call_count, browser.call_count, read.call_count) == (1, 0, 0)
        assert replies == [main.REPEAT_COMMAND_PROMPT]
