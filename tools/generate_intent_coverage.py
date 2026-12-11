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
TOP50_INTENT_COUNT = 50
EXECUTION_LABELS = {
    "existing": "已接入现有执行",
    "partial_existing": "部分执行已接入",
    "existing_waiting_gui": "已实现，等待 GUI 真实验收",
    "recognized_only": "仅识别，不执行",
}


def parse_official_examples(markdown: str) -> dict[str, list[str]]:
    sections = re.split(r"(?m)^### \d+ `([^`]+)`.*$", markdown)
    official_examples: dict[str, list[str]] = {}
    for index in range(1, len(sections), 2):
        intent = sections[index]
        if intent in official_examples:
            raise ValueError(f"文档意图重复：{intent}")
        body = sections[index + 1].split("\n## ", 1)[0]
        phrases = []
        for line in body.splitlines():
            stripped = line.strip()
            if stripped.startswith('- "'):
                phrases.append(stripped[3:].rsplit('"', 1)[0])
        official_examples[intent] = phrases
    return official_examples


def collect_path_metrics(
    cases: list[dict[str, object]],
    official_examples: dict[str, list[str]],
) -> dict[str, dict[str, int]]:
    fixture = {
        "positive": 0,
        "fast": 0,
        "escalate": 0,
        "no_match": 0,
        "wrong_intent": 0,
        "negative": 0,
        "negative_any_match": 0,
        "negative_fast": 0,
    }
    for case in cases:
        expected_intent = str(case["intent"])
        for item in case["positives"]:
            fixture["positive"] += 1
            match = match_intent(item["text"])
            if match is None:
                fixture["no_match"] += 1
            elif match.intent != expected_intent:
                fixture["wrong_intent"] += 1
            elif match.path == "fast":
                fixture["fast"] += 1
            else:
                fixture["escalate"] += 1
        for item in case["negatives"]:
            fixture["negative"] += 1
            match = match_intent(item["text"], item.get("context"))
            if match is not None:
                fixture["negative_any_match"] += 1
                if match.path == "fast":
                    fixture["negative_fast"] += 1

    official = {
        "positive": 0,
        "fast": 0,
        "escalate": 0,
        "no_match": 0,
        "wrong_intent": 0,
    }
    for expected_intent, utterances in official_examples.items():
        for utterance in utterances:
            official["positive"] += 1
            match = match_intent(utterance)
            if match is None:
                official["no_match"] += 1
            elif match.intent != expected_intent:
                official["wrong_intent"] += 1
            elif match.path == "fast":
                official["fast"] += 1
            else:
                official["escalate"] += 1
    return {"fixture": fixture, "official": official}


def slots_match(actual: dict[str, object], expected: dict[str, object]) -> bool:
    return all(actual.get(key) == value for key, value in expected.items())


def main() -> None:
    case_list = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    cases = {}
    for case in case_list:
        intent = case["intent"]
        if intent in cases:
            raise ValueError(f"测试意图重复：{intent}")
        cases[intent] = case
    total_positive = sum(len(case["positives"]) for case in cases.values())
    total_negative = sum(len(case["negatives"]) for case in cases.values())
    official_examples = parse_official_examples(
        TOP50_PATH.read_text(encoding="utf-8")
    )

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
    path_metrics = collect_path_metrics(case_list, official_examples)
    fixture_path = path_metrics["fixture"]
    official_path = path_metrics["official"]
    fixture_fast_pct = fixture_path["fast"] / fixture_path["positive"] * 100
    official_fast_pct = official_path["fast"] / official_path["positive"] * 100
    negative_fast_pct = (
        fixture_path["negative_fast"] / fixture_path["negative"] * 100
        if fixture_path["negative"]
        else 0.0
    )

    lines = [
        "# Top 50 意图覆盖报告",
        "",
        f"生成时间：{generated_at}（Asia/Shanghai）",
        "",
        "## 范围",
        "",
        (
            "- 本报告覆盖 `docs/Top 50 意图清单.md` 的全部 50 项意图，"
            f"并包含 {len(INTENT_CATALOG) - TOP50_INTENT_COUNT} 项冻结版补充意图。"
        ),
        "- 实现范围是归一化、护栏、意图匹配、槽位、风险与路径识别，不因识别直接执行系统操作。",
        "- `80 条规则` 缺失或仅有部分的意图，按 Top 50 示例补充“仅识别、不执行”规则，并在“规则来源”列标明。",
        "- 既有音量、状态、朗读、应用和文件等执行入口保持原逻辑；未接入执行的意图只返回安全识别提示。",
        "",
        "## 汇总",
        "",
        (
            f"- Top 50 意图：{TOP50_INTENT_COUNT}/{TOP50_INTENT_COUNT}；"
            f"补充意图：{len(INTENT_CATALOG) - TOP50_INTENT_COUNT}；"
            f"回归 fixture：{len(cases)}"
        ),
        f"- 正例：{total_positive}",
        f"- 负例：{total_negative}",
        f"- 测试样本合计：{total_positive + total_negative}",
        "- 每条意图：正例 ≥2；陈述、疑问、否定负例各 ≥2。",
        f"- Top 50 文档示例：{official_correct}/{official_total} 命中预期意图。",
        "",
        "## 快路径基线",
        "",
        f"- Fixture 正例：{fixture_path['positive']}；fast {fixture_path['fast']}；"
        f"escalate {fixture_path['escalate']}；快路径占比 {fixture_fast_pct:.1f}%。",
        f"- Top 50 文档示例：{official_path['positive']}；fast {official_path['fast']}；"
        f"escalate {official_path['escalate']}；快路径占比 {official_fast_pct:.1f}%。",
        f"- Fixture 负例：{fixture_path['negative']}；任何意图命中 "
        f"{fixture_path['negative_any_match']}；fast 命中 {fixture_path['negative_fast']}"
        f"（{negative_fast_pct:.2f}%）。",
        (
            "- 该 corpus 按 Top 50 意图均衡取样并加入冻结版补充意图，"
            "不代表真实用户请求分布；0 个 fixture 误触发不等于线上误触发率为 0。"
        ),
        "- 冻结版 `⟨F-20⟩` 快路径阈值和 `⟨F-28⟩` 负样本规模尚未回填，本报告只建立可复现测量基线。",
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
            ".venv/bin/python -m pytest tests/test_intent_coverage_report.py -q",
            ".venv/bin/python -m pytest -q",
            ".venv/bin/python tools/generate_intent_coverage.py",
            "```",
            "",
            (
                f"预期：{len(INTENT_CATALOG)} 项均有 2 个正例和 6 个负例；"
                "完整回归全绿；本文件由脚本重新生成且内容一致。"
            ),
        ]
    )
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
