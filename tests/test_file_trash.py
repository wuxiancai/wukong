from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from file_trash import (
    TrashOutcome,
    TrashTargetError,
    parse_trash_target,
    trash_target,
    validate_trash_target,
)
from orchestration import (
    TaskPlan,
    TaskStep,
    continue_plan_session,
    start_plan_session,
)
from orchestration_actions import ExistingActionExecutor


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class FileTrashTest(unittest.TestCase):
    def test_parse_preserves_spaces_in_explicit_path(self) -> None:
        path = "/Users/example/Documents/临时 文件.txt"

        self.assertEqual(
            parse_trash_target(f"把 {path} 扔进废纸篓"),
            path,
        )

    def test_validation_accepts_project_file_and_rejects_unsafe_targets(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t134-", dir=PROJECT_ROOT) as temp_dir:
            root = Path(temp_dir)
            target = root / "temporary file.txt"
            target.write_text("fixture", encoding="utf-8")
            self.assertEqual(validate_trash_target(str(target)), target)

            symlink = root / "link.txt"
            symlink.symlink_to(target)
            cases = (
                str(Path.home()),
                str(Path.home() / "Downloads"),
                str(root / "missing.txt"),
                str(symlink),
                str(target) + "*",
                str(root / ".." / root.name / target.name),
                "/tmp/outside.txt",
            )
            for value in cases:
                with self.subTest(value=value):
                    with self.assertRaises(TrashTargetError):
                        validate_trash_target(value)

    def test_trash_target_validates_again_and_calls_native_move(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t134-", dir=PROJECT_ROOT) as temp_dir:
            target = Path(temp_dir) / "move.txt"
            target.write_text("fixture", encoding="utf-8")
            mover = Mock()

            outcome = trash_target(str(target), mover=mover)

        self.assertEqual(outcome, TrashOutcome(True, "已将目标移到废纸篓"))
        mover.assert_called_once_with(str(target.resolve()))

    def test_native_failure_is_reported_without_claiming_success(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t134-", dir=PROJECT_ROOT) as temp_dir:
            target = Path(temp_dir) / "move.txt"
            target.write_text("fixture", encoding="utf-8")

            outcome = trash_target(
                str(target),
                mover=Mock(side_effect=OSError("failed")),
            )

        self.assertFalse(outcome.success)
        self.assertIn("废纸篓", outcome.message)

    def test_orchestration_trash_handler_reports_success_and_failure(self) -> None:
        item = TaskStep(
            index=1,
            intent="file.trash",
            slots={"target": "/Users/example/temporary.txt"},
            description="移到废纸篓",
            risk="R3",
        )
        with patch(
            "orchestration_actions.trash_target",
            return_value=TrashOutcome(True, "已将目标移到废纸篓"),
        ) as handler:
            result = ExistingActionExecutor()(item, {})

        self.assertTrue(result.ok)
        self.assertEqual(result.message, "已将目标移到废纸篓")
        handler.assert_called_once_with("/Users/example/temporary.txt")

        with patch(
            "orchestration_actions.trash_target",
            return_value=TrashOutcome(False, "目标不存在"),
        ):
            failure = ExistingActionExecutor()(item, {})

        self.assertFalse(failure.ok)
        self.assertEqual(failure.message, "目标不存在")

    def test_file_trash_voice_confirmation_cannot_execute_r3(self) -> None:
        calls: list[str] = []
        executor = Mock(
            side_effect=lambda step, shared: (
                calls.append(step.intent)
                or SimpleNamespace(ok=True, message="不应执行")
            )
        )
        waiting = start_plan_session(
            TaskPlan(
                (
                    TaskStep(
                        index=1,
                        intent="file.trash",
                        slots={"target": "/Users/example/temporary.txt"},
                        description="移到废纸篓",
                        risk="R3",
                    ),
                )
            ),
            executor,
        )

        result = continue_plan_session(
            waiting.session,
            "确认执行",
            executor,
            confirmation_source="voice",
        )

        self.assertTrue(result.waiting)
        self.assertEqual(calls, [])
        self.assertIn("R3", result.message)


if __name__ == "__main__":
    unittest.main()
