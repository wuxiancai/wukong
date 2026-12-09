import json
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.skipif(sys.platform != "darwin", reason="Core Graphics requires macOS")
def test_probe_separates_display_state_and_untrusted_lock_hint() -> None:
    probe = Path(__file__).parents[1] / "spikes" / "t92_session_probe.swift"
    result = subprocess.run(
        ["/usr/bin/swift", str(probe)], capture_output=True, text=True, timeout=25, check=True
    )
    row = json.loads(result.stdout)
    assert set(row) == {
        "timestamp", "event", "session_on_console", "main_display",
        "private_lock_hint", "io_console_locked_hint", "session_login_done", "screen_lock_status",
    }
    assert row["event"] == "snapshot"
    assert row["main_display"] in {"awake", "asleep", "unknown"}
    assert row["private_lock_hint"] in {"locked", "unlocked", "unknown"}
    assert row["io_console_locked_hint"] in {"yes", "no", "unknown"}
    assert row["session_login_done"] in {"yes", "no", "unknown"}
    # 即使测试机返回私有提示，也不能让它变成可信会话状态。
    assert row["screen_lock_status"] == "unknown"


@pytest.mark.skipif(sys.platform != "darwin", reason="native safety helper requires macOS")
def test_native_safety_never_promotes_an_unverified_lock_hint_to_unlocked() -> None:
    import os

    root = Path(__file__).parents[1]
    helper = Path(os.environ.get("DASHENG_T92_TEST_HELPER", root / ".build" / "dasheng-permissions"))
    if not helper.is_file():
        pytest.skip("native permission helper not built")
    result = subprocess.run(
        [str(helper), "runtime-safety"], capture_output=True, text=True, timeout=5, check=True,
    )
    row = json.loads(result.stdout)
    # 本机只有未公开的拒执线索，没有可信的未锁屏来源。
    assert row["screen_locked"] is None or row["screen_locked"] is True
    assert type(row["secure_input"]) is bool


@pytest.mark.skipif(sys.platform != "darwin", reason="Core Graphics requires macOS")
def test_watch_records_bounded_read_only_session() -> None:
    probe = Path(__file__).parents[1] / "spikes" / "t92_session_probe.swift"
    result = subprocess.run(
        ["/usr/bin/swift", str(probe), "--watch", "1"],
        capture_output=True, text=True, timeout=25, check=True,
    )
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    assert rows[0]["event"] == "snapshot"
    assert rows[-1]["event"] == "finished"
    assert all(row["screen_lock_status"] == "unknown" for row in rows)
