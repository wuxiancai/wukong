import json
import os
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import fastpath
import orchestration
from orchestration import (
    build_multi_action_plan,
    build_cross_app_plan,
    continue_plan_session,
    render_plan,
    start_plan_session,
    StepOutcome,
    StepRegistry,
    TaskPlan,
    TaskStep,
    execute_plan,
)
from orchestration_actions import ExistingActionExecutor
from permissions import PermissionCommandResult
from alias_store import AliasBatchSaveResult, AliasSaveResult
from intent_matcher import match_intent


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def step(
    index: int,
    intent: str = "test.step",
    description: str | None = None,
) -> TaskStep:
    return TaskStep(
        index=index,
        intent=intent,
        slots={},
        description=description or f"步骤 {index}",
    )


class TaskPlanTest(unittest.TestCase):
    def test_accepts_one_to_five_contiguous_steps(self) -> None:
        for count in (1, 2, 5):
            with self.subTest(count=count):
                plan = TaskPlan(tuple(step(index) for index in range(1, count + 1)))
                self.assertEqual(len(plan.steps), count)

    def test_rejects_empty_or_more_than_five_steps(self) -> None:
        with self.assertRaisesRegex(ValueError, "1–5"):
            TaskPlan(())
        with self.assertRaisesRegex(ValueError, "1–5"):
            TaskPlan(tuple(step(index) for index in range(1, 7)))

    def test_rejects_non_contiguous_indices(self) -> None:
        with self.assertRaisesRegex(ValueError, "连续递增"):
            TaskPlan((step(1), step(3)))


class MultiActionPlanTest(unittest.TestCase):
    def test_builds_plan_from_existing_intent_steps(self) -> None:
        match = SimpleNamespace(
            intent="agent.multi_action",
            slots={
                "steps": [
                    {"intent": "sys.volume.set", "slots": {"value": 30}},
                    {"intent": "sys.volume.mute", "slots": {"state": "on"}},
                ]
            },
        )

        plan = build_multi_action_plan(match)

        self.assertEqual(len(plan.steps), 2)
        self.assertIn("音量", plan.steps[0].description)
        self.assertIn("任务计划（2 步）", render_plan(plan))

    def test_builds_three_app_open_plan_with_three_column_layout(self) -> None:
        match = match_intent("打开终端、Safari和Finder，三栏平铺")
        self.assertIsNotNone(match)
        assert match is not None

        plan = build_multi_action_plan(match)

        self.assertEqual(
            [item.intent for item in plan.steps],
            [
                "app.open",
                "app.open",
                "app.open",
                "window.layout_multi",
            ],
        )
        self.assertEqual(
            plan.steps[-1].slots,
            {
                "layout": "three_columns",
                "apps": ["Terminal", "Safari", "Finder"],
            },
        )

    def test_builds_four_app_open_plan_with_two_by_two_grid_layout(self) -> None:
        match = match_intent("打开终端、Safari、Finder和备忘录，四宫格平铺")
        self.assertIsNotNone(match)
        assert match is not None

        plan = build_multi_action_plan(match)

        self.assertEqual(len(plan.steps), 5)
        self.assertEqual(
            [item.intent for item in plan.steps],
            [
                "app.open",
                "app.open",
                "app.open",
                "app.open",
                "window.layout_multi",
            ],
        )
        self.assertEqual(
            plan.steps[-1].slots,
            {
                "layout": "grid_2x2",
                "apps": ["Terminal", "Safari", "Finder", "Notes"],
            },
        )

    def test_delete_all_remains_r2_inside_multi_action_plan(self) -> None:
        delete_all = SimpleNamespace(
            intent="agent.multi_action",
            slots={
                "steps": [
                    {
                        "intent": "text.edit.delete",
                        "slots": {
                            "unit": "all",
                            "count": 1,
                            "direction": "back",
                        },
                    },
                    {
                        "intent": "text.edit.undo",
                        "slots": {"action": "undo", "count": 1},
                    },
                ]
            },
        )
        delete_sentence = SimpleNamespace(
            intent="agent.multi_action",
            slots={
                "steps": [
                    {
                        "intent": "text.edit.delete",
                        "slots": {
                            "unit": "sentence",
                            "count": 1,
                            "direction": "back",
                        },
                    },
                    {
                        "intent": "text.edit.undo",
                        "slots": {"action": "undo", "count": 1},
                    },
                ]
            },
        )

        self.assertEqual(
            build_multi_action_plan(delete_all).steps[0].risk,
            "R2",
        )
        self.assertEqual(
            build_multi_action_plan(delete_sentence).steps[0].risk,
            "R1",
        )

    def test_rejects_more_than_five_steps(self) -> None:
        match = SimpleNamespace(
            intent="agent.multi_action",
            slots={
                "steps": [
                    {"intent": "sys.volume.mute", "slots": {"state": "on"}}
                    for _ in range(6)
                ]
            },
        )

        with self.assertRaisesRegex(ValueError, "最多支持 5 步"):
            build_multi_action_plan(match)

    def test_simple_plan_runs_to_completion(self) -> None:
        calls: list[str] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.intent)
            return StepOutcome.success(f"{item.description}完成")

        plan = TaskPlan(
            (
                TaskStep(1, "sys.volume.mute", {"state": "on"}, "静音"),
                TaskStep(2, "sys.status.query", {"target": "time"}, "查时间"),
            )
        )
        progress = start_plan_session(plan, executor)

        self.assertTrue(progress.success)
        self.assertIsNone(progress.session)
        self.assertEqual(calls, ["sys.volume.mute", "sys.status.query"])
        self.assertIn("任务计划（2 步）", progress.message)

    def test_plan_progress_collects_validated_undo_snapshots(self) -> None:
        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            return StepOutcome.success(
                "成功",
                data={
                    "undo_snapshot": {
                        "kind": "volume",
                        "volume": item.index,
                        "muted": False,
                    }
                },
            )

        progress = start_plan_session(
            TaskPlan(
                (
                    TaskStep(1, "sys.volume.set", {}, "步骤1"),
                    TaskStep(2, "sys.volume.set", {}, "步骤2"),
                )
            ),
            executor,
        )

        self.assertTrue(progress.success)
        self.assertEqual(len(progress.undo_snapshots), 2)
        self.assertEqual(progress.undo_snapshots[0]["volume"], 1)
        self.assertEqual(progress.undo_snapshots[1]["volume"], 2)

    def test_action_timing_boundaries_keep_waiting_retry_and_dispatch_distinct(self) -> None:
        import app_engine
        import orchestration

        plan = TaskPlan((
            TaskStep(1, "shortcut.run", {"name": "合成"}, "需确认步骤", "R2"),
            TaskStep(2, "sys.status.query", {"target": "time"}, "本机合成查询", "R0"),
        ))
        for choice in ("confirmed", "cancelled", "expired"):
            with self.subTest(choice=choice):
                clock = [100]
                executed = []
                audits = []
                query_attempts = 0

                def fake_action(step, _shared):
                    nonlocal query_attempts
                    started = clock[0]
                    clock[0] += 2
                    executed.append((step.index, started, clock[0]))
                    if step.index == 2:
                        query_attempts += 1
                        if query_attempts == 1:
                            return StepOutcome.failure("合成可恢复失败", retryable=True)
                    return StepOutcome.success("合成结果已经校验")

                def audit(**event):
                    audits.append((clock[0], event))
                    clock[0] += 1  # 诊断写盘等待不是适配器本身的阶段耗时。

                with (
                    patch.object(orchestration, "confirmation_timeout_seconds", return_value=30),
                    patch.object(app_engine.risk_audit, "append_event", side_effect=audit),
                    patch.object(orchestration.action_audit, "append_event", side_effect=audit),
                    patch.object(app_engine, "emit_event"),
                ):
                    executor = app_engine.EventingExecutor(fake_action)
                    now = lambda: clock[0]
                    prompt = start_plan_session(plan, executor, clock=now)
                    self.assertTrue(prompt.waiting)
                    self.assertEqual(executed, [])
                    self.assertEqual(audits, [])
                    token = prompt.session.confirmation_token
                    clock[0] += 31 if choice == "expired" else 12
                    result = continue_plan_session(
                        prompt.session, "取消任务" if choice == "cancelled" else "确认执行",
                        executor, confirmation_source="gui", confirmation_token=token,
                        confirmation_step_index=1, clock=now,
                    )
                if choice != "confirmed":
                    self.assertFalse(result.success)
                    self.assertEqual(executed, [])
                    self.assertEqual(audits, [])
                    continue

                self.assertTrue(result.success)
                self.assertEqual(executed, [(1, 113, 115), (2, 117, 119), (2, 121, 123)])
                self.assertEqual([item.attempts for item in result.completed], [1, 2])
                low = [(when, item) for when, item in audits if item["step_index"] == 2]
                self.assertEqual(
                    [(item["attempt"], item["status"]) for _, item in low],
                    [(1, "dispatched"), (1, "failed"), (2, "dispatched"), (2, "succeeded")],
                )
                self.assertNotEqual(low[0][1]["action_id"], low[2][1]["action_id"])
                self.assertEqual(low[0][1]["action_id"], low[1][1]["action_id"])
                self.assertEqual(low[2][1]["action_id"], low[3][1]["action_id"])
                self.assertEqual(low[1][0] - low[0][0], 3)  # 审计间隔不是动作自身的 2。

    def test_each_high_risk_step_requires_separate_confirmation(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("成功")

        plan = TaskPlan(
            (
                TaskStep(1, "app.quit", {"app": "Notes"}, "退出备忘录", "R3"),
                TaskStep(2, "app.quit", {"app": "Finder"}, "退出 Finder", "R3"),
            )
        )
        first = start_plan_session(plan, executor)
        self.assertTrue(first.waiting)
        self.assertEqual(calls, [])
        self.assertIn("第 1 步", first.message)
        self.assertEqual(first.session.pending_kind, "confirm")
        first_token = first.session.confirmation_token
        self.assertTrue(first_token)
        self.assertIn("风险：R3", first.message)
        self.assertIn("App=Notes", first.message)
        self.assertIn("语音确认无效", first.message)

        second = continue_plan_session(
            first.session,
            "确认执行",
            executor,
            confirmation_source="gui",
            confirmation_token=first_token,
        )
        self.assertTrue(second.waiting)
        self.assertEqual(calls, [1])
        self.assertIn("第 2 步", second.message)
        self.assertNotEqual(second.session.confirmation_token, first_token)

        done = continue_plan_session(
            second.session,
            "确认执行",
            executor,
            confirmation_source="gui",
            confirmation_token=second.session.confirmation_token,
        )
        self.assertTrue(done.success)
        self.assertEqual(calls, [1, 2])

    def test_mixed_system_plan_requires_independent_r2_and_r3_authorization(self) -> None:
        match = match_intent("现在几点，运行快捷指令合成检查，退出备忘录，今天几号")
        plan = build_multi_action_plan(match)
        self.assertEqual([step.risk for step in plan.steps], ["R0", "R2", "R3", "R0"])

        for finish in ("confirmed", "cancelled", "expired", "failed"):
            with self.subTest(finish=finish):
                def pretend(step: TaskStep, _shared: dict[str, object]) -> StepOutcome:
                    if finish == "failed" and step.index == 3:
                        return StepOutcome.failure("合成执行失败", retryable=False)
                    return StepOutcome.success("合成已校验")

                executor = Mock(side_effect=pretend)
                now = lambda: 100.0
                def invoked() -> list[int]:
                    return [item.args[0].index for item in executor.call_args_list]

                r2 = start_plan_session(plan, executor, clock=now)
                self.assertEqual(invoked(), [1])
                self.assertEqual(r2.session.pending_step_index, 2)
                first_token = r2.session.confirmation_token
                self.assertTrue(first_token)

                r3 = continue_plan_session(
                    r2.session, "确认执行", executor, confirmation_source="gui",
                    confirmation_token=first_token, confirmation_step_index=2, clock=now,
                )
                self.assertEqual(invoked(), [1, 2])
                self.assertEqual(r3.session.pending_step_index, 3)
                second_token = r3.session.confirmation_token
                self.assertTrue(second_token)
                self.assertNotEqual(second_token, first_token)
                for source, token, index in (
                    ("gui", first_token, 2),
                    ("gui", first_token, 3),
                    ("voice", None, 3),
                ):
                    refused = continue_plan_session(
                        r3.session, "确认执行", executor, confirmation_source=source,
                        confirmation_token=token, confirmation_step_index=index, clock=now,
                    )
                    self.assertTrue(refused.waiting)
                    self.assertEqual(invoked(), [1, 2])

                last = continue_plan_session(
                    r3.session, "取消任务" if finish == "cancelled" else "确认执行",
                    executor, confirmation_source="gui", confirmation_token=second_token,
                    confirmation_step_index=3, clock=(
                        (lambda deadline=r3.session.confirmation_deadline: deadline + 1)
                        if finish == "expired" else now
                    ),
                )
                self.assertIsNone(last.session)
                self.assertEqual(last.success, finish == "confirmed")
                self.assertEqual(invoked(), {
                    "confirmed": [1, 2, 3, 4],
                    "cancelled": [1, 2],
                    "expired": [1, 2],
                    "failed": [1, 2, 3],
                }[finish])

    def test_r3_lock_voice_confirmation_executes_pending_step(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("不应执行")

        waiting = start_plan_session(
            TaskPlan(
                (
                    TaskStep(
                        1,
                        "sys.power",
                        {"action": "lock"},
                        "锁屏",
                        "R3",
                    ),
                )
            ),
            executor,
        )

        completed = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="voice",
        )

        self.assertTrue(completed.success)
        self.assertIsNone(completed.session)
        self.assertEqual(calls, [1])

    def test_r3_lock_confirmation_includes_completed_volume_context(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("已设置")

        waiting = start_plan_session(
            TaskPlan(
                (
                    TaskStep(
                        1,
                        "sys.volume.set",
                        {"value": 30},
                        "音量调到30%",
                    ),
                    TaskStep(2, "sys.power", {"action": "lock"}, "锁屏", "R3"),
                )
            ),
            executor,
        )

        self.assertTrue(waiting.waiting)
        self.assertEqual(calls, [1])
        self.assertIn("风险：R3", waiting.message)
        self.assertIn("动作=锁屏", waiting.message)
        self.assertIn("前序已执行音量=30%", waiting.message)

        completed = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="voice",
        )
        self.assertTrue(completed.success)
        self.assertEqual(calls, [1, 2])

    def test_confirmation_is_valid_at_29_9_seconds_and_expires_at_30(self) -> None:
        plan = TaskPlan(
            (TaskStep(1, "app.quit", {"app": "Notes"}, "退出备忘录", "R3"),)
        )
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("成功")

        now = [100.0]
        waiting = start_plan_session(plan, executor, clock=lambda: now[0])
        now[0] = 129.9
        accepted = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="gui",
            confirmation_token=waiting.session.confirmation_token,
            clock=lambda: now[0],
        )
        self.assertTrue(accepted.success)
        self.assertEqual(calls, [1])

        calls.clear()
        now[0] = 200.0
        expired = start_plan_session(plan, executor, clock=lambda: now[0])
        now[0] = 230.0
        rejected = continue_plan_session(
            expired.session,
            "确认执行",
            executor,
            confirmation_source="gui",
            confirmation_token=expired.session.confirmation_token,
            clock=lambda: now[0],
        )
        self.assertFalse(rejected.success)
        self.assertIn("确认已超时", rejected.message)
        self.assertEqual(calls, [])

    def test_r3_lock_terminal_text_does_not_authorize_voice_confirmation(self) -> None:
        calls: list[int] = []
        executor = lambda item, shared: (
            calls.append(item.index) or StepOutcome.success("不应执行")
        )
        waiting = start_plan_session(
            TaskPlan(
                (TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3"),)
            ),
            executor,
        )

        rejected = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="terminal",
        )

        self.assertTrue(rejected.waiting)
        self.assertEqual(calls, [])
        self.assertIn("终端文本无效", rejected.message)

    def test_r3_lock_history_rerun_and_script_sources_do_not_authorize(self) -> None:
        for source in ("history_rerun", "script"):
            with self.subTest(source=source):
                calls: list[int] = []
                executor = lambda item, shared: (
                    calls.append(item.index) or StepOutcome.success("不应执行")
                )
                waiting = start_plan_session(
                    TaskPlan(
                        (
                            TaskStep(
                                1,
                                "sys.power",
                                {"action": "lock"},
                                "锁屏",
                                "R3",
                            ),
                        )
                    ),
                    executor,
                )

                rejected = continue_plan_session(
                    waiting.session,
                    "确认执行",
                    executor,
                    confirmation_source=source,
                )

                self.assertTrue(rejected.waiting)
                self.assertEqual(calls, [])
                self.assertIn("锁屏 R3 只接受实时语音", rejected.message)

    def test_dangerous_confirmation_rejects_ordinals_fragments_negations_and_mixed_replies(self) -> None:
        for step in (
            TaskStep(2, "sys.power", {"action": "lock"}, "锁屏", "R3"),
            TaskStep(2, "shortcut.run", {"name": "合成捷径"}, "运行捷径", "R2"),
        ):
            for answer in ("", "好", "嗯", "随便", "1", "2", "执行", "确认",
                           "不要确认执行", "取消任务，不要确认执行", "确认执行？", "取消任务"):
                with self.subTest(risk=step.risk, answer=answer):
                    calls: list[int] = []

                    def executor(item, shared):
                        calls.append(item.index)
                        return StepOutcome.success("替身完成")

                    plan = TaskPlan((TaskStep(1, "sys.status.query", {"target": "time"}, "查询时间", "R0"), step))
                    waiting = start_plan_session(plan, executor, clock=lambda: 10)
                    result = continue_plan_session(waiting.session, answer, executor,
                                                   confirmation_source="voice", clock=lambda: 11)
                    self.assertEqual(calls, [1])
                    self.assertFalse(result.success)

    def test_r2_gui_needs_current_confirmation_credentials(self) -> None:
        executor = Mock(return_value=StepOutcome.success("替身完成"))
        plan = TaskPlan((TaskStep(1, "shortcut.run", {"name": "合成捷径"}, "运行捷径", "R2"),))
        session = start_plan_session(plan, executor).session
        for token,index in (("old",1),(None,1),(session.confirmation_token,2)):
            result = continue_plan_session(session, "确认执行", executor, confirmation_source="gui",
                                           confirmation_token=token, confirmation_step_index=index)
            self.assertTrue(result.waiting)
            executor.assert_not_called()
        result = continue_plan_session(session, "确认执行", executor, confirmation_source="gui",
                                       confirmation_token=session.confirmation_token, confirmation_step_index=1)
        self.assertTrue(result.success)
        executor.assert_called_once()

    def test_r3_lock_approximate_confirmation_variants_do_not_authorize(self) -> None:
        for text in ("确认自信", "确认自行"):
            with self.subTest(text=text):
                calls: list[int] = []
                executor = lambda item, shared: (
                    calls.append(item.index) or StepOutcome.success("不应执行")
                )
                waiting = start_plan_session(
                    TaskPlan(
                        (
                            TaskStep(
                                1,
                                "sys.power",
                                {"action": "lock"},
                                "锁屏",
                                "R3",
                            ),
                        )
                    ),
                    executor,
                )

                rejected = continue_plan_session(
                    waiting.session,
                    text,
                    executor,
                    confirmation_source="voice",
                )

                self.assertFalse(rejected.success)
                self.assertEqual(calls, [])

    def test_other_r3_voice_confirmation_still_requires_gui(self) -> None:
        calls: list[int] = []
        executor = lambda item, shared: (
            calls.append(item.index) or StepOutcome.success("不应执行")
        )
        waiting = start_plan_session(
            TaskPlan(
                (
                    TaskStep(
                        1,
                        "app.quit",
                        {"app": "Notes"},
                        "退出备忘录",
                        "R3",
                    ),
                )
            ),
            executor,
        )

        rejected = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="voice",
        )

        self.assertTrue(rejected.waiting)
        self.assertEqual(calls, [])
        self.assertIn("语音确认无效", rejected.message)

    def test_lock_step_must_be_last_in_plan(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("不应执行")

        progress = start_plan_session(
            TaskPlan(
                (
                    TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3"),
                    TaskStep(2, "app.quit", {"app": "Notes"}, "退出备忘录", "R3"),
                )
            ),
            executor,
        )

        self.assertFalse(progress.success)
        self.assertIsNone(progress.session)
        self.assertIn("锁屏必须是计划最后一步", progress.message)
        self.assertEqual(calls, [])

    def test_nonterminal_lock_rejects_plan_before_an_earlier_safe_step(self) -> None:
        calls: list[int] = []
        plan = TaskPlan((
            TaskStep(1, "sys.volume.mute", {"state": "on"}, "静音", "R1"),
            TaskStep(2, "sys.power", {"action": "lock"}, "锁屏", "R1"),
            TaskStep(3, "sys.status.query", {"target": "time"}, "查询", "R0"),
        ))

        def record(step, _shared):
            calls.append(step.index)
            return StepOutcome.success("不应执行")

        result = start_plan_session(plan, record)
        self.assertFalse(result.success)
        self.assertIsNone(result.session)
        self.assertEqual(calls, [])
        self.assertIn("锁屏必须是计划最后一步", result.message)
        self.assertFalse(result.lock_attempted)

    def test_r3_intent_cannot_be_downgraded_by_task_risk_field(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("不应执行")

        waiting = start_plan_session(
            TaskPlan(
                (
                    TaskStep(
                        1,
                        "app.quit",
                        {"app": "Notes"},
                        "退出备忘录",
                        "R1",
                    ),
                )
            ),
            executor,
        )

        self.assertIn("风险：R3", waiting.message)
        rejected = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="voice",
        )

        self.assertTrue(rejected.waiting)
        self.assertEqual(calls, [])
        self.assertIn("语音确认无效", rejected.message)

    def test_r3_gui_confirmation_requires_current_token_and_step(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("成功")

        waiting = start_plan_session(
            TaskPlan(
                (
                    TaskStep(
                        1,
                        "sys.power",
                        {"action": "lock"},
                        "锁屏",
                        "R3",
                    ),
                )
            ),
            executor,
        )

        wrong_token = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="gui",
            confirmation_token="wrong-token",
        )
        self.assertTrue(wrong_token.waiting)
        self.assertEqual(calls, [])

        wrong_index = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="gui",
            confirmation_token=waiting.session.confirmation_token,
            confirmation_step_index=2,
        )
        self.assertTrue(wrong_index.waiting)
        self.assertEqual(calls, [])

    def test_r3_gui_confirmation_token_is_consumed_once(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("成功")

        plan = TaskPlan(
            (
                TaskStep(
                    1,
                    "app.quit",
                    {"app": "Notes"},
                    "退出备忘录",
                    "R3",
                ),
                TaskStep(
                    2,
                    "sys.power",
                    {"action": "lock"},
                    "锁屏",
                    "R3",
                ),
            )
        )
        waiting = start_plan_session(plan, executor)
        first_token = waiting.session.confirmation_token
        second = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="gui",
            confirmation_token=first_token,
        )
        self.assertTrue(second.waiting)
        self.assertEqual(calls, [1])

        replay = continue_plan_session(
            second.session,
            "确认执行",
            executor,
            confirmation_source="gui",
            confirmation_token=first_token,
        )
        self.assertTrue(replay.waiting)
        self.assertEqual(calls, [1])

    def test_r2_explicit_voice_confirmation_remains_supported(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            return StepOutcome.success("成功")

        waiting = start_plan_session(
            TaskPlan(
                (
                    TaskStep(
                        1,
                        "shortcut.run",
                        {"name": "整理桌面"},
                        "运行快捷指令 整理桌面",
                        "R2",
                    ),
                )
            ),
            executor,
        )
        completed = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="voice",
        )

        self.assertTrue(completed.success)
        self.assertEqual(calls, [1])

    def test_cancel_or_expire_shortcut_confirmation_skips_all_remaining_steps(self) -> None:
        plan = TaskPlan((
            TaskStep(1, "sys.status.query", {"target": "time"}, "查询时间", "R0"),
            TaskStep(2, "shortcut.run", {"name": "整理桌面"}, "运行快捷指令", "R2"),
            TaskStep(3, "sys.status.query", {"target": "date"}, "查询日期", "R0"),
        ))
        for expired in (False, True):
            with self.subTest(expired=expired), patch(
                "orchestration_actions.query_current_time", return_value="本地查询成功",
            ) as clock_read, patch("orchestration_actions.handle_status_query") as date_read, patch(
                "orchestration_actions.handle_shortcut_run"
            ) as run:
                executor = ExistingActionExecutor()
                waiting = start_plan_session(plan, executor, clock=lambda: 100.0)
                self.assertTrue(waiting.waiting)
                clock_read.assert_called_once_with()
                date_read.assert_not_called()
                run.assert_not_called()
                deadline = waiting.session.confirmation_deadline
                self.assertIsNotNone(deadline)
                result = continue_plan_session(
                    waiting.session,
                    "确认执行" if expired else "取消任务",
                    executor,
                    confirmation_source="gui",
                    confirmation_token=waiting.session.confirmation_token,
                    clock=lambda: deadline + 1 if expired else 100.0,
                )
                self.assertFalse(result.waiting)
                self.assertFalse(result.success)
                self.assertIn("超时" if expired else "取消", result.message)
                clock_read.assert_called_once_with()
                date_read.assert_not_called()
                run.assert_not_called()

    def test_close_others_cancellation_and_expiration_never_dispatch(self) -> None:
        request = TaskPlan((
            TaskStep(1, "tab.manage", {"action": "close_others", "_target_pid": 7,
                     "_target_window": 91}, "关闭其他标签页", "R2"),
        ))
        for response, elapsed in (("取消任务", 0.0), ("确认执行", 60.0)):
            with self.subTest(response=response, elapsed=elapsed), patch(
                "orchestration_actions.handle_tab_command"
            ) as handler:
                executor = ExistingActionExecutor()
                waiting = start_plan_session(request, executor, clock=lambda: 100.0)
                self.assertTrue(waiting.waiting)
                handler.assert_not_called()
                deadline = waiting.session.confirmation_deadline
                self.assertIsNotNone(deadline)
                now = 100.0 if not elapsed else deadline + elapsed
                result = continue_plan_session(
                    waiting.session, response, executor, clock=lambda: now,
                )
                self.assertFalse(result.success)
                handler.assert_not_called()

    def test_high_risk_step_can_be_cancelled(self) -> None:
        plan = TaskPlan(
            (TaskStep(1, "sys.power", {"action": "lock"}, "锁屏", "R3"),)
        )
        progress = start_plan_session(
            plan,
            lambda item, shared: StepOutcome.success("不应执行"),
        )

        cancelled = continue_plan_session(progress.session, "取消任务", lambda item, shared: StepOutcome.success("不应执行"))

        self.assertFalse(cancelled.waiting)
        self.assertIn("任务已取消", cancelled.message)

    def test_browser_ambiguity_asks_one_question_and_updates_plan(self) -> None:
        calls: list[str] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(str(item.slots.get("app")))
            return StepOutcome.success("打开成功")

        plan = TaskPlan(
            (
                TaskStep(1, "app.open", {"app": "default_browser"}, "打开浏览器"),
                TaskStep(2, "app.open", {"app": "Terminal"}, "打开终端"),
            )
        )
        waiting = start_plan_session(plan, executor)

        self.assertTrue(waiting.waiting)
        self.assertEqual(calls, [])
        self.assertIn("Google Chrome", waiting.message)
        self.assertIn("Safari", waiting.message)

        done = continue_plan_session(waiting.session, "2", executor)

        self.assertTrue(done.success)
        self.assertEqual(calls, ["Safari", "Terminal"])
        self.assertTrue(waiting.session.clarification_used)

    def test_clarification_requires_a_unique_and_complete_current_selection(self) -> None:
        plan = TaskPlan(
            (TaskStep(1, "app.open", {"app": "default_browser"}, "打开浏览器", "R1"),)
        )
        for selection, expected in (
            ("2", "Safari"),
            (" 2。 ", "Safari"),
            ("Safari！", "Safari"),
            (" GOOGLE CHROME ", "Google Chrome"),
            ("不要 Safari", None),
            ("Safari 还是 Google Chrome", None),
            ("Safari？", None),
            ("a", None),
            ("Chrome", None),
            ("", None),
            ("9", None),
            ("取消任务", None),
        ):
            with self.subTest(selection=selection):
                executor = Mock(return_value=StepOutcome.success("合成执行"))
                waiting = start_plan_session(plan, executor)
                self.assertIn("选项编号或完整名称", waiting.message)
                self.assertIsNotNone(waiting.session)
                done = continue_plan_session(waiting.session, selection, executor)
                self.assertIsNone(done.session)
                if expected is None:
                    self.assertFalse(done.success)
                    executor.assert_not_called()
                else:
                    self.assertTrue(done.success)
                    self.assertEqual(executor.call_args.args[0].slots["app"], expected)

    def test_clarification_with_no_choices_never_guesses(self) -> None:
        executor = Mock(return_value=StepOutcome.success("合成执行"))
        plan = TaskPlan(
            (TaskStep(1, "app.open", {"app": "default_browser"}, "打开浏览器", "R1"),)
        )
        waiting = start_plan_session(plan, executor)
        waiting.session.pending_options = ()
        outcome = continue_plan_session(waiting.session, "1", executor)
        self.assertIn("没有获得有效选择", outcome.message)
        self.assertIsNone(outcome.session)
        executor.assert_not_called()

    def test_invalid_clarification_stops_without_second_question(self) -> None:
        plan = TaskPlan(
            (TaskStep(1, "app.open", {"app": "default_browser"}, "打开浏览器"),)
        )
        waiting = start_plan_session(
            plan,
            lambda item, shared: StepOutcome.success("不应执行"),
        )

        stopped = continue_plan_session(
            waiting.session,
            "随便",
            lambda item, shared: StepOutcome.success("不应执行"),
        )

        self.assertIsNone(stopped.session)
        self.assertIn("没有获得有效选择", stopped.message)
        self.assertNotIn("Google Chrome", stopped.message)

    def test_twenty_plan_fixture_cases_all_build_and_run(self) -> None:
        cases = json.loads(
            (PROJECT_ROOT / "tests" / "fixtures" / "orchestration_cases.json")
            .read_text(encoding="utf-8")
        )
        successful = 0

        for case in cases:
            with self.subTest(case=case["id"]):
                match = match_intent(case["text"])
                self.assertIsNotNone(match)
                self.assertEqual(match.intent, "agent.multi_action")
                plan = build_multi_action_plan(match)
                self.assertEqual(
                    [item.intent for item in plan.steps],
                    case["expected_intents"],
                )
                progress = start_plan_session(
                    plan,
                    lambda item, shared: StepOutcome.success(
                        f"{item.description}完成"
                    ),
                )
                self.assertTrue(progress.success)
                successful += 1

        self.assertEqual(len(cases), 20)
        self.assertEqual(successful, 20)

    def test_cross_app_plan_and_document_clarification(self) -> None:
        match = SimpleNamespace(
            intent="agent.cross_app_transfer",
            slots={
                "source": "选中的内容",
                "transform": "summarize",
                "destination": "文档",
                "mode": "new",
            },
        )
        plan = build_cross_app_plan(match)
        self.assertEqual(
            [item.intent for item in plan.steps],
            [
                "cross_app.read_source",
                "cross_app.transform",
                "cross_app.deliver",
            ],
        )

        waiting = start_plan_session(
            plan,
            lambda item, shared: StepOutcome.success("成功"),
        )
        self.assertTrue(waiting.waiting)
        self.assertIn("目标文档用哪个 App", waiting.message)
        self.assertIn("TextEdit", waiting.message)
        self.assertIn("备忘录", waiting.message)

    def test_cross_app_deliver_requires_its_own_confirmation(self) -> None:
        plan = build_cross_app_plan(
            SimpleNamespace(
                intent="agent.cross_app_transfer",
                slots={
                    "source": "选中的内容",
                    "transform": "none",
                    "destination": "备忘录",
                    "mode": "new",
                },
            )
        )
        calls: list[str] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.intent)
            data = {"source_text": "正文", "transformed_text": "正文"}
            return StepOutcome.success("成功", data=data)

        waiting = start_plan_session(plan, executor)
        self.assertTrue(waiting.waiting)
        self.assertEqual(calls, ["cross_app.read_source"])
        self.assertIn("高风险", waiting.message)

        done = continue_plan_session(waiting.session, "确认执行", executor)
        self.assertTrue(done.success)
        self.assertEqual(
            calls,
            ["cross_app.read_source", "cross_app.deliver"],
        )


class ExecutePlanTest(unittest.TestCase):
    def test_executes_steps_in_order_and_shares_validated_data(self) -> None:
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            if item.index == 1:
                return StepOutcome.success("第一步通过", data={"source": "文本"})
            self.assertEqual(shared["source"], "文本")
            return StepOutcome.success("第二步通过", data={"written": True})

        report = execute_plan(TaskPlan((step(1), step(2))), executor)

        self.assertTrue(report.success)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(len(report.completed), 2)
        self.assertIn("2/2", report.message)

    def test_retries_retryable_failure_once_then_passes(self) -> None:
        attempts = 0

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                return StepOutcome.failure("暂时失败", retryable=True)
            return StepOutcome.success("重试通过")

        report = execute_plan(TaskPlan((step(1),)), executor)

        self.assertTrue(report.success)
        self.assertEqual(attempts, 2)
        self.assertEqual(report.completed[0].attempts, 2)

    def test_stops_after_second_failure_and_reports_all_sections(self) -> None:
        attempts = 0

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            nonlocal attempts
            if item.index == 1:
                return StepOutcome.success("准备完成")
            attempts += 1
            return StepOutcome.failure("目标不可用", retryable=True)

        plan = TaskPlan((step(1, description="准备"), step(2, description="执行"), step(3, description="收尾")))
        report = execute_plan(plan, executor)

        self.assertFalse(report.success)
        self.assertEqual(attempts, 2)
        self.assertEqual(len(report.completed), 1)
        self.assertEqual(report.failed.step.index, 2)
        self.assertEqual([item.index for item in report.remaining], [3])
        self.assertIn("已完成：1. 准备：准备完成", report.message)
        self.assertIn("未执行：3. 收尾", report.message)
        self.assertIn("已重试 1 次", report.message)

    def test_non_retryable_failure_stops_immediately(self) -> None:
        attempts = 0

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            nonlocal attempts
            attempts += 1
            return StepOutcome.failure("参数无效", retryable=False)

        report = execute_plan(TaskPlan((step(1),)), executor)

        self.assertFalse(report.success)
        self.assertEqual(attempts, 1)
        self.assertIn("已重试 0 次", report.message)

    def test_task_timeout_stops_after_overrunning_step(self) -> None:
        clock = [0.0]
        calls: list[int] = []

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            calls.append(item.index)
            if item.index == 1:
                return StepOutcome.success("第一步完成")
            if item.index == 2:
                clock[0] = 30.1
                return StepOutcome.success("第二步耗时过长")
            return StepOutcome.success("不应执行")

        plan = TaskPlan(
            (
                step(1, description="准备"),
                step(2, description="慢操作"),
                step(3, description="后续"),
            )
        )

        progress = start_plan_session(
            plan,
            executor,
            timeout_seconds=30,
            clock=lambda: clock[0],
        )

        self.assertFalse(progress.success)
        self.assertFalse(progress.waiting)
        self.assertIsNone(progress.session)
        self.assertEqual(calls, [1, 2])
        self.assertIn("任务超时", progress.message)
        self.assertIn("已完成：1. 准备", progress.message)
        self.assertIn("未执行：3. 后续", progress.message)

    def test_task_and_confirmation_timeouts_accept_env_overrides(self) -> None:
        cases = (
            ("12.5", 12.5),
            ("invalid", 30.0),
            ("0", 30.0),
        )
        for raw_value, expected in cases:
            with self.subTest(kind="task", raw_value=raw_value):
                with patch.dict(
                    os.environ,
                    {"DASHENG_TASK_TIMEOUT_SECONDS": raw_value},
                    clear=True,
                ):
                    self.assertEqual(
                        orchestration.task_timeout_seconds(),
                        expected,
                    )
            with self.subTest(kind="confirmation", raw_value=raw_value):
                with patch.dict(
                    os.environ,
                    {"DASHENG_CONFIRMATION_TIMEOUT_SECONDS": raw_value},
                    clear=True,
                ):
                    self.assertEqual(
                        orchestration.confirmation_timeout_seconds(),
                        expected,
                    )

    def test_task_timeout_env_is_used_by_new_plan(self) -> None:
        clock = [100.0]

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            clock[0] = 103.0
            return StepOutcome.success("done")

        with patch.dict(
            os.environ,
            {"DASHENG_TASK_TIMEOUT_SECONDS": "2.5"},
            clear=True,
        ):
            progress = start_plan_session(
                TaskPlan((step(1),)),
                executor,
                clock=lambda: clock[0],
            )

        self.assertFalse(progress.success)
        self.assertIn("任务超时", progress.message)

    def test_confirmation_deadline_uses_env_override(self) -> None:
        plan = TaskPlan(
            (
                TaskStep(
                    index=1,
                    intent="custom.alias.create",
                    slots={"alias": "test", "target": "现在几点"},
                    description="创建别名",
                    risk="R2",
                ),
            )
        )
        with patch.dict(
            os.environ,
            {"DASHENG_CONFIRMATION_TIMEOUT_SECONDS": "7.5"},
            clear=True,
        ):
            progress = start_plan_session(
                plan,
                lambda item, shared: StepOutcome.success("done"),
                clock=lambda: 100.0,
            )

        self.assertTrue(progress.waiting)
        self.assertIsNotNone(progress.session)
        assert progress.session is not None
        self.assertEqual(progress.session.confirmation_deadline, 107.5)

    def test_task_deadline_caps_command_timeout(self) -> None:
        from operation_timeout import (
            effective_command_timeout,
            task_deadline,
        )

        original = time.monotonic
        try:
            time.monotonic = lambda: 10.0  # type: ignore[assignment]
            with task_deadline(12.5):
                self.assertEqual(effective_command_timeout(10), 2.5)
                self.assertEqual(effective_command_timeout(1), 1.0)
        finally:
            time.monotonic = original

    def test_unvalidated_success_is_treated_as_failure(self) -> None:
        attempts = 0

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                return StepOutcome(
                    ok=True,
                    validated=False,
                    message="表面成功",
                    retryable=True,
                )
            return StepOutcome.success("校验通过")

        report = execute_plan(TaskPlan((step(1),)), executor)

        self.assertTrue(report.success)
        self.assertEqual(attempts, 2)

    def test_unexpected_exception_is_reported_and_retried_once(self) -> None:
        attempts = 0

        def executor(item: TaskStep, shared: dict[str, object]) -> StepOutcome:
            nonlocal attempts
            attempts += 1
            raise RuntimeError("secret raw error")

        report = execute_plan(TaskPlan((step(1),)), executor)

        self.assertFalse(report.success)
        self.assertEqual(attempts, 2)
        self.assertIn("未预期错误", report.message)
        self.assertNotIn("secret raw error", report.message)

    def test_registry_rejects_unimplemented_intent(self) -> None:
        registry = StepRegistry({})

        outcome = registry(step(1, intent="unsupported.step"), {})

        self.assertFalse(outcome.ok)
        self.assertIn("尚未接入执行", outcome.message)


class ExistingActionExecutorTest(unittest.TestCase):
    def test_window_step_uses_only_verified_native_undo_snapshot(self) -> None:
        target = {"pid": 123, "window_id": 225, "x": 1, "y": 2, "width": 800, "height": 600}
        step = TaskStep(1, "window.tile", {"position": "left"}, "分屏", "R1")
        for snapshot in (None, target):
            with self.subTest(snapshot=snapshot):
                with patch("orchestration_actions.handle_accessibility_command", return_value=PermissionCommandResult(
                    handled=True, message="已分屏", window_undo_snapshot=snapshot,
                )) as native:
                    outcome = ExistingActionExecutor()(step, {})
                self.assertTrue(outcome.ok)
                self.assertIs(native.call_args.kwargs["record_window_undo"], True)
                if snapshot is None:
                    self.assertNotIn("undo_snapshot", outcome.data)
                    self.assertIn("不可安全撤销", outcome.message)
                else:
                    self.assertEqual(outcome.data["undo_snapshot"], {"kind": "window", **target})

    def test_window_layout_step_reuses_safe_two_app_layout(self) -> None:
        item = TaskStep(
            index=3,
            intent="window.layout_multi",
            slots={
                "apps": ["Terminal", "Safari"],
                "layout": "side_by_side",
            },
            description="排列 Terminal 和 Safari",
            risk="R1",
        )
        outcome = SimpleNamespace(
            success=True,
            message="Terminal 已放到左侧，Safari 已放到右侧",
        )
        with patch(
            "orchestration_actions.layout_running_apps",
            return_value=outcome,
        ) as layout:
            result = ExistingActionExecutor()(item, {})

        layout.assert_called_once_with(
            ["Terminal", "Safari"],
            "side_by_side",
        )
        self.assertTrue(result.ok)
        self.assertEqual(
            result.message,
            "Terminal 已放到左侧，Safari 已放到右侧",
        )

    def test_window_layout_step_failure_stops_multi_action(self) -> None:
        item = TaskStep(
            index=3,
            intent="window.layout_multi",
            slots={
                "apps": ["Terminal", "Safari"],
                "layout": "side_by_side",
            },
            description="排列 Terminal 和 Safari",
            risk="R1",
        )
        outcome = SimpleNamespace(
            success=False,
            message="Safari 当前未运行，请先打开",
        )
        with patch(
            "orchestration_actions.layout_running_apps",
            return_value=outcome,
        ):
            result = ExistingActionExecutor()(item, {})

        self.assertFalse(result.ok)
        self.assertEqual(
            result.message,
            "Safari 当前未运行，请先打开",
        )

    def test_close_other_tabs_step_reuses_safe_tab_handler(self) -> None:
        item = TaskStep(
            index=1,
            intent="tab.manage",
            slots={"action": "close_others"},
            description="关闭其他标签页",
            risk="R2",
        )
        with patch(
            "orchestration_actions.handle_tab_command",
            return_value=SimpleNamespace(
                success=True,
                message="已关闭其他标签页",
            ),
        ) as handler:
            result = ExistingActionExecutor()(item, {})

        self.assertTrue(result.ok)
        self.assertEqual(result.message, "已关闭其他标签页")
        handler.assert_called_once()

    def test_lock_step_reports_dispatch_without_claiming_lock_state(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="sys.power",
            slots={"action": "lock"},
            description="锁屏",
            risk="R3",
        )

        with patch("orchestration_actions.lock_screen") as lock:
            outcome = executor(item, {})

        self.assertTrue(outcome.ok)
        self.assertIn("已发送锁屏快捷键", outcome.message)
        self.assertIn("需现场核对", outcome.message)
        lock.assert_called_once_with()

    def test_lock_step_fails_if_shortcut_dispatch_fails(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="sys.power",
            slots={"action": "lock"},
            description="锁屏",
            risk="R3",
        )

        with patch(
            "orchestration_actions.lock_screen",
            side_effect=RuntimeError("快捷键发送失败"),
        ):
            outcome = executor(item, {})

        self.assertFalse(outcome.ok)
        self.assertIn("快捷键发送失败", outcome.message)

    def test_power_executor_rejects_sleep_and_display_off(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="sys.power",
            slots={"action": "sleep"},
            description="睡眠",
            risk="R3",
        )

        with patch("orchestration_actions.lock_screen") as lock:
            outcome = executor(item, {})

        self.assertFalse(outcome.ok)
        self.assertIn("只支持锁屏", outcome.message)
        lock.assert_not_called()

    def test_wifi_control_step_fails_closed_without_execution(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="sys.network.wifi",
            slots={"state": "off"},
            description="关闭 Wi-Fi",
            risk="R2",
        )

        outcome = executor(item, {})

        self.assertFalse(outcome.ok)
        self.assertIn("仅完成识别", outcome.message)
        self.assertIn("未执行网络切换", outcome.message)

    def test_volume_step_uses_existing_safe_handler_and_reports_result(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="sys.volume.set",
            slots={"value": 30},
            description="设置音量",
        )

        with (
            patch(
                "orchestration_actions.read_output_audio_state",
                side_effect=[(50, False), (30, False)],
            ),
            patch(
                "fastpath.run_osascript",
                return_value="",
            ) as volume,
        ):
            outcome = executor(item, {})

        self.assertTrue(outcome.ok)
        self.assertTrue(outcome.validated)
        self.assertEqual(outcome.message, "音量 30%")
        self.assertEqual(outcome.data["undo_snapshot"]["volume"], 50)
        volume.assert_called_once_with("set volume output volume 30")

    def test_absolute_volume_plan_preserves_clamp_message_and_original_snapshot(self) -> None:
        match = match_intent("音量调到150%，然后现在几点")
        self.assertIsNotNone(match)
        plan = build_multi_action_plan(match)

        with (
            patch("orchestration_actions.read_output_audio_state",
                  side_effect=[(50, True), (100, False)]) as check,
            patch("fastpath.run_osascript", return_value="") as write,
            patch("orchestration_actions.handle_volume_command",
                  wraps=fastpath.handle_volume_command) as legacy,
        ):
            later = Mock(return_value=StepOutcome.success("合成报时"))
            outcome = start_plan_session(plan, ExistingActionExecutor(handlers={"sys.status.query": later}))

        self.assertTrue(outcome.success)
        self.assertEqual(outcome.completed[0].outcome.message, "音量 100%（已到上限）")
        self.assertEqual(outcome.completed[0].outcome.data["undo_snapshot"],
                         {"kind": "volume", "volume": 50, "muted": True})
        self.assertEqual(check.call_count, 2)
        write.assert_called_once_with("set volume output volume 100")
        later.assert_called_once()
        legacy.assert_not_called()

    def test_absolute_volume_plan_does_not_replay_when_system_result_is_unconfirmed(self) -> None:
        match = match_intent("音量调到30%，然后现在几点")
        self.assertIsNotNone(match)
        plan = build_multi_action_plan(match)

        for failure in ("write_receipt", "readback_runtime", "readback_io", "wrong_readback"):
            with self.subTest(failure=failure):
                current = 50
                read_count = 0
                def read():
                    nonlocal read_count
                    read_count += 1
                    if read_count == 2:
                        if failure == "readback_runtime":
                            raise RuntimeError("synthetic readback unavailable")
                        if failure == "readback_io":
                            raise OSError("synthetic readback I/O")
                        if failure == "wrong_readback":
                            return 27, False
                    return current, False

                def write(expression: str) -> str:
                    nonlocal current
                    # The system can apply the value before the caller loses its receipt.
                    first_write = current == 50
                    current = int(expression.rsplit(" ", 1)[1])
                    if first_write and failure == "write_receipt":
                        raise RuntimeError("synthetic receipt lost after applying value")
                    return ""

                later = Mock(return_value=StepOutcome.success("合成报时"))
                with (
                    patch("orchestration_actions.read_output_audio_state", side_effect=read),
                    patch("fastpath.run_osascript", side_effect=write) as backend,
                ):
                    outcome = start_plan_session(
                        plan, ExistingActionExecutor(handlers={"sys.status.query": later}), max_retries=2,
                    )
                backend.assert_called_once_with("set volume output volume 30")
                self.assertEqual(current, 30)
                self.assertEqual(read_count, 1 if failure == "write_receipt" else 2)
                self.assertFalse(outcome.success)
                self.assertFalse(outcome.completed)
                self.assertFalse(outcome.undo_snapshots)
                self.assertIn("已重试 0 次", outcome.message)
                self.assertIn("未执行：2.", outcome.message)
                later.assert_not_called()

    def test_absolute_volume_plan_rejects_invalid_or_conflicting_structured_slots_before_writes(self) -> None:
        for slots in (
            {"value": True}, {"value": -3}, {"value": 101}, {"value": 25, "requested_value": 150},
            {"value": 30, "requested_value": "30"}, {"value": 1, "requested_value": True},
        ):
            with self.subTest(slots=slots):
                item = TaskStep(1, "sys.volume.set", slots, "合成设置音量")
                with (
                    patch("orchestration_actions.read_output_audio_state", return_value=(50, True)) as read,
                    patch("fastpath.run_osascript", return_value="") as write,
                ):
                    outcome = ExistingActionExecutor()(item, {})
                self.assertFalse(outcome.ok)
                self.assertFalse(outcome.retryable)
                write.assert_not_called()
                read.assert_not_called()

    def test_relative_volume_applies_requested_delta_and_checks_readback(self) -> None:
        for direction, start, delta, actual, requested, succeeded in (
            ("down", 45, 5, 40, 40, True),
            ("up", 95, 10, 100, 100, True),
            ("up", 45, 10, 45, 55, False),
        ):
            with self.subTest(direction=direction, start=start, actual=actual):
                item = TaskStep(1, "sys.volume.relative", {"direction": direction, "step": delta}, "调节音量")
                with (
                    patch("orchestration_actions.read_output_audio_state",
                          side_effect=[(start, False), (actual, False)]),
                    patch("orchestration_actions.handle_volume_command",
                          return_value=f"音量 {requested}%") as volume,
                ):
                    result = ExistingActionExecutor()(item, {})
                volume.assert_called_once_with(f"音量调到{requested}%")
                self.assertEqual(result.validated, succeeded)
                self.assertFalse(result.retryable)

    def test_relative_volume_at_limit_does_not_write_again(self) -> None:
        item = TaskStep(1, "sys.volume.relative", {"direction": "up", "step": 10}, "调大音量")
        with (
            patch("orchestration_actions.read_output_audio_state", return_value=(100, True)),
            patch("orchestration_actions.handle_volume_command") as volume,
        ):
            result = ExistingActionExecutor()(item, {})
        self.assertTrue(result.validated)
        volume.assert_not_called()

    def test_orchestrated_appearance_reuses_readback_validated_handler(self) -> None:
        step = TaskStep(1, "sys.appearance.toggle", {"mode": "dark"}, "深色外观")
        for actual in ("dark", "light"):
            with self.subTest(actual=actual):
                with (
                    patch("fastpath.read_system_appearance", side_effect=["light", actual]),
                    patch("fastpath.set_system_appearance") as set_mode,
                ):
                    outcome = ExistingActionExecutor()(step, {})
                set_mode.assert_called_once_with("dark")
                self.assertEqual(outcome.validated, actual == "dark")
                self.assertFalse(outcome.retryable)
                if actual != "dark":
                    self.assertIn("回读结果与目标模式不一致", outcome.message)

    def test_appearance_captures_undo_only_after_a_verified_change(self) -> None:
        step = TaskStep(1, "sys.appearance.toggle", {"mode": "dark"}, "深色外观")
        for reads, snapshot in (
            (["light", "dark"], {"kind": "appearance", "mode": "light"}),
            (["dark"], None),
            (["light", "light"], None),
        ):
            with (
                self.subTest(reads=reads),
                patch("fastpath.read_system_appearance", side_effect=reads),
                patch("fastpath.set_system_appearance"),
            ):
                outcome = ExistingActionExecutor()(step, {})
                self.assertEqual(outcome.data.get("undo_snapshot"), snapshot)

    def test_app_open_failure_is_explicit(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="app.open",
            slots={"app": "Terminal"},
            description="打开 Terminal",
        )

        with patch(
            "orchestration_actions.handle_app_open",
            return_value="没有找到 Terminal，可能未安装",
        ):
            outcome = executor(item, {})

        self.assertFalse(outcome.ok)
        self.assertIn("没有找到", outcome.message)

    def test_app_switch_uses_permission_result_success_flag(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="app.switch",
            slots={"app": "Finder"},
            description="切到 Finder",
        )

        with patch(
            "orchestration_actions.handle_automation_command",
            return_value=PermissionCommandResult(
                handled=True,
                message="需要自动化权限",
                succeeded=False,
                kind="automation",
            ),
        ):
            outcome = executor(item, {})

        self.assertFalse(outcome.ok)
        self.assertIn("自动化权限", outcome.message)

    def test_vision_step_exposes_redacted_source_text(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="screen.extract",
            slots={"scope": "window", "type": "text"},
            description="提取窗口文字",
        )

        with patch(
            "orchestration_actions.handle_vision_command",
            return_value=PermissionCommandResult(
                handled=True,
                message="当前窗口文字（已脱敏）：\n正文内容",
                speech_text="已提取 4 个字符",
                kind="vision_ocr",
                succeeded=True,
            ),
        ):
            outcome = executor(item, {})

        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.data["source_text"], "正文内容")

    def test_unimplemented_intent_is_rejected(self) -> None:
        executor = ExistingActionExecutor()
        outcome = executor(
            TaskStep(
                index=1,
                intent="shell.run",
                slots={},
                description="运行 Shell",
            ),
            {},
        )

        self.assertFalse(outcome.ok)
        self.assertIn("尚未接入执行", outcome.message)

    def test_shortcut_run_step_uses_high_risk_adapter(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="shortcut.run",
            slots={"name": "新建快捷指令"},
            description="运行快捷指令",
            risk="R2",
        )

        with patch(
            "orchestration_actions.handle_shortcut_run",
            return_value="已运行快捷指令：新建快捷指令",
        ) as run:
            outcome = executor(item, {})

        self.assertTrue(outcome.ok)
        self.assertIn("已运行", outcome.message)
        run.assert_called_once()

    def test_shortcut_run_step_reports_duplicate_as_failure_without_execution(self) -> None:
        item = TaskStep(index=1, intent="shortcut.run", slots={"name": "整理桌面"},
                        description="运行快捷指令", risk="R2")
        with (
            patch("fastpath.run_readonly_command", return_value="整理桌面\n整理桌面\n"),
            patch("fastpath.run_shortcut") as run,
        ):
            outcome = ExistingActionExecutor()(item, {})
        self.assertFalse(outcome.ok)
        self.assertIn("同名快捷指令", outcome.message)
        run.assert_not_called()

    def test_custom_alias_step_reports_overwrite(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="custom.alias.create",
            slots={"alias": "测试", "target": "今天几号"},
            description="创建别名",
            risk="R2",
        )
        with patch(
            "orchestration_actions.save_alias",
            return_value=AliasSaveResult(
                alias="测试",
                target="今天几号",
                overwritten=True,
                previous_target="现在几点",
            ),
        ):
            outcome = executor(item, {})

        self.assertTrue(outcome.ok)
        self.assertIn("已覆盖语音别名", outcome.message)

    def test_custom_alias_step_binds_many_phrases_atomically(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="custom.alias.create",
            slots={
                "aliases": ["收工", "下班"],
                "target": "打开终端和Safari",
            },
            description="创建多说法别名",
            risk="R2",
        )
        with patch(
            "orchestration_actions.save_aliases",
            return_value=AliasBatchSaveResult(
                aliases=("收工", "下班"),
                target="打开终端和Safari",
                overwritten=1,
            ),
        ) as save:
            outcome = executor(item, {})

        self.assertTrue(outcome.ok)
        self.assertIn("收工、下班", outcome.message)
        save.assert_called_once_with(
            ["收工", "下班"],
            "打开终端和Safari",
        )


if __name__ == "__main__":
    unittest.main()
