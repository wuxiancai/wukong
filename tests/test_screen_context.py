import unittest

from intent_matcher import IntentMatch
from permissions import PermissionUnavailable, ScreenText
from screen_context import handle_screen_context_command


def match(intent: str, **slots: object) -> IntentMatch:
    return IntentMatch(
        intent=intent,
        slots=slots,
        rid="test",
        risk="R0",
        path="escalate",
        confidence=1.0,
        reason="test",
        source="test",
    )


class ScreenContextTest(unittest.TestCase):
    def test_summary_uses_only_redacted_screen_reader_text(self) -> None:
        prompts: list[tuple[str, str]] = []

        def answer(system: str, user: str) -> str:
            prompts.append((system, user))
            return "项目截止日期是12月20日"

        result = handle_screen_context_command(
            match("screen.summarize", scope="window", length="short"),
            answer,
            screen_reader=lambda: ScreenText(
                label="测试窗口",
                text="项目计划\n截止日期：[已脱敏]",
            ),
        )

        self.assertTrue(result.succeeded)
        self.assertEqual(result.message, "屏幕总结：项目截止日期是12月20日")
        self.assertIn("只能依据", prompts[0][0])
        self.assertIn("截止日期：[已脱敏]", prompts[0][1])
        self.assertIn("不超过 80", prompts[0][1])

    def test_qa_uses_exact_question(self) -> None:
        captured: list[str] = []

        def answer(system: str, user: str) -> str:
            captured.append(user)
            return "2026年12月20日"

        result = handle_screen_context_command(
            match(
                "screen.qa",
                scope="window",
                question="截止日期是哪天？",
            ),
            answer,
            screen_reader=lambda: ScreenText("测试窗口", "截止日期：2026-12-20"),
        )

        self.assertEqual(result.speech_text, "2026年12月20日")
        self.assertIn("任务：截止日期是哪天？", captured[0])

    def test_empty_screen_text_returns_not_found_without_llm(self) -> None:
        result = handle_screen_context_command(
            match("screen.qa", question="截止日期是哪天？"),
            lambda system, user: self.fail("空屏幕不应调用 LLM"),
            screen_reader=lambda: ScreenText("测试窗口", ""),
        )

        self.assertEqual(result.message, "没找到")
        self.assertTrue(result.succeeded)

    def test_screen_permission_failure_degrades_without_llm(self) -> None:
        def reader() -> ScreenText:
            raise PermissionUnavailable(
                "screen_capture",
                "SCREEN_CAPTURE_PERMISSION_MISSING",
                "需要屏幕录制权限",
            )

        result = handle_screen_context_command(
            match("screen.summarize", length="short"),
            lambda system, user: self.fail("权限失败不应调用 LLM"),
            screen_reader=reader,
        )

        self.assertFalse(result.succeeded)
        self.assertIn("屏幕录制", result.message or "")

    def test_llm_failure_has_explicit_message(self) -> None:
        def answer(system: str, user: str) -> str:
            raise RuntimeError("sensitive upstream detail")

        result = handle_screen_context_command(
            match("screen.explain", focus="报错"),
            answer,
            screen_reader=lambda: ScreenText("测试窗口", "Error: demo"),
        )

        self.assertFalse(result.succeeded)
        self.assertEqual(result.message, "屏幕内容理解失败，请稍后重试")
        self.assertNotIn("sensitive upstream detail", result.message or "")

    def test_long_context_is_bounded_before_llm(self) -> None:
        captured: list[str] = []

        def answer(system: str, user: str) -> str:
            captured.append(user)
            return "已总结"

        handle_screen_context_command(
            match("screen.summarize", length="detail"),
            answer,
            screen_reader=lambda: ScreenText("长窗口", "字" * 13_000),
        )

        self.assertIn("[屏幕文字过长，已截断]", captured[0])
        self.assertLess(len(captured[0]), 13_000)


if __name__ == "__main__":
    unittest.main()
