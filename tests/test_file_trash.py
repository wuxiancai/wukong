from __future__ import annotations

import tempfile
import io
from contextlib import redirect_stdout
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import main

from file_trash import (
    TrashIdentity,
    TrashOutcome,
    identify_trash_target,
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

    def test_link_components_are_rejected_before_resolving_target(self) -> None:
        # 在普通临时目录里替换链接状态；不创建重定向，也不使用真实移动器。
        with tempfile.TemporaryDirectory(prefix="trash-path-", dir=PROJECT_ROOT) as temp_dir:
            folder = Path(temp_dir) / "folder" / "nested"
            folder.mkdir(parents=True)
            target = folder / "fixture.txt"
            target.touch()
            for linked in (target, folder, folder.parent):
                with (
                    self.subTest(component=linked.name),
                    patch.object(
                        Path, "is_symlink", autospec=True, side_effect=lambda path: path == linked
                    ),
                    patch.object(
                        Path, "resolve", autospec=True, side_effect=Path.resolve
                    ) as resolve,
                ):
                    mover = Mock()
                    outcome = trash_target(str(target), mover=mover)

                    self.assertFalse(outcome.success)
                    mover.assert_not_called()
                    self.assertNotIn(call(target, strict=True), resolve.call_args_list)

    def test_existing_outside_file_and_protected_home_root_never_reach_mover(self) -> None:
        with tempfile.TemporaryDirectory(prefix="trash-limits-", dir=PROJECT_ROOT) as temp_dir:
            home = Path(temp_dir) / "home"
            protected = home / "Downloads"
            protected.mkdir(parents=True)
            outside = Path(temp_dir) / "outside.txt"
            outside.touch()
            with patch.object(Path, "home", return_value=home):
                for target in (outside, protected, home):
                    with self.subTest(target=target.name):
                        mover = Mock()
                        self.assertFalse(trash_target(str(target), mover=mover).success)
                        mover.assert_not_called()

    def test_trash_target_validates_again_and_calls_native_move(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t134-", dir=PROJECT_ROOT) as temp_dir:
            target = Path(temp_dir) / "move.txt"
            target.write_text("fixture", encoding="utf-8")
            mover = Mock()

            _, identity = identify_trash_target(str(target))
            outcome = trash_target(str(target), expected_identity=identity, mover=mover)

        self.assertEqual(outcome, TrashOutcome(True, "已将目标移到废纸篓"))
        mover.assert_called_once_with(str(target.resolve()))

    def test_native_failure_is_reported_without_claiming_success(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t134-", dir=PROJECT_ROOT) as temp_dir:
            target = Path(temp_dir) / "move.txt"
            target.write_text("fixture", encoding="utf-8")

            _, identity = identify_trash_target(str(target))
            outcome = trash_target(
                str(target), expected_identity=identity,
                mover=Mock(side_effect=OSError("failed")),
            )

        self.assertFalse(outcome.success)
        self.assertIn("废纸篓", outcome.message)

    def test_orchestration_trash_handler_reports_success_and_failure(self) -> None:
        identity = TrashIdentity(1, 2, 3)
        item = TaskStep(
            index=1,
            intent="file.trash",
            slots={"target": "/Users/example/temporary.txt", "_trash_identity": identity},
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
        handler.assert_called_once_with("/Users/example/temporary.txt", expected_identity=identity)

        with patch(
            "orchestration_actions.trash_target",
            return_value=TrashOutcome(False, "目标不存在"),
        ):
            failure = ExistingActionExecutor()(item, {})

        self.assertFalse(failure.ok)
        self.assertEqual(failure.message, "目标不存在")

    def test_r3_confirmation_only_allows_the_original_target_identity(self) -> None:
        for change in ("same", "replacement", "link", "parent_link", "missing", "unreadable"):
            with self.subTest(change=change), tempfile.TemporaryDirectory(
                prefix="trash-identity-",
            ) as temp_dir:
                home = Path(temp_dir).resolve()
                target = home / "folder" / "target.txt"
                target.parent.mkdir()
                target.write_text("fixture", encoding="utf-8")
                state = main.SessionState(silent_mode=True)
                with (
                    patch.object(Path, "home", return_value=home),
                    patch.object(main, "runtime_safety_state", return_value=SimpleNamespace(safe=True)),
                    patch.object(main, "runtime_safety_block_reason", return_value=None),
                    patch.object(main, "resolve_alias", return_value=None),
                    patch.object(main, "record_audio", return_value=Path("fixture.wav")),
                    patch.object(main, "transcribe_audio", return_value=f"把 {target} 扔进废纸篓"),
                    patch.object(main, "append_asr_observation"),
                    redirect_stdout(io.StringIO()),
                ):
                    self.assertTrue(main.run_voice_turn(state))
                    session = state.pending_orchestration
                    self.assertIsNotNone(session)
                    self.assertEqual(session.pending_kind, "confirm")
                    if change in ("replacement", "link", "missing"):
                        original = target.rename(home / "original.txt")
                        if change == "replacement":
                            target.write_text("different fixture", encoding="utf-8")
                        elif change == "link":
                            target.symlink_to(original)
                    elif change == "parent_link":
                        original_parent = target.parent.rename(home / "original-folder")
                        target.parent.symlink_to(original_parent, target_is_directory=True)

                    mover = Mock()
                    lstat = Path.lstat

                    def read_attributes(path):
                        if change == "unreadable" and path == target:
                            raise PermissionError("fixture access denied")
                        return lstat(path)

                    with (
                        patch.object(Path, "lstat", new=read_attributes),
                        patch("orchestration_actions.trash_target", side_effect=(
                            lambda path, **kwargs: trash_target(path, mover=mover, **kwargs)
                        )),
                    ):
                        result = continue_plan_session(
                            session, "确认执行", ExistingActionExecutor(),
                            confirmation_source="gui",
                            confirmation_token=session.confirmation_token,
                            confirmation_step_index=1,
                        )
                if change == "same":
                    self.assertTrue(result.success, result.message)
                    mover.assert_called_once_with(str(target))
                else:
                    self.assertFalse(result.success, result.message)
                    mover.assert_not_called()

    def test_explicit_clear_contents_does_not_offer_to_trash_directory(self) -> None:
        with tempfile.TemporaryDirectory(prefix="clear-is-not-trash-") as temp_dir:
            home = Path(temp_dir).resolve()
            folder = home / "folder"
            folder.mkdir()
            child = folder / "fixture.txt"
            child.write_text("synthetic fixture", encoding="utf-8")
            for transcript, want_pending in (
                (f"把 {folder} 清空", False),
                (f"把 {folder} 移入废纸篓", True),
            ):
                output = io.StringIO()
                state = main.SessionState(silent_mode=True)
                with (
                    self.subTest(want_pending=want_pending),
                    patch.object(Path, "home", return_value=home),
                    patch.object(main, "runtime_safety_state", return_value=SimpleNamespace(safe=True)),
                    patch.object(main, "runtime_safety_block_reason", return_value=None),
                    patch.object(main, "resolve_alias", return_value=None),
                    patch.object(main, "record_audio", return_value=Path("fixture.wav")),
                    patch.object(main, "transcribe_audio", return_value=transcript),
                    patch.object(main, "append_asr_observation"),
                    patch.object(main, "identify_trash_target", wraps=identify_trash_target) as lookup,
                    patch("orchestration_actions.trash_target") as mover,
                    redirect_stdout(output),
                ):
                    self.assertTrue(main.run_voice_turn(state))
                    if want_pending:
                        self.assertEqual(state.pending_orchestration.pending_kind, "confirm")
                        self.assertEqual(
                            state.pending_orchestration.plan.steps[0].slots["target"],
                            str(folder),
                        )
                        lookup.assert_called_once_with(str(folder))
                    else:
                        self.assertIsNone(state.pending_orchestration)
                        self.assertIn("不支持清空目录内容", output.getvalue())
                        lookup.assert_not_called()
                    mover.assert_not_called()
                    self.assertTrue(child.is_file())

    def test_explicit_move_accepts_clear_as_literal_filename_text(self) -> None:
        path = "/Users/example/计划清空"
        self.assertEqual(parse_trash_target(f"把 {path} 移入废纸篓"), path)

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
