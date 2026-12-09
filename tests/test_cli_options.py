import json
import sys

import pytest

import main


@pytest.mark.parametrize("args", [
    ("--classfy-text", "文本"),
    ("--classify-text=文本",),
    ("--ask-text", "--permission-status"),
    ("--ask-text", "文本", "--permission-status"),
    ("--list-models", "--version"),
    ("--import-aliases",),
    ("--say-text", "   "),
])
def test_invalid_cli_never_falls_through_to_any_entrypoint(args, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py", *args])

    def unexpected(*_args, **_kwargs):
        pytest.fail("错误的参数不能启动录音、联网、朗读或导入")

    for name in ("ensure_transcription_ready", "run_conversation", "chat_completion",
                 "list_llm_models", "permission_status", "import_alias_config", "speak_text"):
        monkeypatch.setattr(main, name, unexpected)
    with pytest.raises(SystemExit, match="--help"):
        main.main()


def test_help_is_read_only(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--help"])
    monkeypatch.setattr(main, "ensure_transcription_ready", lambda: pytest.fail("帮助不得检查录音"))
    main.main()
    assert "--preview-plan" in capsys.readouterr().out


def test_valid_classifier_keeps_its_output(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--classify-text", "打开深色模式"])
    main.main()
    assert json.loads(capsys.readouterr().out.splitlines()[-1])["intent"] == "sys.appearance.toggle"
