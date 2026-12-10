from __future__ import annotations

import json
from pathlib import Path

import pytest

import risk_audit


def test_audit_is_private_and_redacts_known_sensitive_values(tmp_path, monkeypatch):
    path = tmp_path / "audit" / "risk-events.jsonl"
    monkeypatch.setenv("DASHENG_RISK_AUDIT_PATH", str(path))

    risk_audit.append_event(
        event="action_started",
        audit_id="audit-1",
        step_index=2,
        transcript="打开 Notes 后确认执行 sk-abcdefghijklmnopqrstuvwxyz",
        normalized_transcript="打开notes后确认执行sk-abcdefghijklmnopqrstuvwxyz",
        intent="app.quit",
        risk="R3",
        key_parameters="App=Notes；卡号=4111111111111111",
        confirmation_source="voice",
        status="running",
        confirmation_transcript="确认执行",
    )

    record = json.loads(path.read_text().splitlines()[0])
    assert record["audit_id"] == "audit-1"
    assert record["step_index"] == 2
    assert record["confirmation_source"] == "voice"
    assert "[密钥已脱敏]" in record["raw_transcript"]
    assert "[银行卡号已脱敏]" in record["key_parameters"]
    assert "sk-abcdefghijklmnopqrstuvwxyz" not in path.read_text()
    assert path.stat().st_mode & 0o777 == 0o600
    assert path.parent.stat().st_mode & 0o777 == 0o700


def test_audit_write_failure_is_explicit(tmp_path, monkeypatch):
    parent = tmp_path / "not-a-directory"
    parent.write_text("fixture")
    monkeypatch.setenv("DASHENG_RISK_AUDIT_PATH", str(parent / "audit.jsonl"))

    with pytest.raises(risk_audit.RiskAuditError, match="已阻止高风险步骤"):
        risk_audit.append_event(
            event="action_started",
            audit_id="audit-2",
            step_index=1,
            transcript="退出 Notes",
            normalized_transcript="退出notes",
            intent="app.quit",
            risk="R3",
            key_parameters="App=Notes",
            confirmation_source="gui",
            status="running",
        )


def test_low_risk_does_not_create_an_audit_file(tmp_path, monkeypatch):
    path = tmp_path / "risk-events.jsonl"
    monkeypatch.setenv("DASHENG_RISK_AUDIT_PATH", str(path))

    risk_audit.append_event(
        event="action_started",
        audit_id="audit-3",
        step_index=1,
        transcript="查询时间",
        normalized_transcript="查询时间",
        intent="sys.time.query",
        risk="R1",
        key_parameters="无额外参数",
        confirmation_source="voice",
        status="running",
    )

    assert not path.exists()


@pytest.mark.parametrize("template", [
    "Authorization: Bearer {}",
    '"authorization": "Bearer {}"',
    'API Key = "{}"',
    "DASHENG_ASR_API_KEY='{}'",
    "API 密钥：{}",
    "请使用API Key：{}",

])
def test_audit_redacts_explicit_credentials_without_known_prefix(tmp_path, monkeypatch, template):
    path = tmp_path / "audit" / "risk-events.jsonl"
    monkeypatch.setenv("DASHENG_RISK_AUDIT_PATH", str(path))
    dummy = "synthetic_fixture_credential-A7"
    labelled = template.format(dummy)
    risk_audit.append_event(
        event="action_finished", audit_id="fixture-id", step_index=1,
        transcript=labelled, normalized_transcript=labelled.lower(),
        intent="shortcut.run", risk="R2", key_parameters=labelled,
        confirmation_source="gui", status="success",
        result=f"本地执行完成；{labelled}", confirmation_transcript=labelled,
    )
    record = json.loads(path.read_text())
    for field in ("raw_transcript", "normalized_transcript", "key_parameters",
                  "confirmation_transcript", "result"):
        assert dummy.lower() not in record[field].lower()
        assert "[密钥已脱敏]" in record[field]
    assert record["result"].startswith("本地执行完成")
    assert record["intent"] == "shortcut.run"
