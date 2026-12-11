"""统计边界用模拟传输验证，不访问网络、麦克风或用户数据。"""

from concurrent.futures import ThreadPoolExecutor
import json
from threading import Event
import wave

import pytest

import models_gateway as gateway
import privacy_usage


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("synthetic", [False, True])
@pytest.mark.parametrize("result", ["success", "network", "rejected"])
def test_audio_request_attempt_accounting(tmp_path, monkeypatch, native, synthetic, result):
    monkeypatch.setenv("DASHENG_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("DASHENG_RISK_AUDIT_PATH", str(tmp_path / "risk.jsonl"))
    usage = tmp_path / "privacy" / "usage.json"
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage))
    audio = tmp_path / "fixture.wav"
    with wave.open(str(audio), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(64))
    calls = []
    category = "asr_synthetic_sample" if synthetic else "asr_audio"

    def fake_transport(req, timeout):
        assert req.get_method() == "POST"
        # 用量在传输返回后登记，不在最终同意检查与发送之间进行磁盘 IO。
        assert privacy_usage.summary()["categories"] == {}
        calls.append(True)
        if result == "network":
            raise gateway.CloudASRError("network")
        return {"output": {"text": "test only"}} if native else {"text": "test only"}

    endpoint = gateway.QIANWEN_NATIVE_BASE if native else "https://example.invalid/v1"
    model = gateway.MODELS[0] if native else "fixture-model"

    def run():
        return gateway.transcribe_cloud(
            audio, model, "not-an-endpoint" if result == "rejected" else endpoint,
            "fixture-key", synthetic=synthetic, request=fake_transport,
        )

    if result == "success":
        assert run() == "test only"
    else:
        with pytest.raises(gateway.CloudASRError, match="configuration" if result == "rejected" else "network"):
            run()

    stats = privacy_usage.summary()
    if result == "rejected":
        assert not calls and not usage.exists()
        assert stats["total"] == 0 and stats["categories"] == {}
    else:
        assert len(calls) == stats["total"] == 1
        assert stats["categories"] == {category: 1}
        event, = json.loads(usage.read_text())["events"]
        assert event == {"category": category, "timestamp": event["timestamp"]}
        assert isinstance(event["timestamp"], float)


@pytest.mark.parametrize("mode,allowed", [("offline", True), ("local_first", False)])
def test_no_asr_attempt_when_offline_or_unauthorized(tmp_path, monkeypatch, mode, allowed):
    usage = tmp_path / "privacy" / "usage.json"
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage))
    gateway.route(
        tmp_path / "unused.wav", mode=mode, local=lambda: "现在几点，然厚锁屏",
        cloud=lambda _: pytest.fail("不应发起请求"), may_upload=lambda: allowed,
    )
    assert not usage.exists()


def test_simultaneous_asr_and_conversation_counts_keep_both_events(tmp_path, monkeypatch):
    usage = tmp_path / "privacy" / "usage.json"
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage))
    first_writing = Event()
    second_started = Event()
    continue_first = Event()
    write_events = privacy_usage._write_events

    def delayed_write(path, events):
        if events[-1]["category"] == "asr_synthetic_sample":
            first_writing.set()
            assert continue_first.wait(5)
        write_events(path, events)

    def record_conversation():
        second_started.set()
        privacy_usage.record_cloud_request("conversation")

    monkeypatch.setattr(privacy_usage, "_write_events", delayed_write)
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(privacy_usage.record_asr_request, synthetic=True)
        try:
            assert first_writing.wait(5)
            second = pool.submit(record_conversation)
            assert second_started.wait(5)
            # 先让第二笔尝试写入：未串行时它会提交空快照上的计数。
            try:
                second.result(timeout=0.2)
            except TimeoutError:
                pass
        finally:
            continue_first.set()
        first.result(timeout=5)
        second.result(timeout=5)

    assert privacy_usage.summary()["categories"] == {"asr_synthetic_sample": 1, "conversation": 1}


def test_catalog_request_is_not_an_audio_attempt(tmp_path, monkeypatch):
    usage = tmp_path / "privacy" / "usage.json"
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage))

    def fake_catalog(req, timeout):
        assert req.get_method() == "GET"
        return {"data": [{"id": "fixture-model"}]}

    assert gateway.list_models(
        "https://example.invalid/v1", "fixture-key", request=fake_catalog,
    ) == ["fixture-model"]
    assert not usage.exists()


@pytest.mark.parametrize("new_connection", [False, True])
def test_engine_marks_both_synthetic_probe_paths(tmp_path, monkeypatch, new_connection):
    from types import SimpleNamespace
    import app_engine

    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setattr(app_engine.subprocess, "run", lambda *args, **kwargs: None)
    credentials = ("https://example.invalid/v1", "fixture-key")
    monkeypatch.setattr(gateway, "credentials", lambda path: credentials)
    calls = []

    def fake_transcribe(audio, model, endpoint, key, *, synthetic, may_send):
        calls.append(synthetic)
        assert (endpoint, key) == credentials
        assert may_send()
        return "test only"

    monkeypatch.setattr(gateway, "transcribe_cloud", fake_transcribe)
    engine = SimpleNamespace(
        _asr_epoch=1, _asr_settings=gateway.Settings(),
        _asr_settings_block=lambda: None,
    )
    engine._cloud_transcribe = app_engine.HeadlessEngine._cloud_transcribe.__get__(engine)
    assert app_engine.HeadlessEngine._test_cloud_asr(
        engine, "fixture-model", 1, credentials if new_connection else None,
    )
    assert calls == [True]


@pytest.mark.parametrize("synthetic", [False, True])
def test_clearing_usage_during_audio_request_does_not_restore_old_count(tmp_path, monkeypatch, synthetic):
    usage = tmp_path / "usage.json"
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage))
    audio = tmp_path / "fixture.wav"
    with wave.open(str(audio), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(64))
    privacy_usage.record_cloud_request("conversation")

    def in_flight(req, timeout):
        privacy_usage.clear()
        return {"text": "fixture answer"}

    def transcribe(request):
        return gateway.transcribe_cloud(
            audio, "fixture", "https://example.invalid/v1", "fixture-key",
            request=request, synthetic=synthetic,
        )

    assert transcribe(in_flight) == "fixture answer"
    assert not usage.exists()
    assert transcribe(lambda *_: {"text": "fixture answer"}) == "fixture answer"
    category = "asr_synthetic_sample" if synthetic else "asr_audio"
    assert privacy_usage.summary()["categories"] == {category: 1}
