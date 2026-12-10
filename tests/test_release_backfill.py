"""The release worklist must distinguish mechanical checks from approval."""
import csv
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PRD = DOCS / "macOS语音智能体 PRD 冻结版.md"


def test_mechanically_verified_items_and_the_open_gate_are_visible():
    text = PRD.read_text()
    check = text.split("## 15.", 1)[1].split("## 16.", 1)[0]
    marks = re.findall(r"^- \[([ x])\]", check, re.M)
    assert len(marks) == 27
    assert {4, 6, 9} <= {i for i, check in enumerate(marks, 1) if check == "x"}
    assert re.search(r"⟨F-\d+⟩", text)
    # Count all entries, rather than trusting the document's headline metadata.
    top50 = (DOCS / "Top 50 意图清单.md").read_text()
    ids = [int(n) for n in re.findall(r"^### (\d{2}) `[a-z0-9_.]+`", top50, re.M)]
    assert ids == list(range(1, 51))
    assert f"**清单口径意图总数**：{len(ids)} 条" in text
    for line in text.splitlines():
        if line.startswith(("| R-1 |", "| R-5 |", "- [x] 全文无")):
            continue
        assert not re.search(r"预计|大约|视情况|若干|等(?!级|于)", line), line


def test_all_remaining_items_and_explicit_frozen_fr_have_review_entries():
    report = (DOCS / "RELEASE-BACKFILL.md").read_text()
    assert [int(i) for i in re.findall(r"^\| ([1-9][0-9]?) ", report, re.M)] == list(range(3, 28))
    assert re.findall(r"^\| (00[1-8]) ", report, re.M) == [f"{i:03d}" for i in range(1, 9)]
    ids = re.findall(r"^\| (FR-[A-Z]+-\d+) \|", PRD.read_text(), re.M)
    with (DOCS / "FR-AC-CANDIDATES.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    assert [row["冻结版FR"] for row in rows] == ids
    assert len({row["候选验收ID"] for row in rows}) == len(ids)
    for row in rows:
        assert None not in row and all(row.values())
        assert (ROOT / row["已有证据或验收入口"]).is_file()
