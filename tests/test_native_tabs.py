from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from permissions import (
    NativePermissionRunner,
    PermissionUnavailable,
    list_tabs,
    select_tab,
)


FIXTURE = Path(__file__).parents[1] / ".build" / "dasheng-ax-fixture"
TAB_TITLES = ("起始页", "百度一下，你就知道", "Example Domain")


@unittest.skipUnless(sys.platform == "darwin", "macOS AX integration")
class NativeTabsIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not FIXTURE.is_file():
            raise unittest.SkipTest("AX fixture 尚未构建")
        status = NativePermissionRunner().run(["status"])
        if status.get("accessibility") is not True:
            raise unittest.SkipTest("当前测试进程没有辅助功能权限")

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="dasheng-tabs-")
        temp = Path(self.temp_dir.name)
        pid_path = temp / "pid"
        self.process = subprocess.Popen(
            [
                str(FIXTURE),
                "--tab-mode",
                "--pid-file",
                str(pid_path),
                "--event-file",
                str(temp / "event"),
                "--hold-seconds",
                "20",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(self._stop_fixture)
        self.pid = self._wait_for_pid(pid_path)

    def _stop_fixture(self) -> None:
        self.process.terminate()
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=3)
        self.temp_dir.cleanup()

    def _wait_for_pid(self, pid_path: Path) -> int:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if pid_path.is_file():
                return int(pid_path.read_text(encoding="utf-8").strip())
            time.sleep(0.05)
        raise AssertionError("AX fixture 未启动")

    def _refresh(self) -> None:
        # 让 AppKit 有机会处理 AXPress 后的选中状态。
        time.sleep(0.2)

    def test_browser_tabs_ignore_web_area_and_decoy_tab_group(self) -> None:
        tabs = list_tabs(pid=self.pid)

        self.assertEqual(tuple(tab["title"] for tab in tabs), TAB_TITLES)
        self.assertEqual(tuple(tab["selected"] for tab in tabs), (True, False, False))

    def test_select_tab_updates_axvalue_selection(self) -> None:
        result = select_tab(2, pid=self.pid)
        self._refresh()

        self.assertFalse(result["already_selected"])
        tabs = list_tabs(pid=self.pid)
        self.assertEqual(tuple(tab["selected"] for tab in tabs), (False, True, False))

    def test_selecting_current_tab_is_noop(self) -> None:
        result = select_tab(1, pid=self.pid)

        self.assertTrue(result["already_selected"])

    def test_out_of_range_is_rejected(self) -> None:
        with self.assertRaises(PermissionUnavailable) as raised:
            select_tab(9, pid=self.pid)

        self.assertEqual(raised.exception.code, "TAB_INDEX_OUT_OF_RANGE")


class NativeTabCloseBoundaryTest(unittest.TestCase):
    def test_unbound_or_malformed_target_never_invokes_close_other_tabs(self) -> None:
        runner = NativePermissionRunner()
        if sys.platform != "darwin" or not runner.helper.is_file():
            self.skipTest("原生 helper 尚未构建")
        for arguments in (
            ["--pid", "1"],
            ["--pid", "not-a-pid", "--tab-window-id", "1"],
        ):
            with self.subTest(arguments=arguments):
                with self.assertRaises(PermissionUnavailable) as raised:
                    runner.run(["ax-invoke-menu", "--path", "/File/Close Other Tabs", *arguments])
                self.assertEqual(raised.exception.code, "AX_TAB_TARGET_CHANGED")
