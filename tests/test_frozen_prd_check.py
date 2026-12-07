from __future__ import annotations

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_frozen_prd_checker_reports_current_hard_blockers_without_greenwashing() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_frozen_prd.py")],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert "🟥 §13 的 F-36 行" in result.stdout
    assert "T90=WAITING_USER" not in result.stdout
    assert "T92=BLOCKED" in result.stdout
    assert "T93=WAITING_USER" not in result.stdout
    assert "T105=EXCLUDED" in result.stdout
    assert "冻结需求仍未满足" in result.stdout
    assert "T111=WAITING_USER" in result.stdout
    assert "不得标记已冻结" in result.stdout
