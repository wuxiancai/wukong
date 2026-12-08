import json
import stat
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

import privacy_usage


SHANGHAI = ZoneInfo("Asia/Shanghai")


def test_privacy_usage_records_only_category_and_timestamp(tmp_path) -> None:
    path = tmp_path / "privacy" / "usage.json"
    now = datetime(2026, 12, 9, 10, 0, tzinfo=SHANGHAI)

    privacy_usage.record_cloud_request(
        "conversation",
        now=now,
        path=path,
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert len(payload["events"]) == 1
    assert set(payload["events"][0]) == {"timestamp", "category"}
    assert payload["events"][0]["category"] == "conversation"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_privacy_usage_prunes_events_older_than_seven_days(tmp_path) -> None:
    path = tmp_path / "usage.json"
    now = datetime(2026, 12, 9, 10, 0, tzinfo=SHANGHAI)
    privacy_usage.record_cloud_request(
        "conversation",
        now=now - timedelta(days=8),
        path=path,
    )
    privacy_usage.record_cloud_request(
        "screen_context",
        now=now - timedelta(days=2),
        path=path,
    )
    privacy_usage.record_cloud_request(
        "screen_context",
        now=now,
        path=path,
    )

    result = privacy_usage.summary(now=now, path=path)

    assert result["total"] == 2
    assert result["days"] == 7
    assert result["categories"] == {"screen_context": 2}
    assert result["file_bytes"] > 0


def test_privacy_usage_rejects_unknown_category(tmp_path) -> None:
    path = tmp_path / "usage.json"

    with pytest.raises(ValueError, match="不支持的上云数据类型"):
        privacy_usage.record_cloud_request("private transcript", path=path)


def test_privacy_usage_clear_removes_local_file(tmp_path) -> None:
    path = tmp_path / "usage.json"
    privacy_usage.record_cloud_request("selected_text", path=path)

    privacy_usage.clear(path=path)

    assert not path.exists()
    assert privacy_usage.summary(path=path)["total"] == 0


def test_privacy_usage_default_path_uses_supported_location(
    tmp_path,
    monkeypatch,
) -> None:
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "usage.json"))

    privacy_usage.record_cloud_request("cross_app")

    assert (tmp_path / "usage.json").is_file()
