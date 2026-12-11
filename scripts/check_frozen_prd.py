#!/usr/bin/env python3
"""Read-only checker for the frozen PRD §15 and its release blockers."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
FROZEN_PRD = ROOT / "docs" / "macOS语音智能体 PRD 冻结版.md"
TASKS = ROOT / "docs" / "TASKS.md"
WORKBOOK = ROOT / "docs" / "FROZEN-PARAMETERS.csv"


def section(text: str, heading: str, next_heading: str) -> str:
    start = text.index(heading)
    end = text.index(next_heading, start)
    return text[start:end]


def task_statuses(text: str) -> dict[str, str]:
    results: dict[str, str] = {}
    headers = list(re.finditer(r"^### T(\d+)\b.*$", text, re.MULTILINE))
    for index, header in enumerate(headers):
        end = headers[index + 1].start() if index + 1 < len(headers) else len(text)
        record = text[header.end() : end]
        match = re.search(r"^- 状态：([^\n]+)", record, re.MULTILINE)
        if match:
            results[f"T{header.group(1)}"] = match.group(1).split("（", 1)[0].strip()
    return results


def markdown_table_rows(text: str, prefix: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        if not line.startswith("| " + prefix):
            continue
        rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


def check() -> tuple[list[str], bool]:
    frozen = FROZEN_PRD.read_text()
    tasks = TASKS.read_text()
    parameters = section(frozen, "## 13.", "## 14.")
    self_check = section(frozen, "## 15.", "## 16.")
    statuses = task_statuses(tasks)
    output: list[str] = [
        "冻结版 PRD §15 自检（只读；不改门槛、不把草案值算作冻结值）",
        ""
    ]
    passed = True

    checklist = re.findall(r"^- \[([ xX])\] (.+)$", self_check, re.MULTILINE)
    output.append(f"§15 核对项：{len(checklist)} 项")
    for mark, label in checklist:
        checked = mark.lower() == "x"
        passed &= checked
        output.append(f"{'🟩' if checked else '🟥'} {'已勾选' if checked else '未满足'}：{label}")

    rows = markdown_table_rows(parameters, "F-")
    frozen_ids = {row[0] for row in rows}
    expected_ids = {f"F-{number:02d}" for number in range(36)}
    ids_complete = expected_ids.issubset(frozen_ids)
    output.append(
        f"{'🟩' if ids_complete else '🟥'} §13 参数行：发现 {len(frozen_ids)} 行；"
        f"F-00–F-35 {'齐全' if ids_complete else '缺少 ' + ', '.join(sorted(expected_ids - frozen_ids))}。"
    )
    passed &= ids_complete
    f36_in_section13 = "F-36" in frozen_ids
    output.append(
        f"{'🟩' if f36_in_section13 else '🟥'} §13 的 F-36 行："
        + ("存在" if f36_in_section13 else "缺失；冻结版 §14 仍用 F-36 标注 ADR 状态/结论")
    )
    passed &= f36_in_section13

    placeholders = re.findall(r"⟨F-\d+⟩", frozen)
    no_placeholders = not placeholders
    output.append(
        f"{'🟩' if no_placeholders else '🟥'} 冻结版占位符：{len(placeholders)} 个；"
        "不得用草案同编号替代。"
    )
    passed &= no_placeholders

    try:
        with WORKBOOK.open(encoding="utf-8-sig", newline="") as source:
            workbook_rows = list(csv.DictReader(source))
    except (OSError, csv.Error):
        workbook_rows = []
    workbook_ids = [row.get("编号", "") for row in workbook_rows]
    workbook_complete = workbook_ids == [f"F-{number:02d}" for number in range(37)]
    output.append(
        f"{'🟩' if workbook_complete else '🟥'} 回填工作表：{len(workbook_rows)} 行，"
        f"F-00–F-36 {'齐全' if workbook_complete else '不完整'}；"
        "冻结值/签字未获来源前仍标待确认。"
    )
    passed &= workbook_complete

    nfr_rows = markdown_table_rows(frozen, "NFR-")
    nfr_ids = [row[0] for row in nfr_rows]
    output.append(f"\nNFR 冻结门槛：找到 {len(nfr_rows)} 行；逐项显式列出")
    wake_word_excluded = (
        markdown_table_rows(frozen, "唤醒词是否进 v1") == [
            ["唤醒词是否进 v1", "否：首版不纳入唤醒词，后续独立评估", "ADR-007 / SP-04；产品决策"],
        ]
        and markdown_table_rows(frozen, "FR-TRG-02") == [
            ["FR-TRG-02", "唤醒词", "不纳入", "不适用", "不适用；后续独立评估"],
        ]
        and statuses.get("T439") == "PASSED"
    )
    for row in nfr_rows:
        identifier = row[0]
        name = row[1]
        value = row[2]
        if (
            wake_word_excluded
            and identifier in {"NFR-01", "NFR-02", "NFR-15"}
            and value == "不适用（首版不纳入唤醒词）"
        ):
            output.append(f"⬜ {identifier} {name}｜冻结值：{value}｜状态：范围裁决，非实测通过")
            continue
        has_placeholder = "⟨F-" in value
        output.append(
            f"🟥 {identifier} {name}｜冻结值：{value}｜草案值不代填｜状态："
            f"{'参数待确认' if has_placeholder else '仍需对应数据文件与验收证据'}"
        )
        passed = False
    nfr_complete = nfr_ids == [f"NFR-{number:02d}" for number in range(1, 21)]
    output.append(f"{'🟩' if nfr_complete else '🟥'} NFR 编号集合：{'NFR-01–20' if nfr_complete else '缺行或重复'}")
    passed &= nfr_complete

    scenarios = [
        row
        for row in markdown_table_rows(frozen, "S")
        if row and re.fullmatch(r"S\d+", row[0])
    ]
    scenario_ids = [row[0] for row in scenarios]
    scenario_complete = scenario_ids == [f"S{number}" for number in range(1, 11)]
    output.append(f"\nS 场景验收：{'S1–S10 均有登记' if scenario_complete else '登记不完整'}")
    for row in scenarios:
        sid, name = row[0], row[1]
        if sid == "S2":
            approved = row[2:] == [
                "支持：同一显示器上两个已运行 App，各仅一个可操作普通窗口",
                "两个点名窗口分别位于同一显示器的左右区域且不重叠；失败如实提示，部分成功时说明已完成部分。",
                "AC-S2",
            ]
            if approved and statuses.get("T414") == "PASSED":
                output.append(f"🟩 {sid} {name}｜仅两个已运行普通窗口同屏并排；真人与失败回执证据见 T414。")
            else:
                output.append(f"🟥 {sid} {name}｜尚缺匹配的批准范围或验收证据，见 T414。")
                passed = False
        elif sid == "S9":
            # These records only cover the approved, configured Night Shift case.
            approved = row[2:] == [
                "支持：已配置的本机夜览",
                "断网时夜览开／关实际生效；依赖网络的操作明确提示不可用，不得报告成功。",
                "AC-S9",
            ]
            verified = all(statuses.get(task) == "PASSED" for task in ("T404", "T413"))
            if approved and verified:
                output.append(f"🟩 {sid} {name}｜仅已配置本机夜览代表；断网真人与降级证据见 T404、T413。")
            else:
                output.append(f"🟥 {sid} {name}｜尚缺匹配的批准范围或验收证据，见 T404、T413。")
                passed = False
        elif sid == "S10":
            status = statuses.get("T92", "MISSING")
            output.append(
                f"🟥 {sid} {name}｜T92={status}；正式验收仍待闭合；已取得的分项证据见 TASKS.md。"
            )
            passed = False
        elif sid == "S8":
            status = ", ".join(f"T{number}={statuses.get(f'T{number}', 'MISSING')}" for number in (90, 91, 93))
            output.append(f"🟥 {sid} {name}｜{status}；并需解决冻结版 GUI-only 与 T90 已批准例外的版本冲突。")
            passed = False
        else:
            output.append(f"🟥 {sid} {name}｜冻结验收值与现场证据待产品负责人确认。")
            passed = False
    passed &= scenario_complete

    output.append("\nRelease Gate 阻塞关系（任务状态只读自 TASKS.md）")
    blockers = [
        ("T90", "S8 / FR-RISK-01/02", "实时语音 R3 锁屏、确认来源与锁屏后静默；当前公开锁屏探针未知"),
        ("T92", "S10 / FR-RISK-05/06", "锁屏持续运行与交互保护，正式边界见 RELEASE-GATE.md"),
        ("T93", "FR-RISK-08", "R2/R3 本地审计日志与敏感字段排除"),
        ("T105", "FR-SYS-04", "产品负责人已将 Wi-Fi 控制排除；冻结需求仍未满足，不可按此声明完整符合 PRD"),
        ("T111", "FR-PRIV-08", "供应商账户级不训练证据或产品负责人另选关闭云端问答"),
    ]
    for task_id, requirement, reason in blockers:
        status = statuses.get(task_id, "MISSING")
        cleared = status == "PASSED"
        output.append(
            f"{'🟩' if cleared else '🟥'} {task_id}={status}｜{requirement}｜{reason}"
        )
        passed &= cleared

    output.append("")
    output.append("结论：" + ("🟩 全部通过" if passed else "🟥 未通过；冻结版不得标记已冻结或宣称 Release Gate 通过"))
    return output, passed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="以 JSON 输出检查结果")
    args = parser.parse_args()
    lines, passed = check()
    if args.json:
        import json

        print(json.dumps({"passed": passed, "report": lines}, ensure_ascii=False, indent=2))
    else:
        print("\n".join(lines))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
