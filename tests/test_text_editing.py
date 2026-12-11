from __future__ import annotations

import unittest

from text_editing import (
    TextEditContext,
    TextEditResult,
    delete_all,
    delete_characters,
    delete_paragraph,
    delete_sentence,
    insert_dictation_paragraphs,
    insert_text,
)


class TextEditingTest(unittest.TestCase):
    def test_delete_sentence_uses_previous_sentence_boundary(self) -> None:
        context = TextEditContext("第一句。第二句！", 8, 0, "token")

        self.assertEqual(
            delete_sentence(context),
            TextEditResult("第一句。", 4, 0),
        )

    def test_delete_sentence_at_start_is_noop(self) -> None:
        context = TextEditContext("abc", 0, 0, "token")

        self.assertEqual(
            delete_sentence(context),
            TextEditResult("abc", 0, 0),
        )

    def test_delete_sentence_supports_english_punctuation(self) -> None:
        context = TextEditContext("First. Second!", len("First. Second!"), 0, "token")

        self.assertEqual(
            delete_sentence(context),
            TextEditResult("First. ", len("First. "), 0),
        )

    def test_delete_sentence_keeps_spacing_after_previous_boundary(self) -> None:
        text = "First!   Second?"
        context = TextEditContext(text, len(text), 0, "token")

        self.assertEqual(
            delete_sentence(context),
            TextEditResult("First!   ", len("First!   "), 0),
        )

    def test_delete_sentence_treats_consecutive_endings_as_one_sentence(self) -> None:
        text = "A.!?"
        context = TextEditContext(text, len(text), 0, "token")

        self.assertEqual(
            delete_sentence(context),
            TextEditResult("", 0, 0),
        )

    def test_delete_sentence_includes_trailing_space_after_sentence(self) -> None:
        text = "First. Second. "
        context = TextEditContext(text, len(text), 0, "token")

        self.assertEqual(
            delete_sentence(context),
            TextEditResult("First. ", len("First. "), 0),
        )

    def test_delete_sentence_includes_trailing_newline_after_sentence(self) -> None:
        text = "First. Second.\n"
        context = TextEditContext(text, len(text), 0, "token")

        self.assertEqual(
            delete_sentence(context),
            TextEditResult("First. ", len("First. "), 0),
        )

    def test_delete_paragraph_keeps_previous_paragraph(self) -> None:
        text = "第一段\n第二段"
        context = TextEditContext(text, len(text), 0, "token")

        self.assertEqual(
            delete_paragraph(context),
            TextEditResult("第一段\n", 4, 0),
        )

    def test_delete_paragraph_without_newline_deletes_to_start(self) -> None:
        context = TextEditContext("只有一段", 4, 0, "token")

        self.assertEqual(
            delete_paragraph(context),
            TextEditResult("", 0, 0),
        )

    def test_delete_characters_never_cross_start(self) -> None:
        context = TextEditContext("abc", 2, 0, "token")

        self.assertEqual(
            delete_characters(context, 9),
            TextEditResult("c", 0, 0),
        )

    def test_delete_characters_preserves_emoji_codepoints(self) -> None:
        text = "A😀😃"
        context = TextEditContext(text, len(text), 0, "token")

        self.assertEqual(
            delete_characters(context, 1),
            TextEditResult("A😀", len("A😀"), 0),
        )

    def test_delete_all_returns_empty_value(self) -> None:
        context = TextEditContext("全部内容", 2, 1, "token")

        self.assertEqual(
            delete_all(context),
            TextEditResult("", 0, 0),
        )

    def test_selection_is_deleted_before_directional_edit(self) -> None:
        context = TextEditContext("abcdef", 1, 3, "token")

        self.assertEqual(
            delete_sentence(context),
            TextEditResult("aef", 1, 0),
        )

    def test_insert_text_replaces_selection_and_places_cursor_after_content(self) -> None:
        context = TextEditContext("abcdef", 1, 3, "token")

        self.assertEqual(
            insert_text(context, "XY"),
            TextEditResult("aXYef", 3, 0),
        )

    def test_insert_text_preserves_surrounding_content_at_cursor(self) -> None:
        context = TextEditContext("头尾", 1, 0, "token")

        self.assertEqual(
            insert_text(context, "中间"),
            TextEditResult("头中间尾", 3, 0),
        )

    def test_invalid_selection_range_is_rejected(self) -> None:
        context = TextEditContext("abc", 2, 4, "token")

        with self.assertRaisesRegex(ValueError, "选区"):
            delete_sentence(context)

    def test_negative_character_count_is_rejected(self) -> None:
        context = TextEditContext("abc", 1, 0, "token")

        with self.assertRaisesRegex(ValueError, "count"):
            delete_characters(context, -1)

    def test_dictation_segmentation_breaks_after_third_sentence_and_keeps_tail(self) -> None:
        text = "第一句。第二句！第三句？第四句。最后一句"

        self.assertEqual(
            insert_dictation_paragraphs(text, sentences_per_paragraph=3),
            "第一句。第二句！第三句？\n\n第四句。最后一句",
        )

    def test_dictation_segmentation_threshold_is_configurable(self) -> None:
        text = "第一句。第二句。第三句。"

        self.assertEqual(
            insert_dictation_paragraphs(text, sentences_per_paragraph=2),
            "第一句。第二句。\n\n第三句。",
        )

    def test_dictation_segmentation_preserves_existing_paragraph_boundaries(self) -> None:
        text = "第一段。\n第二段。第三句。第四句。"

        self.assertEqual(
            insert_dictation_paragraphs(text, sentences_per_paragraph=2),
            "第一段。\n第二段。第三句。\n\n第四句。",
        )

    def test_dictation_segmentation_does_not_count_decimal_points(self) -> None:
        text = "版本1.2。第一句。第二句。第三句。"

        self.assertEqual(
            insert_dictation_paragraphs(text, sentences_per_paragraph=3),
            "版本1.2。第一句。第二句。\n\n第三句。",
        )

    def test_dictation_segmentation_breaks_after_closing_quotes(self) -> None:
        text = "第一句。第二句。第三句。”第四句。"

        self.assertEqual(
            insert_dictation_paragraphs(text, sentences_per_paragraph=3),
            "第一句。第二句。第三句。”\n\n第四句。",
        )

    def test_dictation_segmentation_rejects_non_positive_threshold(self) -> None:
        with self.assertRaisesRegex(ValueError, "sentences_per_paragraph"):
            insert_dictation_paragraphs("正文。", sentences_per_paragraph=0)


if __name__ == "__main__":
    unittest.main()
