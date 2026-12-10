"""A1/S9：验证替身语音回合，不需 App、网络、录音或真实系统设置。"""
from unittest.mock import Mock

import fastpath
import main
import permissions
import pytest


def test_offline_chat_failure_does_not_redirect_local_voice_turns(
    monkeypatch, tmp_path, capsys
):
    state = main.SessionState(silent_mode=True)
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "append_asr_observation", Mock())
    monkeypatch.setattr(main, "record_audio", lambda path: path)
    monkeypatch.setattr(
        main, "runtime_safety_state", lambda: permissions.RuntimeSafetyState(False, False)
    )
    monkeypatch.setenv("DASHENG_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("DASHENG_PRIVACY_USAGE_PATH", str(tmp_path / "privacy.json"))
    monkeypatch.setattr(main, "_llm_circuit_open_until", 0.0)
    monkeypatch.setattr(main, "_cloud_consent_override", True)
    monkeypatch.setenv("DASHENG_LLM_FAILURE_GUIDANCE_THRESHOLD", "2")
    monkeypatch.setattr(
        main, "get_llm_config",
        lambda: main.LLMConfig("custom", "https://example.invalid", "fixture", "fixture"),
    )

    def disconnected(*_args, before_send, **_kwargs):
        before_send()
        raise RuntimeError("simulated disconnected transport")

    transport = Mock(side_effect=disconnected)
    chat = Mock(wraps=main.chat_completion)
    monkeypatch.setattr(main, "request_llm_json", transport)
    monkeypatch.setattr(main, "chat_completion", chat)

    def unexpected(*_args, **_kwargs):
        pytest.fail("不应转网页或播放语音")

    monkeypatch.setattr(fastpath, "open_browser_url", unexpected)
    monkeypatch.setattr(main, "speak_text", unexpected)
    appearance = Mock()
    monkeypatch.setattr(fastpath, "set_system_appearance", appearance)
    monkeypatch.setattr(
        fastpath, "read_system_appearance", lambda: "dark" if appearance.called else "light"
    )

    def turn(transcript):
        monkeypatch.setattr(main, "transcribe_audio", lambda _path: transcript)
        assert main.run_voice_turn(state)
        return capsys.readouterr().out

    assert "助手回复：云端问答暂不可用；本地命令仍可使用" in turn("请给我讲个故事")
    assert "助手回复：已切换到深色模式" in turn("打开深色模式")
    appearance.assert_called_once_with("dark")

    appearance.reset_mock(side_effect=True)
    appearance.side_effect = RuntimeError("simulated Automation denial")
    assert "助手回复：切换外观失败：" in turn("打开深色模式")
    appearance.assert_called_once_with("dark")

    assert "只完成识别，尚未接入执行" in turn("把窗口移到另一个屏幕")
    assert "助手回复：我没听明白，请重说一遍" in turn("查这个东西啦")
    chat.assert_called_once_with("请给我讲个故事")
    transport.assert_called_once()
    assert state.consecutive_llm_failures == 1
