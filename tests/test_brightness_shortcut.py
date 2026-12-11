from __future__ import annotations

import os
import io
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import main
from fastpath import handle_brightness_shortcut, run_shortcut


class BrightnessShortcutTest(TestCase):
    def test_configured_shortcut_receives_percent_as_input(self) -> None:
        match = SimpleNamespace(
            intent="sys.brightness.set",
            slots={"value": 80},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_BRIGHTNESS_SHORTCUT": "Set Brightness"},
                clear=False,
            ),
            patch(
                "fastpath.list_shortcut_names",
                return_value=("Set Brightness", "Other"),
            ),
            patch("fastpath.run_shortcut") as run,
        ):
            result = handle_brightness_shortcut(match)

        self.assertEqual(result, "已通过快捷指令设置屏幕亮度为 80%")
        run.assert_called_once_with(
            "Set Brightness",
            shortcuts_command=Path("/usr/bin/shortcuts"),
            input_text="80",
        )

    def test_missing_shortcut_configuration_does_not_run(self) -> None:
        match = SimpleNamespace(
            intent="sys.brightness.set",
            slots={"value": 50},
        )
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("fastpath.run_shortcut") as run,
        ):
            result = handle_brightness_shortcut(match)

        self.assertIn("未配置", result or "")
        run.assert_not_called()

    def test_missing_named_shortcut_does_not_run(self) -> None:
        match = SimpleNamespace(
            intent="sys.brightness.set",
            slots={"value": 30},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_BRIGHTNESS_SHORTCUT": "Missing"},
                clear=False,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Other",)),
            patch("fastpath.run_shortcut") as run,
        ):
            result = handle_brightness_shortcut(match)

        self.assertIn("没有找到", result or "")
        run.assert_not_called()

    def test_run_shortcut_passes_text_through_temporary_input_file(self) -> None:
        observed: list[tuple[list[str], str]] = []

        def fake_run(arguments: list[str], **kwargs: object) -> SimpleNamespace:
            input_index = arguments.index("--input-path")
            input_path = arguments[input_index + 1]
            with open(input_path, encoding="utf-8") as stream:
                observed.append((arguments, stream.read()))
            return SimpleNamespace(returncode=0)

        with patch("fastpath.subprocess.run", side_effect=fake_run):
            run_shortcut("Set Brightness", input_text="65")

        arguments, content = observed[0]
        self.assertEqual(arguments[:4], ["/usr/bin/shortcuts", "run", "Set Brightness", "--input-path"])
        self.assertEqual(content, "65")

    def test_main_routes_brightness_to_shortcut_without_llm(self) -> None:
        output = io.StringIO()
        with (
            patch.object(main, "record_audio", return_value=Path("fixture.wav")),
            patch.object(main, "transcribe_audio", return_value="亮度调到50%"),
            patch.object(
                main,
                "handle_brightness_shortcut",
                return_value="已通过快捷指令设置屏幕亮度为 50%",
            ) as adapter,
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
            patch("sys.stdout", output),
        ):
            main.run_voice_turn(main.SessionState())

        adapter.assert_called_once()
        chat.assert_not_called()
        speak.assert_called_once_with("已通过快捷指令设置屏幕亮度为 50%")
        self.assertIn("命中屏幕亮度快捷指令", output.getvalue())
