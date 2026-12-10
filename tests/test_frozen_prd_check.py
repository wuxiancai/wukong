from __future__ import annotations

import csv
import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest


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
        if row[0] == "F-03":
            assert row[3] == parameter["冻结值"] == "不适用（不设最低数量）"
            assert row[8] == "产品负责人；具体需求独立验收"
            assert parameter["未关闭项"] == "无（不取消具体需求的独立验收）"
        elif row[0] == "F-07":
            assert row[3] == parameter["冻结值"] == "P1/P2 并列主打；P4 次要；P3 无障碍贯穿"
            assert row[8] == "产品负责人；整版签署仍见 §0.2"
            assert parameter["未关闭项"] == "无（用户优先级已确认；整版签署另行）"
            assert parameter["数据文件"] == "docs/TASKS.md#t416"
        elif row[0] == "F-11":
            assert row[3] == parameter["冻结值"] == "沿用 §3.3 既有不承诺范围，不新增排除；未列能力不自动支持"
            assert row[8] == "产品负责人；整版签署仍见 §0.2"
            assert parameter["未关闭项"] == "无（不承诺范围已确认；整版签署另行）"
        else:
            assert row[8] == "待确认；" + parameter["未关闭项"]

    personas = frozen.split("### 2.1 ", 1)[1].split("### 2.2 ", 1)[0]
    assert "| P1 开发者/技术人 | 并列主打 |" in personas
    assert "| P2 知识工作者 | 并列主打 |" in personas
    assert "| P3 无障碍需求用户 | 设计约束贯穿 | 不作为独立功能，但 NFR 无障碍项必达 |" in personas
    assert "| P4 效率爱好者 | 次要 | 延续现有快捷指令与语音别名，不据此新增通用扩展平台。 |" in personas
    assert "⟨F-07⟩" not in personas

    layers = frozen.split("### 5.1 ", 1)[1].split("### 5.2 ", 1)[0]
    assert "| L8 | MCP 第三方工具 | 首版不支持，不开发或预留接口，不启用客户端、SDK 或外部工具 | — | 仅在本文注明未来可另行评估，不承诺版本或发布日期；现有快捷指令与语音别名不变。 |" in layers
    assert layers.count("⟨F-17⟩") == 8
    assert "| L6 | 多步编排 | ⟨F-17⟩ | 5 | 步数上限 ⟨F-17⟩ |" in layers
    assert workbook["F-17"]["冻结值"] == "部分：L8 首版不支持，仅文档注明未来可另行评估；L1–L7 及编排步数上限待正式确认"
    assert workbook["F-17"]["未关闭项"] == "缺 L1–L7 正式范围及编排步数上限"

    system = frozen.split("### 3.2 ", 1)[1].split("### 3.3 ", 1)[0]
    paths = {row.split("|")[1].strip(): row for row in system.splitlines() if row.startswith("| ")}
    assert {name for name, row in paths.items() if "⟨F-10⟩" in row} == {"锁屏/睡眠", "媒体控制"}
    assert "关闭超时不宣称成功" in paths["专注模式"]
    assert "读不到网络名称或无法确认状态时如实提示" in paths["Wi-Fi"]
    assert "不支持（永久排除）" in paths["键盘背光"]
    assert "不执行蓝牙写入控制" in paths["蓝牙"]
    assert "本机 IP 取决于可用接口和地址" in paths["状态查询"]

    exclusions = frozen.split("### 3.3 ", 1)[1].split("### 3.4 ", 1)[0]
    assert "首版沿用本节既有不承诺范围，不新增排除。未列出的能力不因此获得支持；正式承诺以 §3.1、§3.2 与 §5 为准，§7 安全要求保持。" in exclusions
    assert [line.split("|")[1].strip() for line in exclusions.splitlines() if line.startswith("| NS-")] == ["NS-01", "NS-02"]
    assert len([line for line in exclusions.splitlines() if line.startswith("- ")]) == 7
    channels = frozen.split("### 3.4 ", 1)[1].split("## 4.", 1)[0]
    assert channels.count("⟨F-12⟩") == 4

    assert "| OBJ-05 | 能力边界清晰 | 承诺支持 App = ⟨F-04⟩ 个 | SP-08 |" in frozen
    assert "承诺范围实际通过后，每个唯一 App 计一次" in frozen
    app_support = frozen.split("### 3.1 ", 1)[1].split("### 3.2 ", 1)[0]
    assert "⟨F-09⟩" in app_support
    assert "实际通过后的唯一 App 数" in workbook["F-04"]["未关闭项"]
    assert "与 F-04 同源" in workbook["F-09"]["未关闭项"]
    assert "ADR-001–008" in rows[-1][5]
    assert "每路径 9（历史，不足 100）" == rows[19][6]


@pytest.mark.parametrize(
    ("support", "expected", "field_status", "closure_status", "s9_passes"),
    [
        ("支持：已配置的本机夜览", "断网时夜览开／关实际生效；依赖网络的操作明确提示不可用，不得报告成功。", "PASSED", "PASSED", True),
        ("⟨F-08⟩", "⟨F-08⟩", "PASSED", "PASSED", False),
        ("支持：已配置的本机夜览", "⟨F-08⟩", "PASSED", "PASSED", False),
        ("支持：Safari 启动", "打开 Safari。", "PASSED", "PASSED", False),
        ("支持：已配置的本机夜览", "断网时夜览开／关实际生效；依赖网络的操作明确提示不可用，不得报告成功。", "WAITING_USER", "PASSED", False),
        ("支持：已配置的本机夜览", "断网时夜览开／关实际生效；依赖网络的操作明确提示不可用，不得报告成功。", "PASSED", "MISSING", False),
    ],
)
def test_frozen_prd_s9_requires_matching_scope_and_field_evidence(
    tmp_path, monkeypatch, support, expected, field_status, closure_status, s9_passes
) -> None:
    spec = importlib.util.spec_from_file_location("check_frozen_prd", ROOT / "scripts/check_frozen_prd.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)

    frozen = tmp_path / "frozen.md"
    original = checker.FROZEN_PRD.read_text()
    s9_row = next(line for line in original.splitlines() if line.startswith("| S9 |"))
    frozen.write_text(original.replace(s9_row, f"| S9 | 离线基础操作 | {support} | {expected} | AC-S9 |"))
    monkeypatch.setattr(checker, "FROZEN_PRD", frozen)
    statuses = [("T404", field_status), ("T413", closure_status)]
    tasks = tmp_path / "tasks.md"
    tasks.write_text("".join(f"### {key} fixture\n- 状态：{status}\n" for key, status in statuses if status != "MISSING"))
    monkeypatch.setattr(checker, "TASKS", tasks)

    lines, released = checker.check()
    s9 = next(line for line in lines if "S9 离线基础操作｜" in line)
    assert s9.startswith("🟩" if s9_passes else "🟥")
    assert any(line.startswith("🟥 S2 ") for line in lines)
    assert not released


@pytest.mark.parametrize(
    ("scope", "expectation", "status", "accepted"),
    [
        ("支持：同一显示器上两个已运行 App，各仅一个可操作普通窗口",
         "两个点名窗口分别位于同一显示器的左右区域且不重叠；失败如实提示，部分成功时说明已完成部分。",
         "PASSED", True),
        ("支持：跨显示器窗口", "两个窗口左右并排。", "PASSED", False),
        ("支持：同一显示器上两个已运行 App，各仅一个可操作普通窗口",
         "⟨F-08⟩", "PASSED", False),
        ("支持：同一显示器上两个已运行 App，各仅一个可操作普通窗口",
         "两个点名窗口分别位于同一显示器的左右区域且不重叠；失败如实提示，部分成功时说明已完成部分。",
         "WAITING_USER", False),
        ("支持：同一显示器上两个已运行 App，各仅一个可操作普通窗口",
         "两个点名窗口分别位于同一显示器的左右区域且不重叠；失败如实提示，部分成功时说明已完成部分。",
         None, False),
    ],
    ids=["accepted", "broader-scope", "unapproved-expectation", "waiting", "missing"],
)
def test_frozen_prd_s2_requires_exact_scope_and_field_acceptance(
    tmp_path, monkeypatch, scope, expectation, status, accepted
) -> None:
    spec = importlib.util.spec_from_file_location("check_frozen_prd", ROOT / "scripts/check_frozen_prd.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)

    frozen = tmp_path / "frozen.md"
    original = checker.FROZEN_PRD.read_text()
    s2_row = next(line for line in original.splitlines() if line.startswith("| S2 |"))
    frozen.write_text(original.replace(s2_row, f"| S2 | 窗口左右分屏 | {scope} | {expectation} | AC-S2 |"))
    monkeypatch.setattr(checker, "FROZEN_PRD", frozen)
    tasks = tmp_path / "tasks.md"
    tasks.write_text(f"### T414 fixture\n- 状态：{status}\n" if status is not None else "")
    monkeypatch.setattr(checker, "TASKS", tasks)

    lines, released = checker.check()
    s2 = next(line for line in lines if "S2 窗口左右分屏｜" in line)
    assert s2.startswith("🟩" if accepted else "🟥")
    assert not released


@pytest.mark.parametrize(
    ("wake_in_release", "decision", "excluded"),
    [(False, "PASSED", True), (True, "PASSED", False),
     (False, "WAITING_USER", False), (False, None, False)],
)
def test_wake_nfr_not_applicable_only_for_confirmed_v1_exclusion(
    tmp_path, monkeypatch, wake_in_release, decision, excluded,
) -> None:
    spec = importlib.util.spec_from_file_location("check_frozen_prd", ROOT / "scripts/check_frozen_prd.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    source = checker.FROZEN_PRD.read_text()
    wake_row = next(line for line in source.splitlines() if line.startswith("| FR-TRG-02 |"))
    assert "不纳入" in wake_row
    if wake_in_release:
        source = source.replace(wake_row, "| FR-TRG-02 | 唤醒词 | 纳入 | 是 | 待配置 |")
    frozen = tmp_path / "frozen.md"
    frozen.write_text(source)
    monkeypatch.setattr(checker, "FROZEN_PRD", frozen)
    tasks = tmp_path / "tasks.md"
    tasks.write_text(f"### T439 fixture\n- 状态：{decision}\n" if decision else "")
    monkeypatch.setattr(checker, "TASKS", tasks)

    lines, released = checker.check()
    for identifier in ("NFR-01", "NFR-02", "NFR-15"):
        line = next(line for line in lines if f"{identifier} " in line and "冻结值" in line)
        assert line.startswith("⬜" if excluded else "🟥")
        assert ("范围裁决，非实测通过" in line) is excluded
    assert any(line.startswith("🟥 NFR-14 ") for line in lines)
    assert len([line for line in lines if line.startswith("⬜ NFR-")]) == (3 if excluded else 0)
    assert not released
