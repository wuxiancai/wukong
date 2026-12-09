import json
import unittest
from pathlib import Path

import asr_normalize


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "asr_variants.jsonl"


class AsrNormalizeTest(unittest.TestCase):
    def test_normalizes_nfkc_traditional_text_and_whitespace(self) -> None:
        self.assertEqual(
            asr_normalize.normalize_asr_text("  朗 讀 簡帖板上的內容。"),
            "朗 读 简帖板上的内容",
        )
        self.assertEqual(asr_normalize.normalize_asr_text("音量调到３０％"), "音量调到30%")

    def test_collapses_whitespace_instead_of_deleting(self) -> None:
        self.assertEqual(
            asr_normalize.normalize_asr_text("hello  world"),
            "hello world",
        )
        self.assertEqual(
            asr_normalize.normalize_asr_text("  hello   world  "),
            "hello world",
        )

    def test_phonetic_key_joins_pinyin_without_separators(self) -> None:
        self.assertEqual(asr_normalize.phonetic_key("终端"), "zhongduan")
        self.assertEqual(asr_normalize.phonetic_key("Terminal"), "terminal")
        self.assertEqual(
            asr_normalize.phonetic_key("朗读剪贴板内容"),
            "langdujiantiebanneirong",
        )

    def test_ranks_exact_text_and_unique_exact_pinyin(self) -> None:
        exact = asr_normalize.rank_phonetic_matches("终端", ["终端", "Terminal"])
        self.assertEqual(exact[0].candidate, "终端")
        self.assertEqual(exact[0].score, 1.0)
        self.assertFalse(exact[0].exact_pinyin)

        same_pinyin = asr_normalize.rank_phonetic_matches(
            "中端",
            ["Terminal", "终端"],
        )
        self.assertEqual(same_pinyin[0].candidate, "终端")
        self.assertEqual(same_pinyin[0].score, 0.98)
        self.assertTrue(same_pinyin[0].exact_pinyin)
        self.assertLess(same_pinyin[1].score, 0.98)

    def test_canonicalizes_exact_high_low_and_none(self) -> None:
        cases = [
            ("终端", ["终端", "Terminal"], "exact", "终端"),
            ("中端", ["终端", "Terminal"], "high", "终端"),
            ("简帖版", ["剪贴板"], "high", "剪贴板"),
            ("应量", ["音量"], "low", "音量"),
            ("未知", ["音量"], "none", None),
        ]
        for text, candidates, confidence, candidate in cases:
            with self.subTest(text=text):
                result = asr_normalize.canonicalize_unique(text, candidates)
                self.assertEqual(result.confidence, confidence)
                self.assertEqual(result.candidate, candidate)

    def test_exact_pinyin_ambiguity_is_rejected(self) -> None:
        result = asr_normalize.canonicalize_unique("中端", ["终端", "忠端"])
        self.assertEqual(result.confidence, "none")
        self.assertIsNone(result.candidate)

    def test_find_best_match_extracts_embedded_marker(self) -> None:
        result = asr_normalize.find_best_match("请把应量调到30%", ["音量"])
        self.assertEqual(result.candidate, "音量")
        self.assertEqual(result.confidence, "low")

    def test_classifies_restricted_command_families(self) -> None:
        cases = [
            ("打开一个终端", "app.open"),
            ("开一个中端", "app.open"),
            ("朗读简帖版内容", "text.read_aloud"),
            ("朗读简帖版", "text.read_aloud"),
            ("读一下上一条回复", "text.read_aloud"),
            ("应量调到30%", "volume.set"),
            ("音量调到30%", "volume.set"),
            ("音量调整到30%", "volume.set"),
        ]
        for text, family in cases:
            with self.subTest(text=text):
                self.assertEqual(asr_normalize.classify_command_family(text), family)

    def test_rejects_non_command_mentions_and_questions(self) -> None:
        utterances = [
            "中端市场分析",
            "朗读困难怎么办",
            "怎么打开终端",
            "如何调整音量",
            "为什么朗读不了",
            "别打开终端",
            "帮我写：打开 Safari 然后搜索天气",
            "打开终端？",
            "音量调到30%？",
        ]
        for text in utterances:
            with self.subTest(text=text):
                self.assertIsNone(asr_normalize.classify_command_family(text))

    def test_prompt_hints_use_central_vocabulary(self) -> None:
        prompt = asr_normalize.build_asr_prompt_hints()
        for phrase in (
            "打开深色模式",
            "切换到浅色模式",
            "外观模式",
            "音量",
            "静音",
            "截图",
            "截全屏保存到桌面",
            "截取选区保存到下载",
            "专注模式",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_prompt_hints_include_confirmation_and_stop_phrases(self) -> None:
        prompt = asr_normalize.build_asr_prompt_hints()
        for phrase in ("确认执行", "停", "停止", "停下", "暂停", "stop"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_prompt_hints_include_dictation_mode_commands(self) -> None:
        prompt = asr_normalize.build_asr_prompt_hints()
        for phrase in ("开始听写", "口述模式", "退出口述"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_corrects_fuzzy_appearance_command_without_global_alias(self) -> None:
        for raw in ("打开生声模式", "打开 生声 模式"):
            with self.subTest(raw=raw):
                result = asr_normalize.correct_command_text(raw)

                self.assertEqual(result.canonical_text, "打开深色模式")
                self.assertEqual(result.candidate, "深色模式")
                self.assertEqual(result.confidence, "low")
                self.assertTrue(result.requires_confirmation)

    def test_corrects_fuzzy_appearance_fragment_in_noisy_transcript(self) -> None:
        raw = "打开深色、深声模式、打开深声模式 中文字幕:J Chong"

        result = asr_normalize.correct_command_text(raw)

        self.assertEqual(result.canonical_text, "打开深色模式")
        self.assertEqual(result.candidate, "深色模式")
        self.assertEqual(result.confidence, "low")
        self.assertTrue(result.requires_confirmation)
        self.assertEqual(result.reason, "known-fuzzy-mode-fragment")

    def test_corrects_real_screenshot_asr_variants(self) -> None:
        cases = [
            ("截前屏保存到桌面", "截全屏保存到桌面"),
            ("截起选区,保存到下载", "截取选区保存到下载"),
            ("截取显示保存到下载", "截取选区保存到下载"),
            ("打开截齐、选齐、保存到下载", "截取选区保存到下载"),
            ("截全屏保存到桌面上", "截全屏保存到桌面"),
        ]
        for raw, canonical in cases:
            with self.subTest(raw=raw):
                result = asr_normalize.correct_command_text(raw)

                self.assertEqual(result.canonical_text, canonical)
                self.assertEqual(result.candidate, canonical)
                self.assertEqual(result.confidence, "high")
                self.assertFalse(result.requires_confirmation)

    def test_command_correction_keeps_exact_and_aliases(self) -> None:
        cases = [
            ("打开深色模式", "打开深色模式", "深色模式", "exact"),
            ("切换到夜间模式", "切换到深色模式", "深色模式", "high"),
            ("换成亮色模式", "换成浅色模式", "浅色模式", "high"),
        ]
        for raw, canonical, candidate, confidence in cases:
            with self.subTest(raw=raw):
                result = asr_normalize.correct_command_text(raw)
                self.assertEqual(result.canonical_text, canonical)
                self.assertEqual(result.candidate, candidate)
                self.assertEqual(result.confidence, confidence)
                self.assertFalse(result.requires_confirmation)

    def test_command_correction_guards_conditions_and_unrelated_modes(self) -> None:
        for raw in (
            "如果打开生声模式的话",
            "你觉得生声模式好看吗",
            "帮我写：打开生声模式",
            "帮我写：换成亮色模式",
            "写：打开生声模式",
            "写：换成亮色模式",
            "重复一下：打开生声模式",
            "引用一下：打开生声模式",
            "我刚才说的是打开生声模式",
            "打开保护模式",
            "生声模式",
        ):
            with self.subTest(raw=raw):
                result = asr_normalize.correct_command_text(raw)
                self.assertEqual(result.canonical_text, raw)
                self.assertIsNone(result.candidate)
                self.assertEqual(result.confidence, "none")
                self.assertFalse(result.requires_confirmation)

    def test_corpus_records_route_to_expected_families_and_candidates(self) -> None:
        records = [
            json.loads(line)
            for line in FIXTURE_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(records), 10)

        candidate_sets = {
            "volume.set": ["音量", "声音"],
            "text.read_aloud": [
                "朗读剪贴板内容",
                "朗读剪贴板上的内容",
                "朗读剪贴板",
                "读一下上一条回复",
                "全读",
                "不读",
            ],
            "app.open": ["终端", "Terminal"],
            "none": [],
        }

        for record in records:
            with self.subTest(raw=record["raw"]):
                if "command_correction" in record:
                    result = asr_normalize.correct_command_text(record["raw"])
                    self.assertEqual(
                        result.canonical_text,
                        record["command_correction"],
                    )
                    self.assertEqual(result.candidate, record["candidate"])
                    self.assertEqual(result.confidence, record["confidence"])
                    continue
                actual_family = asr_normalize.classify_command_family(record["raw"])
                if actual_family is None:
                    actual_family = "none"
                self.assertEqual(actual_family, record["family"])
                expected_by_confidence = {
                    "exact": "execute",
                    "high": "execute",
                    "low": "clarify",
                    "none": "ignore",
                }
                self.assertEqual(
                    record["expected"],
                    expected_by_confidence[record["confidence"]],
                )
                result = asr_normalize.find_best_match(
                    record["raw"],
                    candidate_sets[record["family"]],
                )
                self.assertEqual(result.candidate, record["candidate"])
                self.assertEqual(result.confidence, record["confidence"])


if __name__ == "__main__":
    unittest.main()


def test_night_shift_correction_does_not_guess_from_substrings_or_questions() -> None:
    for text in (
        "打开夜烂？", "关闭一览？", "不要打开夜烂", "口述打开夜缆",
        "打开夜烂App", "关闭一览表", "打开热烂然后调亮屏幕", "打开一览",
        "不要关闭越南模式", "关闭业栏然后打开相机", "关闭夜纱这个应用",
        "打开屏幕护眼？", "请重复关闭屏幕护眼", "打开其他护眼软件",
    ):
        correction = asr_normalize.correct_command_text(text)
        assert correction.candidate is None, text


def test_whisper_prompt_contains_night_shift_words_but_not_mishearings() -> None:
    prompt = asr_normalize.build_asr_prompt_hints()
    for phrase in ("打开夜览", "关闭夜览", "打开屏幕护眼", "关闭屏幕护眼"):
        assert phrase in prompt
    for phrase in ("夜蓝", "业栏", "越南模式", "夜纱"):
        assert phrase not in prompt
