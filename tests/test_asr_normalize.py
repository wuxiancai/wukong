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
        self.assertEqual(
            asr_normalize.build_asr_prompt_hints(),
            "以下是普通话的简体中文句子。用户可能会说："
            "朗读剪贴板内容、读一下上一条回复、全读、不读、"
            "开个终端、打开 Terminal、Safari、音量、静音。",
        )

    def test_corpus_records_route_to_expected_families_and_candidates(self) -> None:
        records = [
            json.loads(line)
            for line in FIXTURE_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(records), 8)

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
