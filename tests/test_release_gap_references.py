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


def test_cli_checks_current_checklist_without_treating_examples_as_references(tmp_path):
    (tmp_path / "FROZEN-PARAMETERS.csv").write_text("编号\nF-15\n")
    (tmp_path / "TASKS.md").write_text('<a id="t9"></a>\n')
    legacy = tmp_path / "prd_v1.0.md"
    current = tmp_path / "终版剩余清单.md"
    legacy.write_text("[现有](TASKS.md#t9) F-15")
    current.write_text(
        "普通示例 F-99、编号举例 T9999；不打开 [示例](missing-artifact.md)。"
        " [未知](TASKS.md#t999) ⟨F-97⟩ `F-96`"
    )

    def check():
        return subprocess.run(
            [sys.executable, "-m", "tools.check_release_gap_references", "--docs", str(tmp_path)],
            capture_output=True, text=True, timeout=5,
        )

    failure = check()
    assert failure.returncode == 1
    assert "终版剩余清单.md：未找到任务锚点：t999" in failure.stderr
    assert "终版剩余清单.md：未登记冻结参数：F-97" in failure.stderr
    assert "终版剩余清单.md：未登记冻结参数：F-96" in failure.stderr
    assert "F-99" not in failure.stderr and "missing-artifact.md" not in failure.stderr

    current.write_text(
        "普通示例 F-99；[尚未生成证据](missing-artifact.md)。"
        " [现有](./TASKS.md#t9) `F-15`"
    )
    legacy.write_text("[旧索引中也应发现](TASKS.md#t7) F-89")
    old_failure = check()
    assert "prd_v1.0.md：未找到任务锚点：t7" in old_failure.stderr
    assert "prd_v1.0.md：未登记冻结参数：F-89" in old_failure.stderr
    legacy.write_text("[现有](TASKS.md#t9) F-15")
    assert check().returncode == 0

    current.unlink()
    assert check().returncode == 2
