"""A1/S9：验证替身语音回合，不需 App、网络、录音或真实系统设置。"""
from collections import Counter
import errno
from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import Mock, call
from urllib.error import URLError
import wave

import app_engine
import fastpath
from intent_matcher import match_intent
import llm_transport
import models_gateway
import main
import permissions
import pytest


def test_offline_chat_failure_does_not_redirect_local_voice_turns(
    monkeypatch, tmp_path, capsys
):
    state = main.SessionState(silent_mode=True)
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(
        main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False)
    )
    monkeypatch.setenv("DASHENG_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "privacy.json"))
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    monkeypatch.setenv("DASHENG_LLM_FAILURE_GUIDANCE_THRESHOLD", "2")
    monkeypatch.setattr(
        main, "get_llm_config",
        lambda: main.LLMConfig("custom", "https://example.invalid", "fixture", "fixture"),
    )

    def disconnected(*_args, before_send, **_kwargs):
        before_send()
        raise RuntimeError("simulated disconnected transport")

    transport = Mock(side_effect=disconnected)
    chat = Mock(wraps=main.chat_completion)
    monkeypatch.setattr(main, "request_llm_json", transport)
    monkeypatch.setattr(main, "chat_completion", chat)

    def unexpected(*_args, **_kwargs):
        pytest.fail("不应转网页或播放语音")

    monkeypatch.setattr(fastpath, "open_browser_url", unexpected)
    monkeypatch.setattr(main, "speak_text", unexpected)
    appearance = Mock()
    monkeypatch.setattr(fastpath, "set_system_appearance", appearance)
    monkeypatch.setattr(
        fastpath, "read_system_appearance", lambda: "dark" if appearance.called else "light"
    )

    def turn(transcript):
        monkeypatch.setattr(main, "transcribe_audio", lambda _path: transcript)
        assert main.run_voice_turn(state)
        return capsys.readouterr().out

    assert "助手回复：云端问答暂不可用；本地命令仍可使用" in turn("请给我讲个故事")
    assert "助手回复：已切换到深色模式" in turn("打开深色模式")
    appearance.assert_called_once_with("dark")

    appearance.reset_mock(side_effect=True)
    appearance.side_effect = RuntimeError("simulated Automation denial")
    assert "助手回复：切换外观失败：" in turn("打开深色模式")
    appearance.assert_called_once_with("dark")

    assert "只完成识别，尚未接入执行" in turn("把窗口移到另一个屏幕")
    assert "助手回复：我没听明白，请重说一遍" in turn("查这个东西啦")
    chat.assert_called_once()
    assert chat.call_args.args == ("请给我讲个故事",)
    transport.assert_called_once()
    assert state.consecutive_llm_failures == 1


@pytest.mark.parametrize("case", ["not_enabled", "legacy_connection", "revoked"])
def test_a1_local_voice_does_not_attempt_either_cloud_transport(case, monkeypatch, tmp_path, capsys):
    profile = "19a72269-0638-46bb-9663-fda83b808ba4"
    endpoint, key = "https://asr.example.invalid/v1", "synthetic-key"
    asr_path = tmp_path / "asr.json"
    if case != "not_enabled":
        asr_path.write_text(json.dumps({
            "mode": "local_first" if case == "legacy_connection" else "local_repair",
            "model": "fixture-asr", "profile": profile,
        }))
    clip = tmp_path / "synthetic.wav"
    with wave.open(str(clip), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(64))

    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(permissions, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "fixture.env")
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    for name, filename in (
        ("DASHENG_ACTION_AUDIT_PATH", "action.jsonl"),
        ("DASHENG_RISK_AUDIT_PATH", "risk.jsonl"),
        ("DASHENG_PRIVACY_USAGE_PATH", "privacy.json"),
    ):
        monkeypatch.setenv(name, str(tmp_path / filename))

    # Replace only HTTP dispatch, after all real routing, validation and consent checks.
    attempts = Counter()
    positive_control = True

    def observe_open(service, reply):
        def open_request(request, *, timeout):
            attempts[service] += 1
            assert positive_control, f"不应尝试发送 {service}"
            assert request.get_method() == "POST"
            return BytesIO(json.dumps(reply).encode())
        return lambda *_: SimpleNamespace(open=open_request)

    monkeypatch.setattr(models_gateway, "build_opener", observe_open("ASR", {"text": "现在几点"}))
    monkeypatch.setattr(llm_transport, "build_opener", observe_open("LLM", {
        "choices": [{"message": {"content": "合成回执"}}],
    }))
    monkeypatch.setattr(main, "get_llm_config", lambda: main.LLMConfig(
        "custom", "https://llm.example.invalid/v1", key, "fixture-llm",
    ))
    main.set_cloud_consent(True)
    assert models_gateway.transcribe_cloud(clip, "fixture-asr", endpoint, key) == "现在几点"
    assert main.chat_completion("合成正控") == "合成回执"
    assert attempts == {"ASR": 1, "LLM": 1}
    attempts.clear()
    positive_control = False

    def safe():
        return permissions.RuntimeSafetyState(False, False)

    monkeypatch.setattr(main, "runtime_safety_state", safe)
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "record_audio", lambda _: clip)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._session_state.silent_mode = True
    monkeypatch.setattr(engine, "_read_runtime_safety", safe)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    if case != "not_enabled":
        assert engine._dispatch(app_engine.EngineCommand("restore_asr_connection", None, {
            "token": profile, "endpoint": endpoint, "apiKey": key,
        }))
        assert engine._asr_connection == (profile, (endpoint, key))
    if case == "revoked":
        assert engine._asr_settings.mode == "local_repair"
        assert engine._dispatch(app_engine.EngineCommand("set_cloud_consent", None, {"value": True}))
        assert engine._dispatch(app_engine.EngineCommand("configure_asr", None, {
            "text": "offline", "token": "fixture-asr",
        }))
        assert engine._dispatch(app_engine.EngineCommand("set_cloud_consent", None, {"value": False}))
    assert engine._asr_settings.mode == "offline"
    assert not main.cloud_consent_enabled()
    with pytest.raises(main.CloudConsentRequired):
        main.chat_completion("合成未授权输入")
    assert attempts == {}

    # One representative sequence for the six approved groups; OS I/O is substituted.
    wifi = Mock(return_value="合成本机 Wi-Fi 状态")
    battery = Mock(return_value="电量 87%，使用电池")
    volume = Mock()
    appearance = Mock()
    media = Mock()
    shortcut = Mock()
    capture = Mock()
    copy = Mock()
    monkeypatch.setattr(fastpath, "query_wifi_ssid", wifi)
    monkeypatch.setattr(fastpath, "query_battery", battery)
    monkeypatch.setattr(fastpath, "run_osascript", volume)
    monkeypatch.setattr(fastpath, "read_current_volume", lambda: 30)
    monkeypatch.setattr(fastpath, "set_system_appearance", appearance)
    monkeypatch.setattr(fastpath, "read_system_appearance", lambda: "dark" if appearance.called else "light")
    monkeypatch.setattr(fastpath, "send_media_control", media)
    for variable, name in (
        ("DASHENG_BRIGHTNESS_SHORTCUT", "fixture-brightness"),
        ("DASHENG_FOCUS_ON_SHORTCUT", "fixture-focus"),
        ("DASHENG_NIGHT_SHIFT_ON_SHORTCUT", "fixture-night-shift"),
        ("DASHENG_INPUT_METHOD_SHORTCUT", "fixture-input-method"),
    ):
        monkeypatch.setenv(variable, name)
    monkeypatch.setattr(fastpath, "list_shortcut_names", lambda **_: [
        "fixture-brightness", "fixture-focus", "fixture-night-shift", "fixture-input-method",
    ])
    monkeypatch.setattr(fastpath, "run_shortcut", shortcut)
    monkeypatch.setattr(permissions, "capture_display_image", capture)
    monkeypatch.setattr(permissions, "copy_image_to_clipboard", copy)
    browser = Mock(side_effect=AssertionError("不应打开浏览器"))
    monkeypatch.setattr(fastpath, "open_browser_url", browser)

    for utterance, expected in (
        ("查询 Wi-Fi 状态", "合成本机 Wi-Fi 状态"),
        ("查询电池电量", "电量 87%，使用电池"),
        ("现在电量多少", "电量 87%，使用电池"),
        ("查询电量", "电量 87%，使用电池"),
        ("电量多少", "电量 87%，使用电池"),
        ("音量调到30%", "音量 30%"),
        ("打开深色模式", "已切换到深色模式"),
        ("下一首", "已发送下一首指令"),
        ("亮度调到50%", "已通过快捷指令设置屏幕亮度为 50%"),
        ("开启专注模式", "已通过快捷指令开启专注模式"),
        ("开启夜览", "已通过快捷指令开启夜览"),
        ("切换输入法", "已通过快捷指令切换输入法"),
        ("截全屏", "已截取整个屏幕并复制到剪贴板"),
        ("帮我查一下奇怪的东西", "我没听明白，请重说一遍"),
        ("", "我没听明白，请重说一遍"),
    ):
        # Model a fresh active recording after every settings change, not a stale generation.
        engine._cloud_recording = True
        engine._cloud_capture_generation = engine._asr_epoch
        monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_, **__: utterance)
        assert main.run_voice_turn(engine._session_state), utterance
        assert f"助手回复：{expected}" in capsys.readouterr().out
        if expected.startswith("电量 "):
            battery_intent = match_intent(utterance)
            assert battery_intent is not None
            assert (battery_intent.intent, battery_intent.slots["target"], battery_intent.risk) == (
                "sys.status.query", "battery", "R0",
            )
    wifi.assert_called_once_with()
    assert battery.call_count == 4
    volume.assert_called_once_with("set volume output volume 30")
    appearance.assert_called_once_with("dark")
    media.assert_called_once_with("next")
    assert shortcut.call_args_list == [
        call("fixture-brightness", shortcuts_command=fastpath.SHORTCUTS, input_text="50"),
        call("fixture-focus", shortcuts_command=fastpath.SHORTCUTS, input_text=None),
        call("fixture-night-shift", shortcuts_command=fastpath.SHORTCUTS, input_text=None),
        call("fixture-input-method", shortcuts_command=fastpath.SHORTCUTS, input_text=None),
    ]
    capture.assert_called_once()
    copy.assert_called_once()
    battery.side_effect = RuntimeError("合成电量读取失败")
    monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_, **__: "查询电池电量")
    with pytest.raises(RuntimeError, match="合成电量读取失败"):
        main.run_voice_turn(engine._session_state)
    assert battery.call_count == 5
    browser.assert_not_called()
    assert attempts == {}


@pytest.mark.parametrize("explicit_web", ["搜索网页 查询电池电量", "百度搜索电量多少"])
def test_explicit_web_search_about_battery_is_not_a_local_status_query(monkeypatch, explicit_web):
    battery = Mock()
    monkeypatch.setattr(fastpath, "query_battery", battery)
    result = match_intent(explicit_web)
    assert result is not None and result.intent == "browser.search"
    assert fastpath.handle_status_query(explicit_web) is None
    battery.assert_not_called()


@pytest.mark.parametrize("network_down", [False, True], ids=["asr-ready", "network-unreachable"])
def test_ac02_local_voice_bypasses_both_available_cloud_transports(monkeypatch, tmp_path, capsys, network_down):
    profile = "19a72269-0638-46bb-9663-fda83b808ba4"
    endpoint, key = "https://asr.example.invalid/v1", "synthetic-key"
    models_gateway.write_settings(
        tmp_path / "asr.json", models_gateway.Settings("local_repair", "fixture-asr", profile),
    )
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "fixture.env")
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "privacy.json"))

    attempts = Counter()

    def fake_opener(service, reply):
        def open_request(request, *, timeout):
            assert request.get_method() == "POST"
            attempts[service] += 1
            if service == "ASR" and network_down:
                raise URLError(OSError(errno.ENETUNREACH, "synthetic network unreachable"))
            return BytesIO(json.dumps(reply).encode())
        return lambda *_: SimpleNamespace(open=open_request)

    monkeypatch.setattr(models_gateway, "build_opener", fake_opener("ASR", {"text": "现在几点"}))
    monkeypatch.setattr(llm_transport, "build_opener", fake_opener("LLM", {
        "choices": [{"message": {"content": "合成问答正控"}}],
    }))
    monkeypatch.setattr(main, "get_llm_config", lambda: main.LLMConfig(
        "custom", "https://llm.example.invalid/v1", key, "fixture-llm",
    ))
    monkeypatch.setattr(models_gateway, "_read_clip", lambda _: b"fixture-only")
    monkeypatch.setattr(main, "record_audio", lambda _: tmp_path / "unused-audio")
    monkeypatch.setattr(main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    browser = Mock(side_effect=AssertionError("不应打开网页"))
    monkeypatch.setattr(fastpath, "open_browser_url", browser)
    routes, fallbacks = [], []

    def capture_route(kind, **fields):
        if kind == "asr_route":
            routes.append((fields["mode"], fields["route"]))
        elif kind == "asr_fallback":
            fallbacks.append((fields["code"], fields["active"]))

    monkeypatch.setattr(app_engine, "emit_event", capture_route)
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    engine._session_state.silent_mode = True
    monkeypatch.setattr(engine, "_read_runtime_safety", main.runtime_safety_state)
    monkeypatch.setattr(main, "transcribe_audio", engine._transcribe_audio)
    assert engine._dispatch(app_engine.EngineCommand("restore_asr_connection", None, {
        "token": profile, "endpoint": endpoint, "apiKey": key,
    }))
    assert engine._dispatch(app_engine.EngineCommand("set_cloud_consent", None, {"value": True}))
    assert engine._asr_settings.mode == "local_repair"
    assert engine._asr_connection == (profile, (endpoint, key))
    assert main.cloud_consent_enabled()

    monkeypatch.setenv("DASHENG_KEYBOARD_BRIGHTNESS_SHORTCUT", "Keyboard Light Synthetic")
    names = Mock(return_value=("Keyboard Light Synthetic",))
    run = Mock()
    monkeypatch.setattr(fastpath, "list_shortcut_names", names)
    monkeypatch.setattr(fastpath, "run_shortcut", run)
    audit = Mock()
    monkeypatch.setattr(main.action_audit, "append_completed_action", audit)
    keyboard_reply = "不支持控制键盘背光，请使用系统原生操作"

    now_reply = "现在是 "
    unclear_reply = "我没听明白，请重说一遍" if network_down else now_reply
    for utterance, expected_attempts, reply in (
        ("现在几点", {}, now_reply),
        ("把键盘背光调到60%", {}, keyboard_reply),
        ("键盘灯亮一点", {}, keyboard_reply),
        ("帮我查一下奇怪的东西", {"ASR": 1}, unclear_reply),
        ("现在几点", {"ASR": 1}, now_reply),
    ):
        engine._cloud_recording = True
        engine._cloud_capture_generation = engine._asr_epoch
        monkeypatch.setattr(app_engine, "_original_transcribe_audio", Mock(return_value=utterance))
        assert main.run_voice_turn(engine._session_state)
        assert f"助手回复：{reply}" in capsys.readouterr().out
        assert attempts == expected_attempts
    assert routes == [
        ("local_repair", "local"),
        ("local_repair", "local"),
        ("local_repair", "local"),
        ("local_repair", "failed" if network_down else "cloud"),
        ("local_repair", "local"),
    ]
    assert fallbacks == ([("network", False)] if network_down else [])
    browser.assert_not_called()
    names.assert_not_called()
    run.assert_not_called()
    assert all(
        call.kwargs.get("intent") != "sys.keyboard_brightness.set"
        for call in audit.call_args_list
    )
    # A separate synthetic positive control proves the enabled LLM boundary was reachable.
    assert main.chat_completion("合成问答输入") == "合成问答正控"
    assert attempts == {"ASR": 1, "LLM": 1}


@pytest.mark.parametrize("route", ["conversation", "selected_text", "screen_context"])
@pytest.mark.parametrize("result", ["ordinary", "timeout", "cancelled_reply", "cancelled_timeout"])
def test_actual_text_post_timeout_and_cancelled_result_are_distinct(
    monkeypatch, tmp_path, capsys, route, result,
):
    from contextlib import nullcontext
    from functools import partial

    import privacy_usage
    import screen_context
    from text_rewriting import rewrite_text

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(main, "check_text_turn_current", engine._check_current_text_turn)
    state = engine._session_state
    state.silent_mode = True
    utterance = {
        "conversation": "请给我讲个故事",
        "selected_text": "把选中的改正式些",
        "screen_context": "总结一下这个页面",
    }[route]
    response, source = "合成本轮回复", "合成输入"
    usage_path = tmp_path / "usage.json"
    attempts, writes, events = [], [], []

    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "recording_workspace", lambda _: nullcontext(tmp_path / "unused.wav"))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "transcribe_audio", lambda _: utterance)
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "should_record_asr_observation", lambda *_a: False)
    monkeypatch.setattr(main, "_audit_structured_action", lambda *_a: None)
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    monkeypatch.setenv("DASHENG_LLM_TIMEOUT_SECONDS", "2.5")
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage_path))
    monkeypatch.setattr(main, "get_llm_config", lambda: main.LLMConfig(
        "custom", "https://llm.example.invalid/v1", "fixture-key", "fixture",
    ))
    monkeypatch.setattr(main, "respond", engine._respond)
    monkeypatch.setattr(main, "read_text_context", lambda: permissions.TextSelectionContext(
        role="AXTextArea", text=source, selection_start=0,
        selection_length=len(source), context_token="fixture",
    ))
    monkeypatch.setattr(main, "rewrite_text", partial(
        rewrite_text, replace=lambda text, **_k: writes.append(text),
    ))
    monkeypatch.setattr(main, "handle_screen_context_command", partial(
        screen_context.handle_screen_context_command,
        screen_reader=lambda: permissions.ScreenText(label="合成窗口", text=source),
    ))
    monkeypatch.setattr(app_engine, "emit_event", lambda name, **fields: events.append((name, fields)))
    monkeypatch.setattr(fastpath, "open_browser_url", lambda *_a: pytest.fail("不能转网页"))

    def opener(request, *, timeout):
        attempts.append((request.get_method(), timeout))
        if result.startswith("cancelled"):
            engine._dispatch(app_engine.EngineCommand("abort", None, {}))
        if result.endswith("timeout"):
            raise TimeoutError("synthetic-only")
        return BytesIO(json.dumps({"choices": [{"message": {"content": response}}]}).encode())

    monkeypatch.setattr(llm_transport, "build_opener", lambda *_: SimpleNamespace(open=opener))
    if result.startswith("cancelled"):
        with pytest.raises(llm_transport.TextTurnCancelled):
            main.run_voice_turn(state)
        assert not any(response in str(fields) for _, fields in events)
        assert response not in capsys.readouterr().out
        assert state.last_user_text is None
        assert main._llm_circuit_open_until == 0.0
    else:
        assert main.run_voice_turn(state)
        if result == "timeout":
            assert state.last_reply is None or response not in state.last_reply
            assert main._llm_circuit_open_until > 0.0
        elif route != "selected_text":
            assert response in state.last_reply

    assert writes == ([response] if route == "selected_text" and result == "ordinary" else [])
    assert attempts == [("POST", 2.5)]
    assert privacy_usage.summary(path=usage_path)["categories"] == {route: 1}
    assert response not in usage_path.read_text() and source not in usage_path.read_text()
    if result == "timeout":
        monkeypatch.setattr(main, "transcribe_audio", lambda _: "现在几点")
        monkeypatch.setattr(main, "query_current_time", lambda: "合成本机报时")
        assert main.run_voice_turn(state) and state.last_reply == "合成本机报时"
        assert attempts == [("POST", 2.5)]


@pytest.mark.parametrize("nested", [True, False])
def test_asr_transport_timeout_is_one_audio_attempt(monkeypatch, tmp_path, nested):
    import privacy_usage

    attempts = []
    usage_path = tmp_path / "usage.json"
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage_path))
    monkeypatch.setattr(models_gateway, "_read_clip", lambda _: b"synthetic-only")

    def opener(request, *, timeout):
        attempts.append((request.get_method(), timeout))
        error = TimeoutError("synthetic-only")
        raise URLError(error) if nested else error

    monkeypatch.setattr(models_gateway, "build_opener", lambda *_: SimpleNamespace(open=opener))
    answer = models_gateway.route(
        tmp_path / "not-read.wav", mode="local_repair",
        local=lambda: "不在指令里的合成句",
        cloud=lambda path: models_gateway.transcribe_cloud(
            path, "fixture-asr", "https://asr.example.invalid/v1", "fixture-key"
        ),
        may_upload=lambda: True,
    )
    assert answer.notice == "timeout" and not answer.text
    assert attempts == [("POST", models_gateway.TIMEOUT)]
    assert privacy_usage.summary(path=usage_path)["categories"] == {"asr_audio": 1}


@pytest.mark.parametrize("cancel_stage", ["none", "pre_send", "in_flight"])
def test_cross_app_text_cancellation_never_retries_or_reaches_delivery(
    monkeypatch, tmp_path, cancel_stage,
):
    from cross_app import CrossAppActionExecutor
    from orchestration import TaskPlan, TaskStep, start_plan_session

    engine = app_engine.HeadlessEngine(speech_enabled=False)
    monkeypatch.setattr(main, "check_text_turn_current", engine._check_current_text_turn)
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    monkeypatch.setattr(main, "get_llm_config", lambda: main.LLMConfig(
        "custom", "https://llm.example.invalid/v1", "fixture-key", "fixture",
    ))
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "usage.json"))
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "actions.jsonl"))
    monkeypatch.setattr(app_engine, "emit_event", lambda *_a, **_k: None)
    posts, invoked = [], []

    def opener(request, *, timeout):
        posts.append(request.get_method())
        if cancel_stage == "in_flight":
            engine._dispatch(app_engine.EngineCommand("abort", None, {}))
        return BytesIO(b'{"choices":[{"message":{"content":"synthetic result"}}]}')

    def prepare(*_a):
        if cancel_stage == "pre_send":
            engine._dispatch(app_engine.EngineCommand("abort", None, {}))
        return SimpleNamespace(open=opener)

    monkeypatch.setattr(llm_transport, "build_opener", prepare)
    cross_app = CrossAppActionExecutor(
        lambda *a: main.chat_from_system_prompt(*a, usage_category="cross_app"),
        selection_reader=lambda: "合成来源",
    )

    def execute(step, shared):
        invoked.append(step.intent)
        assert step.intent != "cross_app.deliver"
        return cross_app(step, shared)

    plan = TaskPlan((
        TaskStep(1, "cross_app.read_source", {"source": "选中的内容"}, "读取选择", "R0"),
        TaskStep(2, "cross_app.transform", {"transform": "summarize"}, "变换文字", "R0"),
        TaskStep(3, "cross_app.deliver", {"destination": "备忘录"}, "写入选择", "R2"),
    ))
    progress = start_plan_session(plan, execute)
    assert invoked == ["cross_app.read_source", "cross_app.transform"]
    assert posts == ([] if cancel_stage == "pre_send" else ["POST"])
    if cancel_stage == "none":
        assert progress.session.pending_kind == "confirm"
    else:
        assert progress.session is None and not progress.success
        assert "已取消跨 App 文本变换" in progress.message
    assert main._llm_circuit_open_until == 0.0


def test_text_circuit_counts_only_new_failures_and_leaves_local_asr_and_mac_commands_available(
    monkeypatch, tmp_path, capsys,
):
    from contextlib import nullcontext

    import privacy_usage

    now = [100.0]
    calls = []
    state = main.SessionState(silent_mode=True)
    utterance = ["请给我讲个故事"]
    usage = tmp_path / "usage.json"
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(main, "recording_workspace", lambda _: nullcontext(tmp_path / "unused.wav"))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "transcribe_audio", lambda _: utterance[0])
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "should_record_asr_observation", lambda *_: False)
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    monkeypatch.delenv("DASHENG_LLM_FAILURE_GUIDANCE_THRESHOLD", raising=False)
    monkeypatch.setenv("DASHENG_LLM_CIRCUIT_SECONDS", "30")
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage))
    monkeypatch.setattr(main, "get_llm_config", lambda: main.LLMConfig(
        "custom", "https://llm.example.invalid/v1", "fixture-key", "fixture",
    ))

    def open_text(request, *, timeout):
        calls.append(("text", request.get_method()))
        if now[0] == 100.0:
            raise TimeoutError("synthetic-only")
        if now[0] == 130.0:
            raise llm_transport.HTTPError(request.full_url, 503, "synthetic-only", {}, BytesIO())
        if now[0] == 160.0:
            return BytesIO(b'{"choices":[{"message":{"content":""}}]}')
        return BytesIO(b'{"choices":[{"message":{"content":"synthetic text success"}}]}')

    def open_asr(request, *, timeout):
        calls.append(("asr", request.get_method()))
        return BytesIO(b'{"text":"synthetic speech success"}')

    monkeypatch.setattr(llm_transport, "build_opener", lambda *_: SimpleNamespace(open=open_text))
    monkeypatch.setattr(models_gateway, "build_opener", lambda *_: SimpleNamespace(open=open_asr))
    monkeypatch.setattr(models_gateway, "_read_clip", lambda _: b"synthetic-only")
    monkeypatch.setattr(main, "query_current_time", lambda: "合成本机报时")

    assert main.run_voice_turn(state)
    assert state.consecutive_llm_failures == 1
    assert main._llm_circuit_open_until == 130.0
    capsys.readouterr()

    now[0] = 129.99
    assert main.run_voice_turn(state)
    assert "熔断" in capsys.readouterr().out
    assert state.consecutive_llm_failures == 1
    for category in ("screen_context", "selected_text", "cross_app"):
        with pytest.raises(main.LLMCircuitOpen):
            main.chat_from_system_prompt("synthetic prompt", "synthetic text", usage_category=category)
    assert calls == [("text", "POST")]

    utterance[0] = "现在几点"
    assert main.run_voice_turn(state)
    assert state.last_reply == "合成本机报时"
    assert state.consecutive_llm_failures == 1
    assert models_gateway.transcribe_cloud(
        tmp_path / "unused.wav", "fixture-asr", "https://asr.example.invalid/v1", "fixture-key",
    ) == "synthetic speech success"
    assert main._llm_circuit_open_until == 130.0

    utterance[0] = "请给我讲个故事"
    now[0] = 130.0
    assert main.run_voice_turn(state)
    assert state.consecutive_llm_failures == 2
    assert "连续 2 次" not in capsys.readouterr().out

    # 熔断期撤回只提示未开启；重新授权也不发送，不自动重试。
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    assert main.run_voice_turn(state)
    assert "未开启" in capsys.readouterr().out
    assert state.consecutive_llm_failures == 2 and len(calls) == 3
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    now[0] = 160.0
    assert main.run_voice_turn(state)
    assert state.consecutive_llm_failures == 3
    assert "连续 3 次" in capsys.readouterr().out

    now[0] = 190.0
    assert main.run_voice_turn(state)
    assert state.last_reply == "synthetic text success"
    assert state.consecutive_llm_failures == 0 and main._llm_circuit_open_until == 0.0
    assert calls == [("text", "POST"), ("asr", "POST")] + [("text", "POST")] * 3
    assert privacy_usage.summary(path=usage)["categories"] == {"conversation": 4, "asr_audio": 1}


def test_revoked_text_consent_precedes_old_circuit_without_resolving_credentials(monkeypatch):
    monkeypatch.setattr(main.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(main, "_llm_circuit_open_until", 130.0)
    monkeypatch.setattr(main, "_cloud_consent_override", False)
    monkeypatch.setattr(main, "get_llm_config", lambda: pytest.fail("没有同意不能读取连接配置"))
    monkeypatch.setattr(llm_transport, "build_opener", lambda *_: pytest.fail("没有同意不能发送"))
    with pytest.raises(main.CloudConsentRequired, match="未开启"):
        main.chat_completion("合成问答")
    with pytest.raises(main.CloudConsentRequired, match="未开启"):
        main.chat_from_system_prompt("合成提示", "合成上下文")
    assert main._llm_circuit_open_until == 130.0


def test_cli_cloud_consent_can_still_be_loaded_from_its_config(monkeypatch, tmp_path):
    settings = tmp_path / "synthesized-settings.txt"
    configured = {
        "DASHENG_CLOUD_CONSENT": "1",
        "LLM_PROVIDER": "custom",
        "LLM_BASE_URL": "https://example.invalid/v1",
        "LLM_MODEL": "fixture",
        "LLM_API_KEY": "fixture-key",
    }
    settings.write_text("".join(f"{key}={value}\n" for key, value in configured.items()))
    for key in configured:
        # Restore even keys that were absent before the loader populated the temp config.
        monkeypatch.setenv(key, "temporary")
        monkeypatch.delenv(key)
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "usage.json"))
    monkeypatch.setattr(main, "ENV_PATH", settings)
    monkeypatch.setattr(main, "_cloud_consent_override", None)
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    posts = []

    def opener(request, *, timeout):
        posts.append(request.get_method())
        return BytesIO(b'{"choices":[{"message":{"content":"synthetic configured reply"}}]}')

    monkeypatch.setattr(llm_transport, "build_opener", lambda *_: SimpleNamespace(open=opener))
    assert main.chat_completion("合成问答") == "synthetic configured reply"
    assert posts == ["POST"]


@pytest.mark.parametrize("invalid", ["missing-key", "unsafe-url", "invalid-key"])
def test_local_llm_configuration_rejection_does_not_count_as_service_failure(
    monkeypatch, tmp_path, capsys, invalid,
):
    from contextlib import nullcontext

    import privacy_usage

    state = main.SessionState(silent_mode=True, consecutive_llm_failures=2)
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "recording_workspace", lambda _: nullcontext(tmp_path / "unused.wav"))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "transcribe_audio", lambda _: "请给我讲个故事")
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "should_record_asr_observation", lambda *_: False)
    monkeypatch.setattr(main.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "nonexistent-config")
    monkeypatch.setenv("LLM_PROVIDER", "custom")
    monkeypatch.setenv("LLM_BASE_URL", "http://example.invalid/v1" if invalid == "unsafe-url" else "https://example.invalid/v1")
    monkeypatch.setenv("LLM_MODEL", "fixture")
    monkeypatch.setenv("LLM_API_KEY", {"missing-key": "", "invalid-key": "合成格式错误"}.get(invalid, "fixture-key"))
    monkeypatch.delenv("DASHENG_LLM_FAILURE_GUIDANCE_THRESHOLD", raising=False)
    usage = tmp_path / "usage.json"
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(usage))
    monkeypatch.setattr(llm_transport, "build_opener", lambda *_: pytest.fail("本机配置无效不得构建连接"))

    assert main.run_voice_turn(state)
    receipt = capsys.readouterr().out
    assert state.consecutive_llm_failures == 2
    assert "连续" not in receipt and "设置" in receipt
    assert main._llm_circuit_open_until == 0.0
    assert privacy_usage.summary(path=usage)["categories"] == {}

    # 共同的服务冷却也不能被选区／屏幕之类的本机配置错误打开。
    with pytest.raises(RuntimeError):
        main.chat_from_system_prompt("合成提示", "合成上下文", usage_category="selected_text")
    assert main._llm_circuit_open_until == 0.0


@pytest.mark.parametrize("implementation", ["terminal", "app"])
def test_muted_pending_read_can_cancel_without_speaking(
    monkeypatch, tmp_path, capsys, implementation,
):
    from contextlib import nullcontext

    state = main.SessionState(silent_mode=True, pending_read_text="合成的上一段长文")
    utterance = ["不读"]
    speech, events = [], []
    monkeypatch.setattr(main, "wait_for_runtime_safety", lambda: None)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "recording_workspace", lambda _: nullcontext(tmp_path / "unused.wav"))
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(main, "transcribe_audio", lambda _: utterance[0])
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "should_record_asr_observation", lambda *_: False)
    monkeypatch.setattr(main, "read_clipboard_text", lambda: pytest.fail("取消不应再读剪贴板"))
    monkeypatch.setattr(main, "chat_completion", lambda *_: pytest.fail("取消不应进入云端"))
    if implementation == "app":
        engine = app_engine.HeadlessEngine(speech_enabled=True)
        engine._session_state = state
        monkeypatch.setattr(app_engine, "emit_event", lambda kind, **fields: events.append((kind, fields)))
        monkeypatch.setattr(app_engine, "_original_speak_text", lambda text, **_: speech.append(text))
        monkeypatch.setattr(main, "speak_text", engine._speak_text)
        monkeypatch.setattr(main, "respond", engine._respond)
        assert engine._dispatch(app_engine.EngineCommand("set_muted", None, {"value": True}))
    else:
        monkeypatch.setattr(main, "speak_text", speech.append)

    assert main.run_voice_turn(state)
    assert "已取消朗读" in capsys.readouterr().out
    assert state.pending_read_text is None
    assert speech == []
    assert not any(kind == "state" and fields.get("value") == "speaking" for kind, fields in events)

    if implementation == "app":
        assert ("assistant_reply", {"text": "已取消朗读"}) in events
        assert engine._dispatch(app_engine.EngineCommand("set_muted", None, {"value": False}))
    else:
        utterance[0] = "恢复朗读"
        assert main.run_voice_turn(state)
        assert speech.pop() == "已恢复语音朗读"
    utterance[0] = "现在几点"
    monkeypatch.setattr(main, "query_current_time", lambda: "合成报时")
    assert main.run_voice_turn(state)
    assert speech == ["合成报时"]
