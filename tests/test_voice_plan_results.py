"""用合成语音文字覆盖真实 App 编排至本机朗读的边界。"""

from datetime import datetime, timedelta, timezone
import json
from unittest.mock import Mock

import pytest

import app_engine
import fastpath
import main
import orchestration_actions
from permissions import RuntimeSafetyState


UTTERANCE = "今天几号 然后今天星期几 然后现在几点"


def run_plan(monkeypatch, tmp_path, utterance, *, source="voice", silent=False, mode="normal"):
    spoken, events, queries = [], [], []
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "actions.jsonl"))
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    engine = app_engine.HeadlessEngine(speech_enabled=True)
    engine._speech_backend = lambda text, **_kwargs: spoken.append(text)
    state = engine._session_state
    state.silent_mode = silent
    safe = RuntimeSafetyState(False, False)
    moment = datetime(2026, 12, 11, 8, 39)

    def query(text):
        queries.append(text)
        if text == "本机 IP":
            return "SYNTHETIC-LOCAL-ADDRESS"
        return fastpath.handle_status_query(text, now=moment)

    def query_time():
        queries.append("time")
        if mode == "failure":
            raise fastpath.ClockReadError("合成本机时钟读取失败")
        return fastpath.query_current_time(now=moment)

    def no_network(*_args, **_kwargs):
        pytest.fail("本机合成查询不应调用云问答")

    monkeypatch.setattr(orchestration_actions, "handle_status_query", query)
    monkeypatch.setattr(orchestration_actions, "query_current_time", query_time)
    monkeypatch.setattr(app_engine, "emit_event", lambda event, **values: events.append((event, values)))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: safe)
    monkeypatch.setattr(main, "runtime_safety_block_reason",
                        lambda: "secure_input" if mode == "protected" and len(queries) == 3 else None)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(engine, "_route_asr", lambda *_args, **_kwargs: utterance)
    monkeypatch.setattr(main, "locked_plan_can_run_locally", engine._locked_plan_can_run_locally)
    monkeypatch.setattr(main, "ExistingActionExecutor", engine._existing_action_executor)
    monkeypatch.setattr(main, "present_plan_started", engine._present_plan_started)
    monkeypatch.setattr(main, "present_orchestration", engine._present_orchestration)
    monkeypatch.setattr(main, "speak_text", engine._speak_text)
    monkeypatch.setattr(main, "append_asr_observation", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(main, "resolve_alias", lambda _text: None)
    monkeypatch.setattr(main, "chat_completion", no_network)
    if source == "terminal":
        engine._pending_text = utterance
        engine._pending_confirmation_source = source

    assert main.run_voice_turn(state)
    return spoken, events, queries


def test_voice_calendar_time_plan_speaks_each_result_in_order(monkeypatch, tmp_path):
    spoken, events, _queries = run_plan(monkeypatch, tmp_path, UTTERANCE)
    assert spoken == ["今天是 12月11日。今天是 12月11日，星期五。现在是 08:39。"]
    replies = [value for event, value in events if event == "assistant_reply"]
    assert len(replies) == 1
    assert "任务完成：3/3 步全部通过校验" in replies[0]["text"]


@pytest.mark.parametrize("weekday_query", ["今天星期几", "今天周几"])
def test_weekday_plan_step_is_not_reconstructed_as_date(monkeypatch, tmp_path, weekday_query):
    _spoken, _events, queries = run_plan(
        monkeypatch, tmp_path, f"今天几号 然后{weekday_query} 然后现在几点"
    )
    assert queries == ["今天几号", "今天星期几", "time"]


@pytest.mark.parametrize(("source", "silent", "mode", "utterance", "expected"), [
    ("voice", True, "normal", UTTERANCE, []),
    ("voice", False, "protected", UTTERANCE, []),
    ("terminal", False, "normal", UTTERANCE, ["任务全部完成"]),
    ("voice", False, "failure", UTTERANCE, ["任务失败，已停止"]),
    ("voice", False, "normal", "今天几号 然后本机IP", ["任务全部完成"]),
])
def test_calendar_readout_does_not_expand_to_other_boundaries(
    monkeypatch, tmp_path, source, silent, mode, utterance, expected
):
    spoken, events, queries = run_plan(
        monkeypatch, tmp_path, utterance, source=source, silent=silent, mode=mode
    )
    assert spoken == expected
    if mode == "failure":
        assert queries == ["今天几号", "今天星期几", "time"]
        assert any(kind == "assistant_reply" and "任务已停止" in fields["text"] for kind, fields in events)


@pytest.mark.parametrize("source,utterance,clock_fails", [
    ("voice", "嗯，现在几点了", False),
    ("terminal", "呃，现在什么时间", False),
    ("voice", "嗯，现在几点了", True),
    ("terminal", "呃，现在什么时间", True),
])
def test_single_time_executes_matched_slot_instead_of_reparsing(monkeypatch, tmp_path, source, utterance, clock_fails):
    import llm_transport
    import models_gateway

    profile = "19a72269-0638-46bb-9663-fda83b808ba4"
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._session_state.silent_mode = True
    safe = RuntimeSafetyState(False, False)
    events = []
    moment = datetime(2026, 12, 11, 0, 8, tzinfo=timezone(timedelta(hours=8)))
    as_local = Mock(return_value=moment, side_effect=OSError("fixture clock error") if clock_fails else None)
    clock = Mock()
    clock.now.return_value.astimezone = as_local
    monkeypatch.setattr(fastpath, "datetime", clock)
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "actions.jsonl"))
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: safe)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(main, "respond", engine._respond)
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: safe)
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: True)
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **fields: events.append((name, fields)))
    no_effect = Mock(side_effect=AssertionError("本机报时不应打开网页、调用云或开麦"))
    monkeypatch.setattr(fastpath, "open_browser_url", no_effect)
    monkeypatch.setattr(llm_transport, "build_opener", no_effect)
    monkeypatch.setattr(models_gateway, "build_opener", no_effect)
    monkeypatch.setattr(main.sd, "InputStream", no_effect)
    monkeypatch.setattr(engine, "_cloud_transcribe", no_effect)
    monkeypatch.setattr(main, "chat_completion", no_effect)

    local = Mock(return_value=utterance)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", local)
    legacy = Mock(wraps=main.handle_status_query)
    monkeypatch.setattr(main, "handle_status_query", legacy)
    if source == "voice":
        engine._asr_settings = models_gateway.Settings("local_repair", "fixture", profile)
        engine._asr_connection = (profile, ("https://example.invalid/v1", "synthetic"))
        engine._cloud_recording = True
        engine._cloud_capture_generation = engine._asr_epoch
        monkeypatch.setattr(main, "record_audio", lambda path: path)
    else:
        assert engine._dispatch(app_engine.EngineCommand("submit_text", None, {"text": utterance}))
        monkeypatch.setattr(main, "record_audio", engine._record_audio)

    assert main.run_voice_turn(engine._session_state)
    expected = "状态查询失败：无法读取本机时间" if clock_fails else "现在是 00:08"
    assert [fields["text"] for name, fields in events if name == "assistant_reply"] == [expected]
    assert [fields["route"] for name, fields in events if name == "asr_route"] == (
        ["local"] if source == "voice" else []
    )
    assert local.call_count == (1 if source == "voice" else 0)
    no_effect.assert_not_called()
    legacy.assert_not_called()
    clock.now.assert_called_once_with()
    as_local.assert_called_once_with()
    audit_path = tmp_path / "actions.jsonl"
    audit = [json.loads(line) for line in audit_path.read_text().splitlines()] if audit_path.exists() else []
    assert [(entry["intent"], entry["status"]) for entry in audit] == (
        [] if clock_fails else [("sys.status.query", "completed")]
    )


def test_compiled_time_step_does_not_convert_target_to_command_text(monkeypatch):
    from orchestration import TaskStep

    moment = datetime(2026, 12, 11, 8, 39)
    clock = Mock()
    clock.now.return_value.astimezone.return_value = moment
    monkeypatch.setattr(fastpath, "datetime", clock)
    legacy = Mock(wraps=orchestration_actions.handle_status_query)
    monkeypatch.setattr(orchestration_actions, "handle_status_query", legacy)

    result = orchestration_actions.ExistingActionExecutor()(
        TaskStep(1, "sys.status.query", {"target": "time"}, "查时间", "R0"), {},
    )

    assert result.ok and result.validated and result.message == "现在是 08:39"
    legacy.assert_not_called()
    clock.now.assert_called_once_with()


def test_clock_read_failure_is_not_retried_by_plan(monkeypatch, tmp_path):
    from orchestration import TaskPlan, TaskStep, start_plan_session

    clock = Mock()
    clock.now.side_effect = OSError("synthetic clock unavailable")
    monkeypatch.setattr(fastpath, "datetime", clock)
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "actions.jsonl"))
    plan = TaskPlan((
        TaskStep(1, "sys.status.query", {"target": "time"}, "查时间", "R0"),
        TaskStep(2, "sys.status.query", {"target": "date"}, "查日期", "R0"),
    ))
    progress = start_plan_session(plan, orchestration_actions.ExistingActionExecutor(), max_retries=2)

    assert not progress.success
    assert not progress.completed
    clock.now.assert_called_once_with()



def test_explicit_web_search_about_time_is_not_a_clock_read(monkeypatch, tmp_path):
    browser = Mock()
    clock = Mock(side_effect=AssertionError("网页搜索不应读取本机时间"))
    monkeypatch.setattr(fastpath, "open_browser_url", browser)
    monkeypatch.setattr(main, "query_current_time", clock)

    spoken, _events, queries = run_plan(monkeypatch, tmp_path, "在百度搜索现在几点")

    browser.assert_called_once()
    assert "baidu.com" in browser.call_args.args[0]
    clock.assert_not_called()
    assert not queries
    assert spoken == ["已在 百度 搜索"]
