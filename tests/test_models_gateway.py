import base64
import json
import wave

import pytest

import models_gateway as gateway


@pytest.fixture
def clip(tmp_path):
    path = tmp_path / "clip.wav"
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        f.writeframes(b"\x01\x00" * 16000)
    return path


@pytest.mark.parametrize("mode,local,expected,remote", [
    ("offline", "现在几点", "现在几点", 0),
    ("local_first", "现在几点", "现在几点", 0),
    ("local_first", "给我讲个故事", "给我讲个故事", 0),
    ("local_first", "现在几点，然厚锁屏", "现在几点，然后锁屏", 1),
    ("cloud_first", "现在极点", "现在几点，然后锁屏", 1),
])
def test_route(mode, local, expected, remote, clip):
    calls = []
    def cloud(path):
        calls.append(path)
        return "现在几点，然后锁屏"
    result = gateway.route(
        clip, mode=mode, local=lambda: local, cloud=cloud, may_upload=lambda: True,
    )
    assert result.text == expected
    assert calls == [clip] * remote


def test_local_repair_must_not_return_general_chat(clip):
    result = gateway.route(clip, mode="local_first", local=lambda: "现在几点，然厚锁屏",
                           cloud=lambda _: "给我讲故事", may_upload=lambda: True)
    assert result.text == ""
    assert result.notice == "unrecognized"


@pytest.mark.parametrize("status", ["quota", "timeout", "authentication"])
def test_cloud_failure_falls_back_once(status, clip):
    calls = []
    def cloud(path):
        calls.append(path)
        raise gateway.CloudASRError(status)
    result = gateway.route(clip, mode="cloud_first", local=lambda: "现在几点", cloud=cloud, may_upload=lambda: True)
    assert (result.text, result.notice) == ("现在几点", status)
    assert calls == [clip]


def test_upload_gate_is_checked_even_after_local_transcription(clip):
    eligible = True
    def local():
        nonlocal eligible
        eligible = False
        return "现在几点，然厚锁屏"
    result = gateway.route(clip, mode="local_first", local=local,
                           cloud=lambda _: pytest.fail("must not upload"), may_upload=lambda: eligible)
    assert result.text == "现在几点，然厚锁屏"


def test_provider_payload_and_reply(clip):
    def request(req, timeout):
        assert timeout > 0
        assert req.get_header("Authorization") == "Bearer mock-key"
        payload = json.loads(req.data)
        assert payload["model"] == "qwen-audio-3.1-asr-flash"
        encoded = payload["input"]["messages"][0]["content"][0]["input_audio"]["data"]
        assert base64.b64decode(encoded.split(",", 1)[1]) == clip.read_bytes()
        return {"output": {"text": "现在几点"}}
    assert gateway.transcribe_qwen(clip, "qwen-audio-3.1-asr-flash",
            "https://ws-fixture.cn-beijing.maas.aliyuncs.com/api/v1", "mock-key", request=request) == "现在几点"


@pytest.mark.parametrize("url", ["http://ws-fixture.cn-beijing.maas.aliyuncs.com/api/v1",
    "https://ws-fixture.cn-beijing.maas.aliyuncs.com.evil.example/api/v1", "https://evil.example/api/v1",
    "https://ws-fixture.cn-beijing.maas.aliyuncs.com/api/v1?key=bad"])
def test_provider_rejects_untrusted_hosts_before_sending(clip, url):
    with pytest.raises(gateway.CloudASRError, match="configuration"):
        gateway.transcribe_qwen(clip, "qwen-audio-3.1-asr-flash", url, "mock-key",
                               request=lambda *_: pytest.fail("must not send"))


def test_settings_default_offline_and_persist_without_secret(tmp_path):
    path = tmp_path / "asr.json"
    assert gateway.read_settings(path).mode == "offline"
    expected = gateway.Settings("cloud_first", "qwen-audio-3.0-asr-flash")
    gateway.write_settings(path, expected)
    assert gateway.read_settings(path) == expected
    assert json.loads(path.read_text()) == {"mode": "cloud_first", "model": "qwen-audio-3.0-asr-flash"}
    assert path.stat().st_mode & 0o777 == 0o600
    path.write_text('{"mode":"bad","model":"not-supported"}')
    assert gateway.read_settings(path).mode == "offline"


def test_failed_route_in_engine_disables_cloud_for_quota(monkeypatch, tmp_path, clip):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("cloud_first"))
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._cloud_recording = True
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: True)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: "现在几点")
    def quota(*_a):
        raise gateway.CloudASRError("quota")
    monkeypatch.setattr(engine, "_cloud_transcribe", quota)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    assert engine._transcribe_audio(clip) == "现在几点"
    assert gateway.read_settings(tmp_path / "asr.json").mode == "offline"
    assert any(kind == "asr_settings" and fields.get("code") == "quota" for kind, fields in events)


@pytest.mark.parametrize("blocked", ["not_user_recorded", "dictation", "confirmation", "unsafe"])
def test_engine_never_uploads_protected_turns(monkeypatch, tmp_path, clip, blocked):
    import app_engine
    from types import SimpleNamespace
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("cloud_first"))
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._cloud_recording = blocked != "not_user_recorded"
    engine._session_state.dictation_mode = blocked == "dictation"
    if blocked == "confirmation":
        engine._session_state.pending_orchestration = SimpleNamespace()
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: blocked != "unsafe")
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: "现在几点")
    monkeypatch.setattr(engine, "_cloud_transcribe", lambda *_: pytest.fail("must not upload"))
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)
    assert engine._transcribe_audio(clip) == "现在几点"


def test_settings_only_apply_after_synthetic_probe(monkeypatch, tmp_path):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: True)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)
    mode = gateway.Settings("local_first", gateway.MODELS[1])
    def denied(model, epoch):
        raise gateway.CloudASRError("authentication")
    monkeypatch.setattr(engine, "_test_cloud_asr", denied)
    engine._finish_asr_probe(mode, 0)
    assert engine._asr_settings.mode == "offline"
    monkeypatch.setattr(engine, "_test_cloud_asr", lambda model, epoch: model == mode.model)
    engine._finish_asr_probe(mode, 0)
    assert engine._asr_settings == mode
    assert gateway.read_settings(tmp_path / "asr.json") == mode


def test_switching_offline_invalidates_inflight_configuration_probe(monkeypatch, tmp_path):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: True)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)

    def probe(model, epoch):
        engine._dispatch(app_engine.EngineCommand("configure_asr", None, {"text": "offline", "token": model}))
        return True

    monkeypatch.setattr(engine, "_test_cloud_asr", probe)
    engine._finish_asr_probe(gateway.Settings("cloud_first"), 0)
    assert engine._asr_settings.mode == "offline"
    assert gateway.read_settings(tmp_path / "asr.json").mode == "offline"


def test_voice_command_provenance_not_overridable_by_payload(monkeypatch, tmp_path):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)
    monkeypatch.setattr(app_engine.main, "ensure_microphone_available", lambda: None)
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    engine._dispatch(app_engine.EngineCommand("start_recording", None, {"_user_recording": True}))
    assert engine.commands.get_nowait().payload["_user_recording"] is False
    engine._dispatch(app_engine.EngineCommand("start_recording", None, {}), user_recording=True)
    assert engine.commands.get_nowait().payload["_user_recording"] is True


def test_cancelled_inflight_asr_does_not_dispatch_transcription(monkeypatch, tmp_path, clip):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("cloud_first"))
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._cloud_recording = True
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: True)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append(kind))

    def interrupted(*_):
        engine._dispatch(app_engine.EngineCommand("abort", None, {}))
        return "现在几点，然后锁屏"

    monkeypatch.setattr(engine, "_cloud_transcribe", interrupted)
    with pytest.raises(app_engine.EngineAbort):
        engine._transcribe_audio(clip)
    assert "transcript" not in events


def test_packaged_run_persists_configuration_outside_the_bundle(monkeypatch, tmp_path):
    import app_engine
    import io
    bundle_env = tmp_path / "bundle" / ".env"
    data_env = tmp_path / "app-data" / ".env"
    monkeypatch.setattr(app_engine.main, "ENV_PATH", bundle_env)
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "configure_resource_paths",
                        lambda: monkeypatch.setattr(app_engine.main, "ENV_PATH", data_env))
    monkeypatch.setattr(engine, "_install_adapters", lambda: None)
    monkeypatch.setattr(engine, "_emit_permission_status", lambda: None)
    monkeypatch.setattr(engine, "_emit_privacy_stats", lambda: None)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)
    monkeypatch.setattr(app_engine.threading, "Thread", lambda **_: type("Worker", (), {
        "start": lambda self: None, "join": lambda self, timeout: None,
    })())
    monkeypatch.setattr(app_engine.sys, "stdin", io.StringIO(
        '{"type":"configure_asr","text":"offline","token":"qwen-audio-3.0-asr-flash"}\n'
        '{"type":"shutdown"}\n'
    ))

    assert engine.run() == 0
    assert not bundle_env.with_name("asr.json").exists()
    assert gateway.read_settings(data_env.with_name("asr.json")).model == gateway.MODELS[1]
