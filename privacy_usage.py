"""本地隐私仪表盘使用的上云类别统计，不保存任何请求正文。"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from threading import Lock
import uuid
from zoneinfo import ZoneInfo

import action_audit
import risk_audit


SHANGHAI = ZoneInfo("Asia/Shanghai")
WINDOW_DAYS = 7
_WRITE_LOCK = Lock()
_CLEAR_GENERATION = 0
CATEGORIES = (
    "conversation",
    "screen_context",
    "selected_text",
    "cross_app",
    "asr_audio",
    "asr_synthetic_sample",
    "semantic_text",
    "semantic_synthetic_sample",
)


def _usage_path() -> Path:
    configured = os.getenv("DASHENG_PRIVACY_USAGE_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    data_root = os.getenv("DASHENG_DATA_ROOT", "").strip()
    root = (
        Path(data_root).expanduser()
        if data_root
        else Path.home() / "Library" / "Application Support" / "DaSheng"
    )
    return root / "privacy" / "usage.json"


def _current_time(now: datetime | None) -> datetime:
    current = now or datetime.now(SHANGHAI)
    return current if current.tzinfo else current.replace(tzinfo=SHANGHAI)


def _load_events(path: Path) -> list[dict[str, object]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    events = payload.get("events") if isinstance(payload, dict) else None
    if not isinstance(events, list):
        return []
    valid: list[dict[str, object]] = []
    for event in events:
        if not isinstance(event, dict):
            continue
        timestamp = event.get("timestamp")
        category = event.get("category")
        if (
            isinstance(timestamp, (int, float))
            and not isinstance(timestamp, bool)
            and isinstance(category, str)
            and category in CATEGORIES
        ):
            valid.append({"timestamp": float(timestamp), "category": category})
    return valid


def _recent_events(
    events: list[dict[str, object]],
    now: datetime,
) -> list[dict[str, object]]:
    cutoff = (_current_time(now) - timedelta(days=WINDOW_DAYS)).timestamp()
    return [
        event
        for event in events
        if isinstance(event.get("timestamp"), float)
        and float(event["timestamp"]) >= cutoff
    ]


def _write_events(path: Path, events: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path.parent, 0o700)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            json.dump(
                {"version": 1, "events": events},
                output,
                ensure_ascii=False,
                separators=(",", ":"),
            )
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def record_cloud_request(
    category: str,
    *,
    now: datetime | None = None,
    path: Path | None = None,
    expected_generation: int | None = None,
) -> None:
    if category not in CATEGORIES:
        raise ValueError("不支持的上云数据类型")
    destination = path or _usage_path()
    current = _current_time(now)
    # ASR 测试和问答可并发；原子替换文件只保护读取方，不能防止两笔互相覆盖。
    with _WRITE_LOCK:
        if expected_generation is not None and expected_generation != _CLEAR_GENERATION:
            return
        events = _recent_events(_load_events(destination), current)
        events.append({"timestamp": current.timestamp(), "category": category})
        _write_events(destination, events)


def usage_generation() -> int:
    return _CLEAR_GENERATION


def record_asr_request(*, synthetic: bool, expected_generation: int | None = None) -> None:
    """只记录真正发起的音频 POST；不在用户清空后重记旧请求。"""
    record_cloud_request(
        "asr_synthetic_sample" if synthetic else "asr_audio",
        expected_generation=expected_generation,
    )


def summary(
    *,
    now: datetime | None = None,
    path: Path | None = None,
) -> dict[str, object]:
    destination = path or _usage_path()
    events = _recent_events(_load_events(destination), _current_time(now))
    categories: dict[str, int] = {}
    for event in events:
        category = str(event["category"])
        categories[category] = categories.get(category, 0) + 1
    try:
        file_bytes = destination.stat().st_size
    except OSError:
        file_bytes = 0
    action_audit_bytes = 0
    try:
        action_audit_bytes = action_audit.audit_path().stat().st_size
    except OSError:
        pass
    risk_audit_bytes = 0
    try:
        risk_audit_bytes = risk_audit.audit_path().stat().st_size
    except OSError:
        pass
    return {
        "total": len(events),
        "days": WINDOW_DAYS,
        "categories": categories,
        "file_bytes": file_bytes,
        "action_audit_bytes": action_audit_bytes,
        "risk_audit_bytes": risk_audit_bytes,
    }


def clear(*, path: Path | None = None) -> None:
    global _CLEAR_GENERATION
    destination = path or _usage_path()
    with _WRITE_LOCK:
        try:
            destination.unlink()
        except FileNotFoundError:
            pass
        _CLEAR_GENERATION += 1
