"""明确说音量调高/调低，仍走已有相对音量执行器。"""

from unittest.mock import Mock

import app_engine
import fastpath
import pytest
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize("ingress", ["app-text", "app-voice", "cli"])
@pytest.mark.parametrize(("utterance", "current", "target"), [
    ("音量调高10%", 31, 41),
    ("把声音调低百分之十", 31, 21),
    ("音量调高10%", 95, 100),
    ("音量调到10%", 31, 10),
    ("不要把音量调高10%", 31, None),
])
def test_relative_volume_phrasing(voice_engine, monkeypatch, ingress, utterance, current, target):
    engine = voice_engine
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    if ingress == "app-text":
        engine._pending_text = utterance
    elif ingress == "app-voice":
        monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: utterance)
    else:
        monkeypatch.setattr(main, "transcribe_audio", lambda *_a, **_k: utterance)

    writes, uploads, replies, chats = [], [], [], []
    monkeypatch.setattr(main, "chat_completion", lambda *_a, **_kw: chats.append(True) or "不应走问答")
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: (
        replies.append(kw["text"]) if kind == "assistant_reply" else None
    ))
    monkeypatch.setattr(engine, "_cloud_transcribe", lambda *_a, **_k: uploads.append(True) or "音量调到10%")
    monkeypatch.setattr(main, "speak_text", lambda *_a: pytest.fail("不真实播放"))
    monkeypatch.setattr(fastpath, "read_current_volume", lambda: writes[-1] if writes else current)

    def audio(expression):
        prefix = "set volume output volume "
        assert expression.startswith(prefix), expression
        writes.append(int(expression.removeprefix(prefix)))
        return ""

    monkeypatch.setattr(fastpath, "run_osascript", audio)
    assert main.run_voice_turn(state)
    assert (uploads, chats) == ([], [])
    assert writes == ([target] if target is not None else [])
    assert len(replies) == 1
    if target is not None:
        assert replies[0] == f"音量 {target}%"
    else:
        assert "音量 10%" not in replies[0]
