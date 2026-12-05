import json
from pathlib import Path
import unittest

import intent_matcher


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "intent_cases.json"


class IntentMatcherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

    def test_positive_cases_match_expected_intent_and_slots(self) -> None:
        for case in self.cases:
            for positive in case["positives"]:
                with self.subTest(intent=case["intent"], text=positive["text"]):
                    match = intent_matcher.match_intent(
                        positive["text"],
                        positive.get("context"),
                    )
                    self.assertIsNotNone(match)
                    assert match is not None
                    self.assertEqual(match.intent, case["intent"])
                    for slot, expected in positive.get("slots", {}).items():
                        actual = match.slots.get(slot)
                        if isinstance(expected, list):
                            self.assertEqual(actual, expected)
                        else:
                            self.assertEqual(actual, expected)

    def test_negative_cases_do_not_match(self) -> None:
        for case in self.cases:
            for negative in case["negatives"]:
                with self.subTest(
                    intent=case["intent"],
                    kind=negative["kind"],
                    text=negative["text"],
                ):
                    match = intent_matcher.match_intent(
                        negative["text"],
                        negative.get("context"),
                    )
                    self.assertIsNone(match)

    def test_catalog_has_no_unknown_rule_intents(self) -> None:
        unknown = {
            rule.intent
            for rule in intent_matcher.RULES
            if rule.intent not in intent_matcher.INTENT_CATALOG
        }
        self.assertEqual(unknown, set())
        self.assertEqual(
            set(intent_matcher.INTENT_CATALOG),
            {rule.intent for rule in intent_matcher.RULES},
        )

    def test_fixture_covers_all_50_intents_with_required_case_counts(self) -> None:
        case_intents = {case["intent"] for case in self.cases}
        self.assertEqual(case_intents, set(intent_matcher.INTENT_CATALOG))
        self.assertEqual(len(self.cases), 50)

        for case in self.cases:
            with self.subTest(intent=case["intent"]):
                self.assertGreaterEqual(len(case["positives"]), 2)
                negative_kinds = [item["kind"] for item in case["negatives"]]
                for kind in ("statement", "question", "negation"):
                    self.assertGreaterEqual(negative_kinds.count(kind), 2)

    def test_dictate_mode_passes_raw_content_without_matching_embedded_command(self) -> None:
        match = intent_matcher.match_intent(
            "打开 Safari 然后搜索天气",
            {"mode": "dictate"},
        )
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match.intent, "text.dictate")
        self.assertEqual(match.slots["content"], "打开 Safari 然后搜索天气")


if __name__ == "__main__":
    unittest.main()
