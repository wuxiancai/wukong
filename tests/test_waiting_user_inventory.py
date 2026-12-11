import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def task_ids_with_status(tasks_text: str, status: str) -> set[str]:
    task_ids: set[str] = set()
    for block in re.split(r'(?=<a id="t\d+"></a>)', tasks_text):
        task_match = re.search(r'<a id="t(\d+)"></a>', block)
        if task_match and f"- 状态：{status}" in block:
            task_ids.add(f"T{task_match.group(1)}")
    return task_ids


def inventory_task_ids(waiting_text: str) -> set[str]:
    task_ids: set[str] = set()
    for line in waiting_text.splitlines():
        if not line.startswith("|"):
            continue
        first_cell = line.strip().strip("|").split("|")[0]
        task_ids.update(f"T{number}" for number in re.findall(r"\bT(\d+)\b", first_cell))
    return task_ids


def test_waiting_inventory_matches_task_ledger():
    tasks_text = (ROOT / "docs" / "TASKS.md").read_text(encoding="utf-8")
    waiting_text = (ROOT / "docs" / "WAITING_USER.md").read_text(encoding="utf-8")

    ledger_ids = task_ids_with_status(tasks_text, "WAITING_USER")
    inventory_ids = inventory_task_ids(waiting_text)

    assert not ledger_ids - inventory_ids, (
        "WAITING_USER.md 漏掉任务台账中的等待项："
        + "、".join(sorted(ledger_ids - inventory_ids))
    )
    assert not inventory_ids - ledger_ids, (
        "WAITING_USER.md 保留了非 WAITING_USER 任务："
        + "、".join(sorted(inventory_ids - ledger_ids))
    )
