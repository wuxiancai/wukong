"""Independent P3 sibling: file and Finder tails must not become broad lookups."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import fastpath

from test_asr_partial_app_plan import exercise_partial_plan
from test_models_gateway import clip, voice_engine


@pytest.fixture
def file_stubs(monkeypatch):
    find = Mock(return_value=(None, 0))
    open_local = Mock()
    monkeypatch.setattr(fastpath, "_find_unique_open_path", find)
    monkeypatch.setattr(fastpath, "open_local_path", open_local)
    return SimpleNamespace(find=find, open_local=open_local)


@pytest.mark.parametrize("source", ["gui-text", "voice"])
@pytest.mark.parametrize("text", [
    "打开访达并且把它弄一下",
    "打开下载文件夹然后把它弄一下",
], ids=["finder-classified-as-file", "downloads-explicit"])
def test_partial_file_or_finder_plan_never_passes_tail_to_lookup(
    exercise_partial_plan, file_stubs, source, text,
):
    result = exercise_partial_plan(text, source)
    assert (result.lookup.call_count, file_stubs.find.call_count, result.repair.call_count) == (0, 0, 0)
    file_stubs.open_local.assert_not_called()
    assert result.replies == ["无法生成任务计划：第 2 段无法识别，请重说整条指令"]


def test_normal_downloads_lookup_contract_remains(exercise_partial_plan, file_stubs):
    result = exercise_partial_plan("打开下载文件夹", "gui-text")
    file_stubs.find.assert_not_called()
    file_stubs.open_local.assert_called_once()
    assert file_stubs.open_local.call_args.args[0].name == "Downloads"
    assert result.replies == ["已打开 Downloads"]
    result.repair.assert_not_called()
