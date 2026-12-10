from pathlib import Path

import pytest

import fastpath
import intent_matcher
import main


@pytest.mark.parametrize("text", [
    "查询wifi状态。", "查询 Wi-Fi 状态", "查询无线网络状态",
    "查询无限网络状态",
    "查看 Wi-Fi 连接状态", "查型、Wi-Fi状态", "查查询wifi状态。",
])
def test_exact_wifi_status_goes_to_local_readonly_in_both_layers(monkeypatch, text):
    result = intent_matcher.match_intent(text)
    assert result is not None
    assert (result.intent, result.slots.get("target"), result.risk) == ("sys.status.query", "wifi_ssid", "R0")
    monkeypatch.setattr(fastpath, "query_wifi_ssid", lambda: "本机状态")
    assert fastpath.handle_status_query(text) == "本机状态"


@pytest.mark.parametrize(("text", "expected"), [
    ("在百度搜索 Wi-Fi 状态", "browser.search"),
    ("查询 Wi-Fi 状态排查教程", "browser.search"),
    ("搜索无限网络状态", "browser.search"),
    ("查询无限网络状态排查教程", "browser.search"),
    ("关闭 Wi-Fi", "sys.network.wifi"),
    ("重启无线网络", "sys.network.wifi"),
])
def test_wifi_web_search_and_unimplemented_controls_stay_separate(monkeypatch, text, expected):
    result = intent_matcher.match_intent(text)
    assert result is not None and result.intent == expected
    monkeypatch.setattr(fastpath, "query_wifi_ssid", lambda: pytest.fail("不应读取本机 Wi-Fi"))
    assert fastpath.handle_status_query(text) is None


@pytest.mark.parametrize("spoken", ["查询wifi状态。", "查型、Wi-Fi状态", "查查询wifi状态。", "查询无限网络状态"])
def test_full_voice_pipeline_never_runs_browser_for_status_transcripts(monkeypatch, tmp_path, spoken):
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "record_audio", lambda _: Path("fixture.wav"))
    monkeypatch.setattr(main, "transcribe_audio", lambda _: spoken)
    monkeypatch.setattr(main, "runtime_safety_state",
                        lambda: type("Safety", (), {"safe": True})())
    monkeypatch.setattr(main, "append_asr_observation", lambda *_: None)
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    monkeypatch.setattr(main, "chat_completion", lambda *_a, **_k: pytest.fail("不应调用云端"))
    browser = main.handle_browser_search
    def guarded_browser(match):
        if match is not None and match.intent == "browser.search":
            pytest.fail("不应打开网页")
        return browser(match)
    monkeypatch.setattr(main, "handle_browser_search", guarded_browser)
    monkeypatch.setattr(fastpath, "query_wifi_ssid", lambda: "本机状态")
    replies = []
    monkeypatch.setattr(main, "speak_text", replies.append)
    assert main.run_voice_turn(main.SessionState())
    assert replies == ["本机状态"]


@pytest.mark.parametrize(("media", "route", "reply"), [
    ("active", "en0", "Wi-Fi 已连接，但无法读取网络名称"),
    ("active", "en1", "Wi-Fi 已开启，但无法确认连接状态"),
    ("inactive", "en1", "当前没有连接 Wi-Fi"),
])
def test_wifi_status_does_not_mistake_hidden_name_for_disconnection(monkeypatch, media, route, reply):
    monkeypatch.setattr(fastpath, "discover_wifi_interface", lambda: "en0")
    monkeypatch.setattr(fastpath, "read_wifi_power", lambda _: "on")
    monkeypatch.setattr(fastpath, "run_status_command", lambda args: (
        "You are not associated with an AirPort network." if "-getairportnetwork" in args else
        f"status: {media}" if args[0].endswith("/ifconfig") else f"interface: {route}"
    ))
    assert fastpath.handle_status_query("查询 Wi-Fi 状态") == reply
