import json
from pathlib import Path

import pytest

from tools.generate_intent_coverage import (
    FIXTURE_PATH,
    TOP50_PATH,
    collect_path_metrics,
    parse_official_examples,
)


def test_coverage_report_counts_fast_escalate_and_negative_matches() -> None:
    cases = json.loads(Path(FIXTURE_PATH).read_text(encoding="utf-8"))
    official = parse_official_examples(
        Path(TOP50_PATH).read_text(encoding="utf-8")
    )

    metrics = collect_path_metrics(cases, official)

    assert metrics["fixture"] == {
        "positive": 108,
        "fast": 79,
        "escalate": 29,
        "no_match": 0,
        "wrong_intent": 0,
        "negative": 324,
        "negative_any_match": 0,
        "negative_fast": 0,
    }
    assert metrics["official"] == {
        "positive": 254,
        "fast": 180,
        "escalate": 74,
        "no_match": 0,
        "wrong_intent": 0,
    }

def test_duplicate_official_intent_does_not_hide_examples() -> None:
    document = (
        '### 1 `sys.status.query`\n- "合成第一句"\n'
        '### 2 `sys.status.query`\n- "合成第二句"\n'
    )
    with pytest.raises(ValueError, match="文档意图重复"):
        parse_official_examples(document)


@pytest.mark.parametrize("duplicate", [False, True])
def test_generator_keeps_distinct_phrases_but_rejects_duplicate_fixture_groups(tmp_path, monkeypatch, duplicate) -> None:
    from tools import generate_intent_coverage as coverage

    fixture = tmp_path / "synthetic-fixture.json"
    document = tmp_path / "synthetic-examples.md"
    report = tmp_path / "synthetic-report.md"
    asset = {
        "intent": "sys.status.query",
        "positives": [{"text": "现在几点"}, {"text": "今天几号"}],
        "negatives": [],
    }
    fixture.write_text(json.dumps([asset, asset] if duplicate else [asset], ensure_ascii=False),
                       encoding="utf-8")
    document.write_text('### 1 `sys.status.query`\n- "现在几点"\n- "今天几号"\n', encoding="utf-8")
    report.write_text("此前有效报告\n", encoding="utf-8")
    monkeypatch.setattr(coverage, "FIXTURE_PATH", fixture)
    monkeypatch.setattr(coverage, "TOP50_PATH", document)
    monkeypatch.setattr(coverage, "REPORT_PATH", report)
    monkeypatch.setattr(coverage, "INTENT_CATALOG", {
        "sys.status.query": coverage.INTENT_CATALOG["sys.status.query"],
    })
    if duplicate:
        with pytest.raises(ValueError, match="测试意图重复"):
            coverage.main()
        assert report.read_text(encoding="utf-8") == "此前有效报告\n"
    else:
        coverage.main()
        text = report.read_text(encoding="utf-8")
        assert "- 正例：2" in text and "- Top 50 文档示例：2/2" in text
        assert "- Fixture 正例：2" in text
