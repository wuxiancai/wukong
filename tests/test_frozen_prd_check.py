from __future__ import annotations

import csv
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
    assert "🟩 §13 参数行：发现 37 行" in result.stdout
    assert "🟩 §13 的 F-36 行：存在" in result.stdout
    assert "🟥 冻结版占位符：" in result.stdout
    assert "未满足：§13 溯源表" in result.stdout
    assert "T90=WAITING_USER" not in result.stdout
    assert "T92=BLOCKED" in result.stdout
    assert "正式验收仍待闭合；已取得的分项证据见 TASKS.md" in result.stdout
    assert "真实安全输入与暂停证据未完成" not in result.stdout
    assert "T93=WAITING_USER" not in result.stdout
    assert "T105=EXCLUDED" in result.stdout
    assert "冻结需求仍未满足" in result.stdout
    assert "T111=WAITING_USER" in result.stdout
    assert "不得标记已冻结" in result.stdout


def test_section_13_traceability_matches_workbook_without_fabricating_evidence() -> None:
    frozen = (ROOT / "docs/macOS语音智能体 PRD 冻结版.md").read_text()
    trace = frozen.split("## 13.", 1)[1].split("## 14.", 1)[0]
    rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in trace.splitlines() if line.startswith("| F-")
    ]
    assert [row[0] for row in rows] == [f"F-{n:02d}" for n in range(37)]
    with (ROOT / "docs/FROZEN-PARAMETERS.csv").open(encoding="utf-8-sig", newline="") as source:
        workbook = {row["编号"]: row for row in csv.DictReader(source)}
    assert set(workbook) == {row[0] for row in rows}
    for row in rows:
        assert len(row) == 9 and all(row)
        parameter = workbook[row[0]]
        assert row[5] == parameter["数据文件"]
        assert row[6] == parameter["样本数"]
        assert row[7] == parameter["采集时间（Asia/Shanghai）"]
        assert row[8] == "待确认；" + parameter["未关闭项"]
    assert "ADR-001–008" in rows[-1][5]
    assert "每路径 9（历史，不足 100）" == rows[19][6]
