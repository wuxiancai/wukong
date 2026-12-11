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


def resource_row(i, **overrides):
    return {
        "metric": "gui_cold_start_ms", "configuration": "offline_no_prewarm",
        "sample_id": str(i), "outcome": "ok", "candidate_sha": "a" * 40,
        "machine": "air-ref-01", "macos_version": "26.0 (synthetic)",
        "process_scope": "app_and_own_children", "process_count": "2",
        "checkpoint": "launch_to_gui_ready_and_first_local_reply", "value": "100", **overrides,
    }


@pytest.mark.parametrize(("metric", "checkpoint"), [
    ("idle_cpu_pct", "idle_no_wake"),
    ("resident_rss_mib", "resident_stable"),
    ("gui_cold_start_ms", "launch_to_gui_ready_and_first_local_reply"),
])
def test_resource_summary_reports_denom_and_no_formal_gate(metric, checkpoint):
    from tools.check_release_latency_samples import summarize_resource

    rows = [
        resource_row(1, metric=metric, checkpoint=checkpoint),
        resource_row(2, metric=metric, checkpoint=checkpoint, process_count="3", value="200"),
        resource_row(3, metric=metric, checkpoint=checkpoint, outcome="failed", value="", process_count="0"),
    ]
    result = summarize_resource(rows, metric, "offline_no_prewarm")
    assert result["n"] == 2 and result["failed"] == 1
    assert (result["min_process_count"], result["max_process_count"]) == (2, 3)
    assert result["median"] == 150 and result["max"] == 200
    assert "sample_gate_met" not in result


@pytest.mark.parametrize("override", [
    {"checkpoint": "engine_ready"},
    {"checkpoint": "whisper_first_turn"},
    {"process_scope": "engine_only"},
    {"process_count": "1"},
    {"candidate_sha": "b" * 40},
    {"machine": "different-test-device"},
    {"macos_version": "26.1 (synthetic)"},
    {"outcome": "failed"},
    {"value": "nan"},
])
def test_resource_rejects_wrong_clock_scope_or_mixed_release_data(override):
    from tools.check_release_latency_samples import summarize_resource

    with pytest.raises(ValueError):
        summarize_resource(
            [resource_row(1), resource_row(2, **override)],
            "gui_cold_start_ms", "offline_no_prewarm",
        )


def test_resource_cli_reads_csv_does_not_write_or_pass_a_release_gate(tmp_path, monkeypatch, capsys):
    import csv
    import json
    import sys
    from tools.check_release_latency_samples import main

    good = resource_row(1)
    failed = resource_row(2, outcome="failed", process_count="0", value="")
    source = tmp_path / "resource.csv"
    monkeypatch.setattr(sys, "argv", [
        "check", str(source), "--metric", good["metric"], "--configuration", good["configuration"],
    ])

    for duplicate_device, status in ((False, 0), (True, 2)):
        headers = list(good)
        if duplicate_device:
            headers.append("machine")
        with source.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            for row in (good, failed):
                writer.writerow(list(row.values()) + (["ambiguous-device"] if duplicate_device else []))
        original = source.read_bytes()
        assert main() == status
        assert source.read_bytes() == original
        captured = capsys.readouterr()
        if status == 0:
            checked = json.loads(captured.out)
            assert checked["n"] == 1 and checked["failed"] == 1
            assert "sample_gate_met" not in checked
        else:
            assert "重复字段" in captured.err


@pytest.mark.parametrize("duplicate", [False, True])
def test_latency_cli_does_not_silently_choose_duplicate_elapsed_column(tmp_path, monkeypatch, capsys, duplicate):
    import csv
    import json
    import sys
    from tools.check_release_latency_samples import main

    source = tmp_path / "latency.csv"
    monkeypatch.setattr(sys, "argv", [
        "check", str(source), "--metric", "first_sound", "--configuration", "local-fast",
    ])
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(list(row(1)) + (["elapsed_ms"] if duplicate else []))
        for index in range(1, 101):
            writer.writerow(list(row(index).values()) + (["0"] if duplicate else []))
    before = source.read_bytes()
    assert main() == (2 if duplicate else 0)
    captured = capsys.readouterr()
    assert source.read_bytes() == before
    if duplicate:
        assert "重复字段" in captured.err
        assert captured.out == ""
    else:
        assert json.loads(captured.out)["p50_ms"] == 50.5


@pytest.mark.parametrize(("changed", "expected_exit"), [
    ({}, 0),
    ({"candidate_sha": "b" * 40}, 2),
    ({"machine": "room-b"}, 2),
    ({"macos_version": "alternate-fixture"}, 2),
    ({"candidate_sha": ""}, 2),
])
def test_fast_e2e_cli_respects_supplied_release_group(tmp_path, monkeypatch, capsys, changed, expected_exit):
    import csv
    import json
    import sys
    from tools.check_release_latency_samples import main

    source = tmp_path / "latency.csv"
    common = {
        "candidate_sha": "a" * 40, "machine": "room-a", "macos_version": "synthetic",
    }
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[*row(1), *common])
        writer.writeheader()
        for n in range(1, 101):
            writer.writerow({**row(n), **common, **(changed if n > 50 else {})})
        # 其它配置是独立分组，不影响所选组。
        writer.writerow({**row(1, configuration="other"), **common, "candidate_sha": "f" * 40})
    before = source.read_bytes()
    monkeypatch.setattr(sys, "argv", [
        "check", str(source), "--metric", "first_sound", "--configuration", "local-fast",
    ])

    assert main() == expected_exit
    captured = capsys.readouterr()
    assert source.read_bytes() == before
    if expected_exit == 0:
        assert json.loads(captured.out)["n"] == 100
    else:
        assert "无法核对样本" in captured.err
        assert captured.out == ""


@pytest.mark.parametrize("fields", [
    ["candidate_sha"], ["machine", "macos_version"],
])
def test_fast_e2e_cli_refuses_incomplete_supplied_release_group(tmp_path, monkeypatch, capsys, fields):
    import csv
    import sys
    from tools.check_release_latency_samples import main

    common = {"candidate_sha": "a" * 40, "machine": "room-a", "macos_version": "synthetic"}
    source = tmp_path / "partial.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[*row(1), *fields])
        writer.writeheader()
        for n in range(1, 101):
            writer.writerow({**row(n), **{field: common[field] for field in fields}})
    monkeypatch.setattr(sys, "argv", [
        "check", str(source), "--metric", "first_sound", "--configuration", "local-fast",
    ])
    assert main() == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "分组字段不完整" in captured.err
