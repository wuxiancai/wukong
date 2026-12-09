from pathlib import Path
import subprocess
import sys

from tools.check_release_gap_references import check_references


ROOT = Path(__file__).resolve().parents[1]


def test_reports_all_unknown_task_and_parameter_references():
    gaps = "[有效](TASKS.md#t9) [无效](TASKS.md#t99)，未确认 ⟨F-15⟩ 和 `F-97`。"
    assert check_references(gaps, '<a id="t9"></a>', ['F-15']) == (
        "未找到任务锚点：t99", "未登记冻结参数：F-97",
    )


def test_current_release_gap_references_exist():
    run = subprocess.run(
        [sys.executable, "-m", "tools.check_release_gap_references", "--docs", str(ROOT / "docs")],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5,
    )
    assert run.returncode == 0, run.stderr
    assert "引用检查通过" in run.stdout
