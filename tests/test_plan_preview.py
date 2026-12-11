import json
import sys

import pytest

import main


@pytest.fixture(autouse=True)
def block_side_effects(monkeypatch):
    def unexpected(*_args, **_kwargs):
        pytest.fail("预览不得探测系统、启动会话、播报、录音或上云")

    for name in ("runtime_safety_state", "start_plan_session", "speak_text",
                 "chat_completion", "ensure_transcription_ready", "run_conversation"):
        monkeypatch.setattr(main, name, unexpected)


def preview(monkeypatch, capsys, *args):
    monkeypatch.setattr(sys, "argv", ["main.py", "--preview-plan", *args])
    main.main()
    return json.loads(capsys.readouterr().out)


def test_preview_marks_r3_without_granting_confirmation(monkeypatch, capsys):
    result = preview(monkeypatch, capsys, "音量调到30%，锁屏")
    assert result["status"] == "preview"
    assert result["executed"] is False
    assert [(s["intent"], s["risk"], s["requires_confirmation"]) for s in result["steps"]] == [
        ("sys.volume.set", "R1", False), ("sys.power", "R3", True),
    ]
    assert "30" in result["steps"][0]["parameters"]
    assert "token" not in str(result)


def test_preview_rejects_nonterminal_lock(monkeypatch, capsys):
    result = preview(monkeypatch, capsys, "锁屏，音量调到30%")
    assert result["status"] == "invalid_plan"
    assert "最后一步" in result["reason"]
    assert result["executed"] is False


def test_preview_does_not_fall_back_to_chat_or_execution(monkeypatch, capsys):
    result = preview(monkeypatch, capsys, "给我讲个故事")
    assert result["status"] == "not_a_plan"
    assert result["steps"] == []


def test_mixed_cli_modes_rejected_before_doing_work(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--ask-text", "不上云", "--preview-plan", "静音，取消静音"])
    with pytest.raises(SystemExit, match="独立使用"):
        main.main()
    assert not capsys.readouterr().out


def test_preview_cross_app_never_reads_or_writes_user_content(monkeypatch, capsys):
    result = preview(monkeypatch, capsys, "把选中的内容总结一下放到备忘录")
    assert result["status"] == "preview"
    assert [step["intent"] for step in result["steps"]] == [
        "cross_app.read_source", "cross_app.transform", "cross_app.deliver",
    ]
    assert result["steps"][2]["requires_confirmation"] is True


def test_preview_rejects_explicit_new_target_instead_of_previewing_existing_field(monkeypatch, capsys):
    result = preview(monkeypatch, capsys, "把选中的内容总结一下放到备忘录新建一条")
    assert result["status"] == "invalid_plan"
    assert result["executed"] is False
    assert "手动新建" in result["reason"]


def test_bad_preview_flag_never_falls_through_to_recording(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py", "--preview-plan=现在几点"])
    with pytest.raises(SystemExit, match="独立使用"):
        main.main()


def test_preview_rejects_entire_plan_if_relative_target_is_missing(monkeypatch, capsys):
    result = preview(monkeypatch, capsys, "静音，调大5%，现在几点")
    assert result["status"] == "invalid_plan"
    assert "第 2 段" in result["reason"]
    assert result["steps"] == []
    clear = preview(monkeypatch, capsys, "静音，音量调大5%，现在几点")
    assert clear["status"] == "preview"
    assert len(clear["steps"]) == 3


def test_preview_does_not_silently_drop_unrecognized_plan_clause(monkeypatch, capsys):
    result = preview(monkeypatch, capsys, "静音，咕噜火星香蕉，现在几点")
    assert result["status"] == "invalid_plan"
    assert "第 2 段" in result["reason"]
    assert result["steps"] == []
    clear = preview(monkeypatch, capsys, "静音，现在几点")
    assert [step["intent"] for step in clear["steps"]] == ["sys.volume.mute", "sys.status.query"]


def test_preview_refuses_steps_missing_from_active_executor(monkeypatch, capsys):
    result = preview(monkeypatch, capsys, "静音，退出备忘录")
    assert result["status"] == "invalid_plan"
    assert "第 2 步" in result["reason"]
    assert "尚未接入" in result["reason"]
    assert result["steps"] == []


@pytest.mark.parametrize("text", [
    "现在几点,人后锁屏", "现在几点人后锁屏", "现在极点,然后锁屏",
    "现在极点人后锁屏", "现在极点，锁屏", "现在机电，然后锁屏",
])
def test_preview_repairs_known_lock_connector_without_granting_confirmation(monkeypatch, capsys, text):
    result = preview(monkeypatch, capsys, text)
    assert result["status"] == "preview"
    assert result["executed"] is False
    assert [(s["intent"], s["risk"], s["requires_confirmation"]) for s in result["steps"]] == [
        ("sys.status.query", "R0", False), ("sys.power", "R3", True),
    ]


@pytest.mark.parametrize("text", [
    "为什么说现在几点,人后锁屏", "别执行现在极点,然后锁屏", "现在几点,人后锁屏？",
    "现在极点,然后锁屏？", "现在极点,然后睡眠", "现在几年,然后锁屏",
    "现在九点,然后锁屏", "现在极点锁屏", "现在极点,然后锁屏再打开访达",
])
def test_lock_connector_repair_does_not_expand_to_other_utterances(text):
    assert main.correct_command_text(text).confidence not in {"high", "exact"}
