"""冒号为明确本机命名空间；目标只传精确值，快捷指令继续确认。"""

from pathlib import Path
from unittest.mock import Mock

import app_engine
import fastpath
import models_gateway
import pytest
from intent_matcher import match_intent
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize(("phrase", "target"), [
    ("打开应用：文本编辑器", "文本编辑器"),
    ("打开应用：App Store", "App Store"),
])
def test_explicit_app_prefix_captures_exact_unmodified_target(phrase, target):
    decision = match_intent(phrase)
    assert decision.intent == "app.open"
    assert decision.app_open_target == fastpath.AppOpenTarget(target, exact_only=True)


@pytest.mark.parametrize("names", [
    ["文本编辑器"], ["文本编辑器向导"], ["文本编辑器", "文本编辑器"],
])
def test_explicit_shortcut_prefix_keeps_r2_and_runs_only_unique_exact_name(
    voice_engine, monkeypatch, names,
):
    engine = voice_engine
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    forbidden = Mock()
    launch = Mock()
    monkeypatch.setattr(fastpath, "resolve_app_path", forbidden)
    monkeypatch.setattr(fastpath, "shortcut_name_candidates", forbidden)
    monkeypatch.setattr(fastpath, "list_shortcut_names", lambda **_: names)
    monkeypatch.setattr(fastpath, "run_shortcut", launch)
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(engine, "_cloud_transcribe", forbidden)
    monkeypatch.setattr(main, "chat_completion", forbidden)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: "运行快捷指令：文本编辑器")
    assert main.run_voice_turn(state)
    assert state.pending_orchestration is not None
    step = state.pending_orchestration.plan.steps[0]
    assert (step.intent, step.risk, step.slots["name"]) == ("shortcut.run", "R2", "文本编辑器")
    launch.assert_not_called()
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: "确认执行")
    assert main.run_voice_turn(state)
    assert [call.args[0] for call in launch.call_args_list] == (["文本编辑器"] if names == ["文本编辑器"] else [])
    forbidden.assert_not_called()
    assert state.pending_app_alias is None


@pytest.mark.parametrize("query", ["打开应用：", "打开应用：实际文档.pdf", "运行快捷指令："])
def test_missing_or_non_app_namespace_target_stays_local_without_any_action(voice_engine, monkeypatch, query):
    engine = voice_engine
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    forbidden = Mock()
    monkeypatch.setattr(fastpath, "resolve_app_path", forbidden)
    monkeypatch.setattr(fastpath, "run_shortcut", forbidden)
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(engine, "_cloud_transcribe", forbidden)
    monkeypatch.setattr(main, "chat_completion", forbidden)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: query)
    assert main.run_voice_turn(state)
    assert models_gateway.command_disposition(query) is models_gateway.CommandDisposition.CLARIFY
    forbidden.assert_not_called()
    assert state.pending_orchestration is None


@pytest.mark.parametrize("count", [0, 2])
def test_no_match_or_duplicate_explicit_app_never_calls_fuzzy_or_opens(voice_engine, monkeypatch, count):
    engine = voice_engine
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    forbidden = Mock()
    monkeypatch.setattr(fastpath, "resolve_app_path", lambda *_a, **_k: fastpath.AppResolution(None, count))
    monkeypatch.setattr(fastpath, "list_installed_apps", forbidden)
    monkeypatch.setattr(fastpath, "open_app_path", forbidden)
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(engine, "_cloud_transcribe", forbidden)
    monkeypatch.setattr(main, "chat_completion", forbidden)
    engine._pending_text = "打开应用：文本编辑器"
    assert main.run_voice_turn(state)
    forbidden.assert_not_called()
    assert state.pending_app_alias is None


def test_legacy_literal_and_incomplete_plan_remain_separate():
    assert match_intent("打开App Store").app_open_target.name == "App Store"
    assert match_intent("打开实际文档.pdf").intent == "file.open"
    assert match_intent("运行文本编辑器").intent == "shortcut.run"
    assert match_intent("打开应用：文本编辑器，然后把它处理一下").slots["_incomplete_open_plan"] is True


@pytest.mark.parametrize("ingress", ["text", "synthetic_voice"])
@pytest.mark.parametrize(("utterance", "positive"), [
    ("不要打开应用：文本编辑器", "打开应用：文本编辑器"),
    ("不要运行快捷指令：文本编辑器", "运行快捷指令：文本编辑器"),
    ("刚才打开应用：文本编辑器了", "打开应用：文本编辑器"),
    ("不要打开应用：文本编辑器？", "打开应用：文本编辑器"),
    ("运行快捷指令：文本编辑器？", "运行快捷指令：文本编辑器"),
])
def test_explicit_guard_never_upgrades_a_negation_or_question_to_an_action(
    voice_engine, monkeypatch, ingress, utterance, positive,
):
    engine = voice_engine
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    forbidden = Mock()
    remote = Mock(return_value=positive)
    lookup = Mock(return_value=fastpath.AppResolution(Path("/System/Applications/TextEdit.app"), 1))
    monkeypatch.setattr(fastpath, "resolve_app_path", lookup)
    monkeypatch.setattr(fastpath, "open_app_path", forbidden)
    monkeypatch.setattr(fastpath, "run_shortcut", forbidden)
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(engine, "_cloud_transcribe", remote)
    monkeypatch.setattr(main, "chat_completion", forbidden)
    if ingress == "text":
        engine._pending_text = utterance
    else:
        monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: utterance)
    assert main.run_voice_turn(state)
    remote.assert_not_called()
    lookup.assert_not_called()
    forbidden.assert_not_called()
    assert models_gateway.command_disposition(utterance) is models_gateway.CommandDisposition.PROTECTED
    assert state.pending_app_alias is None and state.pending_orchestration is None


@pytest.mark.parametrize("text", [
    "现在几点，然后不要运行快捷指令：文本编辑器",
    "现在几点，然后不要打开应用：文本编辑器",
    "现在几点，然后运行快捷指令：文本编辑器？",
    "现在几点，然后刚才已经打开应用：Visual Studio Code了",
])
def test_protected_explicit_step_keeps_entire_plan_local_without_execution(
    voice_engine, monkeypatch, text,
):
    engine = voice_engine
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    action = Mock()
    cloud = Mock(return_value="打开应用：文本编辑器")
    monkeypatch.setattr(fastpath, "resolve_app_path", action)
    monkeypatch.setattr(fastpath, "open_app_path", action)
    monkeypatch.setattr(main, "query_current_time", action)
    monkeypatch.setattr(main, "chat_completion", action)
    monkeypatch.setattr(fastpath, "run_shortcut", action)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(engine, "_cloud_transcribe", cloud)
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: text)
    assert main.run_voice_turn(state)
    action.assert_not_called()
    cloud.assert_not_called()
    assert state.pending_orchestration is None
    assert state.pending_app_alias is None
