"""Literal filenames that contain a sequencing word keep the prior file route."""
from pathlib import Path
from unittest.mock import Mock

import pytest

import fastpath
from test_asr_partial_app_plan import exercise_partial_plan
from test_models_gateway import clip, voice_engine


@pytest.mark.parametrize("source", ["gui-text", "voice"])
@pytest.mark.parametrize("name", [
    "报告然后把它处理.pdf",
    "下载文件夹然后把它处理.pdf",
])
def test_literal_basename_reaches_only_the_original_file_lookup(
    exercise_partial_plan, monkeypatch, tmp_path, source, name,
):
    selected = tmp_path / name
    find = Mock(return_value=(selected, 1))
    launch = Mock()
    monkeypatch.setattr(fastpath, "_find_unique_open_path", find)
    monkeypatch.setattr(fastpath, "open_local_path", launch)
    result = exercise_partial_plan("打开" + name, source)
    find.assert_called_once_with(name)
    assert launch.call_args.args[0] == selected
    assert launch.call_count == 1
    result.lookup.assert_not_called()
    result.repair.assert_not_called()
    assert result.replies == ["已打开 " + name]


def test_absolute_literal_path_still_skips_any_lookup(exercise_partial_plan, monkeypatch):
    path = Path("/private/tmp/报告然后把它处理.pdf")
    find = Mock()
    launch = Mock()
    monkeypatch.setattr(fastpath, "_find_unique_open_path", find)
    monkeypatch.setattr(fastpath, "open_local_path", launch)
    result = exercise_partial_plan("打开" + str(path), "gui-text")
    find.assert_not_called()
    result.lookup.assert_not_called()
    result.repair.assert_not_called()
    assert launch.call_count == 1
    assert launch.call_args.args[0] == path


@pytest.mark.parametrize("text", [
    "打开下载文件夹，然后把它处理.pdf",
    "打开Safari然后把它存成.pdf",
])
def test_a_real_plan_does_not_skip_clarification_just_for_a_dot_extension(
    exercise_partial_plan, monkeypatch, text,
):
    find = Mock()
    launch = Mock()
    monkeypatch.setattr(fastpath, "_find_unique_open_path", find)
    monkeypatch.setattr(fastpath, "open_local_path", launch)
    result = exercise_partial_plan(text, "voice")
    find.assert_not_called()
    launch.assert_not_called()
    result.lookup.assert_not_called()
    result.repair.assert_not_called()
    assert result.replies == ["无法生成任务计划：第 2 段无法识别，请重说整条指令"]
