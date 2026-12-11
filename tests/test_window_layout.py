from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from fastpath import AppResolution
from permissions import PermissionUnavailable
from window_layout import LayoutOutcome, layout_running_apps


class WindowLayoutTest(unittest.TestCase):
    def test_side_by_side_activates_each_named_app_and_sets_frames(self) -> None:
        resolved = {
            "Terminal": Path("/Applications/Utilities/Terminal.app"),
            "Safari": Path("/Applications/Safari.app"),
        }
        activated: list[Path] = []
        arranged: list[tuple[str, int]] = []
        pids = {
            resolved["Terminal"]: 101,
            resolved["Safari"]: 202,
        }

        outcome = layout_running_apps(
            ["Terminal", "Safari"],
            "side_by_side",
            resolver=lambda name: AppResolution(resolved[name], 1),
            activator=lambda path: (
                activated.append(path)
                or {"ok": True, "pid": pids[path]}
            ),
            arranger=lambda position, *, pid: arranged.append((position, pid)),
        )

        self.assertEqual(
            outcome,
            LayoutOutcome(True, "Terminal 已放到左侧，Safari 已放到右侧"),
        )
        self.assertEqual(activated, [resolved["Terminal"], resolved["Safari"]])
        self.assertEqual(arranged, [("left", 101), ("right", 202)])

    def test_stacked_layout_uses_top_and_bottom(self) -> None:
        arranged: list[tuple[str, int]] = []

        outcome = layout_running_apps(
            ["Terminal", "Safari"],
            "stacked",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=lambda path: {
                "ok": True,
                "pid": 10 if "Terminal" in path.name else 20,
            },
            arranger=lambda position, *, pid: arranged.append((position, pid)),
        )

        self.assertTrue(outcome.success)
        self.assertEqual(arranged, [("top", 10), ("bottom", 20)])

    def test_three_named_apps_fill_three_columns(self) -> None:
        arranged: list[tuple[str, int]] = []
        pids = {"Terminal": 10, "Safari": 20, "Finder": 30}

        outcome = layout_running_apps(
            ["Terminal", "Safari", "Finder"],
            "three_columns",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=lambda path: {"ok": True, "pid": pids[path.stem]},
            arranger=lambda position, *, pid: arranged.append((position, pid)),
        )

        self.assertTrue(outcome.success)
        self.assertEqual(
            arranged,
            [
                ("left_third", 10),
                ("middle_third", 20),
                ("right_third", 30),
            ],
        )
        self.assertIn("Terminal 已放到左栏", outcome.message)
        self.assertIn("Safari 已放到中栏", outcome.message)
        self.assertIn("Finder 已放到右栏", outcome.message)

    def test_four_named_apps_fill_two_by_two_grid(self) -> None:
        arranged: list[tuple[str, int]] = []
        pids = {
            "Terminal": 10,
            "Safari": 20,
            "Finder": 30,
            "Notes": 40,
        }

        outcome = layout_running_apps(
            ["Terminal", "Safari", "Finder", "Notes"],
            "grid_2x2",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=lambda path: {"ok": True, "pid": pids[path.stem]},
            arranger=lambda position, *, pid: arranged.append((position, pid)),
        )

        self.assertTrue(outcome.success)
        self.assertEqual(
            arranged,
            [("tl", 10), ("tr", 20), ("bl", 30), ("br", 40)],
        )
        self.assertIn("Terminal 已放到左上格", outcome.message)
        self.assertIn("Safari 已放到右上格", outcome.message)
        self.assertIn("Finder 已放到左下格", outcome.message)
        self.assertIn("Notes 已放到右下格", outcome.message)

    def test_layout_rejects_ambiguous_missing_or_duplicate_apps(self) -> None:
        cases = (
            (
                ["Terminal", "Safari"],
                lambda name: AppResolution(None, 2),
                "找到多个",
            ),
            (
                ["Terminal", "Safari"],
                lambda name: AppResolution(None, 0),
                "没有找到",
            ),
            (
                ["Terminal", "Terminal"],
                lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
                "不能是同一个",
            ),
            (
                ["Terminal"],
                lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
                "只支持两个",
            ),
        )

        for apps, resolver, message in cases:
            with self.subTest(apps=apps, message=message):
                outcome = layout_running_apps(
                    apps,
                    "side_by_side",
                    resolver=resolver,
                    activator=lambda path: {"ok": True, "pid": 1},
                    arranger=lambda position, *, pid: None,
                )
                self.assertFalse(outcome.success)
                self.assertIn(message, outcome.message)

    def test_second_app_failure_reports_first_app_already_moved(self) -> None:
        calls = 0

        def activate(path: Path) -> dict[str, object]:
            nonlocal calls
            calls += 1
            if calls == 2:
                raise PermissionUnavailable(
                    "automation",
                    "AUTOMATION_TARGET_NOT_RUNNING",
                    "目标 App 当前未运行",
                )
            return {"ok": True, "pid": 101}

        positioned: list[tuple[str, int]] = []
        outcome = layout_running_apps(
            ["Terminal", "Safari"],
            "side_by_side",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=activate,
            arranger=lambda position, *, pid: positioned.append((position, pid)),
        )

        self.assertFalse(outcome.success)
        self.assertIn("Terminal 已放到左侧", outcome.message)
        self.assertIn("Safari", outcome.message)
        self.assertEqual(positioned, [("left", 101)])

    def test_three_column_layout_stops_after_duplicate_or_third_app_failure(self) -> None:
        duplicate = layout_running_apps(
            ["Terminal", "Safari", "terminal"],
            "three_columns",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=lambda path: {"ok": True, "pid": 1},
            arranger=lambda position, *, pid: None,
        )
        self.assertFalse(duplicate.success)
        self.assertIn("不能是同一个", duplicate.message)

        calls = 0
        positioned: list[tuple[str, int]] = []

        def activate(path: Path) -> dict[str, object]:
            nonlocal calls
            calls += 1
            if calls == 3:
                raise PermissionUnavailable(
                    "automation",
                    "AUTOMATION_TARGET_NOT_RUNNING",
                    "目标 App 当前未运行",
                )
            return {"ok": True, "pid": calls}

        failed = layout_running_apps(
            ["Terminal", "Safari", "Finder"],
            "three_columns",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=activate,
            arranger=lambda position, *, pid: positioned.append((position, pid)),
        )

        self.assertFalse(failed.success)
        self.assertIn("Terminal 已放到左栏", failed.message)
        self.assertIn("Safari 已放到中栏", failed.message)
        self.assertIn("Finder", failed.message)
        self.assertEqual(
            positioned,
            [("left_third", 1), ("middle_third", 2)],
        )

    def test_four_app_grid_stops_after_duplicate_or_fourth_app_failure(self) -> None:
        duplicate = layout_running_apps(
            ["Terminal", "Safari", "Finder", "terminal"],
            "grid_2x2",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=lambda path: {"ok": True, "pid": 1},
            arranger=lambda position, *, pid: None,
        )
        self.assertFalse(duplicate.success)
        self.assertIn("不能是同一个", duplicate.message)

        calls = 0
        positioned: list[tuple[str, int]] = []

        def activate(path: Path) -> dict[str, object]:
            nonlocal calls
            calls += 1
            if calls == 4:
                raise PermissionUnavailable(
                    "automation",
                    "AUTOMATION_PERMISSION_DENIED",
                    "目标 App 自动化权限被拒绝",
                )
            return {"ok": True, "pid": calls}

        failed = layout_running_apps(
            ["Terminal", "Safari", "Finder", "Notes"],
            "grid_2x2",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=activate,
            arranger=lambda position, *, pid: positioned.append((position, pid)),
        )

        self.assertFalse(failed.success)
        self.assertIn("Terminal 已放到左上格", failed.message)
        self.assertIn("Safari 已放到右上格", failed.message)
        self.assertIn("Finder 已放到左下格", failed.message)
        self.assertIn("Notes", failed.message)
        self.assertEqual(
            positioned,
            [("tl", 1), ("tr", 2), ("bl", 3)],
        )

    def test_layout_rejects_unsupported_grid(self) -> None:
        outcome = layout_running_apps(
            ["Terminal", "Safari", "Finder"],
            "grid",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=lambda path: {"ok": True, "pid": 1},
            arranger=lambda position, *, pid: None,
        )

        self.assertFalse(outcome.success)
        self.assertIn("左右或上下", outcome.message)

    def test_grid_opens_missing_app_once_and_waits_for_its_window(self) -> None:
        apps = ["Terminal", "Music", "Finder", "Notes"]
        paths = {name: Path(f"/Applications/{name}.app") for name in apps}
        activator = Mock(side_effect=[
            {"pid": 1},
            PermissionUnavailable("automation", "AUTOMATION_TARGET_NOT_RUNNING", "not running"),
            PermissionUnavailable("automation", "AUTOMATION_TARGET_NOT_RUNNING", "starting"),
            {"pid": 2},
            {"pid": 3},
            {"pid": 4},
        ])
        placed = Mock(side_effect=[
            None, PermissionUnavailable("accessibility", "WINDOW_NOT_FOUND", "starting"), None, None, None,
        ])
        launcher = Mock()
        with patch("window_layout.sleep", create=True):
            outcome = layout_running_apps(
                apps, "grid_2x2", resolver=lambda name: AppResolution(paths[name], 1),
                activator=activator, arranger=placed, launcher=launcher,
            )
        self.assertTrue(outcome.success, outcome.message)
        launcher.assert_called_once_with(paths["Music"])
        self.assertEqual(
            [(c.args[0], c.kwargs["pid"]) for c in placed.call_args_list],
            [("tl", 1), ("tr", 2), ("tr", 2), ("bl", 3), ("br", 4)],
        )

    def test_grid_checks_all_resolved_paths_before_moving_or_launching(self) -> None:
        activated, placed, launched = Mock(), Mock(), Mock()
        def resolve(name: str) -> AppResolution:
            if name == "Unknown":
                return AppResolution(None, 0)
            return AppResolution(Path("/Applications/Same.app"), 1)
        for names in (
            ["Terminal", "Music", "Finder", "Unknown"],
            ["Terminal", "Alias", "Finder", "Notes"],
        ):
            with self.subTest(names=names):
                result = layout_running_apps(
                    names, "grid_2x2", resolver=resolve, activator=activated,
                    arranger=placed, launcher=launched,
                )
                self.assertFalse(result.success)
                activated.assert_not_called()
                placed.assert_not_called()
                launched.assert_not_called()

    def test_grid_does_not_retry_after_permission_error(self) -> None:
        launched = Mock()
        denied = PermissionUnavailable("automation", "AUTOMATION_PERMISSION_DENIED", "denied")
        activator, placed = Mock(side_effect=denied), Mock()
        result = layout_running_apps(
            ["Terminal", "Music", "Finder", "Notes"], "grid_2x2",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=activator, arranger=placed, launcher=launched,
        )
        self.assertFalse(result.success)
        self.assertIn("权限", result.message)
        activator.assert_called_once()
        placed.assert_not_called()
        launched.assert_not_called()


    def test_grid_running_app_without_window_opens_once_then_times_out(self) -> None:
        readiness = PermissionUnavailable("accessibility", "WINDOW_NOT_FOUND", "no window")
        launched, activate, place, pause = Mock(), Mock(return_value={"pid": 2}), Mock(side_effect=readiness), Mock()
        with (
            patch("window_layout.monotonic", side_effect=[0, 0, 1, 7, 7]),
            patch("window_layout.sleep", pause),
        ):
            result = layout_running_apps(
                ["Terminal", "Music", "Finder", "Notes"], "grid_2x2",
                resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
                activator=activate, arranger=place, launcher=launched,
            )
        self.assertFalse(result.success)
        self.assertIn("Terminal 启动后未等到可摆放的窗口", result.message)
        launched.assert_called_once_with(Path("/Applications/Terminal.app"))
        self.assertEqual(place.call_count, 2)
        pause.assert_called_once()

    def test_two_app_layout_does_not_auto_open_a_closed_app(self) -> None:
        launcher = Mock()
        activate = Mock(side_effect=PermissionUnavailable("automation", "AUTOMATION_TARGET_NOT_RUNNING", "not running"))
        result = layout_running_apps(
            ["Terminal", "Music"], "side_by_side",
            resolver=lambda name: AppResolution(Path(f"/Applications/{name}.app"), 1),
            activator=activate, arranger=Mock(), launcher=launcher,
        )
        self.assertFalse(result.success)
        self.assertIn("请先打开", result.message)
        launcher.assert_not_called()


if __name__ == "__main__":
    unittest.main()
