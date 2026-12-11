"""多步编排低风险动作的最小本地审计，不保存转写、参数或正文。"""

from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo


SHANGHAI = ZoneInfo("Asia/Shanghai")
LOW_RISK_LEVELS = frozenset({"R0", "R1"})
EVENTS = frozenset({"action_started", "action_finished"})


class ActionAuditError(RuntimeError):
    """低风险动作审计无法持久化。"""


def audit_path() -> Path:
    configured = os.getenv("DASHENG_ACTION_AUDIT_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    data_root = os.getenv("DASHENG_DATA_ROOT", "").strip()
    root = (
        Path(data_root).expanduser()
        if data_root
        else Path.home() / "Library" / "Application Support" / "DaSheng"
    )
    return root / "audit" / "action-events.jsonl"


def new_action_id() -> str:
    return str(uuid.uuid4())


def _identifier(value: object, *, field: str, limit: int) -> str:
    text = str(value).strip()
    if not text or len(text) > limit:
        raise ValueError(f"动作审计字段无效：{field}")
    return text


def append_event(
    *,
    action_id: str,
    step_index: int,
    attempt: int,
    intent: str,
    risk: str,
    event: str,
    status: str,
    result_code: str,
    source: str,
    path: Path | None = None,
) -> None:
    if risk not in LOW_RISK_LEVELS:
        raise ValueError("低风险动作审计只接受 R0/R1")
    if event not in EVENTS:
        raise ValueError("动作审计事件无效")
    if (
        not isinstance(step_index, int)
        or isinstance(step_index, bool)
        or step_index < 1
        or not isinstance(attempt, int)
        or isinstance(attempt, bool)
        or attempt < 1
    ):
        raise ValueError("动作审计步骤或尝试次数无效")

    record = {
        "timestamp_asia_shanghai": datetime.now(SHANGHAI).isoformat(
            timespec="milliseconds"
        ),
        "action_id": _identifier(action_id, field="action_id", limit=80),
        "step_index": step_index,
        "attempt": attempt,
        "intent": _identifier(intent, field="intent", limit=120),
        "risk": risk,
        "event": event,
        "status": _identifier(status, field="status", limit=40),
        "result_code": _identifier(result_code, field="result_code", limit=60),
        "source": _identifier(source, field="source", limit=40),
    }
    encoded = (
        json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    destination = path or audit_path()
    try:
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(destination.parent, 0o700)
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT
        flags |= getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(destination, flags, 0o600)
        try:
            os.fchmod(descriptor, 0o600)
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            offset = 0
            while offset < len(encoded):
                offset += os.write(descriptor, encoded[offset:])
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except OSError as error:
        raise ActionAuditError(
            "低风险动作审计记录失败，已阻止未执行动作"
        ) from error


def append_completed_action(
    *,
    intent: str,
    risk: str,
    source: str = "fastpath",
    status: str = "completed",
    result_code: str = "returned",
    path: Path | None = None,
) -> None:
    append_event(
        action_id=new_action_id(),
        step_index=1,
        attempt=1,
        intent=intent,
        risk=risk,
        event="action_finished",
        status=status,
        result_code=result_code,
        source=source,
        path=path,
    )
