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
def test_native_safety_reports_compatibility_separately_from_public_lock_state() -> None:
    import os

    root = Path(__file__).parents[1]
    helper = Path(os.environ.get("DASHENG_T92_TEST_HELPER", root / ".build" / "dasheng-permissions"))
    if not helper.is_file():
        pytest.skip("native permission helper not built")

    def read(command):
        return json.loads(subprocess.check_output([str(helper), command], text=True, timeout=5))

    row = read("runtime-safety")
    assert row["screen_lock_basis"] in {"lock_hint", "console_compatibility", "unknown"}
    expected_state = {"lock_hint": True, "console_compatibility": False, "unknown": None}
    assert row["screen_locked"] is expected_state[row["screen_lock_basis"]]
    assert type(row["secure_input"]) is bool
    assert read("public-runtime-status")["screen_lock_status"] == "unknown"


@pytest.mark.skipif(sys.platform != "darwin", reason="native safety helper requires macOS")
def test_console_compatibility_rejects_explicit_lock_and_invalid_session(tmp_path) -> None:
    root = Path(__file__).parents[1]
    native = (root / "native" / "permission_helper.swift").read_text()
    start = native.index("func runtimeScreenLockDecision(")
    end = native.index("func commandRuntimeSafety()", start)
    logic = native[start:end]
    script = tmp_path / "session_matrix.swift"
    script.write_text("""
import Foundation
import CoreGraphics
""" + logic + """
let console = kCGSessionOnConsoleKey as String
let login = kCGSessionLoginDoneKey as String
let uid = kCGSessionUserIDKey as String
let lock = "CGSSessionScreenIsLocked"
let basic: [String: Any] = [console: true, login: true, uid: 501]
func check(_ fields: [String: Any]?, _ expected: Bool?, _ basis: String) {
    let decision = runtimeScreenLockDecision(fields.map { $0 as NSDictionary }, currentUID: 501)
    precondition(decision.locked == expected && decision.basis == basis)
}
func with(_ key: String, _ value: Any?) -> [String: Any] {
    var fields = basic
    fields[key] = value
    return fields
}
check(basic, false, "console_compatibility")
check(with(lock, false), false, "console_compatibility")
check(with(lock, true), true, "lock_hint")
check([lock: true], true, "lock_hint")
check(with(lock, "false"), nil, "unknown")
check(with(lock, 0), nil, "unknown")
check(with(console, false), nil, "unknown")
check(with(console, nil), nil, "unknown")
check(with(login, false), nil, "unknown")
check(with(login, nil), nil, "unknown")
check(with(uid, 502), nil, "unknown")
check(with(uid, nil), nil, "unknown")
check(nil, nil, "unknown")
print("session matrix passed")
""")
    result = subprocess.run(
        ["/usr/bin/swift", str(script)], capture_output=True, text=True, timeout=25, check=True
    )
    assert result.stdout.strip() == "session matrix passed"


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
