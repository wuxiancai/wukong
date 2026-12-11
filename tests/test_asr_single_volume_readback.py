"""明确绝对音量：已写不等于已回验，失败不重试或发到云。"""

from unittest.mock import Mock

import app_engine
import fastpath
import pytest
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize("ingress", ["text", "spoken"])
@pytest.mark.parametrize(("utterance", "target", "actual", "reply", "succeeded"), [
    ("把声音调到30%", 30, 30, "音量 30%", True),
    ("把声音设为三成", 30, 32, "未达到目标 30%", False),
    ("把声音调到30%", 30, RuntimeError("synthetic inaccessible read"), "无法确认实际音量", False),
    ("音量调到150%", 100, 100, "音量 100%（已到上限）", True),
])
def test_explicit_absolute_single_volume_verifies_actual_readback(
    voice_engine, monkeypatch, ingress, utterance, target, actual, reply, succeeded,
):
    engine = voice_engine
    main = app_engine.main
    engine._session_state.silent_mode = True
    monkeypatch.setattr(main, "append_asr_observation", Mock())

    if ingress == "text":
        engine._pending_text = utterance
    else:
        monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: utterance)
    events, commands = [], []
    monkeypatch.setattr(app_engine, "emit_event", lambda kind, **kw: events.append((kind, kw)))
    monkeypatch.setattr(main, "speak_text", lambda *_a: pytest.fail("不真实播放"))
    monkeypatch.setattr(engine, "_cloud_transcribe", lambda *_a, **_k: pytest.fail("明确音量不得出站"))
    audit = Mock()
    monkeypatch.setattr(main.action_audit, "append_completed_action", audit)

    def audio(expression):
        commands.append(expression)
        if expression == "get volume settings":
            if isinstance(actual, Exception):
                raise actual
            return f"output volume:{actual}, input volume:35, alert volume:15, output muted:false"
        assert expression == f"set volume output volume {target}"
        return ""
    monkeypatch.setattr(fastpath, "run_osascript", audio)

    assert main.run_voice_turn(engine._session_state)

    replies = [fields["text"] for kind, fields in events if kind == "assistant_reply"]
    statuses = [a.kwargs.get("status", "succeeded") for a in audit.call_args_list]
    assert (commands, statuses) == (
        [f"set volume output volume {target}", "get volume settings"],
        ["succeeded" if succeeded else "failed"],
    )
    assert len(replies) == 1 and reply in replies[0]
    assert "synthetic inaccessible" not in replies[0]
    assert engine._session_state.pending_orchestration is None
    assert not any(kind == "confirmation_required" for kind, _ in events)
