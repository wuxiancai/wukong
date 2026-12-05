import unittest
from unittest.mock import patch

from orchestration import (
    StepOutcome,
    StepRegistry,
    TaskPlan,
    TaskStep,
    execute_plan,
)
from orchestration_actions import ExistingActionExecutor
from permissions import PermissionCommandResult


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
    def test_volume_step_uses_existing_safe_handler_and_reports_result(self) -> None:
        executor = ExistingActionExecutor()
        item = TaskStep(
            index=1,
            intent="sys.volume.set",
            slots={"value": 30},
            description="设置音量",
        )

        with patch(
            "orchestration_actions.handle_volume_command",
            return_value="音量 30%",
        ) as volume:
            outcome = executor(item, {})

        self.assertTrue(outcome.ok)
        self.assertTrue(outcome.validated)
        self.assertEqual(outcome.message, "音量 30%")
        volume.assert_called_once_with("音量调到30%")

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


if __name__ == "__main__":
    unittest.main()
