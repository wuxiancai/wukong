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
    invoke_menu,
    read_text_context,
    replace_text_value,
    text_history,
)


FIXTURE = Path(__file__).parents[1] / ".build" / "dasheng-ax-fixture"
NATIVE_TEXT = "e\u0301x👨‍👩‍👧‍👦"


@unittest.skipUnless(sys.platform == "darwin", "macOS AX integration")
class NativeTextEditIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not FIXTURE.is_file():
            raise unittest.SkipTest("AX fixture 尚未构建")
        status = NativePermissionRunner().run(["status"])
        if status.get("accessibility") is not True:
            raise unittest.SkipTest("当前测试进程没有辅助功能权限")

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="dasheng-text-edit-")
        self.temp = Path(self.temp_dir.name)
        self.pid_path = self.temp / "pid"
        self.event_path = self.temp / "event"
        self.process = subprocess.Popen(
            [
                str(FIXTURE),
                "--text-edit-mode",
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


if __name__ == "__main__":
    unittest.main()
