#!/usr/bin/env python3
"""根据冻结参数工作表生成单条产品负责人裁决弹窗正文。"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "docs" / "FROZEN-PARAMETERS.csv"
SECTION_LABELS = (
    "【条目】",
    "【为什么要你本人做】",
    "【风险与影响】",
    "【前置检查】",
    "【操作步骤】",
    "【预期结果】",
    "【失败判定】",
    "【回滚方法】",
    "【证据采集】",
)


def load_parameter(parameter_id: str) -> dict[str, str]:
    with WORKBOOK.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        for row in rows:
            if row.get("编号") == parameter_id:
                return {key: value or "" for key, value in row.items()}
    raise ValueError(f"工作表中找不到 {parameter_id}")


def render(row: dict[str, str]) -> str:
    parameter_id = row["编号"]
    name = row["名称"]
    frozen = row["冻结值"]
    draft = row["草案值（仅参考，禁止当冻结值）"]
    frozen_source = row["冻结来源文档与节"]
    draft_source = row["草案来源文档与节"]
    evidence = row["数据文件"]
    sample_count = row["样本数"]
    captured = row["采集时间（Asia/Shanghai）"]
    open_items = row["未关闭项"]
    return f"""【条目】T91 / 冻结参数 {parameter_id}：{name}
【为什么要你本人做】冻结版 PRD §13/相关章节仍有未确认字段；只有产品负责人能提交正式冻结决定。草案数值、旧报告或代码常量都不能冒充冻结值。
【风险与影响】冻结该项会影响相关验收、NFR/S 场景或 Release Gate。你可提供有来源的冻结值、明确“待确认/不适用”并说明理由，或点“跳过并记录”；本次不代替其他五个角色签字。
【前置检查】冻结工作表当前记录：冻结值={frozen}；草案参考值={draft}；冻结来源={frozen_source}；草案来源={draft_source}；数据文件={evidence}；样本数={sample_count}；采集时间={captured}；未关闭项={open_items}。草案参考值与冻结值始终分栏显示。
【操作步骤】请在“其他意见”中提交以下任一内容：①确切冻结值及权威来源/章节；若实测还需数据文件、样本数、采集时间；②写“待确认”并说明尚缺材料；③若不适用，说明理由；④写“跳过”。确认前请勿在签字栏代填其他角色姓名或签名。
【预期结果】系统只保存你的原始决定和意见；只有来源可复核且字段完整的值才会由后续受控文档更新录入冻结值列。无依据、未说明的不适用或空白保持待确认；草案参考值不转为冻结值。
【失败判定】来源无法定位、数值来自草案/推测、实测字段缺少数据文件或样本数、把本人意见当作六方签字、记录写入失败，均不通过并保持该参数待确认。
【回滚方法】弹窗本身不修改 PRD 或工作表；如发现误填，使用带新时间的更正记录并恢复待确认，不覆盖历史答复。
【证据采集】自动保存本条弹窗 JSON/TXT、操作人和 Asia/Shanghai 时间；来源页、数据文件和签字证据由产品负责人提供并核验后再引用。"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parameter_id", help="F-00 至 F-36 中的编号")
    parser.add_argument("--output", type=Path, help="可选：把正文写入指定文件")
    args = parser.parse_args()
    try:
        body = render(load_parameter(args.parameter_id)) + "\n"
        if args.output:
            args.output.expanduser().write_text(body, encoding="utf-8")
        else:
            sys.stdout.write(body)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
