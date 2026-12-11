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
    ("local_repair", "现在几点", "现在几点", 0),
    ("local_repair", "给我讲个故事", "现在几点，然后锁屏", 1),
    ("local_repair", "现在几点，然厚锁屏", "现在几点，然后锁屏", 1),
    ("local_repair", "现在极点", "现在几点，然后锁屏", 1),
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


@pytest.mark.parametrize("mode", ["offline", "local_repair"])
def test_gateway_protection_terminates_before_even_checking_upload(mode, clip):
    def forbidden(*_a):
        pytest.fail("已在本机终止，不应尝试走复识")

    result = gateway.route(
        clip, mode=mode, local=lambda: "不要把音量调到30%",
        cloud=forbidden, may_upload=forbidden,
    )

    assert result.protected and result.text == "" and result.notice is None


def test_gateway_protection_discards_protected_cloud_transcript(clip):
    sent = []

    def cloud(path):
        sent.append(path)
        return "我昨天把音量调到30%了"

    result = gateway.route(
        clip, mode="local_repair", local=lambda: "合成陌生命令",
        cloud=cloud, may_upload=lambda: True,
    )

    assert sent == [clip]
    assert result.protected and result.text == "" and result.notice is None


def test_local_repair_must_not_return_general_chat(clip):
    result = gateway.route(clip, mode="local_repair", local=lambda: "现在几点，然厚锁屏",
                           cloud=lambda _: "给我讲故事", may_upload=lambda: True)
    assert result.text == ""
    assert result.notice == "unrecognized"


@pytest.mark.parametrize("status", ["quota", "timeout", "authentication"])
def test_cloud_failure_never_dispatches_unknown(status, clip):
    calls = []
    def cloud(path):
        calls.append(path)
        raise gateway.CloudASRError(status)
    result = gateway.route(clip, mode="local_repair", local=lambda: "查不明确的东西", cloud=cloud, may_upload=lambda: True)
    assert (result.text, result.notice) == ("", status)
    assert calls == [clip]


def test_upload_gate_is_checked_even_after_local_transcription(clip):
    eligible = True
    def local():
        nonlocal eligible
        eligible = False
        return "现在几点，然厚锁屏"
    result = gateway.route(clip, mode="local_repair", local=local,
                           cloud=lambda _: pytest.fail("must not upload"), may_upload=lambda: eligible)
    assert result.text == ""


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
    expected = gateway.Settings("local_repair", "qwen-audio-3.0-asr-flash")
    gateway.write_settings(path, expected)
    assert gateway.read_settings(path) == expected
    assert json.loads(path.read_text()) == {"mode": "local_repair", "model": "qwen-audio-3.0-asr-flash"}
    assert path.stat().st_mode & 0o777 == 0o600
    path.write_text('{"mode":"bad","model":"not-supported"}')
    assert gateway.read_settings(path).mode == "offline"


def test_failed_route_in_engine_disables_cloud_for_quota(monkeypatch, tmp_path, clip):
    import app_engine
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("local_repair", gateway.MODELS[0]))
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._cloud_recording = True
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: True)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: "查询些东西")
    def quota(*_a, **_k):
        raise gateway.CloudASRError("quota")
    monkeypatch.setattr(engine, "_cloud_transcribe", quota)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    with pytest.raises(app_engine.main.UnclearSpeech, match="我没听明白，请重说一遍"):
        engine._transcribe_audio(clip)
    assert gateway.read_settings(tmp_path / "asr.json").mode == "offline"
    assert any(kind == "asr_settings" and fields.get("code") == "quota" for kind, fields in events)


@pytest.mark.parametrize("blocked", ["not_user_recorded", "dictation", "confirmation", "unsafe"])
def test_engine_never_uploads_protected_turns(monkeypatch, tmp_path, clip, blocked):
    import app_engine
    from types import SimpleNamespace
    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("local_repair", gateway.MODELS[0]))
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
    mode = gateway.Settings("local_repair", gateway.MODELS[1])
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
    engine._finish_asr_probe(gateway.Settings("local_repair", gateway.MODELS[0]), 0)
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
    gateway.write_settings(tmp_path / "asr.json", gateway.Settings("local_repair", gateway.MODELS[0]))
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._cloud_recording = True
    monkeypatch.setattr(engine, "_cloud_asr_safe", lambda: True)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append(kind))

    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: "查询些东西")
    def interrupted(*_, **_k):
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
    monkeypatch.setattr(gateway, "discover_models", lambda e, k, **kw: ([gateway.MODELS[0]], "listed") if (e, k) == (endpoint, key) else ([], "models_empty"))
    engine._asr_catalog_id = "current-request"
    engine._finish_asr_discovery("stale-request", (endpoint, key))
    assert events == []
    engine._finish_asr_discovery("current-request", (endpoint, key))
    assert events == [("asr_catalog", {"id": "current-request", "code": "listed", "models": [gateway.MODELS[0]]})]
    assert engine._asr_settings == gateway.Settings("offline", "")
    assert not (tmp_path / "asr.json").exists()
    engine._dispatch(app_engine.EngineCommand("configure_asr", None, {
        "text": "local_repair", "token": gateway.MODELS[1], "catalog": "current-request",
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
    settings = gateway.Settings("local_repair", gateway.MODELS[0], "19a72269-0638-46bb-9663-fda83b808ba4")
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
            "text": "local_repair", "token": model,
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
    def discover(*connection, **kw):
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
            "text": "local_repair", "token": "sample/asr", "catalog": "catalog-request",
            "profile": "19a72269-0638-46bb-9663-fda83b808ba4",
        }))
        assert events[-1][1]["code"] == "secure_input"


@pytest.mark.parametrize(("mode", "offline", "failure", "expected"), [
    ("offline", False, False, "local"),
    ("local_repair", True, False, "local"),
    ("local_repair", False, False, "cloud"),
    ("local_repair", False, True, "failed"),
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
                        lambda *_a, **_k: "现在几点，然厚锁屏" if mode == "local_repair" and not offline else "现在几点")

    def cloud(*_, **_k):
        if failure:
            raise gateway.CloudASRError("timeout")
        return "打开夜览"

    monkeypatch.setattr(engine, "_cloud_transcribe", cloud)
    if expected == "failed":
        with pytest.raises(app_engine.main.UnclearSpeech, match="我没听明白，请重说一遍"):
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

@pytest.mark.parametrize("legacy", ["local_first", "cloud_first"])
def test_old_upload_consent_never_covers_unmatched_recordings(tmp_path, legacy):
    profile = "19a72269-0638-46bb-9663-fda83b808ba4"
    path = tmp_path / "asr.json"
    path.write_text(json.dumps({"mode": legacy, "model": "my-asr", "profile": profile}))
    assert gateway.read_settings(path) == gateway.Settings("offline", "my-asr", profile)
    assert not gateway.valid_settings(legacy, "my-asr", profile)


@pytest.mark.parametrize(("spoken", "remote", "expected", "calls"), [
    ("查询雪山高度", "查询其他东西", "", 1),
    ("可能不是一句命令", "搜网页 雪山高度", "搜网页 雪山高度", 1),
    ("百度一下 雪山高度", None, "百度一下 雪山高度", 0),
    ("查询wifi状态", None, "查询wifi状态", 0),
    ("调小五格", "调小五格", "", 1),
    ("连我的耳机", "关闭其他标签页", "关闭其他标签页", 1),
    ("现在几点", None, "现在几点", 0),
    ("现在几点，然后锁屏", None, "现在几点，然后锁屏", 0),
    ("", "现在几点", "现在几点", 1),
])
def test_explicit_repair_classifies_both_transcripts(clip, spoken, remote, expected, calls):
    events = []
    def local():
        events.append("local")
        return spoken
    def cloud(path):
        assert path == clip
        events.append("remote")
        return remote
    result = gateway.route(clip, mode="local_repair", local=local, cloud=cloud, may_upload=lambda: True)
    assert events == ["local"] + ["remote"] * calls
    assert result.text == expected

@pytest.fixture
def voice_engine(monkeypatch, tmp_path, clip):
    import app_engine

    main = app_engine.main
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._asr_settings = gateway.Settings("local_repair", "mock-asr")
    engine._cloud_recording = True
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "record_audio", lambda _: clip)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: app_engine.permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(engine, "_read_runtime_safety", main.runtime_safety_state)
    monkeypatch.setattr(main, "chat_completion", lambda *_: pytest.fail("未知录音不应进入云端问答"))
    monkeypatch.setattr(main, "append_asr_observation", engine._append_asr_observation)
    monkeypatch.setattr(app_engine, "_original_append_asr_observation", lambda *a, **k: pytest.fail("不应记录转写正文"))
    monkeypatch.setattr(main, "respond", engine._respond)
    return engine


@pytest.mark.parametrize(("mode", "failure", "silent", "retries"), [
    ("offline", None, False, 0),
    ("local_repair", None, False, 1),
    ("local_repair", None, True, 1),
    ("local_repair", "network", False, 1),
    ("local_repair", "quota", False, 1),
])
def test_unclear_voice_turn_displays_and_speaks_only_if_enabled(voice_engine, monkeypatch, mode, failure, silent, retries):
    import app_engine

    engine = voice_engine
    engine._asr_settings = gateway.Settings(mode, "mock-asr")
    engine._session_state.silent_mode = silent
    events, speech, calls = [], [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(app_engine.main, "speak_text", speech.append)
    monkeypatch.setattr(app_engine.main, "handle_browser_search", lambda *_: pytest.fail("不应打开网页"))
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: "帮我查一下奇怪的东西")
    def cloud(path, model, **_k):
        calls.append(path)
        if failure:
            raise gateway.CloudASRError(failure)
        return "查询还是不懂的东西"
    monkeypatch.setattr(engine, "_cloud_transcribe", cloud)
    assert app_engine.main.run_voice_turn(engine._session_state)
    assert len(calls) == retries
    assert [fields["text"] for kind, fields in events if kind == "assistant_reply"] == ["我没听明白，请重说一遍"]
    assert speech == ([] if silent else ["我没听明白，请重说一遍"])
    assert not any(kind in {"action_started", "confirmation_required", "transcript"} for kind, _ in events)


@pytest.mark.parametrize(("fixed", "risk"), [("关闭其他标签页", "R2"), ("现在几点，然后锁屏", "R3")])
def test_repaired_commands_use_existing_confirmation_gates(voice_engine, monkeypatch, fixed, risk):
    import app_engine
    import orchestration_actions

    engine = voice_engine
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: "这次本地没有识别出来")
    calls = []
    def remote(path, model, **_k):
        calls.append(path)
        return fixed
    monkeypatch.setattr(engine, "_cloud_transcribe", remote)
    monkeypatch.setattr(app_engine.main, "tab_close_target", lambda: {"app": "Safari", "pid": 10, "window_id": "fixture"})
    monkeypatch.setattr(orchestration_actions, "lock_screen", lambda: pytest.fail("未确认不能锁屏"))
    monkeypatch.setattr(app_engine.main, "speak_text", lambda *_: None)
    monkeypatch.setattr(app_engine.main, "present_orchestration", lambda progress, state, **_:
                        app_engine.main.store_orchestration_progress(progress, state))
    assert app_engine.main.run_voice_turn(engine._session_state)
    pending = engine._session_state.pending_orchestration
    assert len(calls) == 1 and pending.pending_kind == "confirm"
    assert pending.plan.steps[pending.pending_step_index - 1].risk == risk


@pytest.mark.parametrize("context", ["wake", "pending", "deferred", "dictation", "reading_confirmation",
                                     "locked", "secure", "no_keychain"])
def test_unmatched_recording_cannot_trigger_upload_in_protected_context(voice_engine, monkeypatch, clip, context):
    import app_engine
    state = voice_engine._session_state
    if context == "wake":
        voice_engine._cloud_recording = False
    elif context == "pending":
        state.pending_orchestration = object()
    elif context == "deferred":
        state.deferred_orchestration = object()
    elif context == "dictation":
        state.dictation_mode = True
    elif context == "reading_confirmation":
        state.pending_read_text = "fixture"
    elif context == "no_keychain":
        voice_engine._asr_settings = gateway.Settings("local_repair", "mock", "19a72269-0638-46bb-9663-fda83b808ba4")
    else:
        monkeypatch.setattr(voice_engine, "_read_runtime_safety",
                            lambda: app_engine.permissions.RuntimeSafetyState(context == "locked", context == "secure"))
    unknown = "查询未识别的内容"
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: unknown)
    monkeypatch.setattr(voice_engine, "_cloud_transcribe", lambda *_: pytest.fail("不应上传"))
    if context in {"pending", "dictation"}:
        assert voice_engine._route_asr(clip, clip) == unknown
    else:
        with pytest.raises(app_engine.main.UnclearSpeech):
            voice_engine._route_asr(clip, clip)


def test_known_local_execution_failure_is_not_asr_failure(voice_engine, monkeypatch):
    import app_engine
    from tab_control import TabOutcome
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: "下一个标签页")
    monkeypatch.setattr(voice_engine, "_cloud_transcribe", lambda *_: pytest.fail("不得上云"))
    monkeypatch.setattr(app_engine.main, "handle_tab_command", lambda _: TabOutcome(False, "找不到可用的标签页"))
    speech = []
    monkeypatch.setattr(app_engine.main, "speak_text", speech.append)
    assert app_engine.main.run_voice_turn(voice_engine._session_state)
    assert speech == ["找不到可用的标签页"]

@pytest.mark.parametrize("text", ["读刚才回复", "现在几点", "看看我的自动化"])
def test_local_commands_outside_or_inside_top50_need_no_remote(voice_engine, monkeypatch, clip, text):
    import app_engine
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: text)
    monkeypatch.setattr(voice_engine, "_cloud_transcribe", lambda *_: pytest.fail("明确指令不复识"))
    assert voice_engine._route_asr(clip, clip) == text


@pytest.mark.parametrize("text", ["百度地图", "百度一下", "搜网页", "打开 Safari 然后听不清"])
def test_broad_app_or_search_target_is_not_an_explicit_command(text):
    assert not gateway.recognized_command(text)


def test_old_protocol_cannot_start_test_even_with_a_valid_selection(voice_engine, monkeypatch):
    import app_engine
    engine = voice_engine
    engine._asr_settings = gateway.Settings()
    engine._asr_catalog_id = "fixture"
    engine._asr_catalog = (("https://example.test/v1", "mock-key"), ["mock-asr"])
    monkeypatch.setattr(app_engine.threading, "Thread", lambda **_: pytest.fail("旧启用操作不等于新版授权"))
    for old in ("cloud_first", "local_first"):
        engine._dispatch(app_engine.EngineCommand("configure_asr", None, {
            "text": old, "token": "mock-asr", "catalog": "fixture",
            "profile": "19a72269-0638-46bb-9663-fda83b808ba4"}))
    assert engine._asr_settings.mode == "offline"


@pytest.mark.parametrize("cancel", ["offline", "discard"])
@pytest.mark.parametrize("already_sent", [False, True])
def test_revoked_asr_catalog_cannot_send_late_or_restore_draft(monkeypatch, tmp_path, cancel, already_sent):
    import app_engine

    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_asr_settings_block", lambda **kwargs: None)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    connection = ("https://example.test/v1", "synthetic-key")
    current = gateway.Settings("local_repair", gateway.MODELS[0], "00000000-0000-0000-0000-000000000001")
    engine._asr_settings = current
    engine._asr_catalog_id = "abandoned"

    def revoke():
        if cancel == "offline":
            command = app_engine.EngineCommand("configure_asr", None, {"text": "offline", "token": current.model})
        else:
            command = app_engine.EngineCommand("discard_asr_catalog", None, {"token": "abandoned"})
        engine._dispatch(command)

    sent = []

    def discover(*args, **kwargs):
        sent.append(args)
        if already_sent:
            revoke()
        return [gateway.MODELS[0]], "listed"

    monkeypatch.setattr(gateway, "discover_models", discover)
    if not already_sent:
        revoke()
    engine._finish_asr_discovery("abandoned", connection)
    assert sent == ([connection] if already_sent else [])
    assert not any(kind == "asr_catalog" for kind, _ in events)
    assert engine._asr_catalog is None
    assert engine._asr_settings.mode == ("offline" if cancel == "offline" else current.mode)
    engine._dispatch(app_engine.EngineCommand("configure_asr", None, {
        "text": "local_repair", "token": current.model, "catalog": "abandoned", "profile": current.profile,
    }))
    assert events[-1][1]["code"] == "configuration"


def test_revoking_draft_during_synthetic_probe_preserves_live_configuration(monkeypatch, tmp_path):
    import app_engine

    monkeypatch.setattr(app_engine.main, "ENV_PATH", tmp_path / ".env")
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(app_engine, "emit_event", lambda *a, **kw: None)
    current = gateway.Settings("local_repair", gateway.MODELS[0])
    engine._asr_settings = current
    engine._asr_probe_running = True
    engine._asr_catalog_id = "abandoned"
    def probe(*args):
        engine._dispatch(app_engine.EngineCommand("discard_asr_catalog", None, {"token": "abandoned"}))
        return True
    monkeypatch.setattr(engine, "_test_cloud_asr", probe)
    engine._finish_asr_probe(gateway.Settings("local_repair", gateway.MODELS[1]), 0)
    assert engine._asr_settings == current
    assert not engine._asr_probe_running
    assert not (tmp_path / "asr.json").exists()


def test_revoked_native_catalog_stops_before_requesting_next_page():
    calls = []
    def send(req, timeout):
        calls.append(req.get_method())
        return {"output": {"models": [{"model": "synthetic-asr"}], "total": 2, "page_size": 1}}

    with pytest.raises(gateway.CloudASRError, match="unavailable"):
        gateway.list_models("https://vendor.test/v1", "synthetic-key",
                            request=send, may_request=lambda: not calls)
    assert calls == ["GET"]


@pytest.mark.parametrize("ingress", ["spoken", "text"])
@pytest.mark.parametrize("backend_fails", [False, True])
@pytest.mark.parametrize(("utterance", "alias_target", "level", "reply"), [
    ("把声音设为三成", None, 30, "音量 30%"),
    ("嗯，音量调到30%", None, 30, "音量 30%"),
    ("呃，声音调到150%", None, 100, "音量 100%（已到上限）"),
    ("音量调到150%", None, 100, "音量 100%（已到上限）"),
    ("嗯，把音量调到百分之三十", None, 30, "音量 30%"),
    ("呃，声音调到３０％", None, 30, "音量 30%"),
    ("嗯，音量调到30%", "音量调到65%", 65, "音量 65%"),
])
def test_explicit_spoken_ratio_uses_existing_volume_write_audit_and_undo(
    voice_engine, monkeypatch, ingress, backend_fails, utterance, alias_target, level, reply,
):
    from unittest.mock import Mock
    import app_engine
    import fastpath
    from undo import UndoRecord

    engine = voice_engine
    state = engine._session_state
    state.silent_mode = True
    state.last_undo = UndoRecord("既有多步", ({"kind": "volume"}, {"kind": "appearance"}))
    # 走现有 GUI 文本命令和主动转写入口，设备与文本观测使用替身。
    observation = Mock()
    monkeypatch.setattr(app_engine, "_original_append_asr_observation", observation)
    monkeypatch.setattr(app_engine.main, "resolve_alias", lambda _text: alias_target)
    local = Mock(return_value=utterance)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", local)
    microphone = Mock(side_effect=AssertionError("禁止打开真实麦克风"))
    monkeypatch.setattr(app_engine.main.sd, "InputStream", microphone)
    if ingress == "text":
        assert engine._dispatch(app_engine.EngineCommand("submit_text", None, {"text": utterance}))
        monkeypatch.setattr(app_engine.main, "record_audio", engine._record_audio)
    monkeypatch.setattr(engine, "_cloud_transcribe", Mock(side_effect=AssertionError("不用云端")))
    write = Mock(side_effect=RuntimeError("合成音量失败") if backend_fails else None)
    monkeypatch.setattr(fastpath, "run_osascript", write)
    monkeypatch.setattr(fastpath, "read_current_volume", lambda: level)
    audit = Mock()
    monkeypatch.setattr(app_engine.main.action_audit, "append_completed_action", audit)
    legacy = Mock(wraps=app_engine.main.handle_volume_command)
    monkeypatch.setattr(app_engine.main, "handle_volume_command", legacy)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))

    if backend_fails:
        with pytest.raises(RuntimeError, match="合成音量失败"):
            app_engine.main.run_voice_turn(state)
        audit.assert_not_called()
        assert not any(kind == "assistant_reply" for kind, _ in events)
    else:
        assert app_engine.main.run_voice_turn(state)
        assert [fields["text"] for kind, fields in events if kind == "assistant_reply"] == [reply]
        audit.assert_called_once_with(intent="sys.volume.set", risk="R1", source="fastpath")

    write.assert_called_once_with(f"set volume output volume {level}")
    engine._cloud_transcribe.assert_not_called()
    legacy.assert_not_called()
    microphone.assert_not_called()
    assert local.call_count == (1 if ingress == "spoken" else 0)
    if ingress == "spoken":
        observation.assert_not_called()
    assert state.pending_orchestration is None
    assert state.last_undo is not None
    assert state.last_undo.snapshots == ({"kind": "appearance"},)


@pytest.mark.parametrize("utterance", ["音量降30个百分点", "音量调到30 percent", "嗯，音量调到30"])
def test_r001_without_explicit_absolute_percentage_does_not_gain_a_write(voice_engine, monkeypatch, utterance):
    from unittest.mock import Mock

    import app_engine
    import fastpath
    from intent_matcher import match_intent

    match = match_intent(utterance)
    assert match is not None and match.rid == "R001"
    engine = voice_engine
    engine._session_state.silent_mode = True
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: utterance)
    write = Mock()
    upload = Mock()
    legacy = Mock(wraps=app_engine.main.handle_volume_command)
    monkeypatch.setattr(app_engine.main, "handle_volume_command", legacy)
    monkeypatch.setattr(fastpath, "run_osascript", write)
    monkeypatch.setattr(engine, "_cloud_transcribe", upload)

    assert app_engine.main.run_voice_turn(engine._session_state)
    write.assert_not_called()
    upload.assert_not_called()
    if utterance != "嗯，音量调到30":
        legacy.assert_not_called()


@pytest.mark.parametrize("local_text", ["不要把声音设为三成", "我昨天把声音设为三成了"])
def test_protected_spoken_ratio_keeps_existing_local_stop(voice_engine, monkeypatch, local_text):
    from unittest.mock import Mock
    import app_engine
    import fastpath

    engine = voice_engine
    engine._session_state.silent_mode = True
    write = Mock()
    monkeypatch.setattr(fastpath, "run_osascript", write)
    upload = Mock(return_value="音量调到30%")
    monkeypatch.setattr(engine, "_cloud_transcribe", upload)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: local_text)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))

    assert app_engine.main.run_voice_turn(engine._session_state)
    upload.assert_not_called()
    write.assert_not_called()
    assert engine._session_state.pending_orchestration is None
    assert [fields["text"] for kind, fields in events if kind == "assistant_reply"] == [
        app_engine.main.REPEAT_COMMAND_PROMPT,
    ]


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize(("local_text", "repair_text", "attempts", "volume", "route"), [
    ("不要把音量调到30%", "音量调到30%", 0, False, "local"),
    ("我昨天把音量调到30%了", "音量调到30%", 0, False, "local"),
    ("刚才已经把声音开到最大了", "音量调到100%", 0, False, "local"),
    ("刚才已经把音量调到30%了", "音量调到30%", 0, False, "local"),
    ("这次本地没有识别出来", "音量调到30%", 1, True, "cloud"),
    ("这次本地没有识别出来", "不要把音量调到30%", 1, False, "failed"),
])
def test_protected_volume_voice_turn_does_not_repair_or_execute(
    voice_engine, monkeypatch, native, local_text, repair_text, attempts, volume, route,
):
    from io import BytesIO
    from types import SimpleNamespace
    from unittest.mock import Mock
    import app_engine
    import fastpath

    engine = voice_engine
    profile = "00000000-0000-0000-0000-000000000001"
    endpoint = gateway.QIANWEN_NATIVE_BASE if native else "https://example.invalid/v1"
    model = gateway.MODELS[0] if native else "fixture-asr"
    settings = gateway.Settings("local_repair", model, profile)
    engine._asr_settings = settings
    engine._asr_connection = (profile, (endpoint, "fixture-key"))
    engine._cloud_capture_generation = engine._asr_epoch
    engine._session_state.silent_mode = True
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: local_text)
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    write_volume = Mock()
    monkeypatch.setattr(fastpath, "run_osascript", write_volume)
    monkeypatch.setattr(fastpath, "read_current_volume", lambda: 30)
    ask_model = Mock()
    monkeypatch.setattr(app_engine.main, "chat_completion", ask_model)
    usage = Mock()
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", usage)
    reply = {"output": {"text": repair_text}} if native else {"text": repair_text}
    opener = Mock(side_effect=lambda req, **kw: BytesIO(json.dumps(reply).encode()))
    monkeypatch.setattr(gateway, "build_opener", lambda *_a: SimpleNamespace(open=opener))

    assert app_engine.main.run_voice_turn(engine._session_state)
    assert opener.call_count == usage.call_count == attempts
    if attempts:
        assert opener.call_args.args[0].get_method() == "POST"
    ask_model.assert_not_called()
    assert [fields["route"] for kind, fields in events if kind == "asr_route"] == [route]
    assert not any(kind in {"asr_fallback", "confirmation_required"} for kind, _ in events)
    assert engine._asr_settings == settings
    if volume:
        write_volume.assert_called_once_with("set volume output volume 30")
    else:
        write_volume.assert_not_called()
        assert engine._session_state.pending_orchestration is None
        assert [fields["text"] for kind, fields in events if kind == "assistant_reply"] == [
            app_engine.main.REPEAT_COMMAND_PROMPT,
        ]


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("when", ["unchanged", "offline", "destination", "locked", "secure", "unknown", "inflight"])
def test_active_asr_rechecks_authorization_at_http_boundary(voice_engine, monkeypatch, clip, native, when):
    from unittest.mock import MagicMock
    import app_engine

    engine = voice_engine
    profile = "00000000-0000-0000-0000-000000000001"
    endpoint = gateway.QIANWEN_NATIVE_BASE if native else "https://example.invalid/v1"
    model = gateway.MODELS[0] if native else "fixture-asr"
    engine._asr_settings = gateway.Settings("local_repair", model, profile)
    engine._asr_connection = (profile, (endpoint, "fixture-key"))
    engine._cloud_capture_generation = engine._asr_epoch
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **k: "这次本地没有识别出来")
    events, usage = [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", lambda *, synthetic, expected_generation: usage.append(synthetic))
    opener = MagicMock()

    def switch_offline():
        engine._dispatch(app_engine.EngineCommand("configure_asr", None, {"text": "offline", "token": model}))

    def send(req, **_):
        assert usage == []
        assert req.get_method() == "POST"
        assert req.full_url.startswith(endpoint)
        assert req.data
        if when == "inflight":
            switch_offline()
        reply = {"output": {"text": "现在几点"}} if native else {"text": "现在几点"}
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(reply).encode()
        return response

    def prepare(*_):
        if when == "offline":
            switch_offline()
        elif when == "destination":
            engine._dispatch(app_engine.EngineCommand("restore_asr_connection", None, {
                "token": profile, "endpoint": "https://other.invalid/v1", "apiKey": "other-key",
            }))
        elif when in {"locked", "secure", "unknown"}:
            state = app_engine.permissions.RuntimeSafetyState(
                None if when == "unknown" else when == "locked", when == "secure",
            )
            monkeypatch.setattr(engine, "_read_runtime_safety", lambda: state)
        return opener

    opener.open.side_effect = send
    monkeypatch.setattr(gateway, "build_opener", prepare)
    if when == "unchanged":
        assert engine._route_asr(clip, clip) == "现在几点"
    else:
        with pytest.raises((app_engine.EngineAbort, app_engine.main.UnclearSpeech)):
            engine._route_asr(clip, clip)
    if when in {"unchanged", "inflight"}:
        opener.open.assert_called_once()
        assert usage == [False]
    else:
        opener.open.assert_not_called()
        assert usage == []
        assert not any(fields.get("route") == "cloud" for _, fields in events)


@pytest.mark.parametrize("when", ["unchanged", "withdrawn", "inflight"])
def test_synthetic_asr_rechecks_draft_at_http_boundary(voice_engine, monkeypatch, clip, when):
    from unittest.mock import MagicMock
    import app_engine

    engine = voice_engine
    engine._asr_settings = gateway.Settings()
    engine._asr_probe_running = True
    engine._asr_catalog_id = "fixture-draft"
    endpoint = "https://example.invalid/v1"
    settings = gateway.Settings("local_repair", "fixture-asr", "00000000-0000-0000-0000-000000000002")
    usage = []
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)
    monkeypatch.setattr(app_engine.subprocess, "run", lambda *_a, **_k: None)
    monkeypatch.setattr(gateway, "_read_clip", lambda _: clip.read_bytes())
    monkeypatch.setattr(gateway.privacy_usage, "record_asr_request", lambda *, synthetic, expected_generation: usage.append(synthetic))
    opener = MagicMock()

    def revoke_draft():
        engine._dispatch(app_engine.EngineCommand("discard_asr_catalog", None, {"token": "fixture-draft"}))

    def send(req, **_):
        assert usage == []
        assert req.get_method() == "POST"
        if when == "inflight":
            revoke_draft()
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"text":"fixture sentence"}'
        return response

    def prepare(*_):
        if when == "withdrawn":
            revoke_draft()
        return opener

    opener.open.side_effect = send
    monkeypatch.setattr(gateway, "build_opener", prepare)
    engine._finish_asr_probe(settings, engine._asr_epoch, (endpoint, "fixture-key"))
    assert engine._asr_settings == (settings if when == "unchanged" else gateway.Settings())
    if when == "withdrawn":
        opener.open.assert_not_called()
        assert usage == []
    else:
        opener.open.assert_called_once()
        assert usage == [True]


@pytest.mark.parametrize(("utterance", "unit", "rid"), [
    ("嗯，音量调到30%", "percent", "R001"),
    ("把音量调到百分之三十", "percent", "R001"),
    ("音量降30个百分点", "percentage_points", "R001"),
    ("嗯，音量调到30", "unspecified", "R001"),
    ("音量调到30 percent", "other_percent", "R001"),
    ("音量降低百分之三十", None, "R007"),
    ("把音量减小百分之三十", None, "R007"),
    ("降低百分之三十", None, "R007"),
    ("把音量调到三成", None, "R002A"),
])
def test_existing_volume_match_keeps_r001_unit_origin_without_changing_volume_slots(utterance, unit, rid):
    from intent_matcher import match_intent

    match = match_intent(utterance)
    assert match is not None and match.rid == rid
    assert match.absolute_volume_unit == unit
    if rid == "R001":
        assert match.slots == {"value": 30, "requested_value": 30}
    elif rid == "R007":
        assert match.slots == {"direction": "down", "step": 30}
    else:
        assert match.slots == {"value": 30}


@pytest.mark.parametrize("utterance", [
    "音量降30个百分点，然后现在几点",
    "音量调到40%，然后音量降30个百分点，然后现在几点",
    "音量降30个百分点，然后锁屏",
])
def test_ambiguous_absolute_volume_unit_blocks_whole_plan_before_dispatch(voice_engine, monkeypatch, utterance):
    from unittest.mock import Mock

    import app_engine
    import fastpath
    import orchestration_actions

    engine = voice_engine
    engine._session_state.silent_mode = True
    events = []
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **fields: events.append((name, fields)))
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *a, **kw: utterance)
    # 若被误分派，替身确实先修改音量，能让旧写法复现错误路径。
    current = [50]
    write = Mock(side_effect=lambda command: current.__setitem__(0, int(command.rsplit(" ", 1)[1])))
    monkeypatch.setattr(fastpath, "run_osascript", write)
    monkeypatch.setattr(orchestration_actions, "read_output_audio_state", lambda: (current[0], False))
    lock = Mock()
    monkeypatch.setattr(orchestration_actions, "lock_screen", lock)
    transfer = Mock()
    monkeypatch.setattr(engine, "_cloud_transcribe", transfer)

    assert app_engine.main.run_voice_turn(engine._session_state)
    write.assert_not_called()
    lock.assert_not_called()
    transfer.assert_not_called()
    assert engine._session_state.pending_orchestration is None
    assert not any(name in {"confirmation_required", "plan", "action_started"} for name, _ in events)
    assert [fields["route"] for name, fields in events if name == "asr_route"] == ["local"]
    assert any("百分点" in fields["text"] and "未执行" in fields["text"]
               for name, fields in events if name == "assistant_reply")


@pytest.mark.parametrize(("utterance", "expected"), [
    ("降低百分之三十", None),
    ("音量降低百分之三十", "set volume output volume 20"),
    ("把音量减小百分之三十", "set volume output volume 20"),
    ("音量调到30", "set volume output volume 30"),
])
def test_absolute_percent_change_keeps_relative_and_old_unitless_semantics(voice_engine, monkeypatch, utterance, expected):
    from unittest.mock import Mock

    import app_engine
    import fastpath

    engine = voice_engine
    engine._session_state.silent_mode = True
    monkeypatch.setattr(fastpath, "read_current_volume", lambda: 50)
    monkeypatch.setattr(app_engine, "_original_append_asr_observation", Mock())
    write = Mock()
    monkeypatch.setattr(fastpath, "run_osascript", write)

    assert engine._dispatch(app_engine.EngineCommand("submit_text", None, {"text": utterance}))
    monkeypatch.setattr(app_engine.main, "record_audio", engine._record_audio)
    assert app_engine.main.run_voice_turn(engine._session_state)
    if expected is None:
        write.assert_not_called()
    else:
        write.assert_called_once_with(expected)


@pytest.mark.parametrize(("name", "legacy_name"), [
    ("预算30个百分点", "预算30%"),
    ("Budget30percent", "budget30%"),
])
def test_kept_volume_unit_does_not_change_other_plan_payloads(name, legacy_name):
    from intent_matcher import match_intent
    from orchestration import build_multi_action_plan

    match = match_intent(f"退出{name}和备忘录，然后现在几点")
    assert match is not None and match.intent == "agent.multi_action"
    plan = build_multi_action_plan(match)
    assert [(step.intent, step.slots) for step in plan.steps] == [
        ("app.quit", {"app": legacy_name, "force": False}),
        ("app.quit", {"app": "Notes", "force": False}),
        ("sys.status.query", {"target": "time"}),
    ]
