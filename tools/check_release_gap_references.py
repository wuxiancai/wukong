"""只检查历史与终版清单约定的任务和参数引用，不判断验收。"""

import argparse
import csv
from collections.abc import Iterable
from pathlib import Path
import re
import sys


def check_references(
    gaps: str, ledger: str, registered: Iterable[str], *, explicit_parameters: bool = False,
) -> tuple[str, ...]:
    task_links = set(re.findall(r"\]\((?:\./)?TASKS\.md#(t\d+)\)", gaps))
    task_anchors = set(re.findall(r'<a id="(t\d+)"></a>', ledger))
    if explicit_parameters:
        # Only explicit placeholders/inline parameter IDs; prose can contain examples.
        marked = re.findall(r"⟨(F-[0-9]{2,})⟩|(?<!`)`(F-[0-9]{2,})`(?!`)", gaps)
        frozen_ids = {placeholder or code for placeholder, code in marked}
    else:
        frozen_ids = set(re.findall(r"(?<![\w-])F-\d{2,}(?!\d)", gaps, re.ASCII))
    return (
        *(f"未找到任务锚点：{item}" for item in sorted(task_links - task_anchors)),
        *(f"未登记冻结参数：{item}" for item in sorted(frozen_ids - set(registered))),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docs", type=Path, default=Path("docs"), help="文档目录")
    args = parser.parse_args()
    docs = args.docs
    try:
        with (docs / "FROZEN-PARAMETERS.csv").open(encoding="utf-8-sig", newline="") as file:
            table = csv.DictReader(file)
            if "编号" not in (table.fieldnames or ()):
                print("冻结参数表缺少「编号」列", file=sys.stderr)
                return 2
            registered = {row["编号"] for row in table}
        ledger = (docs / "TASKS.md").read_text(encoding="utf-8")
        # Read fixed repository documents only; never read or execute linked targets.
        issues = [
            f"{name}：{issue}"
            for name, explicit in (("prd_v1.0.md", False), ("终版剩余清单.md", True))
            for issue in check_references(
                (docs / name).read_text(encoding="utf-8"),
                ledger,
                registered,
                explicit_parameters=explicit,
            )
        ]
    except (OSError, UnicodeError, csv.Error):
        print("无法读取残余清单、任务台账或冻结参数表", file=sys.stderr)
        return 2
    if issues:
        print("\n".join(issues), file=sys.stderr)
        return 1
    print("历史与终版剩余清单引用检查通过（只验任务锚点和约定参数标记，不代表验收通过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
