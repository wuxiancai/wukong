import pytest
from tools.check_release_latency_samples import summarize


def row(i, **overrides):
    return {"metric": "first_sound", "configuration": "local-fast", "sample_id": str(i),
            "outcome": "ok", "elapsed_ms": str(i), **overrides}


def test_no_pooling_other_configs_or_failed_turns():
    rows = [row(i) for i in range(1, 100)]
    rows.extend([row(100, outcome="failed", elapsed_ms=""), row(101, configuration="slow")])
    assert summarize(rows, "first_sound", "local-fast") == {
        "n": 99, "failed": 1, "sample_gate_met": False, "p50_ms": None, "p95_ms": None,
    }


def test_percentiles_with_enough_unique_records():
    result = summarize([row(i) for i in range(1, 101)], "first_sound", "local-fast")
    assert result["sample_gate_met"] and result["p50_ms"] == 50.5 and result["p95_ms"] == 95


@pytest.mark.parametrize("rows", [[row(1), row(1)], [row(1, elapsed_ms="nan")], [row(1, outcome="unsure")]])
def test_reject_bad_records(rows):
    with pytest.raises(ValueError):
        summarize(rows, "first_sound", "local-fast")
