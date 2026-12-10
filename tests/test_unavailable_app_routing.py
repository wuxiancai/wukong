"""App failure acceptance from fixture transcript to local reply/plan halt."""

from pathlib import Path
from unittest.mock import Mock

import pytest

import fastpath
import main
from orchestration import TaskPlan, TaskStep, execute_plan
from orchestration_actions import ExistingActionExecutor


@pytest.fixture
def system_substitutes(monkeypatch):
    resolve = Mock(return_value=fastpath.AppResolution(path=None, match_count=0))
    apps = Mock(return_value=())
    open_app = Mock(side_effect=AssertionError("must not open another App"))
    web = Mock(side_effect=AssertionError("must not open a webpage"))
    monkeypatch.setattr(fastpath, "resolve_app_path", resolve)
    monkeypatch.setattr(fastpath, "list_installed_apps", apps)
    monkeypatch.setattr(fastpath, "open_app_path", open_app)
    monkeypatch.setattr(fastpath, "open_browser_url", web)
    return resolve, apps, open_app, web


@pytest.mark.parametrize(("transcript", "message"), [
    ("打开青橙测试七号", "没有找到 青橙测试七号，可能未安装"),
    ("关闭青橙测试七号", "尚未接入执行"),
])
def test_turn_reports_local_failure_without_opening_app_or_webpage(
    monkeypatch, tmp_path, system_substitutes, transcript, message,
):
    _, _, open_app, web = system_substitutes
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "record_audio", Mock(return_value=Path("fixture.wav")))
    monkeypatch.setattr(main, "transcribe_audio", Mock(return_value=transcript))
    monkeypatch.setattr(main, "runtime_safety_state", lambda: type("Safety", (), {"safe": True})())
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setenv("DASHENG_ACTION_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    cloud = Mock(side_effect=AssertionError("must not call cloud Q&A"))
    monkeypatch.setattr(main, "chat_completion", cloud)
    speak = Mock()
    monkeypatch.setattr(main, "speak_text", speak)

    assert main.run_voice_turn(main.SessionState())
    speak.assert_called_once()
    assert message in speak.call_args.args[0]
    open_app.assert_not_called()
    web.assert_not_called()
    cloud.assert_not_called()


def test_missing_app_with_same_sounding_installed_name_does_not_launch_substitute(
    system_substitutes,
):
    resolve, apps, open_app, _ = system_substitutes
    path = Path("/Applications/星路.app")
    apps.return_value = (fastpath.InstalledApp(name="星路", path=path),)
    resolve.side_effect = lambda name, **_: fastpath.AppResolution(
        path=path if name == "星路" else None, match_count=int(name == "星路")
    )

    assert fastpath.handle_app_open("打开星鹭") == "你是要打开 星路 吗？请再说一次完整应用名"
    open_app.assert_not_called()


def test_missing_app_plan_stops_before_next_supported_step(system_substitutes):
    _, _, open_app, web = system_substitutes
    missing = TaskStep(1, "app.open", {"app": "青橙测试七号"}, "打开青橙测试七号")
    later = TaskStep(2, "sys.status.query", {"target": "time"}, "查询时间")
    clock_step = Mock(side_effect=AssertionError("remaining steps must not run"))

    report = execute_plan(TaskPlan((missing, later)), ExistingActionExecutor({
        "sys.status.query": clock_step,
    }))

    assert not report.success
    assert report.failed.step == missing
    assert "可能未安装" in report.message
    assert report.remaining == (later,)
    clock_step.assert_not_called()
    open_app.assert_not_called()
    web.assert_not_called()
