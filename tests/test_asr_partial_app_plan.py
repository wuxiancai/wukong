"""Partial App plans reuse the local plan rejection, not an App name or ASR repair."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import app_engine
import fastpath
import main
import models_gateway
import orchestration_actions

from test_models_gateway import clip, voice_engine


@pytest.fixture
def exercise_partial_plan(voice_engine, monkeypatch):
    engine = voice_engine
    state = engine._session_state
    state.silent_mode = True
    engine._cloud_capture_generation = engine._asr_epoch
    events = []
    lookup = Mock(return_value=SimpleNamespace(match_count=2, path=None))
    launch = Mock()
    repair = Mock(return_value="打开终端")
    chat = Mock()
    started = Mock()
    write = Mock()
    search = Mock()
    recognizer = Mock()
    monkeypatch.setattr(fastpath, "resolve_app_path", lookup)
    monkeypatch.setattr(fastpath, "open_app_path", launch)
    monkeypatch.setattr(orchestration_actions, "open_app_path", launch)
    monkeypatch.setattr(fastpath, "run_osascript", write)
    def guarded_browser(match):
        if match is not None and match.intent == "browser.search":
            search()
        return None
    monkeypatch.setattr(main, "handle_browser_search", guarded_browser)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(main, "chat_completion", chat)
    monkeypatch.setattr(main, "present_plan_started", started)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", recognizer)
    monkeypatch.setattr(engine, "_cloud_transcribe", repair)
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **info: events.append((kind, info)))

    def execute(text, source, *, repair_text="打开终端", mode="local_repair"):
        engine._asr_settings = models_gateway.Settings(mode, "mock-asr")
        repair.return_value = repair_text
        if source == "gui-text":
            engine._pending_text = text
            engine._pending_confirmation_source = "gui"
        else:
            recognizer.return_value = text
        assert main.run_voice_turn(state)
        for no_action in (launch, chat, started, write, search):
            no_action.assert_not_called()
        assert not any(kind in {"confirmation_required", "plan_started"} for kind, _ in events)
        assert state.pending_orchestration is None
        if source == "gui-text":
            recognizer.assert_not_called()
        else:
            recognizer.assert_called_once()
        return SimpleNamespace(
            lookup=lookup, repair=repair,
            routes=[payload["route"] for kind, payload in events if kind == "asr_route"],
            replies=[payload["text"] for kind, payload in events if kind == "assistant_reply"],
        )

    return execute


@pytest.mark.parametrize("source", ["gui-text", "voice"])
@pytest.mark.parametrize("text", [
    "打开终端，然后把它处理一下",
    "打开终端然后把它处理一下",
    "打开Safari并且把它弄一下",
])
def test_explicit_partial_app_plan_names_only_the_missing_step(exercise_partial_plan, source, text):
    result = exercise_partial_plan(text, source)
    assert (result.lookup.call_count, result.repair.call_count) == (0, 0)
    assert result.replies == ["无法生成任务计划：第 2 段无法识别，请重说整条指令"]
    assert result.routes == ([] if source == "gui-text" else ["local"])


def test_repaired_partial_app_plan_cannot_be_mistaken_for_a_single_app(exercise_partial_plan):
    # A separately authorized repair of genuinely unrecognized audio can occur once;
    # a partial plan returned by that repair still cannot execute.
    result = exercise_partial_plan(
        "这次本地没有识别出来", "voice", repair_text="打开终端然后把它处理一下",
    )
    assert (result.lookup.call_count, result.repair.call_count) == (0, 1)
    assert result.replies == ["无法生成任务计划：第 2 段无法识别，请重说整条指令"]


def test_partial_app_plan_never_reaches_lookup_if_cloud_is_unavailable(exercise_partial_plan):
    result = exercise_partial_plan("打开终端然后把它处理一下", "voice", mode="offline")
    result.lookup.assert_not_called()
    result.repair.assert_not_called()
    assert result.replies == ["无法生成任务计划：第 2 段无法识别，请重说整条指令"]


@pytest.mark.parametrize(("text", "expected_app"), [
    ("打开终端", "终端"),
    ("打开然后科技", "然后科技"),
])
def test_existing_single_app_preserves_literal_lookup_and_ambiguity(exercise_partial_plan, text, expected_app):
    result = exercise_partial_plan(text, "gui-text")
    result.repair.assert_not_called()
    assert [call.args[0] for call in result.lookup.call_args_list] == [expected_app]


def test_manual_full_phrase_alias_still_takes_existing_precedence(exercise_partial_plan, monkeypatch):
    text = "打开终端然后把它处理一下"
    monkeypatch.setattr(main, "resolve_alias", lambda spoken: "打开Safari" if spoken == text else None)
    result = exercise_partial_plan(text, "voice")
    result.repair.assert_not_called()
    assert [call.args[0] for call in result.lookup.call_args_list] == ["Safari"]


def test_existing_three_step_partial_plan_keeps_the_same_error(exercise_partial_plan):
    result = exercise_partial_plan("打开终端，然后把它处理一下，然后现在几点", "gui-text")
    result.repair.assert_not_called()
    result.lookup.assert_not_called()
    assert result.replies == ["无法生成任务计划：第 2 段无法识别，请重说整条指令"]
