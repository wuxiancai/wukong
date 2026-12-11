from pathlib import Path

import pytest

import app_engine
import main
import orchestration as plan
from permissions import RuntimeSafetyState


@pytest.fixture(autouse=True)
def local_action_audit(tmp_path, monkeypatch):
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "actions.jsonl"))


def test_locked_local_work_finishes_then_desktop_requires_new_gui_review(monkeypatch):
    state = [RuntimeSafetyState(False, False)]
    monkeypatch.setattr(main, "runtime_safety_state", lambda: state[0])
    monkeypatch.setattr(main, "locked_plan_can_run_locally",
                        lambda: state[0] == RuntimeSafetyState(True, False), raising=False)
    seen = []

    def execute(step, shared):
        seen.append(step.index)
        if step.index == 1:
            state[0] = RuntimeSafetyState(True, False)
        return plan.StepOutcome.success("通过")

    guarded = main.runtime_guarded_executor(execute)
    task = plan.TaskPlan((
        plan.TaskStep(1, "sys.status.query", {"target": "time"}, "报时", "R0"),
        plan.TaskStep(2, "file.find", {"query": "测试文件"}, "找文件", "R0"),
        plan.TaskStep(3, "app.open", {"app": "TextEdit"}, "打开文本编辑", "R1"),
    ))
    parked = plan.start_plan_session(task, guarded)
    assert seen == [1, 2]
    assert parked.session.pending_kind == "locked" and parked.session.cursor == 2
    assert parked.session.confirmation_token is None
    state[0] = RuntimeSafetyState(False, False)
    waiting = plan.resume_locked_plan(parked.session, guarded)
    assert seen == [1, 2] and waiting.session.pending_kind == "confirm"
    token = waiting.session.confirmation_token
    assert token
    denied = plan.continue_plan_session(waiting.session, "确认执行", guarded)
    assert denied.waiting and seen == [1, 2]
    denied = plan.continue_plan_session(waiting.session, "确认执行", guarded,
                                       confirmation_source="gui", confirmation_token="old")
    assert denied.waiting and seen == [1, 2]
    done = plan.continue_plan_session(waiting.session, "确认执行", guarded,
                                     confirmation_source="gui", confirmation_token=token)
    assert done.success and seen == [1, 2, 3]


def test_resuming_unbound_desktop_focus_does_not_touch_new_window(monkeypatch):
    state = [RuntimeSafetyState(True, False)]
    monkeypatch.setattr(main, "runtime_safety_state", lambda: state[0])
    monkeypatch.setattr(main, "locked_plan_can_run_locally", lambda: True, raising=False)
    guarded = main.runtime_guarded_executor(lambda *_: pytest.fail("不应执行没有明确目标的步骤"))
    parked = plan.start_plan_session(plan.TaskPlan((
        plan.TaskStep(1, "window.tile", {"layout": "left"}, "当前窗口左半屏", "R1"),
    )), guarded)
    state[0] = RuntimeSafetyState(False, False)
    result = plan.resume_locked_plan(parked.session, guarded)
    assert not result.success and "目标" in result.message
    assert result.session.pending_kind == "locked"


def test_unknown_session_never_allows_new_background_step(monkeypatch):
    monkeypatch.setattr(main, "runtime_safety_state", lambda: RuntimeSafetyState(None, False))
    monkeypatch.setattr(main, "locked_plan_can_run_locally", lambda: False, raising=False)
    guarded = main.runtime_guarded_executor(lambda *_: pytest.fail("未知会话不应执行"))
    progress = plan.start_plan_session(plan.TaskPlan((
        plan.TaskStep(1, "file.find", {"query": "测试文件"}, "找文件", "R0"),
    )), guarded)
    assert progress.safety_block_reason == "screen_lock_unknown"
    assert progress.session.pending_kind == "locked"


def test_lock_clears_prelock_confirmation_but_retains_typed_plan(monkeypatch):
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_, **__: None)
    old = plan.start_plan_session(plan.TaskPlan((
        plan.TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3"),
    )), lambda *_: pytest.fail("必须先确认")).session
    old_token = old.confirmation_token
    engine._session_state.pending_orchestration = old
    engine._dispatch(app_engine.EngineCommand("system_suspend", None, {}))
    saved = engine._session_state.deferred_orchestration
    assert saved.pending_kind == "locked" and saved.confirmation_token is None
    assert engine._session_state.pending_orchestration is None
    assert engine.commands.empty()
    engine._dispatch(app_engine.EngineCommand("confirm_execution", None, {"index": 1, "token": old_token}))
    assert engine.commands.empty()


def test_real_voice_turn_controls_parked_plan_without_cloud(monkeypatch):
    monkeypatch.setattr(main, "locked_plan_can_run_locally", lambda: False)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "record_audio", lambda _: Path("unused.wav"))
    monkeypatch.setattr(main, "speak_text", lambda *_: None)
    monkeypatch.setattr(main, "chat_completion", lambda *_: pytest.fail("恢复命令不应走问答"))
    calls = []
    monkeypatch.setattr(main, "orchestration_executor", lambda _: lambda step, shared:
                        calls.append(step.index) or plan.StepOutcome.success("打开"))
    task = plan.OrchestrationSession(plan.TaskPlan((
        plan.TaskStep(1, "app.open", {"app": "TextEdit"}, "打开文本编辑", "R1"),
    )))
    state = main.SessionState(deferred_orchestration=plan.park_locked_plan(task, "screen_locked").session)
    monkeypatch.setattr(main, "transcribe_audio", lambda _: "继续任务")
    main.run_voice_turn(state)
    assert state.deferred_orchestration is None
    assert state.pending_orchestration.confirmation_token and not calls
    monkeypatch.setattr(main, "transcribe_audio", lambda _: "确认执行")
    first = state.pending_orchestration.confirmation_token
    main.run_voice_turn(state)
    assert state.pending_orchestration.confirmation_token == first and not calls
    state.confirmation_source = "gui"
    state.confirmation_token = first
    state.confirmation_step_index = 1
    main.run_voice_turn(state)
    assert state.pending_orchestration is None and calls == [1]


def test_reviewed_app_name_must_resolve_uniquely_without_phonetic_fallback(monkeypatch):
    import orchestration_actions
    from fastpath import AppResolution

    monkeypatch.setattr(orchestration_actions, "handle_app_open", lambda *_: pytest.fail("不能改用同音 App"))
    monkeypatch.setattr(orchestration_actions, "resolve_app_path", lambda _: AppResolution(None, 2))
    opened = []
    monkeypatch.setattr(orchestration_actions, "open_app_path", opened.append)
    step = plan.TaskStep(1, "app.open", {"app": "TextEdit", "_resume_exact_app": True}, "文本编辑", "R1")
    execute = orchestration_actions.ExistingActionExecutor(check_safety=lambda: None)
    assert not execute(step, {}).ok and opened == []
    target = Path("/Applications/TextEdit.app")
    monkeypatch.setattr(orchestration_actions, "resolve_app_path", lambda _: AppResolution(target, 1))
    blocked = orchestration_actions.ExistingActionExecutor(check_safety=lambda: "screen_locked")
    assert not blocked(step, {}).ok and opened == []
    assert execute(step, {}).ok and opened == [target]


def test_does_not_replay_step_already_invoked_before_lock(monkeypatch):
    monkeypatch.setattr(main, "locked_plan_can_run_locally", lambda: False)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: RuntimeSafetyState(False, False))
    task = plan.TaskPlan((plan.TaskStep(1, "app.open", {"app": "TextEdit"}, "打开文本编辑", "R1"),))
    result = plan.start_plan_session(task, main.runtime_guarded_executor(
        lambda *_: plan.StepOutcome.failure("执行后状态无法确认", data={"safety_block_reason": "screen_locked"})
    ))
    assert result.safety_block_reason == "screen_locked" and result.session is None
