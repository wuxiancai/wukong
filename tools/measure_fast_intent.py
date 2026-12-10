"""Measure one warm production matcher call per distinct positive fixture text."""
from collections import Counter
import json
from math import ceil
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from intent_matcher import match_intent


def main():
    cases = json.loads((ROOT / "tests/fixtures/intent_cases.json").read_text())
    expected = {}
    total = 0
    for case in cases:
        for item in case["positives"]:
            text = item["text"]
            total += 1
            if expected.setdefault(text, case["intent"]) != case["intent"]:
                raise ValueError("Conflicting expected intents: " + text)
    # Import and cold initialization are deliberately outside the timed interval.
    for text in expected:
        match_intent(text)
    counts = Counter()
    durations = []
    for text, intent in expected.items():
        start = perf_counter_ns()
        result = match_intent(text)
        elapsed = perf_counter_ns() - start
        path = ("no_match" if result is None else "wrong_intent"
                if result.intent != intent else result.path)
        counts[path] += 1
        if path == "fast":
            durations.append(elapsed)
    if not durations:
        raise RuntimeError("No correct fast matches to measure")
    durations.sort()
    def percentile(q):
        return round(durations[ceil(q * len(durations)) - 1] / 1e6, 4)
    print(json.dumps(dict(python=platform.python_version(), system=platform.system(),
                          machine=platform.machine(), positive_rows=total,
                          distinct_texts=len(expected), outcomes=dict(counts),
                          fast_distinct=len(durations), p50_ms=percentile(.50),
                          p95_ms=percentile(.95)), ensure_ascii=False))


if __name__ == "__main__":
    main()
