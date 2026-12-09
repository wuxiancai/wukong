import json
import subprocess
import sys


def run_summary(tmp_path, rows):
    path = tmp_path / "engine-events.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "tools.summarize_turn_timing", str(path)],
        text=True, capture_output=True, timeout=5,
    )


def test_reports_samples_missing_and_percentiles_only(tmp_path):
    result = run_summary(tmp_path, [
        {"type": "transcript", "text": "private sample"},
        {"type": "turn_timing", "recording_ms": 200, "asr_ms": 100,
         "reply_ready_ms": None, "text": "private extra"},
        {"type": "turn_timing", "recording_ms": None, "asr_ms": 300},
        {"type": "turn_timing", "recording_ms": 600, "asr_ms": 500, "reply_ready_ms": 0},
    ])
    assert result.returncode == 0
    assert json.loads(result.stdout) == {
        "turns": 3,
        "stages": {
            "recording_ms": {"samples": 2, "missing": 1, "p50": 400.0, "p95": 600},
            "asr_ms": {"samples": 3, "missing": 0, "p50": 300, "p95": 500},
            "reply_ready_ms": {"samples": 1, "missing": 2, "p50": 0, "p95": 0},
        },
    }
    assert "private" not in result.stdout + result.stderr


def test_rejects_bad_numeric_sample_without_echoing_input(tmp_path):
    result = run_summary(tmp_path, [{"type": "turn_timing", "asr_ms": True, "text": "private"}])
    assert result.returncode == 2
    assert "第 1 行" in result.stderr
    assert not result.stdout and "private" not in result.stderr


def test_no_timing_is_not_reported_as_zero_latency(tmp_path):
    result = run_summary(tmp_path, [{"type": "state", "value": "idle"}])
    assert result.returncode == 0
    assert all(stage == {"samples": 0, "missing": 0, "p50": None, "p95": None}
               for stage in json.loads(result.stdout)["stages"].values())
