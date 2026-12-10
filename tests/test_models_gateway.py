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
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("cloud_first", gateway.MODELS[0]))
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
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("cloud_first", gateway.MODELS[0]))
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
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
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
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)

    def probe(model, epoch):
        engine._dispatch(app_engine.EngineCommand("configure_asr", None, {"text": "offline", "token": model}))
        return True

    monkeypatch.setattr(engine, "_test_cloud_asr", probe)
    engine._finish_asr_probe(gateway.Settings("cloud_first", gateway.MODELS[0]), 0)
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
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("cloud_first", gateway.MODELS[0]))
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


def test_native_catalog_paginates_and_keeps_non_asr_models():
    calls = []
    def request(req, timeout):
        calls.append(req.full_url)
        assert req.data is None and req.method == "GET"
        return {"output": {"page_size": 1, "total": 2, "models": [
            {"model": "text-model" if len(calls) == 1 else gateway.MODELS[0]},
        ]}}
    base = "https://ws-fixture.cn-beijing.maas.aliyuncs.com/api/v1"
    assert gateway.list_models(base, "mock-key", request=request) == ["text-model", gateway.MODELS[0]]
    assert calls == [base + "/models", base + "/models?page_no=2&page_size=1"]


def test_discovery_produces_list_without_selecting_or_enabling(monkeypatch, tmp_path):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    assert engine._asr_settings == gateway.Settings("offline", "")
    events = []
    key = "mock-discovery-secret"
    endpoint = "https://ws-fixture.cn-beijing.maas.aliyuncs.com/api/v1"
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(gateway, "discover_models", lambda e, k: ([gateway.MODELS[0]], "listed") if (e, k) == (endpoint, key) else ([], "models_empty"))
    engine._asr_catalog_id = "current-request"
    engine._finish_asr_discovery("stale-request", (endpoint, key))
    assert events == []
    engine._finish_asr_discovery("current-request", (endpoint, key))
    assert events == [("asr_catalog", {"id": "current-request", "code": "listed", "models": [gateway.MODELS[0]]})]
    assert engine._asr_settings == gateway.Settings("offline", "")
    assert not (tmp_path / "asr.json").exists()
    engine._dispatch(app_engine.EngineCommand("configure_asr", None, {
        "text": "cloud_first", "token": gateway.MODELS[1], "catalog": "current-request",
        "profile": "19a72269-0638-46bb-9663-fda83b808ba4",
    }))
    assert events[-1][1]["code"] == "configuration"
    assert not engine._asr_probe_running


def test_confirmed_connection_persists_id_but_never_key_or_url(monkeypatch, tmp_path):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    endpoint = "https://ws-fixture.cn-beijing.maas.aliyuncs.com/api/v1"
    key = "mock-asr-key"
    settings = gateway.Settings("cloud_first", gateway.MODELS[0], "19a72269-0638-46bb-9663-fda83b808ba4")
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)
    monkeypatch.setattr(engine, "_test_cloud_asr", lambda model, epoch, connection: connection == (endpoint, key))
    engine._finish_asr_probe(settings, 0, (endpoint, key))
    saved = (tmp_path / "asr.json").read_text()
    assert key not in saved and endpoint not in saved
    assert gateway.read_settings(tmp_path / "asr.json") == settings
    assert engine._asr_connection == (settings.profile, (endpoint, key))


@pytest.mark.parametrize("suffix", ["/compatible-mode/v1", "/api/v1/"])
def test_qianwen_asr_keeps_same_host_and_native_protocol(clip, suffix):
    endpoint = "https://maas.qianwenaiapi.com" + suffix
    def request(req, timeout):
        assert req.get_header("Authorization") == "Bearer mock-key"
        assert req.full_url == "https://maas.qianwenaiapi.com/api/v1" + gateway.ASR_PATH
        return {"output": {"text": "现在几点"}}
    assert gateway.transcribe_cloud(clip, gateway.MODELS[0], endpoint, "mock-key", request=request) == "现在几点"


@pytest.mark.parametrize("endpoint", [
    "https://maas.qianwenaiapi.com.evil.example/compatible-mode/v1",
    "https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1",
    "https://name@maas.qianwenaiapi.com/compatible-mode/v1",
    "https://maas.qianwenaiapi.com/compatible-mode/v1?next=hello",
])
def test_qianwen_alias_never_expands_to_unapproved_hosts(endpoint, clip):
    with pytest.raises(gateway.CloudASRError, match="configuration"):
        gateway.transcribe_qwen(clip, gateway.MODELS[0], endpoint, "mock-key",
                               request=lambda *_: pytest.fail("must not send"))


def test_qianwen_catalog_uses_same_host_native_endpoint(monkeypatch):
    calls = []
    def catalog(address, key):
        calls.append(address)
        return ["unfiltered-text", gateway.MODELS[0]]
    monkeypatch.setattr(gateway, "list_models", catalog)
    assert gateway.discover_models(
        "https://maas.qianwenaiapi.com/compatible-mode/v1", "mock-key"
    ) == (["unfiltered-text", gateway.MODELS[0]], "listed")
    assert calls == [gateway.QIANWEN_NATIVE_BASE]


def test_openai_catalog_keeps_all_model_types_and_exact_supplied_path():
    def request(req, timeout):
        assert req.full_url == "https://vendor.example/custom/v1/models"
        assert req.method == "GET" and req.data is None
        return {"data": [{"id": "vision:any"}, {"id": "text/any"}, {"id": "audio/new"}]}
    assert gateway.list_models("https://vendor.example/custom/v1", "mock", request=request) == [
        "vision:any", "text/any", "audio/new",
    ]


def test_generic_asr_uses_selected_model_and_multipart_not_chat(clip):
    def request(req, timeout):
        assert req.full_url == "https://vendor.example/custom/v1/audio/transcriptions"
        assert req.method == "POST"
        assert req.get_header("Authorization") == "Bearer mock"
        assert req.get_header("Content-type").startswith("multipart/form-data; boundary=")
        assert b'name="model"\r\n\r\naudio/new\r\n' in req.data
        assert clip.read_bytes() in req.data
        return {"text": "现在几点"}
    assert gateway.transcribe_cloud(clip, "audio/new", "https://vendor.example/custom/v1", "mock", request=request) == "现在几点"


@pytest.mark.parametrize("address", ["http://vendor.example/v1", "https://user@vendor.example/v1", "https://vendor.example/v1?key=bad", "https://vendor.example/v1#frag"])
def test_generic_catalog_rejects_unsafe_or_ambiguous_addresses(address):
    with pytest.raises(gateway.CloudASRError, match="invalid_base_url"):
        gateway.list_models(address, "mock", request=lambda *_: pytest.fail("must not send"))


def test_catalog_model_must_pass_probe_before_activation(monkeypatch, tmp_path):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    calls = []
    def thread(*, target, args, daemon):
        class Immediate:
            def start(self):
                target(*args)
        return Immediate()
    monkeypatch.setattr(app_engine.threading, "Thread", thread)
    def test_connection(model, epoch, connection):
        calls.append((model, connection))
        if model != "custom/asr-2026":
            raise gateway.CloudASRError("invalid_response")
        return True
    monkeypatch.setattr(engine, "_test_cloud_asr", test_connection)
    profile = "19a72269-0638-46bb-9663-fda83b808ba4"
    endpoint, key = "https://vendor.example/v1", "mock-key"
    def configure(model):
        engine._dispatch(app_engine.EngineCommand("configure_asr", None, {
            "text": "cloud_first", "token": model,
            "catalog": "response-id", "profile": profile,
        }))
    configure("custom/asr-2026")
    assert not calls
    engine._asr_catalog_id = "response-id"
    engine._asr_catalog = ((endpoint, key), ["general-text", "custom/asr-2026"])
    configure("general-text")
    assert engine._asr_settings.mode == "offline"
    assert not (tmp_path / "asr.json").exists()
    configure("custom/asr-2026")
    assert calls[-1] == ("custom/asr-2026", (endpoint, key))
    assert engine._asr_settings.model == "custom/asr-2026"
    assert key not in str(events) and key not in (tmp_path / "asr.json").read_text()


def test_catalog_accepts_pasted_bearer_format_without_double_prefix():
    def request(req, timeout):
        assert req.get_header("Authorization") == "Bearer test-only-key"
        return {"data": [{"id": "asr/custom"}]}
    assert gateway.list_models("https://vendor.example/v1", "Authorization: Bearer  test-only-key\n",
                               request=request) == ["asr/custom"]


def test_catalog_reasons_distinguish_base_url_from_key():
    with pytest.raises(gateway.CloudASRError, match="invalid_base_url"):
        gateway.list_models("http://vendor.example", "test-only-key")
    with pytest.raises(gateway.CloudASRError, match="invalid_api_key"):
        gateway.list_models("https://vendor.example/v1", "part one")


def test_catalog_supports_model_map_without_filtering_modalities():
    result = {"models": {
        "asr/custom": {"modality": "asr"}, "chat/custom": {"modality": "text"},
        "vision/custom": {"modality": "vision"},
    }}
    assert gateway.list_models("https://vendor.example/v1", "test-only-key",
                               request=lambda *_: result) == ["asr/custom", "chat/custom", "vision/custom"]


@pytest.mark.parametrize(("locked", "secure", "pause", "catalog_code"), [
    (False, True, None, "listed"),
    (False, True, "secure_input", "listed"),
    (False, False, "secure_input", "listed"),
    (True, True, "secure_input", "screen_locked"),
    (None, True, None, "screen_lock_unknown"),
    (False, False, "system_session_suspended", "asr_session_paused"),
])
def test_manual_asr_catalog_is_not_audio_capture(monkeypatch, tmp_path, locked, secure, pause, catalog_code):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._safety_pause_reason = pause
    monkeypatch.setattr(engine, "_read_runtime_safety",
                        lambda: app_engine.permissions.RuntimeSafetyState(locked, secure))
    events, calls = [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    def discover(*connection):
        calls.append(connection)
        return ["sample/text", "sample/asr"], "listed"
    monkeypatch.setattr(gateway, "discover_models", discover)
    class ImmediateThread:
        def __init__(self, *, target, args, daemon):
            self.run = lambda: target(*args)
        def start(self):
            self.run()
    monkeypatch.setattr(app_engine.threading, "Thread", ImmediateThread)
    endpoint, key = "https://vendor.example/v1", "fake-key"
    engine._dispatch(app_engine.EngineCommand("discover_asr_models", "catalog-request",
                                              {"endpoint": endpoint, "apiKey": key}))
    assert events[-1][1]["code"] == catalog_code
    assert calls == ([(endpoint, key)] if catalog_code == "listed" else [])
    assert engine._asr_settings.mode == "offline"
    assert key not in str(events) and not (tmp_path / "asr.json").exists()
    assert not engine._cloud_asr_safe()
    if catalog_code == "listed" and secure:
        engine._dispatch(app_engine.EngineCommand("configure_asr", None, {
            "text": "cloud_first", "token": "sample/asr", "catalog": "catalog-request",
            "profile": "19a72269-0638-46bb-9663-fda83b808ba4",
        }))
        assert events[-1][1]["code"] == "secure_input"


@pytest.mark.parametrize(("mode", "offline", "failure", "expected"), [
    ("offline", False, False, "local"),
    ("cloud_first", True, False, "local"),
    ("cloud_first", False, False, "cloud"),
    ("cloud_first", False, True, "local_fallback"),
    ("local_first", False, True, "failed"),
])
def test_acceptance_log_proves_asr_route_without_content(
    monkeypatch, tmp_path, clip, mode, offline, failure, expected,
):
    import app_engine

    log = tmp_path / "acceptance.jsonl"
    log.touch(mode=0o600)
    monkeypatch.setenv("DASHENG_ACCEPTANCE_LOG", str(log))
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._asr_settings = gateway.Settings(mode, "mock-model")
    engine._cloud_recording = not offline
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: True)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio",
                        lambda *_a, **_k: "现在几点，然厚锁屏" if mode == "local_first" else "本机识别正文")

    def cloud(*_):
        if failure:
            raise gateway.CloudASRError("timeout")
        return "云端识别正文"

    monkeypatch.setattr(engine, "_cloud_transcribe", cloud)
    if expected == "failed":
        with pytest.raises(RuntimeError, match="没听清"):
            engine._transcribe_audio(clip)
    else:
        engine._transcribe_audio(clip)

    events = [json.loads(line) for line in log.read_text().splitlines()]
    routes = [event for event in events if event["type"] == "asr_route"]
    assert len(routes) == 1
    assert routes[0]["mode"] == mode and routes[0]["route"] == expected
    assert set(routes[0]) == {"timestamp_asia_shanghai", "type", "mode", "route"}
    assert all(value not in log.read_text() for value in ["本机识别正文", "云端识别正文", "mock-model", str(clip)])


def test_asr_route_acceptance_log_drops_non_enum_values(monkeypatch, tmp_path):
    import app_engine
    log = tmp_path / "acceptance.jsonl"
    log.touch(mode=0o600)
    monkeypatch.setenv("DASHENG_ACCEPTANCE_LOG", str(log))
    app_engine._write_acceptance_event("asr_route", {"mode": "private", "route": "secret"})
    assert log.read_text() == ""
