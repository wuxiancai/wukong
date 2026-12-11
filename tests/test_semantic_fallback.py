"""云端语义仅能提议允许的现有动作；这里始终使用假传输。"""
import json

import pytest

import models_gateway as gateway


ENDPOINT = "https://semantic.invalid/v1"
KEY = "test-semantic-not-a-real-token"


def completion(content, **fields):
    return {"choices": [{"finish_reason": "stop", "message": {"content": content, **fields}}]}


@pytest.mark.parametrize("text", ["打开夜览模式", "请帮我把夜览功能开启。"])
def test_qualified_text_posts_one_short_turn_without_audio_or_context(text):
    sent = []

    def fake(req, timeout, *, before_send=None):
        before_send()
        assert 0 < timeout <= 5
        assert req.full_url == ENDPOINT + "/chat/completions"
        assert req.get_header("Authorization") == "Bearer " + KEY
        payload = json.loads(req.data)
        sent.append(payload)
        assert set(payload) == {"model", "messages", "response_format", "max_completion_tokens", "reasoning_effort"}
        assert payload["max_completion_tokens"] <= 256
        assert payload["model"] == "router-model"
        assert payload["reasoning_effort"] == "none"
        assert [message["role"] for message in payload["messages"]] == ["system", "user"]
        assert payload["messages"][1]["content"] == text.rstrip("。")
        fmt = payload["response_format"]
        assert fmt["type"] == "json_schema" and fmt["json_schema"]["strict"] is True
        return completion('{"intent":"sys.nightshift.set","state":"on"}')

    result = gateway.propose_semantic_intent(text, "router-model", ENDPOINT, KEY,
                                            thinking=False, thinking_control="reasoning_effort",
                                            may_send=lambda: True, request=fake)
    assert result.intent == "sys.nightshift.set"
    assert result.slots == {"state": "on"}
    assert (result.rid, result.risk) == ("R061", "R1")
    assert len(sent) == 1


@pytest.mark.parametrize("text", [
    "", "打开夜览模式并且打开夜览功能", "不要打开夜览模式", "刚才把夜览关了", "开启夜览？",
    "解释怎么打开夜览模式", "把夜览调整一下", "关闭再开启夜览", "昨天已开启夜览模式",
    "帮我替张三打开夜览模式", "让我把2026夜览打开", "打开夜览模式/path", "打开夜览模式\n秘密",
    "告诉李老师打开夜览模式", "把夜览模式发给谁", "夜览模式",
])
def test_sensitive_or_structurally_unsafe_input_never_reaches_transport(text):
    def forbidden(*args, **kwargs):
        pytest.fail("不可发送的文字不能进入传输")
    assert gateway.propose_semantic_intent(text, "router-model", ENDPOINT, KEY,
                                           thinking=False, thinking_control="reasoning_effort",
                                           may_send=forbidden, request=forbidden) is None


@pytest.mark.parametrize("content,extra", [
    ('{"intent":"sys.nightshift.set","state":"off"}', {}),
    ('{"intent":"sys.nightshift.set","state":true}', {}),
    ('{"intent":"sys.nightshift.set","state":"on","risk":"R0"}', {}),
    ('{"intent":"sys.nightshift.set","state":"off","state":"on"}', {}),
    ('{"intent":"shortcut.run","state":"on"}', {}),
    ('{"intent":"sys.power","state":"on"}', {}),
    ('{"intent":"clarify","state":null}', {}),
    ('{"intent":"sys.nightshift.set","state":"on"}', {"tool_calls":[{}]}),
    ('{"intent":"sys.nightshift.set","state":"on"}', {"refusal":"no"}),
    ('not JSON', {}),
])
def test_untrusted_provider_cannot_supply_inverted_or_executable_other_output(content, extra):
    assert gateway.propose_semantic_intent("打开夜览模式", "router-model", ENDPOINT, KEY,
                                           thinking=False, thinking_control="reasoning_effort",
                                           may_send=lambda: True,
                                           request=lambda *_args, **_kwargs: completion(content, **extra)) is None


def test_revocation_inside_transport_cannot_return_a_proposal():
    allowed = True
    def fake(_req, _timeout, *, before_send=None):
        nonlocal allowed
        before_send()
        allowed = False
        return completion('{"intent":"sys.nightshift.set","state":"on"}')
    assert gateway.propose_semantic_intent("打开夜览模式", "router-model", ENDPOINT, KEY,
                                           thinking=False, thinking_control="reasoning_effort",
                                           may_send=lambda: allowed, request=fake) is None


def test_thinking_off_needs_explicit_provider_control_without_silent_retry():
    def forbidden(*args, **kwargs):
        pytest.fail("无法保证关闭时不能上传")
    with pytest.raises(gateway.CloudASRError, match="thinking_unsupported"):
        gateway.propose_semantic_intent("打开夜览模式", "router-model", ENDPOINT, KEY,
                                        thinking=False, thinking_control="provider_default",
                                        may_send=lambda: True, request=forbidden)


@pytest.mark.parametrize(
    "text,authorized,pending,late_status,local_repair,expected_posts,expected_action",
    [
        ("打开夜览模式", True, None, None, False, 1, True),
        ("请帮我把夜览功能开启。", True, None, None, True, 1, True),
        ("打开夜览", True, None, None, False, 0, True),
        ("打开夜览模式", False, None, None, False, 0, False),
        ("不要打开夜览模式", True, None, None, False, 0, False),
        ("打开夜览模式，请发给张三", True, None, None, False, 0, False),
        ("打开夜览模式", True, "reading", None, False, 0, False),
        ("打开夜览模式", True, None, "revoke", True, 1, False),
        ("打开夜览模式", True, None, "switch_model", False, 1, False),
        ("打开夜览模式", True, None, "abort", True, 1, False),
        ("打开夜览模式", True, None, "timeout", True, 1, False),
        ("打开夜览模式", True, None, "locked_before_execute", False, 1, False),
        ("打开夜览模式", True, None, "revoke_during_shortcut_lookup", False, 1, False),
        ("打开夜览模式", True, None, "slow_transport", True, 1, False),
    ],
)
def test_app_normal_voice_turn_reuses_original_execution_and_no_other_cloud(
    text, authorized, pending, late_status, local_repair, expected_posts, expected_action,
    monkeypatch, tmp_path,
):
    from io import BytesIO
    import threading
    from types import SimpleNamespace
    from unittest.mock import Mock

    import app_engine
    import fastpath
    import main
    import permissions

    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    semantic_profile = "ea098def-3ae5-46d1-976a-988d41d7a89c"
    engine._semantic_settings = gateway.SemanticSettings(
        authorized, "router-model", semantic_profile, False, "reasoning_effort", ENDPOINT,
    )
    engine._semantic_connection = (semantic_profile, (ENDPOINT, KEY))
    engine._asr_settings = gateway.Settings("local_repair" if local_repair else "offline", "fake-asr")
    state = engine._session_state
    state.silent_mode = True
    if pending == "reading":
        state.pending_read_text = "SYNTHETIC PRIVATE READING"
    if late_status == "locked_before_execute":
        # No runtime lock; only this synthetic read can become unsafe.
        baseline_safe = engine._read_runtime_safety
    else:
        baseline_safe = None
    always_safe = lambda: permissions.RuntimeSafetyState(False, False)
    monkeypatch.setattr(main, "runtime_safety_state", always_safe)
    monkeypatch.setattr(engine, "_read_runtime_safety", always_safe)

    def record(path):
        engine._cloud_recording = True
        engine._cloud_capture_generation = engine._asr_epoch
        engine._semantic_capture_generation = engine._semantic_epoch
        return path

    monkeypatch.setattr(main, "record_audio", record)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_kw: text)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(main, "chat_completion", Mock(side_effect=AssertionError("no cloud Q&A")))
    monkeypatch.setattr(engine, "_cloud_transcribe", Mock(side_effect=AssertionError("no cloud ASR")))
    monkeypatch.setenv("DASHENG_NIGHT_SHIFT_ON_SHORTCUT", "synthetic-night-shift")
    def list_shortcuts(**_):
        if late_status == "revoke_during_shortcut_lookup":
            engine._dispatch(app_engine.EngineCommand("configure_semantic", None, {"value": False}))
        return ["synthetic-night-shift"]
    monkeypatch.setattr(fastpath, "list_shortcut_names", list_shortcuts)
    shortcut = Mock()
    monkeypatch.setattr(fastpath, "run_shortcut", shortcut)
    posts = []
    replies = []
    monkeypatch.setattr(main, "respond", lambda reply, *_a, **_k: replies.append(reply))

    release_transport = threading.Event()
    if late_status == "slow_transport":
        monkeypatch.setattr(gateway, "SEMANTIC_TIMEOUT", 0.15)

    def open_request(req, *, timeout):
        posts.append(req.full_url)
        if late_status == "slow_transport":
            assert release_transport.wait(2)
        assert json.loads(req.data)["messages"][1]["content"] == text.rstrip("。")
        if late_status == "revoke":
            engine._dispatch(app_engine.EngineCommand("configure_semantic", None, {"value": False}))
        if late_status == "switch_model":
            engine._semantic_epoch += 1
        if late_status == "abort":
            engine._dispatch(app_engine.EngineCommand("abort", None, {}))
        if late_status == "timeout":
            raise TimeoutError()
        return BytesIO(json.dumps(completion('{"intent":"sys.nightshift.set","state":"on"}')).encode())

    monkeypatch.setattr(gateway, "build_opener", lambda *_: SimpleNamespace(open=open_request))
    if baseline_safe is not None:
        original = main.transcribe_audio

        def lock_after_proposal(path):
            result = original(path)
            monkeypatch.setattr(engine, "_read_runtime_safety",
                                lambda: permissions.RuntimeSafetyState(True, False))
            return result

        monkeypatch.setattr(main, "transcribe_audio", lock_after_proposal)

    try:
        assert main.run_voice_turn(state)
    except (app_engine.EngineAbort, main.TextTurnCancelled):
        assert late_status in {"abort", "locked_before_execute", "revoke_during_shortcut_lookup"}
    if late_status == "slow_transport":
        try:
            inflight = engine._semantic_inflight
            assert inflight is not None and not inflight.is_set()
            assert replies == [main.REPEAT_COMMAND_PROMPT]
            monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_kw: "现在几点")
            monkeypatch.setattr(main, "query_current_time", lambda: "现在是 07:42")
            assert main.run_voice_turn(state)
            assert replies[-1] == "现在是 07:42"
        finally:
            release_transport.set()
        assert inflight is not None and inflight.wait(2)
    assert posts == [ENDPOINT + "/chat/completions"] * expected_posts
    assert shortcut.call_count == int(expected_action)
    assert main.chat_completion.call_count == engine._cloud_transcribe.call_count == 0
    if expected_action:
        assert "已通过快捷指令开启夜览" in replies


def test_semantic_settings_require_new_purpose_consent_and_only_send_synthetic_sample(
    monkeypatch, tmp_path,
):
    from io import BytesIO
    import threading
    from types import SimpleNamespace

    import app_engine
    import main
    import permissions
    import privacy_usage

    monkeypatch.setattr(main, "ENV_PATH", tmp_path / ".env")
    # A legacy env and separate purpose do not activate semantic interpretation.
    (tmp_path / ".env").write_text("DASHENG_ASR_BASE_URL=https://asr.invalid/v1\n")
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "privacy" / "counts.json"))
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: permissions.RuntimeSafetyState(False, False))
    events = []
    ready = threading.Event()
    saw_post = []
    profile = "2018caca-3084-469b-af5c-283307553eea"

    def event(name, **fields):
        events.append((name, fields))
        if (name == "semantic_catalog" and fields.get("code") == "listed") or (
                name == "semantic_settings" and fields.get("code") == "applied"):
            ready.set()

    monkeypatch.setattr(app_engine, "emit_event", event)
    monkeypatch.setattr(gateway, "discover_models", lambda *_, **__: (["router-model"], "listed"))

    def open_request(req, *, timeout):
        assert req.full_url == ENDPOINT + "/chat/completions"
        assert req.get_method() == "POST"
        payload = json.loads(req.data)
        saw_post.append(payload["messages"][1]["content"])
        assert payload["enable_thinking"] is False
        return BytesIO(json.dumps(completion('{"intent":"sys.nightshift.set","state":"on"}')).encode())

    monkeypatch.setattr(gateway, "build_opener", lambda *_: SimpleNamespace(open=open_request))

    def send(name, request_id=None, **fields):
        assert engine._dispatch(app_engine.EngineCommand(name, request_id, fields))

    assert engine._semantic_settings == gateway.SemanticSettings()
    send("restore_semantic_connection", token=profile, endpoint=ENDPOINT, apiKey=KEY, value=True)
    assert engine._semantic_connection is None
    send("discover_semantic_models", "semantic-catalog", endpoint=ENDPOINT, apiKey=KEY)
    assert ready.wait(1)
    assert saw_post == []
    common = dict(value=True, token="router-model", profile=profile, catalog="semantic-catalog",
                  thinking=False, thinkingControl="enable_thinking")
    send("configure_semantic", **common)
    assert saw_post == []
    assert not engine._semantic_settings.enabled
    ready.clear()
    send("configure_semantic", "switch-ack", **common, consent=True, noTraining=True)
    assert ready.wait(1)
    receipt = next(i for i, (kind, fields) in enumerate(events)
                   if kind == "semantic_consent_ack" and fields.get("id") == "switch-ack")
    applied = next(i for i, (kind, fields) in enumerate(events)
                   if kind == "semantic_settings" and fields.get("code") == "applied")
    assert events[receipt][1] == {"id": "switch-ack", "value": "retired"}
    assert receipt < applied
    assert saw_post == ["打开夜览模式"]
    assert engine._semantic_settings.enabled and engine._semantic_settings.endpoint == ENDPOINT
    assert privacy_usage.summary()["categories"] == {"semantic_synthetic_sample": 1}

    stored = (tmp_path / "semantic.json").read_text()
    assert KEY not in stored and gateway.read_semantic_settings(tmp_path / "semantic.json").enabled
    cold_engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(cold_engine, "_read_runtime_safety", lambda: permissions.RuntimeSafetyState(False, False))
    cold_engine._dispatch(app_engine.EngineCommand("restore_semantic_connection", None, {
        "token": profile, "endpoint": ENDPOINT, "apiKey": KEY, "value": False,
    }))
    assert cold_engine._semantic_connection is None
    cold_engine._dispatch(app_engine.EngineCommand("restore_semantic_connection", None, {
        "token": profile, "endpoint": "https://other.invalid/v1", "apiKey": KEY, "value": True,
    }))
    assert cold_engine._semantic_connection is None
    cold_engine._dispatch(app_engine.EngineCommand("restore_semantic_connection", None, {
        "token": profile, "endpoint": ENDPOINT, "apiKey": KEY, "value": True,
    }))
    assert cold_engine._semantic_connection == (profile, (ENDPOINT, KEY))
    send("configure_semantic", "withdraw-ack", value=False)
    assert events[-1][0] == "semantic_settings"
    assert events[-1][1]["id"] == "withdraw-ack" and events[-1][1]["value"] == "disabled"
    assert not gateway.read_semantic_settings(tmp_path / "semantic.json").enabled
    assert not engine._semantic_settings.enabled and saw_post == ["打开夜览模式"]


def test_semantic_runtime_diagnostics_record_no_content(monkeypatch, tmp_path):
    import privacy_usage

    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "privacy" / "counts.json"))
    result = gateway.propose_semantic_intent(
        "打开夜览模式", "router-model", ENDPOINT, KEY, thinking=False,
        thinking_control="reasoning_effort", may_send=lambda: True,
        request=lambda *_, before_send: (
            before_send(), completion('{"intent":"sys.nightshift.set","state":"on"}')
        )[1],
    )
    assert result is not None
    path = tmp_path / "privacy" / "counts.json"
    assert privacy_usage.summary()["categories"] == {"semantic_text": 1}
    raw = path.read_text()
    assert all(secret not in raw for secret in ["夜览", "router-model", ENDPOINT, KEY])


@pytest.mark.parametrize("utterance,intent,slot,expected_calls,expected_reply", [
    ("告诉我现在的本机时间", "sys.status.query", "time", ["POST", "read-time"], "现在是 07:42"),
    ("现在几点", "sys.status.query", "time", ["read-time"], "现在是 07:42"),
    ("请把系统外观换为深色模式", "sys.appearance.toggle", "dark", ["POST", "write-dark"], "已切换到深色模式"),
    ("打开深色模式", "sys.appearance.toggle", "dark", ["write-dark"], "已切换到深色模式"),
    ("请把系统外观换为深色模式", "sys.appearance.toggle", "light", ["POST"], "我没听明白，请重说一遍"),
    ("不要把系统外观换为深色模式", "sys.appearance.toggle", "dark", [], "我没听明白，请重说一遍"),
    ("把本机时间和电池剩余电量告诉我", "sys.status.query", "time", [], "我没听明白，请重说一遍"),
])
def test_additional_proposals_reuse_typed_local_reader_or_writer(
    utterance, intent, slot, expected_calls, expected_reply, monkeypatch, tmp_path,
):
    from io import BytesIO
    from types import SimpleNamespace
    from unittest.mock import Mock

    import app_engine
    import fastpath
    import main
    import permissions

    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "fixture.env")
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    profile = "ea098def-3ae5-46d1-976a-988d41d7a89c"
    engine._semantic_settings = gateway.SemanticSettings(
        True, "router-model", profile, False, "reasoning_effort", ENDPOINT,
    )
    engine._semantic_connection = (profile, (ENDPOINT, KEY))
    state = engine._session_state
    state.silent_mode = True
    always_safe = lambda: permissions.RuntimeSafetyState(False, False)
    monkeypatch.setattr(main, "runtime_safety_state", always_safe)
    monkeypatch.setattr(engine, "_read_runtime_safety", always_safe)

    def record(path):
        engine._cloud_recording = True
        engine._cloud_capture_generation = engine._asr_epoch
        engine._semantic_capture_generation = engine._semantic_epoch
        return path

    monkeypatch.setattr(main, "record_audio", record)
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_kw: utterance)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    monkeypatch.setattr(main, "chat_completion", Mock(side_effect=AssertionError("no cloud Q&A")))
    monkeypatch.setattr(engine, "_cloud_transcribe", Mock(side_effect=AssertionError("no cloud ASR")))
    replies, calls = [], []
    monkeypatch.setattr(main, "respond", lambda reply, *_a, **_k: replies.append(reply))

    def open_request(req, *, timeout):
        assert req.full_url == ENDPOINT + "/chat/completions"
        calls.append("POST")
        return BytesIO(json.dumps(completion(json.dumps({"intent": intent, "state": slot}))).encode())

    monkeypatch.setattr(gateway, "build_opener", lambda *_: SimpleNamespace(open=open_request))
    monkeypatch.setattr(main, "query_current_time", lambda: calls.append("read-time") or "现在是 07:42")
    monkeypatch.setattr(fastpath, "read_system_appearance",
                        lambda: "dark" if "write-dark" in calls else "light")
    monkeypatch.setattr(fastpath, "set_system_appearance", lambda value: calls.append("write-" + value))
    assert main.run_voice_turn(state)
    assert calls == expected_calls
    assert replies == [expected_reply]


@pytest.mark.parametrize("denied", ["invalid_catalog", "locked"])
def test_switching_settings_retires_previous_live_destination_even_if_new_setup_fails(
    denied, monkeypatch, tmp_path,
):
    import app_engine
    import main
    import permissions

    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "fixture.env")
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    old_id = "ea098def-3ae5-46d1-976a-988d41d7a89c"
    next_id = "2018caca-3084-469b-af5c-283307553eea"
    previous = gateway.SemanticSettings(True, "old-model", old_id, False, "reasoning_effort", ENDPOINT)
    connection = (old_id, (ENDPOINT, KEY))
    engine._semantic_settings = previous
    engine._semantic_connection = connection
    engine._semantic_catalog = (("https://other.invalid/v1", KEY), ["next-model"])
    engine._semantic_catalog_id = "real-catalog"
    monkeypatch.setattr(
        engine, "_read_runtime_safety",
        lambda: permissions.RuntimeSafetyState(denied == "locked", False),
    )
    assert engine._dispatch(app_engine.EngineCommand("configure_semantic", "request-switch", {
        "value": True, "token": "next-model", "profile": next_id,
        "catalog": "real-catalog" if denied == "locked" else "wrong-catalog",
        "thinking": False, "thinkingControl": "reasoning_effort",
        "consent": True, "noTraining": True,
    }))
    # Even after unlocking and making a new deliberate voice turn, the old destination is retired.
    monkeypatch.setattr(engine, "_read_runtime_safety", lambda: permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: "打开夜览模式")
    posts = []
    monkeypatch.setattr(gateway, "propose_semantic_intent", lambda *_a, **_k: posts.append("old"))
    engine._cloud_recording = True
    engine._cloud_capture_generation = engine._asr_epoch
    engine._semantic_capture_generation = engine._semantic_epoch
    with pytest.raises(main.UnclearSpeech):
        engine._route_asr(tmp_path / "unused.wav", main.MODEL_PATH)
    assert posts == []
    assert engine._semantic_epoch != 0 and not engine._semantic_settings.enabled
    assert engine._semantic_connection is None
    assert gateway.read_semantic_settings(tmp_path / "semantic.json").enabled is False
