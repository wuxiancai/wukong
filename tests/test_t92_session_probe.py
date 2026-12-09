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
        "private_lock_hint", "screen_lock_status",
    }
    assert row["event"] == "snapshot"
    assert row["main_display"] in {"awake", "asleep", "unknown"}
    assert row["private_lock_hint"] in {"locked", "unlocked", "unknown"}
    # 即使测试机返回私有提示，也不能让它变成可信会话状态。
    assert row["screen_lock_status"] == "unknown"
