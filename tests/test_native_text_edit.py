from __future__ import annotations

from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time
import unittest

from permissions import (
    NativePermissionRunner,
    PermissionUnavailable,
    invoke_menu,
    read_text_context,
    replace_text_value,
    set_window_frame,
    text_history,
    write_selected_text,
)


FIXTURE = Path(__file__).parents[1] / ".build" / "dasheng-ax-fixture"
NATIVE_TEXT = "e\u0301x👨‍👩‍👧‍👦"


class FixtureProcessMixin:
    def launch_fixture(self, *extra_arguments: str) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="dasheng-text-edit-")
        self.temp = Path(self.temp_dir.name)
        self.pid_path = self.temp / "pid"
        self.event_path = self.temp / "event"
        self.process = subprocess.Popen(
            [
                str(FIXTURE),
                *extra_arguments,
                "--pid-file",
                str(self.pid_path),
                "--event-file",
                str(self.event_path),
                "--hold-seconds",
                "20",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(self._stop_fixture)
        self.pid = self._wait_for_pid()

    def _stop_fixture(self) -> None:
        self.process.terminate()
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=3)
        self.temp_dir.cleanup()

    def _wait_for_pid(self) -> int:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.pid_path.is_file():
                return int(self.pid_path.read_text(encoding="utf-8").strip())
            time.sleep(0.05)
        raise AssertionError("AX fixture 未启动")


@unittest.skipUnless(sys.platform == "darwin", "macOS AX integration")
class NativeTextEditIntegrationTest(FixtureProcessMixin, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not FIXTURE.is_file():
            raise unittest.SkipTest("AX fixture 尚未构建")
        status = NativePermissionRunner().run(["status"])
        if status.get("accessibility") is not True:
            raise unittest.SkipTest("当前测试进程没有辅助功能权限")

    def setUp(self) -> None:
        self.launch_fixture("--text-edit-mode")

    def test_unicode_selection_uses_python_scalar_offsets(self) -> None:
        context = read_text_context(pid=self.pid)

        self.assertEqual(context.text, NATIVE_TEXT)
        self.assertEqual(context.selection_start, len(NATIVE_TEXT))
        self.assertEqual(context.selection_length, 0)

    def test_identical_text_fields_cannot_reuse_context_token_after_focus_change(
        self,
    ) -> None:
        first = read_text_context(pid=self.pid)
        invoke_menu("dasheng-ax-fixture/Focus Second", pid=self.pid)
        second = read_text_context(pid=self.pid)

        self.assertEqual(second.text, first.text)
        self.assertNotEqual(second.context_token, first.context_token)
        with self.assertRaises(PermissionUnavailable) as raised:
            replace_text_value(
                "must-not-write",
                context_token=first.context_token,
                selection_start=0,
                selection_length=0,
                pid=self.pid,
            )
        self.assertEqual(raised.exception.code, "AX_TEXT_CONTEXT_CHANGED")
        self.assertEqual(read_text_context(pid=self.pid).text, NATIVE_TEXT)

    def test_same_context_token_allows_atomic_write(self) -> None:
        context = read_text_context(pid=self.pid)

        replace_text_value(
            "written",
            context_token=context.context_token,
            selection_start=len("written"),
            selection_length=0,
            pid=self.pid,
        )

        written = read_text_context(pid=self.pid)
        self.assertEqual(written.text, "written")
        self.assertEqual(written.selection_start, len("written"))
        self.assertEqual(written.selection_length, 0)

    def test_insert_only_never_replaces_nonempty_selection(self) -> None:
        helper_path = os.environ.get("DASHENG_T92_TEST_HELPER")
        runner = NativePermissionRunner(helper=Path(helper_path)) if helper_path else NativePermissionRunner()
        if runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("隔离 helper 无既有辅助功能授权")
        initial = read_text_context(pid=self.pid, runner=runner)
        replace_text_value(
            initial.text,
            context_token=initial.context_token,
            selection_start=2,
            selection_length=1,
            pid=self.pid,
            runner=runner,
        )
        before = read_text_context(pid=self.pid, runner=runner)
        self.assertEqual(before.selection_length, 1)
        with self.assertRaises(PermissionUnavailable) as error:
            write_selected_text("no overwrite", pid=self.pid, insertion_only=True, runner=runner)
        self.assertEqual(error.exception.code, "AX_TEXT_INSERTION_REQUIRED")
        self.assertEqual(read_text_context(pid=self.pid, runner=runner), before)

    def test_insert_only_accepts_empty_selection(self) -> None:
        helper_path = os.environ.get("DASHENG_T92_TEST_HELPER")
        runner = NativePermissionRunner(helper=Path(helper_path)) if helper_path else NativePermissionRunner()
        if runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("隔离 helper 无既有辅助功能授权")
        original = read_text_context(pid=self.pid, runner=runner)
        self.assertEqual(original.selection_length, 0)
        inserted = write_selected_text(" append", pid=self.pid, insertion_only=True, runner=runner)
        self.assertIs(inserted["verified"], True)
        self.assertEqual(read_text_context(pid=self.pid, runner=runner).text, original.text + " append")
        # 再插入相同的字符串仍须证明是第二次插入，不能只验证其中存在该子串。
        again = write_selected_text(" append", pid=self.pid, insertion_only=True, runner=runner)
        self.assertIs(again["verified"], True)
        self.assertEqual(read_text_context(pid=self.pid, runner=runner).text, original.text + " append append")

    def test_insert_only_refuses_destination_after_it_leaves_foreground(self) -> None:
        helper_path = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper_path:
            self.skipTest("需要用隔离编译的新版 helper")
        runner = NativePermissionRunner(helper=Path(helper_path))
        if runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("隔离 helper 无既有辅助功能授权")
        before = read_text_context(pid=self.pid, runner=runner)
        with tempfile.TemporaryDirectory(prefix="dasheng-second-fixture-") as temp:
            second = subprocess.Popen(
                [
                    str(FIXTURE), "--text-edit-mode",
                    "--pid-file", str(Path(temp) / "pid"),
                    "--event-file", str(Path(temp) / "event"),
                    "--hold-seconds", "10",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                deadline = time.monotonic() + 4
                while runner.run(["automation-frontmost"]).get("pid") != second.pid:
                    if time.monotonic() >= deadline:
                        self.fail("第二个测试窗口没有切到前台")
                    time.sleep(0.05)
                with self.assertRaises(PermissionUnavailable) as error:
                    write_selected_text("not in background", pid=self.pid, insertion_only=True, runner=runner)
                self.assertEqual(error.exception.code, "AX_TEXT_FOCUS_CHANGED")
                self.assertEqual(read_text_context(pid=self.pid, runner=runner).text, before.text)
            finally:
                second.terminate()
                second.wait(timeout=3)

    def test_mismatched_announced_window_is_rejected_before_creating_image(self) -> None:
        helper_path = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper_path:
            self.skipTest("需要隔离编译的 helper")
        runner = NativePermissionRunner(helper=Path(helper_path))
        if runner.run(["status"]).get("screen_capture") is not True:
            self.skipTest("隔离 helper 无既有屏幕录制授权")
        hint = runner.run(["screen-capture-info", "--pid", str(self.pid)])["window"]
        self.assertEqual(hint["pid"], self.pid)
        wrong_id = 1 if hint["window_id"] != 1 else 2
        deadline = time.monotonic() + 3
        while runner.run(["automation-frontmost"]).get("pid") != self.pid:
            if time.monotonic() >= deadline:
                self.fail("测试窗口未到前台")
            time.sleep(0.05)

        for cmd in ("screen-capture-expected-window", "screen-capture-expected-ocr"):
            with self.subTest(cmd=cmd):
                path = self.temp / (cmd + ".png")
                with self.assertRaises(PermissionUnavailable) as error:
                    runner.run([
                        cmd, "--output", str(path), "--pid", str(self.pid),
                        "--expected-window-id", str(wrong_id),
                    ])
                self.assertEqual(error.exception.code, "SCREEN_CAPTURE_WINDOW_CHANGED")
                self.assertFalse(path.exists())

        valid_path = self.temp / "matching-window.png"
        captured = runner.run([
            "screen-capture-expected-window", "--output", str(valid_path),
            "--pid", str(self.pid), "--expected-window-id", str(hint["window_id"]),
        ])
        self.assertEqual(captured["window"]["window_id"], hint["window_id"])
        self.assertTrue(valid_path.is_file())

    def test_text_history_rejects_non_text_focus(self) -> None:
        invoke_menu("dasheng-ax-fixture/Focus Button", pid=self.pid)

        with self.assertRaises(PermissionUnavailable) as raised:
            text_history("undo", pid=self.pid)

        self.assertEqual(raised.exception.code, "AX_TEXT_CONTEXT_UNAVAILABLE")

    def test_text_history_rejects_secure_field(self) -> None:
        invoke_menu("dasheng-ax-fixture/Focus Secure", pid=self.pid)

        with self.assertRaises(PermissionUnavailable) as raised:
            text_history("undo", pid=self.pid)

        self.assertEqual(raised.exception.code, "SECURE_FIELD")


@unittest.skipUnless(sys.platform == "darwin", "macOS AX integration")
class NativeWindowSelectionIntegrationTest(FixtureProcessMixin, unittest.TestCase):
    """回归：Finder/TextEdit 首个 AX 窗口可能是 66×20 辅助窗口，布局必须选中主窗口。"""

    @classmethod
    def setUpClass(cls) -> None:
        if not FIXTURE.is_file():
            raise unittest.SkipTest("AX fixture 尚未构建")
        status = NativePermissionRunner().run(["status"])
        if status.get("accessibility") is not True:
            raise unittest.SkipTest("当前测试进程没有辅助功能权限")

    def setUp(self) -> None:
        self.launch_fixture("--auxiliary-window", "--minimizable-window")

    def test_ax_uses_screen_top_as_smaller_y(self) -> None:
        runner = NativePermissionRunner()
        frames = {
            pos: runner.run(["ax-arrange-window", "--position", pos, "--pid", str(self.pid)])["target"]
            for pos in ("top", "bottom", "tl", "tr", "bl", "br")
        }
        for top, bottom in (("top", "bottom"), ("tl", "bl"), ("tr", "br")):
            self.assertLess(frames[top]["y"], frames[bottom]["y"], (top, bottom))
            self.assertEqual(frames[top]["y"] + frames[top]["height"], frames[bottom]["y"])
        for left, right in (("tl", "tr"), ("bl", "br")):
            self.assertEqual(frames[left]["y"], frames[right]["y"])
            self.assertEqual(frames[left]["x"] + frames[left]["width"], frames[right]["x"])

    def test_minimize_targets_main_window_not_first_auxiliary_window(self) -> None:
        helper = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper:
            self.skipTest("需要隔离编译的新版 helper")
        runner = NativePermissionRunner(helper=Path(helper))
        if runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("隔离 helper 无既有辅助功能授权")
        original = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"]
        self.assertEqual(original[0]["title"], "DaSheng AX Auxiliary")
        result = runner.run(["ax-resize-window", "--action", "minimize", "--pid", str(self.pid)])
        self.assertEqual(result["window"]["title"], "DaSheng AX Fixture")
        self.assertIs(result["window"]["minimized"], True)
        after = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"]
        auxiliary = next(item for item in after if item["title"] == "DaSheng AX Auxiliary")
        self.assertIs(auxiliary["minimized"], False)

    def test_restore_targets_minimized_main_window_not_visible_auxiliary(self) -> None:
        helper = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper:
            self.skipTest("需要隔离编译的新版 helper")
        runner = NativePermissionRunner(helper=Path(helper))
        if runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("隔离 helper 无既有辅助功能授权")
        base = ["ax-resize-window", "--pid", str(self.pid), "--action"]
        minimized = runner.run([*base, "minimize"])
        self.assertEqual(minimized["window"]["title"], "DaSheng AX Fixture")
        self.assertIs(minimized["window"]["minimized"], True)
        restored = runner.run([*base, "restore"])
        self.assertEqual(restored["window"]["title"], "DaSheng AX Fixture")
        self.assertIs(restored["window"]["minimized"], False)
        with self.assertRaises(PermissionUnavailable) as ordinary:
            runner.run([*base, "restore"])
        self.assertEqual(ordinary.exception.code, "AX_WINDOW_WRITE_FAILED")
        self.assertIn("没有", str(ordinary.exception))

    def test_window_undo_uses_identity_and_geometry_of_the_native_target(self) -> None:
        helper = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper:
            self.skipTest("需要隔离编译的新版 helper")
        runner = NativePermissionRunner(helper=Path(helper))
        status = runner.run(["status"])
        if status.get("accessibility") is not True or status.get("screen_capture") is not True:
            self.skipTest("隔离 helper 无测试夹具使用的既有授权")
        deadline = time.monotonic() + 4
        while runner.run(["automation-frontmost"]).get("pid") != self.pid:
            if time.monotonic() >= deadline:
                self.fail("测试应用没有切到前台")
            time.sleep(0.05)
        # AX 窗口会先于 Window Server 的屏幕窗口列表可见。
        runner.run(["screen-capture-info", "--pid", str(self.pid)])
        original = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"]
        arranged = runner.run([
            "ax-arrange-window", "--position", "left", "--pid", str(self.pid), "--undo-snapshot",
        ])
        snapshot = arranged["undo_window"]
        self.assertEqual(snapshot["title"], "DaSheng AX Fixture")
        self.assertEqual(original[0]["title"], "DaSheng AX Auxiliary")
        keys = ("x", "y", "width", "height")
        frame = {key: snapshot[key] for key in keys}
        self.assertEqual(frame, {key: original[1][key] for key in keys})
        with self.assertRaises(PermissionUnavailable) as denied:
            set_window_frame(
                pid=self.pid, window_id=snapshot["window_id"] + 100000, **frame, runner=runner,
            )
        self.assertEqual(denied.exception.code, "AX_WINDOW_ID_CHANGED")
        current = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"]
        main = next(item for item in current if item["title"] == "DaSheng AX Fixture")
        self.assertEqual({key: main[key] for key in keys}, {key: arranged["window"][key] for key in keys})
        restored = set_window_frame(pid=self.pid, window_id=snapshot["window_id"], **frame, runner=runner)
        self.assertEqual({key: restored["window"][key] for key in keys}, frame)
        after = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"]
        auxiliary = next(item for item in after if item["title"] == "DaSheng AX Auxiliary")
        self.assertEqual({key: auxiliary[key] for key in keys}, {key: original[0][key] for key in keys})

    def test_window_commands_select_main_window_not_first_auxiliary_window(self) -> None:
        runner = NativePermissionRunner()
        windows = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"]
        self.assertEqual(windows[0]["title"], "DaSheng AX Auxiliary")
        self.assertEqual(windows[1]["title"], "DaSheng AX Fixture")
        auxiliary_before = windows[0]

        arranged_result = runner.run(
            ["ax-arrange-window", "--position", "left", "--pid", str(self.pid)]
        )
        arranged = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"]
        main_window = next(
            window for window in arranged if window["title"] == "DaSheng AX Fixture"
        )
        target = arranged_result["target"]
        self.assertEqual(main_window["x"], target["x"])
        self.assertEqual(main_window["width"], target["width"])

        adjusted = {
            "x": target["x"] + 20,
            "y": target["y"] + 20,
            "width": max(120, target["width"] - 80),
            "height": max(120, target["height"] - 80),
        }
        set_window_frame(pid=self.pid, **adjusted)
        updated = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"]
        updated_main = next(
            window for window in updated if window["title"] == "DaSheng AX Fixture"
        )
        updated_auxiliary = next(
            window for window in updated if window["title"] == "DaSheng AX Auxiliary"
        )
        for key, value in adjusted.items():
            self.assertEqual(updated_main[key], value)
        for key in ("x", "y", "width", "height"):
            self.assertEqual(updated_auxiliary[key], auxiliary_before[key])

        capabilities = runner.run(["ax-capabilities", "--pid", str(self.pid)])
        self.assertTrue(capabilities["c2_frame_writable"])


@unittest.skipUnless(sys.platform == "darwin", "macOS Swift helper")
class NativeGridFrameProbeTest(unittest.TestCase):
    def test_grid_readback_and_single_retry_without_desktop(self) -> None:
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="dasheng-grid-probe-") as tmp:
            probe = Path(tmp) / "probe"
            subprocess.run([
                "/usr/bin/swiftc", "-parse-as-library", "-D", "GRID_FRAME_PROBE",
                "-target", f"{os.uname().machine}-apple-macosx14.0",
                str(root / "native/permission_helper.swift"),
                str(root / "tests/fixtures/grid_frame_probe.swift"), "-o", str(probe),
            ], check=True)
            subprocess.run([str(probe)], check=True)


@unittest.skipUnless(sys.platform == "darwin", "macOS AX integration")
class NativeGridMinimumSizeIntegrationTest(FixtureProcessMixin, unittest.TestCase):
    def test_window_too_wide_for_grid_is_not_reported_as_arranged(self) -> None:
        runner = NativePermissionRunner()
        if not FIXTURE.is_file() or runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("AX fixture 或已有辅助权限不可用")
        self.launch_fixture("--oversized-grid-window")
        before = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        with self.assertRaises(PermissionUnavailable) as caught:
            runner.run(["ax-arrange-window", "--position", "tr", "--pid", str(self.pid)])
        self.assertEqual(caught.exception.code, "AX_WINDOW_TOO_LARGE")
        after = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        for key in ("x", "y", "width", "height"):
            self.assertEqual(after[key], before[key])

    def test_oversized_half_screen_window_is_rejected_and_restored(self) -> None:
        helper = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper:
            self.skipTest("需要隔离编译的新版 helper")
        runner = NativePermissionRunner(helper=Path(helper))
        if not FIXTURE.is_file() or runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("AX fixture 或已有辅助权限不可用")
        self.launch_fixture("--oversized-grid-window")
        before = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        with self.assertRaises(PermissionUnavailable) as caught:
            runner.run(["ax-arrange-window", "--position", "right", "--pid", str(self.pid)])
        self.assertEqual(caught.exception.code, "AX_WINDOW_TOO_LARGE")
        self.assertIn("已恢复原位", str(caught.exception))
        after = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        self.assertEqual(after, before)

    def test_undo_window_size_limit_does_not_leave_partial_frame(self) -> None:
        helper = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper:
            self.skipTest("需要隔离编译的新版 helper")
        runner = NativePermissionRunner(helper=Path(helper))
        status = runner.run(["status"])
        if not FIXTURE.is_file() or not (status.get("accessibility") and status.get("screen_capture")):
            self.skipTest("测试夹具尚无既有授权")
        self.launch_fixture("--oversized-grid-window")
        deadline = time.monotonic() + 4
        while runner.run(["automation-frontmost"]).get("pid") != self.pid:
            if time.monotonic() >= deadline:
                self.fail("测试应用没有切到前台")
            time.sleep(0.05)
        runner.run(["screen-capture-info", "--pid", str(self.pid)])
        arranged = runner.run([
            "ax-arrange-window", "--position", "top", "--pid", str(self.pid),
        ])
        before = arranged["window"]
        window_id = runner.run(["screen-capture-info", "--pid", str(self.pid)])["window"]["window_id"]
        with self.assertRaises(PermissionUnavailable) as caught:
            set_window_frame(
                pid=self.pid, window_id=window_id, x=before["x"] + 40, y=before["y"] + 35,
                width=200, height=before["height"], runner=runner,
            )
        self.assertEqual(caught.exception.code, "AX_WINDOW_FRAME_UNVERIFIED")
        self.assertIn("已恢复原位", str(caught.exception))
        after = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        self.assertEqual(after, before)

    def test_maximize_outside_visible_area_is_not_reported_as_success(self) -> None:
        helper = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper:
            self.skipTest("需要隔离编译的新版 helper")
        runner = NativePermissionRunner(helper=Path(helper))
        if not FIXTURE.is_file() or runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("AX fixture 或已有辅助权限不可用")
        self.launch_fixture("--top-inset-grid-window", "--large-grid-inset")
        before = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        with self.assertRaises(PermissionUnavailable) as denied:
            runner.run(["ax-resize-window", "--action", "maximize", "--pid", str(self.pid)])
        self.assertEqual(denied.exception.code, "AX_WINDOW_FRAME_UNVERIFIED")
        self.assertIn("已恢复原位", str(denied.exception))
        after = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        self.assertEqual(after, before)

    def test_maximize_accepts_normal_title_bar_inset(self) -> None:
        helper = os.environ.get("DASHENG_T92_TEST_HELPER")
        if not helper:
            self.skipTest("需要隔离编译的新版 helper")
        runner = NativePermissionRunner(helper=Path(helper))
        if not FIXTURE.is_file() or runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("AX fixture 或已有辅助权限不可用")
        self.launch_fixture("--top-inset-grid-window")
        before = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        result = runner.run(["ax-resize-window", "--action", "maximize", "--pid", str(self.pid)])
        self.assertGreater(result["window"]["width"], before["width"])
        self.assertGreater(result["window"]["height"], before["height"])

    def test_top_inset_window_stays_inside_its_grid_cell(self) -> None:
        runner = NativePermissionRunner()
        if not FIXTURE.is_file() or runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("AX fixture 或已有辅助权限不可用")
        self.launch_fixture("--top-inset-grid-window")

        before = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        result = runner.run(["ax-arrange-window", "--position", "tr", "--pid", str(self.pid)])
        target = result["target"]
        window = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        self.assertEqual(window["x"], target["x"])
        self.assertEqual(window["y"], target["y"] + 22)
        # 可留白而不必填满；原夹具大小能放入时，不能退化成一条线或一块图标。
        self.assertGreaterEqual(window["width"], min(before["width"], target["width"]) - 2)
        self.assertGreaterEqual(window["height"], min(before["height"], target["height"] - 22) - 2)
        self.assertLessEqual(window["x"] + window["width"], target["x"] + target["width"] + 2)
        self.assertLessEqual(window["y"] + window["height"], target["y"] + target["height"] + 2)

    def test_large_top_inset_is_rejected_and_original_frame_is_restored(self) -> None:
        runner = NativePermissionRunner()
        if not FIXTURE.is_file() or runner.run(["status"]).get("accessibility") is not True:
            self.skipTest("AX fixture 或已有辅助权限不可用")
        self.launch_fixture("--top-inset-grid-window", "--large-grid-inset")
        before = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        with self.assertRaises(PermissionUnavailable) as caught:
            runner.run(["ax-arrange-window", "--position", "tr", "--pid", str(self.pid)])
        self.assertEqual(caught.exception.code, "AX_WINDOW_FRAME_UNVERIFIED")
        after = runner.run(["ax-windows", "--pid", str(self.pid)])["windows"][0]
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
