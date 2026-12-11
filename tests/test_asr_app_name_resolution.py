"""应用打开必须消费识别所得的候选名，不为执行阶段再解析整条口令。"""

from pathlib import Path
from unittest.mock import Mock

import app_engine
import fastpath
import pytest
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize("ingress", ["app-text", "app-voice", "cli"])
@pytest.mark.parametrize("literal_exists", [False, True])
def test_textedit_exact_alias_yields_to_a_matching_installed_name(
    voice_engine, monkeypatch, ingress, literal_exists,
):
    engine = voice_engine
    main = app_engine.main
    state = engine._session_state
    state.silent_mode = True
    utterance = "打开文本编辑器"
    if ingress == "app-text":
        engine._pending_text = utterance
    elif ingress == "app-voice":
        monkeypatch.setattr(app_engine, "_original_transcribe_audio", lambda *_a, **_k: utterance)
    else:
        monkeypatch.setattr(main, "transcribe_audio", lambda *_a, **_k: utterance)

    literal = Path("/Applications/文本编辑器.app")
    builtin = Path("/System/Applications/TextEdit.app")
    def resolve(name, **_kwargs):
        path = {"文本编辑器": literal if literal_exists else None, "TextEdit": builtin}.get(name)
        return fastpath.AppResolution(path, int(path is not None))
    lookup = Mock(side_effect=resolve)
    launch = Mock()
    monkeypatch.setattr(fastpath, "resolve_app_path", lookup)
    monkeypatch.setattr(fastpath, "list_installed_apps", lambda **_: ())
    monkeypatch.setattr(fastpath, "open_app_path", launch)
    monkeypatch.setattr(fastpath, "parse_app_open_target", lambda *_a, **_k: pytest.fail("执行入口不再解析原句"))
    monkeypatch.setattr(engine, "_cloud_transcribe", lambda *_a, **_k: pytest.fail("本地 App 指令不上云"))
    monkeypatch.setattr(main, "chat_completion", lambda *_a, **_k: pytest.fail("不进入问答"))
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(app_engine, "emit_event", Mock())
    assert main.run_voice_turn(state)
    assert [call.args[0] for call in lookup.call_args_list] == (["文本编辑器"] if literal_exists else ["文本编辑器", "TextEdit"])
    assert [call.args[0] for call in launch.call_args_list] == [literal if literal_exists else builtin]
    assert state.pending_orchestration is None
