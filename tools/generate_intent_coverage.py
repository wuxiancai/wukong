"""从意图目录和回归 fixture 生成 Top 50 覆盖报告。"""

from datetime import datetime
import json
from pathlib import Path
import re
import sys


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from intent_matcher import INTENT_CATALOG, match_intent  # noqa: E402


FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "intent_cases.json"
TOP50_PATH = PROJECT_ROOT / "docs" / "Top 50 意图清单.md"
REPORT_PATH = PROJECT_ROOT / "reports" / "coverage.md"
EXECUTION_LABELS = {
    "existing": "已接入现有执行",
    "partial_existing": "部分执行已接入",
    "existing_waiting_gui": "已实现，等待 GUI 真实验收",
    "recognized_only": "仅识别，不执行",
}


def slots_match(actual: dict[str, object], expected: dict[str, object]) -> bool:
    return all(actual.get(key) == value for key, value in expected.items())


def main() -> None:
    cases = {
        case["intent"]: case
        for case in json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    }
    total_positive = sum(len(case["positives"]) for case in cases.values())
    total_negative = sum(len(case["negatives"]) for case in cases.values())
    markdown = TOP50_PATH.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^### \d+ `([^`]+)`.*$", markdown)
    official_examples: dict[str, list[str]] = {}
    for index in range(1, len(sections), 2):
        intent = sections[index]
        body = sections[index + 1].split("\n## ", 1)[0]
        phrases = []
        for line in body.splitlines():
            stripped = line.strip()
            if stripped.startswith('- "'):
                phrases.append(stripped[3:].rsplit('"', 1)[0])
        official_examples[intent] = phrases

    official_total = sum(len(items) for items in official_examples.values())
    official_correct = 0
    coverage_by_intent: dict[str, bool] = {}
    for intent, meta in INTENT_CATALOG.items():
        case = cases[intent]
        positives_ok = all(
            (match := match_intent(item["text"])) is not None
            and match.intent == intent
            and slots_match(match.slots, item.get("slots", {}))
            for item in case["positives"]
        )
        negatives_ok = all(
            match_intent(
                item["text"],
                item.get("context"),
            )
            is None
            for item in case["negatives"]
        )
        official_ok = True
        for utterance in official_examples.get(intent, []):
            match = match_intent(utterance)
            if match is not None and match.intent == intent:
                official_correct += 1
            else:
                official_ok = False
        coverage_by_intent[intent] = (
            len(case["positives"]) >= 2
            and sum(item["kind"] == "statement" for item in case["negatives"]) >= 2
            and sum(item["kind"] == "question" for item in case["negatives"]) >= 2
            and sum(item["kind"] == "negation" for item in case["negatives"]) >= 2
            and positives_ok
            and negatives_ok
            and official_ok
        )
    generated_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")

    lines = [
        "# Top 50 意图覆盖报告",
        "",
        f"生成时间：{generated_at}（Asia/Shanghai）",
        "",
        "## 范围",
        "",
        "- 本报告覆盖 `docs/Top 50 意图清单.md` 的全部 50 项意图。",
        "- 实现范围是归一化、护栏、意图匹配、槽位、风险与路径识别，不因识别直接执行系统操作。",
        "- `80 条规则` 缺失或仅有部分的意图，按 Top 50 示例补充“仅识别、不执行”规则，并在“规则来源”列标明。",
        "- 既有音量、状态、朗读、应用和文件等执行入口保持原逻辑；未接入执行的意图只返回安全识别提示。",
        "",
        "## 汇总",
        "",
        f"- 意图：{len(cases)}/50",
        f"- 正例：{total_positive}",
        f"- 负例：{total_negative}",
        f"- 测试样本合计：{total_positive + total_negative}",
        "- 每条意图：正例 ≥2；陈述、疑问、否定负例各 ≥2。",
        f"- Top 50 文档示例：{official_correct}/{official_total} 命中预期意图。",
        "",
        "## 明细",
        "",
        "| 序号 | 层级 | 意图 | 名称 | 识别状态 | 执行状态 | 规则来源 | 文档示例 | 正例 | 负例 | 合计 |",
        "| ---: | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]

    for intent, meta in sorted(
        INTENT_CATALOG.items(),
        key=lambda item: item[1].number,
    ):
        case = cases[intent]
        positive = len(case["positives"])
        negative = len(case["negatives"])
        recognition_status = (
            "COMPLETE" if coverage_by_intent[intent] else "INCOMPLETE"
        )
        lines.append(
            f"| {meta.number:02d} | {meta.layer} | `{intent}` | {meta.name} | "
            f"{recognition_status} | {EXECUTION_LABELS[meta.execution_status]} | "
            f"{meta.rule_source} | {len(official_examples.get(intent, []))} | "
            f"{positive} | {negative} | {positive + negative} |"
        )

    lines.extend(
        [
            "",
            "## 规则缺口",
            "",
            "- 80 条规则没有完整对应项：`text.rewrite.tone`、`text.rewrite.length`、`text.translate`、"
            "`text.format`、`window.layout_multi`、`app.menu_invoke`、`screen.qa`、"
            "`screen.translate`、`agent.multi_action`、`agent.cross_app_transfer`、"
            "`file.organize`、`file.trash`。",
            "- 仅在部分槽位上存在 80 条规则：`text.read_aloud`、`browser.search`、"
            "`screen.extract`、`file.find`、`file.open`。",
            "- 上述缺口已按 Top 50 示例补充识别规则；未因此获得系统执行授权。",
            "",
            "## 验证",
            "",
            "```bash",
            ".venv/bin/python -m pytest tests/test_intent_matcher.py -q",
            ".venv/bin/python -m pytest -q",
            ".venv/bin/python tools/generate_intent_coverage.py",
            "```",
            "",
            "预期：50 项均有 2 个正例和 6 个负例；完整回归全绿；本文件由脚本重新生成且内容一致。",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
