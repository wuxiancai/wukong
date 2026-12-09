import unittest
from pathlib import Path
from unittest.mock import patch

from cross_app import CrossAppActionExecutor
from fastpath import AppResolution
from orchestration import TaskPlan, TaskStep, execute_plan
from permissions import PermissionUnavailable, ScreenText


class CrossAppActionExecutorTest(unittest.TestCase):
    def test_reads_selected_text_before_window_fallback(self) -> None:
        executor = CrossAppActionExecutor(
            lambda system, user: "不应调用 LLM",
            selection_reader=lambda: "选中的来源文本",
            window_reader=lambda: self.fail("有选中文本时不应读取窗口"),
        )
        step = TaskStep(
            1,
            "cross_app.read_source",
            {"source": "选中的内容"},
            "读取选中内容",
            "R0",
        )

        outcome = executor(step, {})

        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.data["source_text"], "选中的来源文本")

    def test_empty_selection_falls_back_to_current_window(self) -> None:
        executor = CrossAppActionExecutor(
            lambda system, user: "不应调用 LLM",
            selection_reader=lambda: "",
            window_reader=lambda: ScreenText("测试窗口", "窗口来源文本"),
        )
        step = TaskStep(
            1,
            "cross_app.read_source",
            {"source": "选中内容"},
            "读取选中内容",
            "R0",
        )

        outcome = executor(step, {})

        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.data["source_text"], "窗口来源文本")

    def test_summary_transform_uses_existing_llm_callback(self) -> None:
        captured: list[str] = []

        def transform(system: str, user: str) -> str:
            captured.append(user)
            return "总结结果"

        executor = CrossAppActionExecutor(transform)
        step = TaskStep(
            2,
            "cross_app.transform",
            {"transform": "summarize"},
            "总结文本",
            "R1",
        )

        outcome = executor(step, {"source_text": "原始正文"})

        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.data["transformed_text"], "总结结果")
        self.assertIn("原始正文", captured[0])

    def test_deliver_activates_running_app_writes_and_reads_back(self) -> None:
        executor = CrossAppActionExecutor(
            lambda system, user: "不应调用 LLM",
            app_resolver=lambda app: AppResolution(
                path=Path("/Applications/Notes.app"),
                match_count=1,
            ),
        )
        step = TaskStep(
            3,
            "cross_app.deliver",
            {"destination": "备忘录", "mode": "new"},
            "写入备忘录",
            "R2",
        )

        with (
            patch(
                "cross_app.activate_running_app",
                return_value={"ok": True, "pid": 321},
            ) as activate,
            patch("cross_app.write_selected_text") as write,
            patch(
                "cross_app.read_focused_value",
                return_value="已有内容\n需要搬运的文本",
            ) as read_back,
        ):
            outcome = executor(step, {"source_text": "需要搬运的文本"})

        self.assertTrue(outcome.ok)
        self.assertIn("未发送", outcome.message)
        activate.assert_called_once()
        write.assert_called_once_with("需要搬运的文本", pid=321, insertion_only=True)
        read_back.assert_called_once_with(pid=321)

    def test_deliver_readback_mismatch_fails_explicitly(self) -> None:
        executor = CrossAppActionExecutor(
            lambda system, user: "不应调用 LLM",
            app_resolver=lambda app: AppResolution(
                path=Path("/Applications/Notes.app"),
                match_count=1,
            ),
        )
        step = TaskStep(
            3,
            "cross_app.deliver",
            {"destination": "备忘录", "mode": "new"},
            "写入备忘录",
            "R2",
        )

        with (
            patch(
                "cross_app.activate_running_app",
                return_value={"ok": True, "pid": 321},
            ),
            patch("cross_app.write_selected_text"),
            patch("cross_app.read_focused_value", return_value="没有内容"),
        ):
            outcome = executor(step, {"source_text": "需要搬运的文本"})

        self.assertFalse(outcome.ok)
        self.assertFalse(outcome.retryable)
        self.assertIn("请检查目标 App", outcome.message)

    def test_plan_does_not_repeat_delivery_when_write_outcome_is_uncertain(self) -> None:
        executor = CrossAppActionExecutor(
            lambda system, user: self.fail("本测试不调用 LLM"),
            selection_reader=lambda: "需要搬运的文本",
            app_resolver=lambda app: AppResolution(
                path=Path("/Applications/Notes.app"), match_count=1,
            ),
        )
        plan = TaskPlan((
            TaskStep(1, "cross_app.read_source", {}, "读取选中文本", "R0"),
            TaskStep(2, "cross_app.deliver", {"destination": "备忘录"}, "写入备忘录", "R2"),
        ))

        for failure in ("mismatch", "read_error", "write_error"):
            with self.subTest(failure=failure):
                with (
                    patch("cross_app.activate_running_app", return_value={"pid": 321}),
                    patch("cross_app.write_selected_text", side_effect=(
                        RuntimeError("写后回执中断") if failure == "write_error" else None
                    )) as write,
                    patch("cross_app.read_focused_value", return_value="未读到结果", side_effect=(
                        OSError("回读失败") if failure == "read_error" else None
                    )),
                ):
                    report = execute_plan(plan, executor)

                self.assertFalse(report.success)
                write.assert_called_once_with("需要搬运的文本", pid=321, insertion_only=True)
                self.assertEqual(len(report.completed), 1)
                self.assertIn("请检查目标 App", report.message)

    def test_safe_permission_failure_is_not_retried(self) -> None:
        def selection_reader() -> str:
            raise PermissionUnavailable(
                "accessibility",
                "ACCESSIBILITY_PERMISSION_MISSING",
                "需要辅助功能权限",
            )

        executor = CrossAppActionExecutor(
            lambda system, user: "不应调用 LLM",
            selection_reader=selection_reader,
        )
        outcome = executor(
            TaskStep(
                1,
                "cross_app.read_source",
                {"source": "选中内容"},
                "读取选中内容",
                "R0",
            ),
            {},
        )

        self.assertFalse(outcome.ok)
        self.assertFalse(outcome.retryable)
        self.assertIn("辅助功能", outcome.message)


if __name__ == "__main__":
    unittest.main()
