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


@pytest.mark.parametrize("has_fast", [True, False])
def test_warm_matcher_timing_uses_only_distinct_correct_fast_results(tmp_path, monkeypatch, capsys, has_fast):
    from collections import Counter
    from types import SimpleNamespace
    from tools import measure_fast_intent

    (tmp_path / "tests" / "fixtures").mkdir(parents=True)
    (tmp_path / "tests" / "fixtures" / "intent_cases.json").write_text(json.dumps([{
        "intent": "synthetic_intent",
        "positives": [{"text": value} for value in (
            "fixture-fast", "fixture-fast", "fixture-escalate", "fixture-wrong", "fixture-unmatched",
        )],
    }]), encoding="utf-8")
    outcomes = {
        "fixture-fast": SimpleNamespace(intent="synthetic_intent", path="fast" if has_fast else "escalate"),
        "fixture-escalate": SimpleNamespace(intent="synthetic_intent", path="escalate"),
        "fixture-wrong": SimpleNamespace(intent="other_intent", path="fast"),
        "fixture-unmatched": None,
    }
    synthetic_durations = dict(zip(outcomes, (200_000, 20_000_000, 30_000_000, 40_000_000)))
    calls = Counter()
    clock = 0

    def match(text):
        nonlocal clock
        calls[text] += 1
        clock += 100_000_000 if calls[text] == 1 else synthetic_durations[text]
        return outcomes[text]

    monkeypatch.setattr(measure_fast_intent, "ROOT", tmp_path)
    monkeypatch.setattr(measure_fast_intent, "match_intent", match)
    monkeypatch.setattr(measure_fast_intent, "perf_counter_ns", lambda: clock)
    if has_fast:
        measure_fast_intent.main()
        result = json.loads(capsys.readouterr().out)
        assert result["positive_rows"] == 5
        assert result["distinct_texts"] == 4
        assert result["outcomes"] == {"fast": 1, "escalate": 1, "wrong_intent": 1, "no_match": 1}
        assert result["fast_distinct"] == 1
        assert result["p50_ms"] == result["p95_ms"] == 0.2
    else:
        with pytest.raises(RuntimeError, match="No correct fast matches"):
            measure_fast_intent.main()
        assert capsys.readouterr().out == ""
    assert calls == {text: 2 for text in outcomes}
