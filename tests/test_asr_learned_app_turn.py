"""应用说法从本机询问到真实开启动作收据，不能靠旧的肯定或只凭猜测保存。"""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import alias_store
import app_engine
import fastpath
import pytest
from test_models_gateway import clip, voice_engine


def make_turn_app(voice_engine, monkeypatch, tmp_path, ingress, *, third_party=False):
    engine = voice_engine
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    store = tmp_path / "aliases.json"
    monkeypatch.setattr(alias_store, "DEFAULT_ALIAS_PATH", store)
    if third_party:
        app_path = Path("/Applications/同花顺.app")
        app = alias_store.LearnedAppAlias("同花顺", app_path, "org.fixture.stocks", "ABCDEF0123:" + "a" * 40)
        initial_name = "童话顺"
    else:
        app_path = Path("/System/Applications/TextEdit.app")
        app = alias_store.LearnedAppAlias("TextEdit", app_path, "com.apple.TextEdit")
        initial_name = "文本编集器"
    request = f"打开{initial_name}"
    literal = Mock(return_value=None)

    def resolve(name, **_kwargs):
        path = {app.name: app_path, initial_name: literal()}.get(name)
        return fastpath.AppResolution(path, int(path is not None))

    monkeypatch.setattr(fastpath, "resolve_app_path", resolve)
    monkeypatch.setattr(fastpath, "list_installed_apps", lambda **_:
                        (fastpath.InstalledApp(app.name, app_path),) if third_party else ())
    identity = Mock(return_value=app)
    probe = Mock(return_value="absent")
    launch = Mock()
    events = []
    cloud, chat = Mock(), Mock()
    monkeypatch.setattr(fastpath, "read_learnable_app_identity", identity, raising=False)
    monkeypatch.setattr(fastpath, "read_exact_app_state", probe, raising=False)
    monkeypatch.setattr(fastpath, "open_app_path", launch)
    monkeypatch.setattr(engine, "_cloud_transcribe", cloud)
    monkeypatch.setattr(main, "chat_completion", chat)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))
    # 绕过旧 fixture 的空别名替身，当前说法必须查同一真实临时别名文件。
    monkeypatch.setattr(main, "resolve_alias", lambda text: alias_store.resolve_alias(text, path=store))

    def turn(text, *, source=None):
        events.clear()
        engine._active_text_turn_epoch = engine._text_abort_epoch
        if ingress == "app-text":
            engine._pending_text = text
            engine._pending_alias_replay = source == "replay"
            engine._pending_confirmation_source = "terminal"
        elif ingress == "app-voice":
            monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: text)
        else:
            monkeypatch.setattr(main, "transcribe_audio", lambda *_a, **_k: text)
        assert main.run_voice_turn(state)
        assert (cloud.call_count, chat.call_count) == (0, 0), text
        if state.private_app_alias_reply and ingress.startswith("app-"):
            engine._emit_turn_completed()
            records = [fields for kind, fields in events if kind == "turn_completed"]
            assert not any(fields["history_eligible"] or fields["transcript"] or fields["reply"] for fields in records)
        replies = [fields["text"] for kind, fields in events if kind == "assistant_reply"]
        assert len(replies) == 1
        return replies[0]

    return SimpleNamespace(
        turn=turn, store=store, app=app, request=request, launch=launch, probe=probe,
        identity=identity, state=state, literal=literal, engine=engine, main=main, events=events,
    )


@pytest.mark.parametrize("ingress", ["app-text", "app-voice", "cli"])
def test_confirm_rechecks_and_learns_only_after_exact_new_app_effect(voice_engine, monkeypatch, tmp_path, ingress):
    t = make_turn_app(voice_engine, monkeypatch, tmp_path, ingress)
    prompt = t.turn(t.request)
    assert "没找到" in prompt and "苹果的" in prompt and "记住" in prompt
    assert not t.store.exists()
    t.launch.assert_not_called()
    t.probe.side_effect = ["absent", "frontmost"]
    assert "并记住" in t.turn("是的")
    assert alias_store.load_learned_app_aliases(t.store) == {t.request: t.app}
    assert [call.args[0] for call in t.launch.call_args_list] == [t.app.path]
    assert "已打开" in t.turn(t.request)
    assert [call.args[0] for call in t.launch.call_args_list] == [t.app.path, t.app.path]
    assert t.request in t.turn("查看已记住的应用说法")
    assert "已忘记" in t.turn(f"忘记应用说法「{t.request}」")
    assert "没找到" in t.turn(t.request)
    assert t.launch.call_count == 2


@pytest.mark.parametrize("variant", ["declined", "replay", "expired", "replaced", "running_without_delta", "open_failed", "literal_conflict"])
def test_learning_never_saves_ambiguous_or_unverified_outcomes(voice_engine, monkeypatch, tmp_path, variant):
    t = make_turn_app(voice_engine, monkeypatch, tmp_path, "app-text")
    assert "记住" in t.turn(t.request)
    answer = "是"
    source = None
    expected_opens = 0
    if variant == "declined":
        answer = "不是"
    elif variant == "replay":
        source = "replay"
    elif variant == "expired":
        monkeypatch.setattr(t.main, "monotonic_app_alias_time", lambda: 10**12)
    elif variant == "replaced":
        t.identity.return_value = alias_store.LearnedAppAlias("TextEdit", t.app.path, "com.apple.Other")
    elif variant == "running_without_delta":
        t.probe.side_effect = ["running", "running"]
        expected_opens = 1
    elif variant == "open_failed":
        t.launch.side_effect = RuntimeError("fixture open failed")
        expected_opens = 1
    elif variant == "literal_conflict":
        t.literal.return_value = Path("/Applications/文本编集器.app")
    response = t.turn(answer, source=source)
    if variant == "running_without_delta":
        assert "未能确认本轮的打开效果，没有记住" in response
    assert t.launch.call_count == expected_opens
    assert alias_store.load_learned_app_aliases(t.store) == {}
    t.turn("是")
    assert t.launch.call_count == expected_opens


def test_saved_target_identity_change_does_not_open_or_learn_a_substitute(voice_engine, monkeypatch, tmp_path):
    t = make_turn_app(voice_engine, monkeypatch, tmp_path, "app-voice")
    assert "记住" in t.turn(t.request)
    t.probe.side_effect = ["absent", "frontmost"]
    assert "并记住" in t.turn("是")
    t.identity.return_value = alias_store.LearnedAppAlias("TextEdit", t.app.path, "com.apple.Changed")
    assert "未打开" in t.turn(t.request)
    assert t.launch.call_count == 1
    assert alias_store.load_learned_app_aliases(t.store) == {t.request: t.app}


@pytest.mark.parametrize("expires_during", ["identity_check", "launch_receipt"])
def test_expiry_rechecked_at_app_open_and_persistence_boundary(
    voice_engine, monkeypatch, tmp_path, expires_during,
):
    t = make_turn_app(voice_engine, monkeypatch, tmp_path, "app-text")
    now = [100.0]
    monkeypatch.setattr(t.main, "monotonic_app_alias_time", lambda: now[0])
    assert "记住" in t.turn(t.request)
    deadline = t.state.pending_app_alias.expires_at
    now[0] = deadline - 0.1

    def probe(*_args, wait=False):
        if (expires_during == "launch_receipt") == wait:
            now[0] = deadline
        return "frontmost" if wait else "absent"

    t.probe.side_effect = probe
    reply = t.turn("是")
    assert alias_store.load_learned_app_aliases(t.store) == {}
    if expires_during == "identity_check":
        t.launch.assert_not_called()
        assert "没有打开" in reply and "过期" in reply
    else:
        t.launch.assert_called_once_with(t.app.path)
        assert "已打开" in reply and "没有记住" in reply


@pytest.mark.parametrize("intervening", ["继续任务", "取消暂停任务", "合成低置信句"])
def test_any_intervening_ordinary_turn_consumes_the_old_offer(
    voice_engine, monkeypatch, tmp_path, intervening,
):
    t = make_turn_app(voice_engine, monkeypatch, tmp_path, "app-text")
    assert "记住" in t.turn(t.request)
    monkeypatch.setattr(t.main, "locked_plan_can_run_locally", lambda: False)
    original = t.main.correct_command_text
    if intervening == "合成低置信句":
        monkeypatch.setattr(t.main, "correct_command_text", lambda text: (
            SimpleNamespace(confidence="low", canonical_text="句子不清")
            if text == intervening else original(text)
        ))
    t.turn(intervening)
    t.probe.side_effect = ["absent", "frontmost"]
    assert "没有待确认" in t.turn("是")
    t.launch.assert_not_called()
    assert alias_store.load_learned_app_aliases(t.store) == {}


@pytest.mark.parametrize("cancel_during", ["pending", "identity_check", "launch_receipt"])
def test_app_abort_revokes_offers_and_blocks_late_confirmation(
    voice_engine, monkeypatch, tmp_path, cancel_during,
):
    t = make_turn_app(voice_engine, monkeypatch, tmp_path, "app-text")
    assert "记住" in t.turn(t.request)

    def abort():
        assert t.engine._dispatch(app_engine.EngineCommand("abort", None, {}))

    def probe(*_args, wait=False):
        if ((cancel_during == "identity_check" and not wait)
                or (cancel_during == "launch_receipt" and wait)):
            abort()
        return "frontmost" if wait else "absent"

    t.probe.side_effect = probe
    if cancel_during == "pending":
        abort()
    reply = t.turn("是")
    assert alias_store.load_learned_app_aliases(t.store) == {}
    if cancel_during == "launch_receipt":
        t.launch.assert_called_once_with(t.app.path)
        assert "没有记住" in reply
    else:
        t.launch.assert_not_called()
        assert "没有待确认" in reply or "没有打开" in reply

@pytest.mark.parametrize("decision", ["click", "voice", "decline", "stale", "expire", "abort"])
def test_alias_card_uses_existing_token_ui_and_opens_only_the_current_offer(
    voice_engine, monkeypatch, tmp_path, decision,
):
    t = make_turn_app(
        voice_engine, monkeypatch, tmp_path, "app-voice" if decision == "voice" else "app-text", third_party=True,
    )
    assert "打开「同花顺」" in t.turn(t.request)
    event = next(fields for kind, fields in t.events if kind == "confirmation_required")
    assert event["index"] == 0 and event["risk"] == "R1"
    assert event["token"] and "TextEdit" not in event["token"] and "编集" not in event["token"]
    t.launch.assert_not_called()
    t.probe.side_effect = ["absent", "frontmost"]
    token = event["token"]
    if decision == "voice":
        assert "并记住" in t.turn("是的")
    elif decision == "abort":
        assert t.engine._dispatch(app_engine.EngineCommand("abort", None, {}))
        assert t.state.pending_app_alias is None
    elif decision == "expire":
        monkeypatch.setattr(t.main, "monotonic_app_alias_time", lambda: 10**12)
        assert t.engine._dispatch(app_engine.EngineCommand("expire_confirmation", None, {"token": token}))
        assert t.state.pending_app_alias is None
    else:
        answer = "cancel_confirmation" if decision == "decline" else "confirm_execution"
        command = app_engine.EngineCommand(answer, None, {"index": 0, "token": (
            token if decision != "stale" else "stale-token"
        )})
        assert t.engine._dispatch(command)
        if decision != "stale":
            t.events.clear()
            assert not t.engine._use_gui_confirmation(t.engine.commands.get_nowait())
            assert not any(kind in {"transcript", "asr_route", "semantic_route"} for kind, _ in t.events)
        else:
            assert t.engine.commands.empty()
    if decision in {"click", "voice"}:
        t.launch.assert_called_once_with(t.app.path)
        assert alias_store.load_learned_app_aliases(t.store) == {t.request: t.app}
        assert "已打开 同花顺" in t.turn(t.request)
        assert [call.args[0] for call in t.launch.call_args_list] == [t.app.path, t.app.path]
    else:
        t.launch.assert_not_called()
        assert alias_store.load_learned_app_aliases(t.store) == {}

def test_unrecognized_reply_in_app_confirmation_stays_local(voice_engine, monkeypatch, tmp_path):
    t = make_turn_app(voice_engine, monkeypatch, tmp_path, "app-voice", third_party=True)
    assert "记住" in t.turn(t.request)
    assert "重说" in t.turn("是不是这样呢")
    t.launch.assert_not_called()
    assert not t.store.exists()
    assert t.state.pending_app_alias is None


def test_replaced_signed_target_between_probe_and_launch_is_not_authorized(voice_engine, monkeypatch, tmp_path):
    from dataclasses import replace

    t = make_turn_app(voice_engine, monkeypatch, tmp_path, "app-text", third_party=True)
    assert "记住" in t.turn(t.request)

    def change(*_args, **_kwargs):
        t.identity.return_value = replace(t.app, signature="ABCDEF0123:" + "b" * 40)
        return "absent"

    t.probe.side_effect = change
    assert "目标已变" in t.turn("是的")
    t.launch.assert_not_called()
    assert not t.store.exists()
