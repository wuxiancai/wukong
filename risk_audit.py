"""R2/R3 本地审计记录；写入失败时调用方必须停止高风险动作。"""

from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import re
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from permissions import redact_sensitive_text


SHANGHAI = ZoneInfo("Asia/Shanghai")
RISK_LEVELS = frozenset({"R2", "R3"})
CONFIRMATION_SOURCES = frozenset({"voice", "gui", "terminal", "pending", "unknown"})


# 审计可能收到带字段名、但没有固定厂商前缀的凭据。
_LABELLED_CREDENTIAL = re.compile(
    r"""(?i)(?<![a-z0-9_])(?P<label>(?:authorization['"]?[ \t]*[:=：][ \t]*['"]?bearer[ \t]+"""
    r"""|(?:[a-z0-9_]+_)?api[ _-]*(?:key|密钥)['"]?[ \t]*[:=：][ \t]*['"]?))"""
    r"""[a-z0-9._~+/=-]+"""
)


class RiskAuditError(RuntimeError):
    """审计记录无法持久化；不得继续执行 R2/R3。"""


def audit_path() -> Path:
    configured = os.getenv("DASHENG_RISK_AUDIT_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    data_root = os.getenv("DASHENG_DATA_ROOT", "").strip()
    root = (
        Path(data_root).expanduser()
        if data_root
        else Path.home() / "Library" / "Application Support" / "DaSheng"
    )
    return root / "audit" / "risk-events.jsonl"


def _safe_text(value: object, *, limit: int = 2000) -> str:
    text = _LABELLED_CREDENTIAL.sub(r"\g<label>[密钥已脱敏]", str(value))
    return redact_sensitive_text(text)[:limit]


def append_event(
    *,
    event: str,
    audit_id: str,
    step_index: int,
    transcript: str,
    normalized_transcript: str,
    intent: str,
    risk: str,
    key_parameters: str,
    confirmation_source: str,
    status: str,
    result: str = "",
    confirmation_transcript: str = "",
) -> None:
    if risk not in RISK_LEVELS:
        return
    if confirmation_source not in CONFIRMATION_SOURCES:
        confirmation_source = "unknown"
    record = {
        "timestamp_asia_shanghai": datetime.now(SHANGHAI).isoformat(timespec="milliseconds"),
        "event": _safe_text(event, limit=80),
        "audit_id": audit_id,
        "step_index": step_index,
        "raw_transcript": _safe_text(transcript),
        "normalized_transcript": _safe_text(normalized_transcript),
        "confirmation_transcript": _safe_text(confirmation_transcript),
        "intent": _safe_text(intent, limit=120),
        "risk": risk,
        "key_parameters": _safe_text(key_parameters),
        "confirmation_source": confirmation_source,
        "status": _safe_text(status, limit=80),
        "result": _safe_text(result),
    }
    encoded = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    path = audit_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(path.parent, 0o700)
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT
        flags |= getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags, 0o600)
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
        raise RiskAuditError("R2/R3 审计记录失败，已阻止高风险步骤") from error


def new_audit_id() -> str:
    return str(uuid.uuid4())
