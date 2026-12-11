from pathlib import Path

import pytest

from intent_matcher import match_intent, resolve_intent
from models_gateway import CommandDisposition, command_disposition, route


def _unexpected(*_args, **_kwargs):
    pytest.fail("a definite local command or protected sentence must not go to cloud")


@pytest.mark.parametrize("text,state", [
    ("打开夜览模式", "on"), ("关闭夜览模式", "off"),
    ("开启夜览模式。", "on"), ("关掉夜览模式！", "off"),
    ("打开夜览", "on"), ("关闭夜览", "off"),
])
def test_first_and_repeated_night_shift_command_resolve_to_existing_local_rule(text, state):
    for _ in range(2):
        resolution = route(Path("synthetic.wav"), mode="local_repair", local=lambda: text,
                           cloud=_unexpected, may_upload=_unexpected, take_semantic=_unexpected)
        assert resolution.text == text and not resolution.semantic_pending
        match = resolve_intent(resolution.text).match
        assert match is not None
        assert (match.rid, match.intent, match.risk, match.slots) == (
            "R061", "sys.nightshift.set", "R1", {"state": state}
        )


@pytest.mark.parametrize("text", [
    "不要关闭夜览模式", "别打开夜览模式", "刚才关闭夜览模式了",
    "关闭夜览模式吗", "打开夜览模式可以吗", "关闭夜览模式？", "关闭夜览模式？！",
    "怎么关闭夜览模式", "如何打开夜览模式？", "不要关闭夜览模式？",
])
def test_night_shift_questions_negations_and_past_are_protected(text):
    assert match_intent(text) is None
    assert command_disposition(text) is CommandDisposition.PROTECTED
    resolution = route(Path("synthetic.wav"), mode="local_repair", local=lambda: text,
                       cloud=_unexpected, may_upload=_unexpected, take_semantic=_unexpected)
    assert resolution.protected and not resolution.text and not resolution.semantic_pending


def test_night_shift_fix_retains_ordinary_app_questions_and_other_targets():
    apps = [("关闭文本编辑", "TextEdit"), ("关闭夜览模式编辑器", "夜览模式编辑器")]
    for text, target in apps:
        match = match_intent(text)
        assert match is not None and (match.rid, match.intent, match.slots["app"]) == ("R041", "app.quit", target)
    assert match_intent("关闭文本编辑？") is None
    assert command_disposition("关闭文本编辑？") is CommandDisposition.NO_MATCH


@pytest.mark.parametrize("context", [{"screen_locked": True}, {"secure_input": True}, {"pending_confirmation": True}])
def test_night_shift_does_not_cross_sensitive_context(context):
    assert match_intent("关闭夜览模式", context) is None


def test_dictation_and_real_unknown_single_authorized_retranscription_remain_separate():
    dictated = match_intent("关闭夜览模式", {"mode": "dictate"})
    assert dictated is not None and dictated.intent == "text.dictate"
    cloud_inputs = []
    unknown = "听不清的合成词"
    assert command_disposition(unknown) is CommandDisposition.NO_MATCH

    def synthesize(path):
        cloud_inputs.append(path)
        return "关闭夜览模式"

    clip = Path("synthetic.wav")
    out = route(clip, mode="local_repair", local=lambda: unknown, cloud=synthesize,
                may_upload=lambda: True, take_semantic=lambda _: False)
    assert cloud_inputs == [clip] and out.text == "关闭夜览模式" and not out.semantic_pending
    match = resolve_intent(out.text).match
    assert match is not None and match.rid == "R061" and match.slots == {"state": "off"}
