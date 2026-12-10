from __future__ import annotations

import io
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import fastpath
import main
import permissions
import pytest
from fastpath import handle_extended_system_shortcut


class ExtendedSystemShortcutTest(TestCase):
    def test_input_method_shortcut_receives_optional_target(self) -> None:
        match = SimpleNamespace(
            intent="sys.inputmethod.switch",
            slots={"target": "中文"},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_INPUT_METHOD_SHORTCUT": "Switch Input"},
                clear=True,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Switch Input",)),
            patch("fastpath.run_shortcut") as run,
        ):
            result = handle_extended_system_shortcut(match)

        self.assertEqual(result, "已通过快捷指令切换到中文输入法")
        run.assert_called_once_with(
            "Switch Input",
            shortcuts_command=Path("/usr/bin/shortcuts"),
            input_text="中文",
        )

    def test_input_method_cycle_runs_without_input(self) -> None:
        match = SimpleNamespace(
            intent="sys.inputmethod.switch",
            slots={},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_INPUT_METHOD_SHORTCUT": "Switch Input"},
                clear=True,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Switch Input",)),
            patch("fastpath.run_shortcut") as run,
        ):
            result = handle_extended_system_shortcut(match)

        self.assertEqual(result, "已通过快捷指令切换输入法")
        run.assert_called_once_with(
            "Switch Input",
            shortcuts_command=Path("/usr/bin/shortcuts"),
            input_text=None,
        )

    def test_night_shift_uses_state_specific_shortcut_without_input(self) -> None:
        cases = (
            (
                "on",
                "DASHENG_NIGHT_SHIFT_ON_SHORTCUT",
                "Turn On Night Shift",
                "已通过快捷指令开启夜览",
            ),
            (
                "off",
                "DASHENG_NIGHT_SHIFT_OFF_SHORTCUT",
                "Turn Off Night Shift",
                "已通过快捷指令关闭夜览",
            ),
        )
        for state, variable, name, expected in cases:
            with self.subTest(state=state):
                match = SimpleNamespace(
                    intent="sys.nightshift.set",
                    slots={"state": state},
                )
                with (
                    patch.dict(os.environ, {variable: name}, clear=True),
                    patch("fastpath.list_shortcut_names", return_value=(name,)),
                    patch("fastpath.run_shortcut") as run,
                ):
                    result = handle_extended_system_shortcut(match)

                self.assertEqual(result, expected)
                run.assert_called_once_with(
                    name,
                    shortcuts_command=Path("/usr/bin/shortcuts"),
                    input_text=None,
                )

    def test_keyboard_brightness_accepts_value_and_action(self) -> None:
        cases = (
            (
                {"value": 60},
                "60",
                "已通过快捷指令把键盘背光调到 60%",
            ),
            (
                {"action": "up"},
                "up",
                "已通过快捷指令调亮键盘背光",
            ),
        )
        for slots, input_text, expected in cases:
            with self.subTest(slots=slots):
                match = SimpleNamespace(
                    intent="sys.keyboard_brightness.set",
                    slots=slots,
                )
                with (
                    patch.dict(
                        os.environ,
                        {"DASHENG_KEYBOARD_BRIGHTNESS_SHORTCUT": "Keyboard Light"},
                        clear=True,
                    ),
                    patch(
                        "fastpath.list_shortcut_names",
                        return_value=("Keyboard Light",),
                    ),
                    patch("fastpath.run_shortcut") as run,
                ):
                    result = handle_extended_system_shortcut(match)

                self.assertEqual(result, expected)
                run.assert_called_once_with(
                    "Keyboard Light",
                    shortcuts_command=Path("/usr/bin/shortcuts"),
                    input_text=input_text,
                )

    def test_missing_or_unknown_shortcut_is_rejected(self) -> None:
        cases = (
            (
                SimpleNamespace(intent="sys.inputmethod.switch", slots={}),
                "DASHENG_INPUT_METHOD_SHORTCUT",
                "未配置",
            ),
            (
                SimpleNamespace(
                    intent="sys.nightshift.set",
                    slots={"state": "on"},
                ),
                "DASHENG_NIGHT_SHIFT_ON_SHORTCUT",
                "没有找到",
            ),
            (
                SimpleNamespace(
                    intent="sys.keyboard_brightness.set",
                    slots={"value": 30},
                ),
                "DASHENG_KEYBOARD_BRIGHTNESS_SHORTCUT",
                "没有找到",
            ),
        )
        for match, variable, expected in cases:
            with self.subTest(variable=variable):
                environ = {} if expected == "未配置" else {variable: "Missing"}
                with (
                    patch.dict(os.environ, environ, clear=True),
                    patch("fastpath.list_shortcut_names", return_value=("Other",)),
                    patch("fastpath.run_shortcut") as run,
                ):
                    result = handle_extended_system_shortcut(match)

                self.assertIn(expected, result or "")
                run.assert_not_called()

    def test_run_failure_returns_explicit_message(self) -> None:
        match = SimpleNamespace(
            intent="sys.keyboard_brightness.set",
            slots={"action": "off"},
        )
        with (
            patch.dict(
                os.environ,
                {"DASHENG_KEYBOARD_BRIGHTNESS_SHORTCUT": "Keyboard Light"},
                clear=True,
            ),
            patch("fastpath.list_shortcut_names", return_value=("Keyboard Light",)),
            patch("fastpath.run_shortcut", side_effect=RuntimeError("failed")),
        ):
            result = handle_extended_system_shortcut(match)

        self.assertEqual(result, "运行系统控制快捷指令失败")

    def test_invalid_arguments_are_rejected_before_shortcut_lookup(self) -> None:
        cases = (
            (
                SimpleNamespace(
                    intent="sys.nightshift.set",
                    slots={"state": "toggle"},
                ),
                "夜览状态无效",
            ),
            (
                SimpleNamespace(
                    intent="sys.keyboard_brightness.set",
                    slots={"value": 101},
                ),
                "键盘背光必须是 0–100 的整数",
            ),
            (
                SimpleNamespace(
                    intent="sys.keyboard_brightness.set",
                    slots={"value": 20, "action": "up"},
                ),
                "键盘背光参数无效",
            ),
        )
        for match, expected in cases:
            with self.subTest(expected=expected):
                with (
                    patch("fastpath.list_shortcut_names") as names,
                    patch("fastpath.run_shortcut") as run,
                ):
                    result = handle_extended_system_shortcut(match)

                self.assertEqual(result, expected)
                names.assert_not_called()
                run.assert_not_called()

    def test_main_routes_extended_system_shortcut_without_llm(self) -> None:
        output = io.StringIO()
        with (
            patch.object(main, "record_audio", return_value=Path("fixture.wav")),
            patch.object(main, "transcribe_audio", return_value="打开夜览"),
            patch.object(
                main,
                "handle_extended_system_shortcut",
                return_value="已通过快捷指令开启夜览",
            ) as adapter,
            patch.object(main, "chat_completion") as chat,
            patch.object(main, "speak_text") as speak,
            patch("sys.stdout", output),
        ):
            main.run_voice_turn(main.SessionState())

        adapter.assert_called_once()
        chat.assert_not_called()
        speak.assert_called_once_with("已通过快捷指令开启夜览")
        self.assertIn("命中扩展系统控制快捷指令", output.getvalue())

    def test_voice_night_shift_recovers_only_observed_transcription_errors(self) -> None:
        for transcript, shortcut in (
            ("打开夜烂", "开启夜览"),
            ("打开夜缆", "开启夜览"),
            ("打开热烂", "开启夜览"),
            ("关闭一览", "关闭夜览"),
            ("打开夜蓝", "开启夜览"),
            ("关闭夜纱", "关闭夜览"),
            ("关闭热烂", "关闭夜览"),
            ("关闭业篮", "关闭夜览"),
            ("关闭越南模式", "关闭夜览"),
            ("关闭业栏", "关闭夜览"),
            ("关闭夜篮", "关闭夜览"),
            ("打开屏幕护眼", "开启夜览"),
            ("关闭屏幕护眼", "关闭夜览"),
        ):
            with (
                self.subTest(transcript=transcript),
                patch.dict(os.environ, {
                    "DASHENG_NIGHT_SHIFT_ON_SHORTCUT": "开启夜览",
                    "DASHENG_NIGHT_SHIFT_OFF_SHORTCUT": "关闭夜览",
                }),
                patch.object(main, "record_audio", return_value=Path("fixture.wav")),
                patch.object(main, "transcribe_audio", return_value=transcript),
                patch.object(main, "append_asr_observation"),
                patch.object(main, "_audit_structured_action", return_value=None),
                patch.object(main, "handle_app_open", return_value="wrong route") as app,
                patch.object(main, "chat_completion") as chat,
                patch.object(main, "speak_text"),
                patch("fastpath.list_shortcut_names", return_value=("开启夜览", "关闭夜览")),
                patch("fastpath.run_shortcut") as run,
            ):
                self.assertTrue(main.run_voice_turn(main.SessionState()))
                run.assert_called_once()
                self.assertEqual(run.call_args.args, (shortcut,))
                self.assertIsNone(run.call_args.kwargs["input_text"])
                app.assert_not_called()
                chat.assert_not_called()

    def test_native_input_method_requires_opt_in_and_explicit_target(self) -> None:
        from unittest.mock import MagicMock

        switch = MagicMock(return_value={"changed": True})
        explicit = SimpleNamespace(intent="sys.inputmethod.switch", slots={"target": "中文"})
        cycle = SimpleNamespace(intent="sys.inputmethod.switch", slots={})
        env = {"DASHENG_NATIVE_INPUT_SOURCE": "1"}
        with patch("fastpath.list_shortcut_names", return_value=("Switch Input",)) as names, patch(
            "fastpath.run_shortcut"
        ) as run:
            result = handle_extended_system_shortcut(explicit, environ=env, input_switcher=switch)
            self.assertEqual(result, "已通过系统切换到中文输入法")
            switch.assert_called_once_with("中文")
            names.assert_not_called()
            switch.reset_mock()
            self.assertIn("未配置", handle_extended_system_shortcut(cycle, environ=env, input_switcher=switch))
            self.assertIn("未配置", handle_extended_system_shortcut(explicit, environ={}, input_switcher=switch))
            result = handle_extended_system_shortcut(
                explicit, environ={**env, "DASHENG_INPUT_METHOD_SHORTCUT": "Switch Input"},
                input_switcher=switch,
            )
            self.assertIn("已通过快捷指令", result)
            switch.assert_not_called()
            run.assert_called_once()

    def test_native_input_method_failure_does_not_retry_or_claim_success(self) -> None:
        from unittest.mock import MagicMock

        from permissions import PermissionUnavailable

        match = SimpleNamespace(intent="sys.inputmethod.switch", slots={"target": "英文"})
        switch = MagicMock(side_effect=PermissionUnavailable("system", "INPUT_SOURCE_AMBIGUOUS", "输入法不唯一，未切换"))
        with patch("fastpath.run_shortcut") as run:
            self.assertEqual(handle_extended_system_shortcut(
                match, environ={"DASHENG_NATIVE_INPUT_SOURCE": "1"}, input_switcher=switch,
            ), "输入法不唯一，未切换")
        switch.assert_called_once_with("英文")
        run.assert_not_called()


@pytest.mark.parametrize(("utterance", "name"), [
    ("打开屏幕护眼", "开启夜览"), ("关闭屏幕护眼", "关闭夜览"),
])
@pytest.mark.parametrize("scenario", ["success", "timeout", "nonzero"])
def test_night_shift_voice_does_not_inherit_engine_stdin(
    monkeypatch, tmp_path, capsys, utterance, name, scenario,
):
    turns = []

    def run(args, *, timeout, **options):
        turns.append((args, timeout))
        if args == ["/usr/bin/shortcuts", "list"]:
            assert "stdin" not in options
            return subprocess.CompletedProcess(args, 0, "开启夜览\n关闭夜览", "")
        assert args == ["/usr/bin/shortcuts", "run", name]
        if options.get("stdin") != subprocess.DEVNULL or scenario == "timeout":
            raise subprocess.TimeoutExpired(args, timeout)
        return subprocess.CompletedProcess(args, 1 if scenario == "nonzero" else 0, "", "")

    monkeypatch.setenv("DASHENG_NIGHT_SHIFT_ON_SHORTCUT", "开启夜览")
    monkeypatch.setenv("DASHENG_NIGHT_SHIFT_OFF_SHORTCUT", "关闭夜览")
    monkeypatch.setattr(fastpath.subprocess, "run", run)
    monkeypatch.setattr(main, "ENV_PATH", tmp_path / "fixture.env")
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False))
    monkeypatch.setattr(main, "record_audio", lambda _: tmp_path / "unused-audio")
    monkeypatch.setattr(main, "transcribe_audio", lambda _: utterance)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(main, "resolve_alias", lambda _: None)
    cloud = Mock(side_effect=AssertionError("不应进入云端问答"))
    browser = Mock(side_effect=AssertionError("不应打开网页"))
    monkeypatch.setattr(main, "chat_completion", cloud)
    monkeypatch.setattr(fastpath, "open_browser_url", browser)
    assert main.run_voice_turn(main.SessionState(silent_mode=True))
    expected = f"已通过快捷指令{name}" if scenario == "success" else "运行系统控制快捷指令失败"
    assert f"助手回复：{expected}" in capsys.readouterr().out
    assert turns == [(["/usr/bin/shortcuts", "list"], 5.0), (["/usr/bin/shortcuts", "run", name], 60.0)]
    cloud.assert_not_called()
    browser.assert_not_called()


@pytest.mark.parametrize(("intent", "slots", "expected_input"), [
    ("shortcut.run", {"name": "fixture"}, ""),
    ("sys.focus.set", {"state": "on"}, ""),
    ("sys.inputmethod.switch", {}, ""),
    ("sys.brightness.set", {"value": 60}, "60"),
    ("sys.focus.set", {"state": "on", "duration": 5}, "5"),
    ("sys.inputmethod.switch", {"target": "中文"}, "中文"),
])
def test_shortcut_adapter_does_not_read_parent_pipe(tmp_path, intent, slots, expected_input):
    import json

    helper = tmp_path / "fake-shortcut"
    helper.write_text(
        '#!/bin/sh\n'
        '[ "$1" = run ] && [ "$2" = fixture ] || exit 2\n'
        'if IFS= read -r unexpected; then exit 3; fi\n'
        'if [ "$#" = 4 ] && [ "$3" = --input-path ]; then /bin/cat "$4"; '
        'elif [ "$#" != 2 ]; then exit 4; fi > "$FIXTURE_RESULT"\n'
    )
    helper.chmod(0o700)
    result = tmp_path / "result"
    worker = """
import json, os, sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import fastpath

intent, raw_slots, executable = sys.argv[1:]
match = SimpleNamespace(intent=intent, slots=json.loads(raw_slots))
commands = {
    "shortcut.run": fastpath.handle_shortcut_run,
    "sys.focus.set": fastpath.handle_focus_shortcut,
    "sys.inputmethod.switch": fastpath.handle_extended_system_shortcut,
    "sys.brightness.set": fastpath.handle_brightness_shortcut,
}
with patch.object(fastpath, "list_shortcut_names", return_value=("fixture",)):
    with patch.object(fastpath, "effective_command_timeout", return_value=0.5):
        reply = commands[intent](match, shortcuts_command=Path(executable))
assert reply.startswith("已"), reply
"""
    # Forward the deliberately open read end to a stand-alone engine substitute.
    pipe_read, writer = os.pipe()
    try:
        proc = subprocess.run(
            [sys.executable, "-c", worker, intent, json.dumps(slots), str(helper)],
            stdin=pipe_read, capture_output=True, text=True, timeout=5,
            env={**os.environ, "FIXTURE_RESULT": str(result),
                 "DASHENG_FOCUS_ON_SHORTCUT": "fixture",
                 "DASHENG_INPUT_METHOD_SHORTCUT": "fixture",
                 "DASHENG_BRIGHTNESS_SHORTCUT": "fixture"},
        )
        assert proc.returncode == 0, proc.stderr
        assert result.read_text() == expected_input
    finally:
        os.close(pipe_read)
        os.close(writer)
