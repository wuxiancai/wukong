from __future__ import annotations

import io
import os
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import main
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
