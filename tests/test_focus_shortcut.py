from __future__ import annotations

import io
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import fastpath
import main
import permissions
import pytest
from fastpath import handle_focus_shortcut


class FocusShortcutTest(TestCase):
    def test_on_with_duration_passes_minutes_to_configured_shortcut(self) -> None:
        match = SimpleNamespace(
            intent="sys.focus.set",
            slots={"state": "on", "duration": 60},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_FOCUS_ON_SHORTCUT": "Start Focus"},
                clear=True,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Start Focus",)),
            patch("fastpath.run_shortcut") as run,
        ):
            result = handle_focus_shortcut(match)

        self.assertEqual(result, "已通过快捷指令开启专注模式（60 分钟）")
        run.assert_called_once_with(
            "Start Focus",
            shortcuts_command=Path("/usr/bin/shortcuts"),
            input_text="60",
        )

    def test_off_uses_separate_shortcut_without_input(self) -> None:
        match = SimpleNamespace(
            intent="sys.focus.set",
            slots={"state": "off", "duration": None},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_FOCUS_OFF_SHORTCUT": "Stop Focus"},
                clear=True,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Stop Focus",)),
            patch("fastpath.run_shortcut") as run,
        ):
            result = handle_focus_shortcut(match)

        self.assertEqual(result, "已通过快捷指令关闭专注模式")
        run.assert_called_once_with(
            "Stop Focus",
            shortcuts_command=Path("/usr/bin/shortcuts"),
            input_text=None,
            ignore_stdin=True,
        )

    def test_on_without_duration_runs_without_input(self) -> None:
        match = SimpleNamespace(
            intent="sys.focus.set",
            slots={"state": "on"},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_FOCUS_ON_SHORTCUT": "Start Focus"},
                clear=True,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Start Focus",)),
            patch("fastpath.run_shortcut") as run,
        ):
            result = handle_focus_shortcut(match)

        self.assertEqual(result, "已通过快捷指令开启专注模式")
        run.assert_called_once_with(
            "Start Focus",
            shortcuts_command=Path("/usr/bin/shortcuts"),
            input_text=None,
        )

    def test_shortcut_run_failure_returns_explicit_message(self) -> None:
        match = SimpleNamespace(
            intent="sys.focus.set",
            slots={"state": "on", "duration": 30},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_FOCUS_ON_SHORTCUT": "Start Focus"},
                clear=True,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Start Focus",)),
            patch("fastpath.run_shortcut", side_effect=RuntimeError("failed")),
        ):
            result = handle_focus_shortcut(match)

        self.assertEqual(result, "运行专注模式快捷指令失败")

    def test_missing_configuration_or_shortcut_is_rejected(self) -> None:
        match = SimpleNamespace(
            intent="sys.focus.set",
            slots={"state": "on"},
        )
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("fastpath.run_shortcut") as run,
        ):
            missing = handle_focus_shortcut(match)
        self.assertIn("未配置", missing or "")
        run.assert_not_called()

        with (
            patch.dict(
                os.environ,
                {"DASHENG_FOCUS_ON_SHORTCUT": "Missing"},
                clear=True,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Other",)),
            patch("fastpath.run_shortcut") as run,
        ):
            not_found = handle_focus_shortcut(match)
        self.assertIn("没有找到", not_found or "")
        run.assert_not_called()

    def test_main_routes_focus_to_shortcut_without_llm(self) -> None:
        output = io.StringIO()
        with (
            patch.object(main, "record_audio", return_value=Path("fixture.wav")),
            patch.object(main, "transcribe_audio", return_value="专注模式60分钟"),
            patch.object(
                main,
                "handle_focus_shortcut",
                return_value="已通过快捷指令开启专注模式（60 分钟）",
            ) as adapter,
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
            patch("sys.stdout", output),
        ):
            main.run_voice_turn(main.SessionState())

        adapter.assert_called_once()
        chat.assert_not_called()
        speak.assert_called_once_with("已通过快捷指令开启专注模式（60 分钟）")
        self.assertIn("命中专注模式快捷指令", output.getvalue())


@pytest.mark.parametrize(("scenario", "reply"), [
    ("timeout", "关闭勿扰超时，未能确认状态，请在控制中心检查"),
    ("nonzero", "运行专注模式快捷指令失败"),
    ("missing", "没有找到快捷指令 关闭勿扰"),
    ("ok", "已通过快捷指令关闭专注模式"),
])
def test_close_focus_reports_timeout_without_retry_or_fallback(monkeypatch, tmp_path, capsys, scenario, reply):
    turns = []

    def run(args, *, timeout, **options):
        turns.append((args, timeout))
        if args == ["/usr/bin/shortcuts", "list"]:
            assert "stdin" not in options
            listed = "别的测试快捷指令" if scenario == "missing" else "关闭勿扰"
            return subprocess.CompletedProcess(args, 0, listed, "")
        assert args == ["/usr/bin/shortcuts", "run", "关闭勿扰"]
        assert options["stdin"] == subprocess.DEVNULL
        if scenario == "timeout":
            raise subprocess.TimeoutExpired(args, timeout)
        return subprocess.CompletedProcess(args, 1 if scenario == "nonzero" else 0, "", "")

    monkeypatch.setenv("DASHENG_FOCUS_OFF_SHORTCUT", "关闭勿扰")
    monkeypatch.setattr(fastpath.subprocess, "run", run)
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "fixture.env")
    monkeypatch.setattr(main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(main, "record_audio", lambda _: Path("synthetic.wav"))
    monkeypatch.setattr(main, "transcribe_audio", lambda _: "关闭专注模式")
    cloud = Mock(side_effect=AssertionError("不应进入云端问答"))
    browser = Mock(side_effect=AssertionError("不应打开网页"))
    monkeypatch.setattr(main, "chat_completion", cloud)
    monkeypatch.setattr(fastpath, "open_browser_url", browser)
    assert main.run_voice_turn(main.SessionState(silent_mode=True))
    assert f"助手回复：{reply}" in capsys.readouterr().out
    assert turns == [(["/usr/bin/shortcuts", "list"], 5.0)] + (
        [] if scenario == "missing" else [(["/usr/bin/shortcuts", "run", "关闭勿扰"], 60.0)]
    )
    cloud.assert_not_called()
    browser.assert_not_called()


@pytest.mark.parametrize("input_text", [None, "5"])
def test_shortcut_runner_does_not_change_stdin_by_default(monkeypatch, input_text):
    def run(args, **options):
        assert args[:3] == ["/usr/bin/shortcuts", "run", "合成快捷指令"]
        assert "stdin" not in options
        if input_text is None:
            assert len(args) == 3
        else:
            assert args[3] == "--input-path"
            assert Path(args[4]).read_text(encoding="utf-8") == input_text
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(fastpath.subprocess, "run", run)
    fastpath.run_shortcut("合成快捷指令", input_text=input_text)
