"""ASR 转写文本的统一归一化与候选匹配。"""

from collections.abc import Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
import re
import unicodedata

from pypinyin import Style, lazy_pinyin
from zhconv import convert


PINYIN_THRESHOLD = 0.86
CHAR_THRESHOLD = 0.45
MARGIN_THRESHOLD = 0.08
COMMAND_CORRECTION_THRESHOLD = 0.75


@dataclass(frozen=True)
class PhoneticMatch:
    candidate: str
    pinyin_score: float
    char_score: float
    score: float
    exact_pinyin: bool


@dataclass(frozen=True)
class CanonicalMatch:
    candidate: str | None
    confidence: str


@dataclass(frozen=True)
class CommandCorrection:
    original_text: str
    canonical_text: str
    candidate: str | None
    confidence: str
    reason: str

    @property
    def requires_confirmation(self) -> bool:
        return self.confidence == "low"


APPEARANCE_CANDIDATES = ("深色模式", "浅色模式")

# 真实语音验收中观察到的 ASR 误识短语，归一化到规范口令；只收录有失败证据的条目。
ASR_PHRASE_CORRECTIONS = {
    "、试功格评铺": "，四宫格平铺",
    "、试功格平铺": "，四宫格平铺",
    "、四功格评铺": "，四宫格平铺",
    "、四功格平铺": "，四宫格平铺",
    "试功格评铺": "四宫格平铺",
    "试功格平铺": "四宫格平铺",
    "四功格评铺": "四宫格平铺",
    "四功格平铺": "四宫格平铺",
    "试功格": "四宫格",
    "四功格": "四宫格",
}
# 仅匹配现场出现的整条夜览口令，不替换普通文本、App 名称片段或复合命令。
NIGHT_SHIFT_COMMAND_CORRECTIONS = {
    "打开夜烂": "打开夜览",
    "打开夜缆": "打开夜览",
    "打开热烂": "打开夜览",
    "关闭一览": "关闭夜览",
    "打开夜蓝": "打开夜览",
    "关闭夜纱": "关闭夜览",
    "关闭热烂": "关闭夜览",
    "关闭业篮": "关闭夜览",
    "关闭越南模式": "关闭夜览",
    "关闭业栏": "关闭夜览",
    "关闭夜篮": "关闭夜览",
    # 明确的口语别名；较长的目标名称便于和 App 名区分。
    "打开屏幕护眼": "打开夜览",
    "关闭屏幕护眼": "关闭夜览",
}
APPEARANCE_ALIASES = {
    "暗黑模式": "深色模式",
    "夜间模式": "深色模式",
    "晚上模式": "深色模式",
    "亮色模式": "浅色模式",
    "白天模式": "浅色模式",
}
MODE_COMMAND_PATTERN = re.compile(
    r"^(?P<prefix>.*?)(?P<action>切换到|切换成|换成|切成|换到|打开|开启|进入)"
    r"(?P<target>[^，。！？\s]+模式)$"
)
FUZZY_MODE_FRAGMENT_PATTERN = re.compile(
    r"(?:打开|开启|进入|切换到|切换成|换成|切成|换到)(?:深声|生声)模式"
)
SCREENSHOT_INTERNAL_PUNCTUATION = re.compile(r"[，,、；;]")
SCREENSHOT_DESTINATION_TRAILER = re.compile(
    r"(桌面|下载|文稿|剪贴板)(?:文件夹|里|上)$"
)
COMMAND_GUARD_PATTERN = re.compile(
    r"^(?:如果|要是|假如|假设|万一|别|不要|不用|怎么|如何|为什么|"
    r"你觉得|是不是|对不对|好不好|我朋友|我同事|我老板|他说|她说|"
    r"请重复|重复一下|重复这句话|引用一下|我刚才说的是|我刚才说|"
    r"帮我写|帮我输入|写|记一下|输入|口述|听写)"
    r"|(?:的话|吗)$"
)
# 匹配经过繁简转换、转小写并去空格后的完整只读口令，不扩大普通网页查询。
WIFI_STATUS_QUERY_PATTERN = (
    r"(?:我连的(?:哪个|什么)(?:wifi|无线网(?:络)?)|"
    r"(?:(?:查询|查看|查|查查询|查型[、,]?)?(?:wifi|无线网(?:络)?)(?:连接)?状态))"
)

ASR_PROMPT_COMMANDS = (
    "打开深色模式",
    "切换到浅色模式",
    "外观模式",
    "音量",
    "静音",
    "截图",
    "截全屏保存到桌面",
    "截取选区保存到下载",
    "专注模式",
    "打开夜览",
    "关闭夜览",
    "打开屏幕护眼",
    "关闭屏幕护眼",
    "锁屏",
    "确认执行",
    "停",
    "停止",
    "停下",
    "暂停",
    "开始听写",
    "口述模式",
    "退出口述",
    "stop",
    "打开终端",
    "打开浏览器",
    "朗读剪贴板内容",
    "读一下上一条回复",
    "全读",
    "不读",
)


def normalize_asr_text(text: str) -> str:
    """统一 NFKC、繁简、空白折叠和末尾标点；保留词间单个空格。"""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = convert(normalized, "zh-cn")
    normalized = re.sub(r"\s+", " ", normalized).strip()
    for misheard, canonical in ASR_PHRASE_CORRECTIONS.items():
        normalized = normalized.replace(misheard, canonical)
    normalized = re.sub(r"[。.!！?？~～,，;；:：]+$", "", normalized).strip()
    # 只归一整句实测变体，不改写带「搜索」或教程后缀的网页请求。
    compact = re.sub(r"\s+", "", normalized.lower()).replace("wi-fi", "wifi")
    if compact == "查询无限网络状态" or (
        compact.startswith(("查型", "查查询")) and re.fullmatch(WIFI_STATUS_QUERY_PATTERN, compact)
    ):
        return "查询 Wi-Fi 状态"
    return normalized


def phonetic_key(text: str) -> str:
    """生成无声调、无空白、无标点的拼音键。"""
    normalized = normalize_asr_text(text)
    parts = lazy_pinyin(
        normalized,
        style=Style.NORMAL,
        errors=lambda chars: [char.lower() for char in chars],
    )
    joined = "".join(parts)
    return re.sub(r"[^a-z0-9]", "", joined)


def rank_phonetic_matches(text: str, candidates: Sequence[str]) -> list[PhoneticMatch]:
    """按完整文本、完全同音和近似相似度排序候选。"""
    normalized_text = normalize_asr_text(text)
    text_key = phonetic_key(normalized_text)
    matches: list[PhoneticMatch] = []

    for candidate in candidates:
        normalized_candidate = normalize_asr_text(candidate)
        candidate_key = phonetic_key(normalized_candidate)

        if normalized_text == normalized_candidate:
            matches.append(
                PhoneticMatch(
                    candidate=candidate,
                    pinyin_score=1.0,
                    char_score=1.0,
                    score=1.0,
                    exact_pinyin=False,
                )
            )
            continue

        char_score = SequenceMatcher(
            None,
            normalized_text,
            normalized_candidate,
        ).ratio()

        if text_key == candidate_key:
            matches.append(
                PhoneticMatch(
                    candidate=candidate,
                    pinyin_score=1.0,
                    char_score=char_score,
                    score=0.98,
                    exact_pinyin=True,
                )
            )
            continue

        pinyin_score = SequenceMatcher(None, text_key, candidate_key).ratio()
        score = 0.8 * pinyin_score + 0.2 * char_score
        matches.append(
            PhoneticMatch(
                candidate=candidate,
                pinyin_score=pinyin_score,
                char_score=char_score,
                score=score,
                exact_pinyin=False,
            )
        )

    return sorted(matches, key=lambda match: (-match.score, match.candidate))


def canonicalize_unique(text: str, candidates: Sequence[str]) -> CanonicalMatch:
    """返回唯一 exact/high/low 候选，不确定时返回 none。"""
    normalized_text = normalize_asr_text(text)
    normalized_candidates = [normalize_asr_text(candidate) for candidate in candidates]
    if normalized_text in normalized_candidates:
        index = normalized_candidates.index(normalized_text)
        return CanonicalMatch(candidate=candidates[index], confidence="exact")

    ranked = rank_phonetic_matches(text, candidates)
    if not ranked:
        return CanonicalMatch(candidate=None, confidence="none")

    top = ranked[0]
    margin = top.score - ranked[1].score if len(ranked) > 1 else 1.0
    exact_pinyin_count = sum(1 for match in ranked if match.exact_pinyin)

    if (
        top.exact_pinyin
        and exact_pinyin_count == 1
        and margin >= MARGIN_THRESHOLD
    ):
        return CanonicalMatch(candidate=top.candidate, confidence="high")

    if (
        not top.exact_pinyin
        and top.pinyin_score >= PINYIN_THRESHOLD
        and top.char_score >= CHAR_THRESHOLD
        and margin >= MARGIN_THRESHOLD
    ):
        return CanonicalMatch(candidate=top.candidate, confidence="low")

    return CanonicalMatch(candidate=None, confidence="none")


def find_best_match(text: str, candidates: Sequence[str]) -> CanonicalMatch:
    """在长句中用候选长度 ±1 的窗口寻找最佳匹配。"""
    normalized_text = normalize_asr_text(text)
    if not normalized_text or not candidates:
        return CanonicalMatch(candidate=None, confidence="none")

    confidence_rank = {"exact": 3, "high": 2, "low": 1, "none": 0}
    best = CanonicalMatch(candidate=None, confidence="none")
    best_score = -1.0

    for candidate in candidates:
        candidate_length = len(normalize_asr_text(candidate))
        lengths = range(
            max(1, candidate_length - 1),
            min(len(normalized_text), candidate_length + 1) + 1,
        )
        for length in lengths:
            for start in range(0, len(normalized_text) - length + 1):
                window = normalized_text[start : start + length]
                result = canonicalize_unique(window, candidates)
                ranked = rank_phonetic_matches(window, candidates)
                score = ranked[0].score if ranked else 0.0

                if (
                    confidence_rank[result.confidence] > confidence_rank[best.confidence]
                    or (
                        result.confidence == best.confidence
                        and result.candidate is not None
                        and best.candidate is not None
                        and score > best_score
                    )
                ):
                    best = result
                    best_score = score

    return best


def _correct_screenshot_command(normalized: str) -> CommandCorrection | None:
    """纠正已观察到的截图 ASR 漂移，不处理普通句子。"""
    cleaned = SCREENSHOT_INTERNAL_PUNCTUATION.sub("", normalized)
    corrected = cleaned
    if corrected.startswith("打开截齐选齐"):
        corrected = corrected[len("打开") :]
    if corrected.startswith("截齐选齐"):
        corrected = "截取选区" + corrected[len("截齐选齐") :]
    if corrected.startswith("截前屏"):
        corrected = "截全屏" + corrected[len("截前屏") :]
    elif corrected.startswith("截取显示"):
        corrected = "截取选区" + corrected[len("截取显示") :]
    elif corrected.startswith(("截起选区", "截起区域")):
        corrected = "截取" + corrected[len("截起") :]
    corrected = SCREENSHOT_DESTINATION_TRAILER.sub(r"\1", corrected)

    if corrected == cleaned:
        return None
    return CommandCorrection(
        original_text=normalized,
        canonical_text=corrected,
        candidate=corrected,
        confidence="high",
        reason="known-screenshot-asr-command",
    )


def correct_command_text(text: str) -> CommandCorrection:
    """纠正明确命令结构中的已知 ASR 漂移，不做全局同音替换。"""
    normalized = re.sub(r"\s+", "", normalize_asr_text(text))
    if not normalized:
        return CommandCorrection(text, "", None, "none", "empty")
    if COMMAND_GUARD_PATTERN.search(normalized):
        return CommandCorrection(text, text, None, "none", "guard")

    # 仅在完整「查时间 → 锁屏」结构中修正同音字；保持末步 R3 确认。
    time_lock = re.fullmatch(
        r"现在(?P<clock>[一-鿿]{2})(?:[,、](?:然后|人后)?|然后|人后)锁屏",
        normalized,
    )
    if (
        time_lock is not None
        and not text.rstrip().endswith(("?", "？"))
        and phonetic_key(time_lock["clock"]) == "jidian"
        and (time_lock["clock"] != "几点" or "人后" in normalized)
    ):
        canonical = "现在几点,然后锁屏"
        return CommandCorrection(text, canonical, canonical, "high", "time-lock-phonetic")

    night_shift_command = NIGHT_SHIFT_COMMAND_CORRECTIONS.get(normalized)
    if night_shift_command is not None and not text.rstrip().endswith(("?", "？")):
        return CommandCorrection(
            original_text=text,
            canonical_text=night_shift_command,
            candidate="夜览",
            confidence="high",
            reason="known-night-shift-asr-command",
        )

    screenshot = _correct_screenshot_command(normalized)
    if screenshot is not None:
        return screenshot

    match = MODE_COMMAND_PATTERN.fullmatch(normalized)
    if match is None:
        if FUZZY_MODE_FRAGMENT_PATTERN.search(normalized):
            return CommandCorrection(
                original_text=text,
                canonical_text="打开深色模式",
                candidate="深色模式",
                confidence="low",
                reason="known-fuzzy-mode-fragment",
            )
        return CommandCorrection(text, normalized, None, "none", "no-mode-command")

    target = match.group("target")
    canonical_candidate = APPEARANCE_ALIASES.get(target, target)
    prefix = match.group("prefix")
    action = match.group("action")
    canonical_text = f"{prefix}{action}{canonical_candidate}"

    if canonical_candidate in APPEARANCE_CANDIDATES:
        confidence = "exact" if target == canonical_candidate else "high"
        return CommandCorrection(
            original_text=text,
            canonical_text=canonical_text,
            candidate=canonical_candidate,
            confidence=confidence,
            reason="known-appearance-command",
        )

    ranked = rank_phonetic_matches(target, APPEARANCE_CANDIDATES)
    if not ranked:
        return CommandCorrection(text, normalized, None, "none", "no-candidate")
    top = ranked[0]
    margin = top.score - ranked[1].score if len(ranked) > 1 else 1.0
    if top.score < COMMAND_CORRECTION_THRESHOLD or margin < MARGIN_THRESHOLD:
        return CommandCorrection(text, normalized, None, "none", "below-threshold")

    return CommandCorrection(
        original_text=text,
        canonical_text=f"{prefix}{action}{top.candidate}",
        candidate=top.candidate,
        confidence="low",
        reason="unique-fuzzy-candidate",
    )


def classify_command_family(text: str) -> str | None:
    """只识别明确电脑指令，拒绝问答、否定和普通提及。"""
    if text.rstrip().endswith(("？", "?")):
        return None

    normalized = normalize_asr_text(text)
    if not normalized:
        return None

    question_markers = ("怎么", "如何", "为什么", "什么", "啥", "吗", "？")
    negation_markers = ("别", "不要", "不用")
    connector_markers = ("然后", "并且", "之后再")
    if any(marker in normalized for marker in question_markers + negation_markers + connector_markers):
        return None

    app_open_pattern = re.compile(
        r"^(?:请|帮我|麻烦|给我)?\s*"
        r"(?:打开|开启|启动|运行|开个|开一下|开一个|来一个)\s*"
        r"(?P<app>.+)$"
    )
    if app_open_pattern.fullmatch(normalized):
        return "app.open"

    read_aloud_pattern = re.compile(
        r"^(?:请|帮我|麻烦|给我)?\s*(?:朗读|读|念)(?:一下)?\s*(?P<target>.+)$"
    )
    read_match = read_aloud_pattern.fullmatch(normalized)
    if read_match:
        target = read_match.group("target")
        read_targets = (
            "剪贴板",
            "上一条回复",
            "刚才的回复",
            "回复",
            "内容",
            "正文",
            "文字",
            "这段",
            "这条",
        )
        if find_best_match(target, read_targets).candidate is not None:
            return "text.read_aloud"

    volume_pattern = re.compile(
        r"^(?:请|帮我|麻烦|给我)?\s*(?:把|将)?\s*(?:系统|电脑)?\s*"
        r"(?P<target>.+?)\s*"
        r"(?:调整|调|设|定|改|变|开|降|升|关)?\s*"
        r"(?:到|成|至|为|=)?\s*"
        r"(?P<value>\d{1,3}%?|百分之[零一二两三四五六七八九十百]+|"
        r"大一点|小一点|大声一点|小声一点|静音|取消静音)$"
    )
    volume_match = volume_pattern.fullmatch(normalized)
    if volume_match:
        target = volume_match.group("target")
        volume_targets = ("音量", "声音")
        if find_best_match(target, volume_targets).candidate is not None:
            return "volume.set"

    return None


def build_asr_prompt_hints() -> str:
    """生成统一的 whisper 初始提示。"""
    return "以下是普通话的简体中文命令。用户可能会说：" + "、".join(
        ASR_PROMPT_COMMANDS
    )
