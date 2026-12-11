"""不访问 GUI 的文本删除和光标位置计算。"""

from dataclasses import dataclass


SENTENCE_ENDINGS = frozenset("。！？.!?")
SENTENCE_CLOSERS = frozenset("”’」』】）)]")


@dataclass(frozen=True)
class TextEditContext:
    text: str
    selection_start: int
    selection_length: int
    context_token: str


@dataclass(frozen=True)
class TextEditResult:
    text: str
    selection_start: int
    selection_length: int


@dataclass(frozen=True)
class TextInsertion:
    text: str
    full_text: str
    selection_start: int
    selection_length: int


def _validate_context(context: TextEditContext) -> None:
    if not 0 <= context.selection_start <= len(context.text):
        raise ValueError("选区起点超出文本范围")
    if context.selection_length < 0:
        raise ValueError("选区长度不能为负数")
    if context.selection_start + context.selection_length > len(context.text):
        raise ValueError("选区长度超出文本范围")


def _delete_range(context: TextEditContext, start: int, end: int) -> TextEditResult:
    if start >= end:
        return TextEditResult(
            context.text,
            context.selection_start,
            context.selection_length,
        )
    return TextEditResult(
        context.text[:start] + context.text[end:],
        start,
        0,
    )


def _delete_selection(context: TextEditContext) -> TextEditResult | None:
    if context.selection_length == 0:
        return None
    return _delete_range(
        context,
        context.selection_start,
        context.selection_start + context.selection_length,
    )


def delete_sentence(context: TextEditContext) -> TextEditResult:
    _validate_context(context)
    selected = _delete_selection(context)
    if selected is not None:
        return selected
    if context.selection_start == 0:
        return TextEditResult(context.text, 0, 0)

    search_end = context.selection_start
    while search_end > 0 and context.text[search_end - 1].isspace():
        search_end -= 1
    ending_end = search_end
    while search_end > 0 and context.text[search_end - 1] in SENTENCE_ENDINGS:
        search_end -= 1
    if search_end == ending_end:
        search_end = context.selection_start

    boundary = 0
    for index in range(search_end - 1, -1, -1):
        if context.text[index] in SENTENCE_ENDINGS:
            boundary = index + 1
            break
    while boundary < context.selection_start and context.text[boundary].isspace():
        boundary += 1
    return _delete_range(context, boundary, context.selection_start)


def delete_paragraph(context: TextEditContext) -> TextEditResult:
    _validate_context(context)
    selected = _delete_selection(context)
    if selected is not None:
        return selected
    if context.selection_start == 0:
        return TextEditResult(context.text, 0, 0)

    boundary = context.text.rfind("\n", 0, context.selection_start) + 1
    return _delete_range(context, boundary, context.selection_start)


def delete_characters(context: TextEditContext, count: int) -> TextEditResult:
    _validate_context(context)
    if count < 0:
        raise ValueError("count 不能为负数")
    selected = _delete_selection(context)
    if selected is not None:
        return selected
    start = max(0, context.selection_start - count)
    return _delete_range(context, start, context.selection_start)


def delete_all(context: TextEditContext) -> TextEditResult:
    _validate_context(context)
    return TextEditResult("", 0, 0)


def insert_text(context: TextEditContext, content: str) -> TextEditResult:
    _validate_context(context)
    end = context.selection_start + context.selection_length
    return TextEditResult(
        context.text[:context.selection_start] + content + context.text[end:],
        context.selection_start + len(content),
        0,
    )


def replace_text_range(
    context: TextEditContext,
    start: int,
    length: int,
    content: str,
) -> TextEditResult:
    _validate_context(context)
    if start < 0 or length < 0 or start + length > len(context.text):
        raise ValueError("替换范围超出文本")
    end = start + length
    return TextEditResult(
        context.text[:start] + content + context.text[end:],
        start,
        len(content),
    )


def insert_dictation_paragraphs(
    text: str,
    *,
    sentences_per_paragraph: int = 3,
) -> str:
    """在完整口述的句末插入段落分隔，不删除或替换任何原字符。"""
    if sentences_per_paragraph < 1:
        raise ValueError("sentences_per_paragraph 必须大于 0")

    result: list[str] = []
    sentence_count = 0
    index = 0
    while index < len(text):
        character = text[index]
        if character in SENTENCE_ENDINGS:
            if (
                character == "."
                and index > 0
                and index + 1 < len(text)
                and text[index - 1].isdigit()
                and text[index + 1].isdigit()
            ):
                result.append(character)
                index += 1
                continue
            start = index
            index += 1
            while index < len(text) and text[index] in SENTENCE_ENDINGS:
                index += 1
            while index < len(text) and text[index] in SENTENCE_CLOSERS:
                index += 1
            result.append(text[start:index])
            sentence_count += 1
            if index < len(text) and text[index] in "\r\n":
                sentence_count = 0
            elif sentence_count >= sentences_per_paragraph and index < len(text):
                result.append("\n\n")
                sentence_count = 0
            continue

        result.append(character)
        if character in "\r\n":
            sentence_count = 0
        index += 1
    return "".join(result)
