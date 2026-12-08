import pytest


@pytest.fixture(autouse=True)
def isolate_action_audit_path(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "DASHENG_ACTION_AUDIT_PATH",
        str(tmp_path / "action-events.jsonl"),
    )
