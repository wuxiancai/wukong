import json
import os
from pathlib import Path
import stat

import pytest

import action_audit
import main
import orchestration
from orchestration import TaskPlan, TaskStep, execute_plan


def test_action_audit_records_only_minimal_metadata(tmp_path) -> None:
    path = tmp_path / "audit" / "actions.jsonl"

    action_audit.append_event(
        action_id="action-1",
        step_index=2,
        attempt=1,
        intent="app.open",
        risk="R1",
        event="action_started",
        status="dispatched",
        result_code="pending",
        source="orchestration",
        path=path,
    )

    record = json.loads(path.read_text(encoding="utf-8"))
    assert set(record) == {
        "timestamp_asia_shanghai",
        "action_id",
        "step_index",
        "attempt",
        "intent",
        "risk",
        "event",
        "status",
        "result_code",
        "source",
    }
    assert record["action_id"] == "action-1"
    assert record["intent"] == "app.open"
    assert record["risk"] == "R1"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700


def test_action_audit_rejects_high_risk_records(tmp_path) -> None:
    with pytest.raises(ValueError, match="只接受 R0/R1"):
        action_audit.append_event(
            action_id="action-2",
            step_index=1,
            attempt=1,
            intent="app.quit",
            risk="R3",
            event="action_started",
            status="dispatched",
            result_code="pending",
            source="orchestration",
            path=tmp_path / "actions.jsonl",
        )


def test_low_risk_orchestration_audits_without_content(
    monkeypatch,
) -> None:
    path = Path(os.environ["DASHENG_ACTION_AUDIT_PATH"])
    plan = TaskPlan(
        (
            TaskStep(
                1,
                "app.open",
                {"app": "Secret Notes", "private_text": "do-not-log"},
                "打开 Secret Notes",
                "R1",
            ),
        )
    )

    report = execute_plan(
        plan,
        lambda step, shared: orchestration.StepOutcome.success(
            "private result body"
        ),
    )

    assert report.success
    records = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    assert [item["event"] for item in records] == [
        "action_started",
        "action_finished",
    ]
    assert records[-1]["status"] == "succeeded"
    assert records[-1]["result_code"] == "ok"
    for forbidden in ("Secret Notes", "do-not-log", "private result body"):
        assert forbidden not in path.read_text(encoding="utf-8")


def test_start_audit_failure_blocks_low_risk_execution(
    monkeypatch,
) -> None:
    calls: list[int] = []

    def fail_started(**_: object) -> None:
        raise action_audit.ActionAuditError("fixture")

    monkeypatch.setattr(action_audit, "append_event", fail_started)
    report = execute_plan(
        TaskPlan(
            (
                TaskStep(
                    1,
                    "app.open",
                    {"app": "Finder"},
                    "打开 Finder",
                    "R1",
                ),
            )
        ),
        lambda step, shared: calls.append(step.index)
        or orchestration.StepOutcome.success("已打开"),
    )

    assert not report.success
    assert calls == []
    assert "未执行" in report.message


def test_finish_audit_failure_does_not_reexecute_low_risk_action(
    monkeypatch,
) -> None:
    calls: list[int] = []
    original_append = action_audit.append_event

    def fail_finished(**fields: object) -> None:
        if fields.get("event") == "action_finished":
            raise action_audit.ActionAuditError("fixture")
        original_append(**fields)

    monkeypatch.setattr(action_audit, "append_event", fail_finished)
    report = execute_plan(
        TaskPlan(
            (
                TaskStep(
                    1,
                    "app.open",
                    {"app": "Finder"},
                    "打开 Finder",
                    "R1",
                ),
            )
        ),
        lambda step, shared: calls.append(step.index)
        or orchestration.StepOutcome.success("已打开"),
    )

    assert not report.success
    assert calls == [1]
    assert "可能已执行" in report.message


def test_retry_attempts_have_distinct_action_ids(monkeypatch) -> None:
    path = Path(os.environ["DASHENG_ACTION_AUDIT_PATH"])
    attempts = 0

    def executor(
        step: TaskStep,
        shared: dict[str, object],
    ) -> orchestration.StepOutcome:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return orchestration.StepOutcome.failure(
                "暂时失败",
                retryable=True,
            )
        return orchestration.StepOutcome.success("重试成功")

    report = execute_plan(
        TaskPlan(
            (
                TaskStep(
                    1,
                    "app.open",
                    {"app": "Finder"},
                    "打开 Finder",
                    "R1",
                ),
            )
        ),
        executor,
        max_retries=1,
    )

    assert report.success
    records = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    started_ids = [
        item["action_id"]
        for item in records
        if item["event"] == "action_started"
    ]
    assert len(started_ids) == 2
    assert len(set(started_ids)) == 2
    assert [item["attempt"] for item in records] == [1, 1, 2, 2]


def test_single_step_fastpath_audit_records_completion_only(
    monkeypatch,
) -> None:
    path = Path(os.environ["DASHENG_ACTION_AUDIT_PATH"])

    result = main._audit_fastpath_action(
        "app.open",
        "R1",
        lambda: "private result",
    )

    assert result == "private result"
    records = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    assert len(records) == 1
    assert records[0]["event"] == "action_finished"
    assert records[0]["intent"] == "app.open"
    assert records[0]["risk"] == "R1"
    assert records[0]["status"] == "completed"
    assert records[0]["result_code"] == "returned"
    assert "private result" not in path.read_text(encoding="utf-8")


def test_single_step_fastpath_audit_skips_unhandled_action(
    monkeypatch,
) -> None:
    path = Path(os.environ["DASHENG_ACTION_AUDIT_PATH"])
    calls = 0

    def action() -> None:
        nonlocal calls
        calls += 1
        return None

    assert main._audit_fastpath_action("file.find", "R0", action) is None
    assert calls == 1
    assert not path.exists()


def test_single_step_audit_failure_does_not_rerun_action(
    monkeypatch,
) -> None:
    calls = 0

    def action() -> str:
        nonlocal calls
        calls += 1
        return "已打开"

    def fail_audit(**_: object) -> None:
        raise action_audit.ActionAuditError("fixture")

    monkeypatch.setattr(action_audit, "append_completed_action", fail_audit)
    result = main._audit_fastpath_action("app.open", "R1", action)

    assert calls == 1
    assert "可能已执行" in result


def test_structured_single_step_audit_maps_success_and_failure(
    monkeypatch,
) -> None:
    path = Path(os.environ["DASHENG_ACTION_AUDIT_PATH"])

    assert main._audit_structured_action("tab.manage", "R1", True) is None
    assert main._audit_structured_action("tab.navigate", "R1", False) is None

    records = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    assert [
        (item["intent"], item["status"], item["result_code"])
        for item in records
    ] == [
        ("tab.manage", "succeeded", "ok"),
        ("tab.navigate", "failed", "failed"),
    ]


def test_structured_single_step_audit_failure_returns_warning(
    monkeypatch,
) -> None:
    def fail_audit(**_: object) -> None:
        raise action_audit.ActionAuditError("fixture")

    monkeypatch.setattr(action_audit, "append_completed_action", fail_audit)

    warning = main._audit_structured_action("screen.qa", "R1", True)

    assert warning is not None
    assert "可能已执行" in warning
