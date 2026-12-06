import json
from pathlib import Path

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
        "positive": 100,
        "fast": 71,
        "escalate": 29,
        "no_match": 0,
        "wrong_intent": 0,
        "negative": 300,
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
