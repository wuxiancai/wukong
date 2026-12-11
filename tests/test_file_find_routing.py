"""Local-first ordering for a search the existing Spotlight parser already supports."""

from pathlib import Path
import subprocess
from unittest.mock import Mock

import pytest

import fastpath
import main
import models_gateway
from intent_matcher import match_intent
from permissions import RuntimeSafetyState


@pytest.fixture
def route(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(main, "resolve_alias", Mock(return_value=None))
    monkeypatch.setattr(main, "runtime_safety_state", lambda: RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "record_audio", Mock(return_value=Path("unused-fixture.wav")))
    monkeypatch.setattr(Path, "home", lambda: Path("/Users/fixture"))
    spot = Mock()
    monkeypatch.setattr(fastpath.subprocess, "run", spot)
    browser = Mock()
    remote = Mock(side_effect=AssertionError("must not upload to cloud ASR"))
    chat = Mock(side_effect=AssertionError("must not call cloud Q&A"))
    speak = Mock()
    monkeypatch.setattr(fastpath, "open_browser_url", browser)
    monkeypatch.setattr(main, "chat_completion", chat)
    monkeypatch.setattr(main, "speak_text", speak)

    def turn(text):
        voiced = models_gateway.route(
            Path("unused-fixture.wav"), mode="local_repair", local=lambda: text,
            cloud=remote, may_upload=lambda: True,
        )
        monkeypatch.setattr(main, "transcribe_audio", lambda _: voiced.text)
        return main.run_voice_turn(main.SessionState())

    return turn, spot, browser, remote, chat, speak


@pytest.mark.parametrize(("text", "mode"), [
    ("搜索我的简历", "found"),
    ("搜索 README", "empty"),
    ("搜索我的 README.md", "empty"),
    ("搜索合成报告.docx", "empty"),
    ("搜索昨天的代码", "denied"),
    ("搜索昨天的Word", "empty"),
    ("搜索网页设计文件", "empty"),
])
def test_known_local_file_search_cannot_fall_into_web_or_cloud(route, text, mode):
    turn, spot, browser, remote, chat, speak = route
    assert fastpath.parse_file_find(text) is not None
    spot.return_value = subprocess.CompletedProcess(
        [], 1 if mode == "denied" else 0,
        "/Users/fixture/synthetic-resume.txt\n" if mode == "found" else "",
        "fixture permission denied" if mode == "denied" else "",
    )
    if mode == "denied":
        with pytest.raises(RuntimeError, match="文件查找失败"):
            turn(text)
    else:
        assert turn(text)
        assert ("synthetic-resume.txt" if mode == "found" else "没有找到相关文件") in speak.call_args.args[0]
    assert match_intent(text).intent == "file.find"
    command = spot.call_args.args[0]
    assert command[:3] == [str(fastpath.MDFIND), "-onlyin", "/Users/fixture"]
    spot.assert_called_once()
    browser.assert_not_called()
    chat.assert_not_called()
    remote.assert_not_called()


@pytest.mark.parametrize("text", [
    "搜索网页我的简历", "搜索网页 PDF资料", "百度搜索合成PDF文件", "搜索 Swift 教程",
    "谷歌搜索相关资料", "搜索网页 Swift 教程",
])
def test_explicit_or_existing_non_file_web_search_dispatched_unchanged(route, text):
    turn, spot, browser, remote, chat, _ = route
    assert turn(text)
    assert match_intent(text).intent == "browser.search"
    browser.assert_called_once()
    assert browser.call_args.args[0].startswith("https://")
    spot.assert_not_called()
    chat.assert_not_called()
    remote.assert_not_called()


@pytest.mark.parametrize("text", [
    "搜索 password reset", "搜索 decode", "搜索 excellent", "搜索游戏下载",
    "搜索桌面壁纸", "搜索代码生成器", "搜索发票抬头",
    "搜索桌面", "搜索代码", "搜索发票", "搜索 README 规范",
])
def test_generic_terms_with_embedded_file_hints_stay_web_search(route, text):
    turn, spot, browser, remote, chat, _ = route
    assert turn(text)
    assert match_intent(text).intent == "browser.search"
    browser.assert_called_once()
    spot.assert_not_called()
    chat.assert_not_called()
    remote.assert_not_called()


@pytest.mark.parametrize(("text", "query", "kind"), [
    ("搜索下载的 PDF", "", "pdf"),
    ("搜索游戏下载文件", "游戏", "any"),
])
def test_local_priority_preserves_previous_downloads_search_scope(route, text, query, kind):
    turn, spot, browser, remote, chat, _ = route
    assert fastpath.parse_file_find(text) == fastpath.FileSearch(
        Path("/Users/fixture/Downloads"), query, kind, None,
    )
    spot.return_value = subprocess.CompletedProcess([], 0, "", "")
    assert turn(text)
    assert match_intent(text).intent == "file.find"
    assert spot.call_args.args[0][:3] == [
        str(fastpath.MDFIND), "-onlyin", "/Users/fixture/Downloads",
    ]
    spot.assert_called_once()
    browser.assert_not_called()
    chat.assert_not_called()
    remote.assert_not_called()


def test_unqualified_downloads_file_lookup_stays_local_without_search(route):
    turn, spot, browser, remote, chat, speak = route
    text = "搜索下载的文件"
    assert fastpath.parse_file_find(text) is None
    assert match_intent(text).intent == "file.find"
    assert turn(text)
    assert "请说清要找的文件" in speak.call_args.args[0]
    spot.assert_not_called()
    browser.assert_not_called()
    chat.assert_not_called()
    remote.assert_not_called()
