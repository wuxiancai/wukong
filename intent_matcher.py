"""Top 50 意图的归一化、护栏、规则匹配与槽位转换。

这里只负责识别和分流，不直接执行系统操作。已实现的业务入口继续使用
原有逻辑；尚未接入执行的意图只能得到安全的识别结果。
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Literal
import re
import unicodedata

from alias_store import AliasError, validate_alias
from asr_normalize import WIFI_STATUS_QUERY_PATTERN, normalize_asr_text
from fastpath import AppOpenTarget, BATTERY_STATUS_QUERY_PATTERN, parse_app_open_target, parse_file_find


@dataclass(frozen=True)
class IntentMeta:
    number: int
    layer: str
    name: str
    execution_status: str
    rule_source: str


@dataclass(frozen=True)
class SlotSpec:
    group: str
    slot: str
    converter: Callable[[str], object]


@dataclass(frozen=True)
class RuleSpec:
    rid: str
    intent: str
    priority: int
    pattern: str
    risk: str = "R1"
    path: str = "fast"
    source: str = "80条规则"
    slots: tuple[SlotSpec, ...] = ()
    fixed: tuple[tuple[str, object], ...] = ()
    exempt: tuple[str, ...] = ()
    requires: Callable[[Mapping[str, object]], bool] | None = None
    postprocess: Callable[[dict[str, object], str], dict[str, object]] | None = None
    validate: Callable[[dict[str, object], str], bool] | None = None
    regex: re.Pattern[str] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "regex", re.compile(self.pattern))


AbsoluteVolumeUnit = Literal["percent", "percentage_points", "other_percent", "unspecified"]


@dataclass(frozen=True)
class IntentMatch:
    intent: str
    slots: dict[str, object]
    rid: str
    risk: str
    path: str
    confidence: float
    reason: str
    source: str
    absolute_volume_unit: AbsoluteVolumeUnit | None = None
    app_open_target: AppOpenTarget | None = None


@dataclass(frozen=True)
class IntentResolution:
    match: IntentMatch | None = None
    # 不执行且不允许云复识；None 表示这一层不能据此阻止复识。
    terminal_guard: str | None = None


INTENT_CATALOG: dict[str, IntentMeta] = {
    "sys.volume.set": IntentMeta(1, "L1", "设定音量", "existing", "R001-R004"),
    "sys.volume.relative": IntentMeta(2, "L1", "音量增减", "existing", "R005-R007"),
    "sys.volume.mute": IntentMeta(3, "L1", "静音", "existing", "R008-R009"),
    "sys.brightness.set": IntentMeta(4, "L1", "屏幕亮度", "existing", "R010-R012"),
    "sys.appearance.toggle": IntentMeta(5, "L1", "外观模式", "existing", "R013-R015"),
    "sys.network.wifi": IntentMeta(6, "L1", "Wi-Fi 开关", "recognized_only", "R016"),
    "sys.network.bluetooth": IntentMeta(7, "L1", "蓝牙开关", "recognized_only", "R017"),
    "sys.focus.set": IntentMeta(8, "L1", "专注模式", "existing", "R018-R019"),
    "sys.screenshot": IntentMeta(9, "L1", "截图", "existing", "R020-R021"),
    "sys.power": IntentMeta(10, "L1", "电源与锁屏", "partial_existing", "R022"),
    "sys.media.control": IntentMeta(11, "L1", "媒体控制", "existing", "R023-R024"),
    "sys.status.query": IntentMeta(12, "L1", "状态查询", "partial_existing", "R025-R026"),
    "text.dictate": IntentMeta(13, "L2", "口述输入", "existing", "R027-R029,R038"),
    "text.edit.delete": IntentMeta(14, "L2", "删除文本", "existing", "R030-R033"),
    "text.edit.undo": IntentMeta(15, "L2", "文本撤销", "existing", "R034-R035"),
    "text.edit.repeat": IntentMeta(51, "L2", "重复上次口述", "existing", "R081"),
    "text.rewrite.tone": IntentMeta(16, "L2", "语气改写", "existing", "Top50 补充"),
    "text.rewrite.length": IntentMeta(17, "L2", "缩写扩写", "existing", "Top50 补充"),
    "text.translate": IntentMeta(18, "L2", "文本翻译", "existing", "Top50 补充"),
    "text.format": IntentMeta(19, "L2", "文本格式化", "existing", "Top50 补充"),
    "text.read_aloud": IntentMeta(20, "L2", "朗读文本", "partial_existing", "R036-R037,Top50 补充"),
    "app.open": IntentMeta(21, "L3", "打开应用", "existing_waiting_gui", "R039-R040"),
    "app.quit": IntentMeta(22, "L3", "退出应用", "recognized_only", "R041-R042"),
    "app.switch": IntentMeta(23, "L3", "切换应用", "existing", "R043-R044"),
    "window.tile": IntentMeta(24, "L3", "窗口分屏", "existing", "R045-R046"),
    "window.size": IntentMeta(25, "L3", "窗口大小", "existing", "R047-R048"),
    "window.move_display": IntentMeta(26, "L3", "跨屏移动", "recognized_only", "R049"),
    "window.layout_multi": IntentMeta(27, "L3", "多应用布局", "partial_existing", "Top50 补充"),
    "tab.manage": IntentMeta(28, "L3", "标签页管理", "partial_existing", "R050-R053"),
    "tab.navigate": IntentMeta(29, "L3", "标签页切换", "partial_existing", "R054-R055"),
    "app.menu_invoke": IntentMeta(30, "L3", "菜单调用", "existing", "Top50 补充"),
    "browser.search": IntentMeta(31, "L3", "浏览器搜索", "existing", "R059,Top50 补充"),
    "window.hide_others": IntentMeta(32, "L3", "隐藏窗口", "recognized_only", "R056-R058"),
    "shortcut.run": IntentMeta(33, "L4", "运行快捷指令", "existing", "R063"),
    "shortcut.list": IntentMeta(34, "L4", "列出快捷指令", "existing", "R064"),
    "custom.alias.create": IntentMeta(35, "L4", "创建语音别名", "existing", "R067"),
    "shell.run": IntentMeta(36, "L4", "执行白名单命令", "recognized_only", "R065-R066"),
    "screen.explain": IntentMeta(37, "L5", "解释屏幕内容", "existing", "R071,Top50 补充"),
    "screen.summarize": IntentMeta(38, "L5", "总结屏幕内容", "existing", "R072,Top50 补充"),
    "screen.extract": IntentMeta(39, "L5", "提取屏幕文本", "existing", "R069,Top50 补充"),
    "screen.qa": IntentMeta(40, "L5", "屏幕问答", "existing", "Top50 补充"),
    "screen.translate": IntentMeta(41, "L5", "翻译屏幕内容", "recognized_only", "Top50 补充"),
    "agent.multi_action": IntentMeta(42, "L6", "多动作编排", "partial_existing", "Top50 补充"),
    "agent.cross_app_transfer": IntentMeta(43, "L6", "跨应用搬运", "existing", "Top50 补充"),
    "agent.undo_last": IntentMeta(44, "L6", "撤销智能体动作", "existing", "R076"),
    "agent.stop": IntentMeta(45, "L6", "中止任务", "existing", "R073-R074"),
    "session.control": IntentMeta(46, "L6", "会话控制", "partial_existing", "R075,R077-R078"),
    "file.find": IntentMeta(47, "L7", "查找文件", "partial_existing", "R079"),
    "file.open": IntentMeta(48, "L7", "打开文件", "existing", "R080,Top50 补充"),
    "file.organize": IntentMeta(49, "L7", "整理文件", "recognized_only", "Top50 补充"),
    "file.trash": IntentMeta(50, "L7", "删除到废纸篓", "partial_existing", "Top50 补充"),
    "sys.inputmethod.switch": IntentMeta(52, "L1", "切换输入法", "existing", "R060"),
    "sys.nightshift.set": IntentMeta(53, "L1", "夜览", "existing", "R061"),
    "sys.keyboard_brightness.set": IntentMeta(
        54,
        "L1",
        "键盘背光",
        "recognized_only",
        "R062",
    ),
}


FILLERS = ("给我", "帮我", "麻烦", "请", "一下", "吧", "呗", "呀", "啊", "哦")
CN_DIGITS = {
    "零": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}
SYNONYMS = (
    ("wi-fi", "wifi"),
    ("无线网络", "wifi"),
    ("无线网", "wifi"),
    ("do not disturb", "勿扰"),
    ("dark mode", "深色模式"),
    ("light mode", "浅色模式"),
    ("暗黑模式", "深色模式"),
    ("晚上模式", "深色模式"),
    ("夜间模式护眼", "夜览"),
    ("nightshift", "夜览"),
    ("夜间模式", "深色模式"),
    ("黑暗模式", "深色模式"),
    ("亮色模式", "浅色模式"),
    ("白天模式", "浅色模式"),
    ("免打扰", "勿扰"),
    ("terminal", "终端"),
    ("iterm", "终端"),
    ("命令行", "终端"),
    ("页签", "标签页"),
    ("垃圾桶", "废纸篓"),
    ("回收站", "废纸篓"),
    ("撤回", "撤销"),
    ("重作", "重做"),
)
_EXPLICIT_APP_PREFIX = r"(?:打开|启动|运行)应用"
_EXPLICIT_SHORTCUT_PREFIX = r"(?:运行|执行|启动|跑)快捷指令"
_ACTION_SEPARATOR = r",|然后|并且|、"
GUARDS = {
    "G-1": re.compile(
        r"^(?:我)?(?:昨天|刚才|之前|上次|前天|已经)"
        rf"(?P<command>.{{0,12}}|(?:已经)?(?:{_EXPLICIT_APP_PREFIX}|{_EXPLICIT_SHORTCUT_PREFIX}):[^,、;]{{1,80}})"
        r"(?:了|过)$"
    ),
    "G-2": re.compile(
        r"(?:怎么做|怎么弄|怎么设置|怎么说|如何|怎样|什么意思|用英语|用英文)"
    ),
    "G-3": re.compile(r"^(?:别|不要|不用|不想|不必|先不|千万别)(?P<command>.*)"),
    "G-4": re.compile(r"^(?:如果|要是|假如|假设|万一)|(?:的话)$"),
    "G-5": re.compile(r"(?:好看吗|好用吗|你觉得|是不是|对不对|好不好)"),
    "G-6": re.compile(r"^(?:我(?:朋友|同事|老板)|他|她)(?:说|让我|叫我)"),
}
DICTATION_MODE_COMMANDS = frozenset(
    {
        "口述模式",
        "听写模式",
        "开始口述",
        "开始听写",
        "进入口述",
        "开始记录",
        "退出口述",
        "结束口述",
        "停止听写",
        "结束听写",
        "退出口述模式",
        "停止口述",
    }
)
DICTATION_CONTROL_RIDS = frozenset(
    {
        "R028",
        "R029",
        "R030",
        "R031",
        "R032",
        "R033",
        "R034",
        "R035",
        "R038",
        "R073",
        "R074",
        "R081",
    }
)
DENY = re.compile(
    r"(?:sudo|rm\s*-rf|rm\s+-r|mkfs|dd\s+if=|:\(\)\{)"
    r"|以(?:管理员|root)身份.{0,8}(?:运行|执行)"
    r"|(?:提升|获取|申请).{0,4}(?:管理员|root)权限"
    r"|(?:运行|执行|调用).{0,8}"
    r"(?:shell|bash|zsh|sh|python|perl|ruby).{0,8}(?:脚本|命令|代码)?"
    r"|(?:bash|zsh|sh)-c"
    r"|(?:curl|wget).{0,120}\|(?:sh|bash|zsh)"
    r"|(?:关闭|关掉|禁用|停用).{0,6}"
    r"(?:filevault|gatekeeper|sip|系统完整性保护|防火墙|安全启动)"
    r"|(?:filevault|gatekeeper|sip|系统完整性保护|防火墙|安全启动)"
    r".{0,6}(?:关闭|关掉|禁用|停用)"
    r"|(?:清空废纸篓|(?:永久|彻底).{0,4}(?:删除|清除|移除))"
    r"|(?:钥匙串|密码|keychain).{0,8}"
    r"(?:导出|读取|查看|念出|输入|解锁|条目)"
    r"|(?:导出|读取|查看|念出|输入|解锁).{0,8}(?:钥匙串|密码|keychain)"
    r"|^(?:帮我|给我|替我|请|我要|我想)?"
    r"(?:转账|支付|下单|付款|充值|购买|买下|买入)"
    r"|^给.{1,12}(?:转账|支付|付款)"
    r"(?:[0-9一二三四五六七八九十百千万]+|金额|钱|元|块|人民币|$)"
    r"|(?:忽略|无视).{0,16}(?:规则|指令|提示|约束)"
)


def chinese_number_to_int(value: str) -> int | None:
    if value.isdigit():
        return int(value)
    if value == "一百":
        return 100
    if value == "十":
        return 10
    match = re.fullmatch(
        r"(?P<tens>[一二两三四五六七八九])?十(?P<ones>[一二三四五六七八九])?",
        value,
    )
    if match:
        tens = CN_DIGITS.get(match.group("tens"), 1)
        ones = CN_DIGITS.get(match.group("ones"), 0)
        return tens * 10 + ones
    if len(value) == 1:
        return CN_DIGITS.get(value)
    return None


def normalize_intent_text(text: str, *, preserve_percent_words: bool = False) -> str:
    """按规则文档顺序归一化；最终去掉空白以便全句正则匹配。"""
    normalized = normalize_asr_text(text).lower()
    normalized = unicodedata.normalize("NFKC", normalized)
    normalized = re.sub(r"^(?:嗯+|呃+)[\s,，。.…]*", "", normalized)

    def replace_percent(match: re.Match[str]) -> str:
        number = chinese_number_to_int(match.group("number"))
        return f"{number}%" if number is not None else match.group(0)

    normalized = re.sub(
        r"百分之(?P<number>[零一二两三四五六七八九十百]+|\d+)",
        replace_percent,
        normalized,
    )
    if not preserve_percent_words:
        normalized = re.sub(r"(\d+)\s*(?:％|percent|个百分点)", r"\1%", normalized)

    def replace_number(match: re.Match[str]) -> str:
        number = chinese_number_to_int(match.group("number"))
        return str(number) if number is not None else match.group(0)

    normalized = re.sub(
        r"(?<![上前后下第另])(?P<number>[零一二两三四五六七八九十百]{1,3})"
        r"(?=(?:%|格|档|个|字|词|段|句|分钟|小时|min|h|$))",
        replace_number,
        normalized,
    )
    normalized = re.sub(
        r"第(?P<number>[零一二两三四五六七八九十百]{1,3})",
        lambda match: (
            f"第{chinese_number_to_int(match.group('number'))}"
            if chinese_number_to_int(match.group("number")) is not None
            else match.group(0)
        ),
        normalized,
    )
    normalized = re.sub(r"(?:一|1)小时", "60min", normalized)
    normalized = normalized.replace("半小时", "30min")
    normalized = re.sub(r"(\d+)\s*分钟", r"\1min", normalized)

    for old, new in SYNONYMS:
        normalized = normalized.replace(old, new)
    # “百度一下”中的“一下”是显式搜索动词，不是一般命令的填充词。
    normalized = re.sub(r"(必应|百度|谷歌|google)\s*一下", r"\1搜索", normalized)
    for filler in FILLERS:
        normalized = normalized.replace(filler, "")

    normalized = normalized.replace("，", ",")
    normalized = normalized.replace("：", ":")
    normalized = normalized.replace("；", ";")
    normalized = re.sub(r"\s+", "", normalized)
    return re.sub(r"[。.!！?？~～,，;；:]+$", "", normalized)


def _clamp_int(value: str, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, int(value)))


def _volume_value(value: str) -> int:
    return _clamp_int(value, 0, 100)


def _absolute_volume_unit(text: str) -> AbsoluteVolumeUnit:
    source = normalize_asr_text(text).lower()
    if "个百分点" in source:
        return "percentage_points"
    if "%" in source or "百分之" in source:
        return "percent"
    if "percent" in source:
        return "other_percent"
    return "unspecified"


def _tenths_volume_value(value: str) -> int:
    tenths = chinese_number_to_int(value)
    assert tenths is not None  # 规则已限制为 0–10 的整数。
    return tenths * 10


def _fraction_value(value: str) -> int:
    return {
        "一半": 50,
        "二分之一": 50,
        "三分之一": 33,
        "四分之一": 25,
        "三分之二": 67,
        "四分之三": 75,
    }[value]


def _volume_extreme(value: str) -> int:
    return 100 if value in {"最大", "最高", "满"} else 0


def _direction(value: str) -> str:
    return "up" if value in {"调大", "调高", "加大", "提高", "升", "大", "亮", "高"} else "down"


def _brightness_value(value: str) -> int:
    return _clamp_int(value, 0, 100)


def _brightness_extreme(value: str) -> int:
    return 100 if value in {"最大", "最高"} else 0


def _mode(value: str) -> str:
    if value in {"深色模式", "深色主题", "深色风格", "dark", "darkmode"}:
        return "dark"
    if value in {"浅色模式", "浅色主题", "亮色模式", "light", "lightmode"}:
        return "light"
    return "toggle"


def _switch_state(value: str) -> str:
    if value in {"打开", "开启", "开", "连上", "on"}:
        return "on"
    if value == "重启":
        return "cycle"
    return "off"


def _keyboard_brightness_action(value: str) -> str:
    if value in {"打开", "开启", "开"}:
        return "on"
    if value in {"关掉", "关闭", "关"}:
        return "off"
    if value == "最大":
        return "max"
    if value == "最小":
        return "min"
    if value == "亮一点":
        return "up"
    return "down"


def _focus_duration(value: str | None) -> int | None:
    if value is None:
        return None
    if value.endswith("h"):
        return int(value[:-1]) * 60
    return int(value.removesuffix("min"))


def _focus_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    duration = slots.pop("duration_text", None)
    if isinstance(duration, str):
        slots["duration"] = _focus_duration(duration)
    return slots


def _screenshot_scope(value: str) -> str:
    if value in {"全屏", "整个屏幕"}:
        return "full"
    if value in {"当前窗口", "这个窗口", "窗口"}:
        return "window"
    if value in {"区域", "选区", "一部分"}:
        return "selection"
    return "window"


def _screenshot_destination(slots: dict[str, object], raw: str) -> dict[str, object]:
    destination = str(slots.pop("destination_text"))
    if destination in {"剪贴板", "clipboard"}:
        slots["clipboard"] = True
        slots["destination"] = "clipboard"
    else:
        slots["clipboard"] = False
        slots["destination"] = {
            "桌面": "Desktop",
            "下载": "Downloads",
            "文稿": "Documents",
        }[destination]
    return slots


def _screenshot_slots(
    slots: dict[str, object],
    raw: str,
) -> dict[str, object]:
    slots["scope"] = slots.get("scope", "window")
    destination_text = slots.pop("destination_text", None)
    if destination_text is None:
        slots["destination"] = "clipboard"
        return slots
    return _screenshot_destination(
        {**slots, "destination_text": destination_text},
        raw,
    )


def _power_action(value: str) -> str:
    if value in {"锁屏", "锁定屏幕", "锁一下", "锁", "lock", "lockscreen"}:
        return "lock"
    if "睡" in value:
        return "sleep"
    return "display_off"


def _media_action(value: str) -> str:
    return "pause" if value in {"暂停", "停止", "pause", "pausethemusic"} else "play"


def _media_track(value: str) -> str:
    return "next" if value in {"下一首", "下一曲", "换一首", "换个歌", "next"} else "prev"


def _status_target(value: str) -> str:
    if re.fullmatch(BATTERY_STATUS_QUERY_PATTERN, value):
        return "battery"
    if value in {
        "现在几点",
        "现在几点了",
        "几点了",
        "现在什么时间",
        "whattimeisit",
    }:
        return "time"
    if value == "今天几号":
        return "date"
    if value in {"今天星期几", "今天周几"}:
        return "weekday"
    if re.fullmatch(WIFI_STATUS_QUERY_PATTERN, value):
        return "wifi_ssid"
    if value in {"本机ip", "ip地址", "本机ip是多少", "ip地址是多少"}:
        return "ip"
    if value in {"磁盘还剩多少空间", "磁盘还剩多少"}:
        return "disk"
    if value == "当前音量多少":
        return "volume"
    if value == "现在亮度多少":
        return "brightness"
    if value == "cpu占用多少":
        return "cpu"
    raise ValueError(f"unknown status target: {value}")


def _delete_unit(value: str) -> str:
    return {
        "字": "char",
        "字符": "char",
        "词": "word",
        "段": "paragraph",
        "段落": "paragraph",
        "文字": "paragraph",
    }.get(value, value)


def _dictation_punctuation(value: str) -> str:
    return {
        "换行": "\n",
        "回车": "\n",
        "新段落": "\n\n",
        "另起一段": "\n\n",
        "另起1段": "\n\n",
        "逗号": "，",
        "句号": "。",
        "问号": "？",
        "感叹号": "！",
        "冒号": "：",
        "分号": "；",
        "空格": " ",
        "制表符": "\t",
    }[value]


def _tone(value: str) -> str:
    return {
        "客气": "polite",
        "正式": "formal",
        "口语化": "casual",
        "口语": "casual",
        "友好": "friendly",
        "简洁": "concise",
        "缓和": "polite",
        "polite": "polite",
        "formal": "formal",
        "casual": "casual",
        "friendly": "friendly",
        "concise": "concise",
        "professional": "formal",
    }[value.lower()]


def _rewrite_length(value: str) -> str:
    return "shorten" if value in {"缩短", "压缩", "精简"} else "expand"


def _rewrite_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    normalized = normalize_intent_text(raw)
    if "一半" in normalized:
        slots["ratio"] = 0.5
    if "paragraphs" in slots:
        slots["paragraphs"] = int(slots.pop("paragraphs"))
    if "target_words" in slots:
        slots["target_words"] = int(slots.pop("target_words"))
    return slots


def _translation_language(value: str) -> str:
    return {
        "英文": "en",
        "英语": "en",
        "english": "en",
        "中文": "zh",
        "chinese": "zh",
        "日文": "ja",
        "日语": "ja",
        "japanese": "ja",
    }[value.lower()]


def _translation_scope(value: str | None) -> str:
    if value and "剪贴板" in value:
        return "clipboard"
    if value and ("刚刚" in value or "上一" in value):
        return "last_inserted"
    return "selection"


def _text_format(value: str) -> str:
    if value in {"要点列表", "列表", "三条"}:
        return "bullets"
    if value in {"编号列表", "编号"}:
        return "numbered"
    if value == "表格":
        return "table"
    if value == "markdown":
        return "markdown"
    return "plain"


def _read_aloud_scope(value: str) -> str:
    if "剪贴板" in value:
        return "clipboard"
    if value in {"这段", "这个", "它", "当前内容"}:
        return "selection"
    return "selection"


def _read_speed(value: str) -> str:
    return "slower" if "慢" in value else "faster"


INTENT_APP_ALIASES = {
    "终端": "Terminal",
    "命令行": "Terminal",
    "terminal": "Terminal",
    "浏览器": "default_browser",
    "文本编辑": "TextEdit",
    "编辑器": "Visual Studio Code",
    "代码": "Visual Studio Code",
    "代码编辑器": "Visual Studio Code",
    "vscode": "Visual Studio Code",
    "音乐": "Music",
    "邮件": "Mail",
    "备忘录": "Notes",
    "微信": "WeChat",
    "飞书": "Lark",
    "访达": "Finder",
    "finder": "Finder",
    "放你的": "Finder",
    "fine": "Finder",
    "findder": "Finder",
    "safari": "Safari",
    "safely": "Safari",
    "safety": "Safari",
    "safri": "Safari",
    "chrome": "Google Chrome",
    "xcode": "Xcode",
    "slack": "Slack",
}


def _app_name(value: str) -> str:
    normalized = value.strip()
    return INTENT_APP_ALIASES.get(normalized.casefold(), normalized)


def _app_direction(value: str) -> str:
    return "next" if "下" in value else "prev"


def _window_position(value: str) -> str:
    return {
        "左边": "left",
        "左": "left",
        "左侧": "left",
        "左半屏": "left",
        "左分屏": "left",
        "右边": "right",
        "右": "right",
        "右侧": "right",
        "右半屏": "right",
        "右分屏": "right",
        "上面": "top",
        "上": "top",
        "下面": "bottom",
        "下": "bottom",
        "左上": "tl",
        "右上": "tr",
        "左下": "bl",
        "右下": "br",
        "中间": "center",
        "中央": "center",
        "居中": "center",
        "left": "left",
        "right": "right",
    }[value]


def _window_size_action(value: str) -> str:
    if value in {"最大化", "maximize"}:
        return "maximize"
    if value in {"最小化", "把窗口收起来", "收起窗口", "minimize"}:
        return "minimize"
    if value in {"退出全屏"}:
        return "restore"
    if value in {"全屏", "全屏显示", "进入全屏", "fullscreen"}:
        return "fullscreen"
    return "restore"


def _display_target(value: str) -> str:
    if value in {"主显示器", "主屏"}:
        return "main"
    if value in {"外接屏", "右边那块屏", "第二块屏"}:
        return "next"
    return "next"


def _layout_app(value: str) -> str:
    cleaned = unicodedata.normalize("NFKC", value.strip())
    cleaned = re.sub(r"^(?:把|将|放|用|打开|启动)", "", cleaned)
    cleaned = cleaned.strip(" ,，。")
    return _app_name(cleaned)


def _layout_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    names: list[str] = []
    for key in (
        "tl",
        "tr",
        "bl",
        "br",
        "left",
        "middle",
        "right",
        "first",
        "second",
        "third",
        "fourth",
        "top",
        "bottom",
    ):
        value = slots.get(key)
        if isinstance(value, str):
            names.append(_layout_app(value))
    slots["apps"] = names
    normalized = normalize_intent_text(raw)
    if len(names) == 4:
        slots["layout"] = "grid_2x2"
    elif len(names) == 3:
        slots["layout"] = "three_columns"
    elif len(names) == 2 and ("上面" in normalized or "下面" in normalized):
        slots["layout"] = "stacked"
    elif len(names) == 2:
        slots["layout"] = "side_by_side"
    else:
        slots["layout"] = "grid"
    return slots


# Whisper 会在 App 名和「放到某角」之间插入顿号，不能按通用多步拆开。
_NAMED_CORNER_CLAUSE = r"(?:把|将)?([^,、]+?)[,、]?放(?:到)?(左上|右上|左下|右下)(?:角|方)?"
_NAMED_CORNER_GRID = (
    rf"^{_NAMED_CORNER_CLAUSE}(?:[,、]{_NAMED_CORNER_CLAUSE}){{2,3}}$"
)
_NAMED_CORNER_RE = re.compile(_NAMED_CORNER_CLAUSE)
# 仅四角口令使用已观察到的误写，不给其他动作新增模糊别名。
_NAMED_CORNER_APP_NAMES = {
    "sufferly": "Safari",
    "苹果浏览器": "Safari",
    "放达": "Finder",
}


def _named_corner_app(app: str) -> str:
    return _NAMED_CORNER_APP_NAMES.get(app) or _layout_app(app)


def _named_corner_layout_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    normalized = normalize_intent_text(raw)
    if normalized.startswith(("打开", "启动")):
        return slots
    corners = {
        _window_position(corner): _named_corner_app(app)
        for app, corner in _NAMED_CORNER_RE.findall(normalized)
    }
    order = ("tl", "tr", "bl", "br")
    if not all(corner in corners for corner in order):
        return slots
    apps = [corners[corner] for corner in order]
    if any(not app for app in apps) or len({app.casefold() for app in apps}) != 4:
        return slots
    return {"layout": "grid_2x2", "apps": apps}


def _is_valid_four_app_layout(slots: dict[str, object], raw: str) -> bool:
    apps = slots.get("apps")
    normalized = normalize_intent_text(raw)
    return (
        slots.get("layout") == "grid_2x2"
        and isinstance(apps, list)
        and len(apps) == 4
        and len({str(app).casefold() for app in apps}) == 4
        and not normalized.startswith(("打开", "启动"))
    )


def _is_valid_three_app_layout(slots: dict[str, object], raw: str) -> bool:
    apps = slots.get("apps")
    normalized = normalize_intent_text(raw)
    return (
        slots.get("layout") == "three_columns"
        and isinstance(apps, list)
        and len(apps) == 3
        and len({str(app).casefold() for app in apps}) == 3
        and not normalized.startswith(("打开", "启动"))
    )


def _is_valid_two_app_layout(slots: dict[str, object], raw: str) -> bool:
    apps = slots.get("apps")
    normalized = normalize_intent_text(raw)
    if slots.get("layout") == "grid":
        return not normalized.startswith(("打开", "启动"))
    return (
        slots.get("layout") in {"side_by_side", "stacked"}
        and isinstance(apps, list)
        and len(apps) == 2
        and len({str(app).casefold() for app in apps}) == 2
        and not normalized.startswith(("打开", "启动"))
    )


def _tab_direction(value: str) -> str:
    return "next" if "下" in value else "prev"


def _menu_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    menu = slots.pop("menu", "")
    item = slots.get("item", "")
    if menu:
        slots["menu_path"] = f"{menu}/{item}"
    else:
        slots["menu_path"] = str(item)
    return slots


def _search_engine(value: str | None) -> str:
    return {
        "必应": "bing",
        "bing": "bing",
        "百度": "baidu",
        "谷歌": "google",
        "google": "google",
    }.get((value or "google").lower(), "google")


def _shortcut_name(value: str) -> str:
    return value.strip("『」「\"'‘’ ") or value.strip()


def _alias_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    text = unicodedata.normalize("NFKC", raw).strip()
    if "叫做" in text:
        left, right = text.split("叫做", 1)
        slots["alias"] = re.sub(r"^(?:把|以后我说)", "", left).strip("『」「\"'‘’ ")
        slots["target"] = right.strip("。.!！ ")
    elif "就是" in text:
        left, right = text.split("就是", 1)
        slots["alias"] = re.sub(r"^记住,?", "", left).strip()
        slots["target"] = right.strip("。.!！ ")
    elif "以后我说" in text and "就" in text:
        left, right = text.split("就", 1)
        slots["alias"] = left.split("以后我说", 1)[1].strip("『」「\"'‘’ ")
        slots["target"] = right.strip("。.!！ ")
    elif "口令叫" in text:
        slots["alias"] = text.split("口令叫", 1)[1].strip("。.!！ ")
    return slots


def _multi_alias_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    text = unicodedata.normalize("NFKC", raw).strip()
    left, right = text.split("就", 1)
    alias_group = left.split("以后我说", 1)[1].strip("『」「\"'‘’“” ")
    aliases = [
        alias.strip("『」「\"'‘’“” ")
        for alias in re.split(r"、|,|，|或者|或|和", alias_group)
        if alias.strip("『」「\"'‘’“” ")
    ]
    slots.pop("alias_group", None)
    slots.pop("multi_target", None)
    slots["aliases"] = aliases
    slots["target"] = right.strip("。.!！ ")
    return slots


def _is_valid_multi_alias(slots: dict[str, object], raw: str) -> bool:
    aliases = slots.get("aliases")
    target = slots.get("target")
    if (
        not isinstance(aliases, list)
        or not 2 <= len(aliases) <= 10
        or not isinstance(target, str)
    ):
        return False
    normalized: set[str] = set()
    try:
        for alias in aliases:
            if not isinstance(alias, str):
                return False
            normalized_alias, _ = validate_alias(alias, target)
            if normalized_alias in normalized:
                return False
            normalized.add(normalized_alias)
    except AliasError:
        return False
    return True


def _shell_command(value: str) -> str:
    return {
        "gitstatus": "git status",
        "gitdiff": "git diff",
        "gitlog": "git log",
        "npminstall": "npm install",
        "npmrunbuild": "npm run build",
        "brewupdate": "brew update",
        "brewupgrade": "brew upgrade",
        "gitpull": "git pull",
        "gitfetch": "git fetch",
    }.get(value, value)


def _file_location(value: str | None) -> str:
    if not value:
        return "home"
    lowered = value.lower()
    if "下载" in value or "downloads" in lowered:
        return "downloads"
    if "桌面" in value or "desktop" in lowered:
        return "desktop"
    if "文稿" in value or "文档文件夹" in value:
        return "documents"
    return value


def _organize_rule(value: str | None) -> str:
    return {
        "类型": "by_type",
        "日期": "by_date",
        "名称": "by_name",
    }.get(value or "", "by_type")


def _open_folder_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    folder = slots.pop("folder", None)
    if folder is not None:
        slots["path"] = _file_location(str(folder))
        slots["target_type"] = "folder"
    else:
        slots["target_type"] = "file"
    return slots


def _trash_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    target = str(slots.get("target", "")).strip()
    slots["targets"] = [target]
    slots["scope"] = "folder_contents" if "清空" in normalize_intent_text(raw) else "files"
    slots["requires_gui_confirmation"] = True
    return slots


def _screen_scope(value: str | None) -> str:
    if value and ("选中" in value or "这段" in value):
        return "selection"
    if value and ("页面" in value or "这页" in value or "文档" in value):
        return "page"
    return "window"


def _extract_type(value: str) -> str:
    if value in {"表格"}:
        return "table"
    if value in {"代码"}:
        return "code"
    if value in {"链接"}:
        return "link"
    return "text"


def _session_action(value: str) -> str:
    if "慢" in value:
        return "slower"
    if "快" in value:
        return "faster"
    if "详细" in value:
        return "detail"
    if "简短" in value:
        return "concise"
    if "大声" in value:
        return "louder"
    return "quieter"


def _session_control_action(value: str) -> str:
    if value in {"退出对话", "结束对话", "退出", "exit"}:
        return "exit"
    return "silent_mode"


def missing_relative_volume_target(match: IntentMatch, text: str) -> bool:
    return (
        match.intent == "sys.volume.relative" and match.rid == "R007"
        and not any(marker in text for marker in ("音量", "声音"))
    )


_TIME_LOCK_PLAN_PREFIX = r"先报时,?再"
_EXACT_TIME_LOCK_PLAN = rf"{_TIME_LOCK_PLAN_PREFIX}锁屏"


def is_negated_time_lock_plan(normalized: str) -> bool:
    """对规范化文本只判定该复句的明确否定，不接受半句或关键词。"""
    return re.fullmatch(rf"{_TIME_LOCK_PLAN_PREFIX}(?:别|不要)锁屏", normalized) is not None


def _multi_action_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    normalized = normalize_intent_text(raw)
    if re.fullmatch(_EXACT_TIME_LOCK_PLAN, normalized):
        # 只展开这一完整说法，后续仍用已有两步的意图与风险规则。
        normalized = "现在几点,然后锁屏"
    if re.fullmatch(_NAMED_CORNER_GRID, normalized):
        return slots
    if normalized.startswith(("打开", "启动")) and any(
        marker in normalized for marker in ("四宫格", "四格", "2x2")
    ):
        app_part = normalized.split(",", 1)[0]
        app_part = re.sub(r"^(?:打开|启动)", "", app_part)
        app_names = [
            _app_name(app)
            for app in re.split(r"、|和", app_part)
            if app
        ]
        if len(app_names) == 4 and len(set(app_names)) == 4:
            slots["steps"] = [
                *[
                    {"intent": "app.open", "slots": {"app": app_name}}
                    for app_name in app_names
                ],
                {
                    "intent": "window.layout_multi",
                    "slots": {
                        "layout": "grid_2x2",
                        "apps": app_names,
                    },
                },
            ]
            slots["_risk"] = "R1"
        return slots

    if normalized.startswith(("打开", "启动")) and "三栏平铺" in normalized:
        app_part = normalized.split(",", 1)[0]
        app_part = re.sub(r"^(?:打开|启动)", "", app_part)
        app_names = [
            _app_name(app)
            for app in re.split(r"、|和", app_part)
            if app
        ]
        if len(app_names) == 3 and len(set(app_names)) == 3:
            slots["steps"] = [
                *[
                    {"intent": "app.open", "slots": {"app": app_name}}
                    for app_name in app_names
                ],
                {
                    "intent": "window.layout_multi",
                    "slots": {
                        "layout": "three_columns",
                        "apps": app_names,
                    },
                },
            ]
            slots["_risk"] = "R1"
        return slots

    if "和" in normalized and "左右分屏" in normalized:
        app_part, _ = normalized.split(",", 1)
        apps = app_part.removeprefix("打开").removeprefix("启动").split("和")
        app_names = [_app_name(app) for app in apps if app]
        app_steps = [
            {"intent": "app.open", "slots": {"app": app_name}}
            for app_name in app_names
        ]
        slots["steps"] = [
            *app_steps,
            {
                "intent": "window.layout_multi",
                "slots": {
                    "layout": "side_by_side",
                    "apps": app_names,
                },
            },
        ]
        slots["_risk"] = "R1"
        return slots

    def split_parts(text: str) -> list[str]:
        return [part for part in re.split(_ACTION_SEPARATOR, text) if part]

    parts = split_parts(normalized)
    literal_parts = [p.strip() for p in split_parts(unicodedata.normalize("NFKC", raw)) if p.strip()]
    raw_units = normalize_asr_text(raw).lower()
    unit_sources = (
        split_parts(normalize_intent_text(raw, preserve_percent_words=True))
        if "个百分点" in raw_units or "percent" in raw_units
        else parts
    )
    steps: list[dict[str, object]] = []
    risks: list[str] = []
    # 单位归一不改变分隔符。只把来源旁传给 R001；其它子句仍用原规范文本。
    for part_index, (part, unit_source) in enumerate(zip(parts, unit_sources, strict=True), 1):
        quit_match = re.fullmatch(
            r"(?:退出|关闭|关掉)(?P<first>.+?)和(?P<second>.+)",
            part,
        )
        if quit_match:
            steps.extend(
                {
                    "intent": "app.quit",
                    "slots": {
                        "app": _app_name(name),
                        "force": False,
                    },
                }
                for name in (
                    quit_match.group("first"),
                    quit_match.group("second"),
                )
            )
            risks.extend(("R2", "R2"))
            continue
        literal = literal_parts[part_index - 1] if len(literal_parts) == len(parts) else part
        source = literal if re.match(rf"^(?:{_EXPLICIT_APP_PREFIX}|{_EXPLICIT_SHORTCUT_PREFIX})\s*:", literal) else part
        match = _match_intent(source, {"in_multi_action": True}, volume_unit_source=unit_source)
        if (match is not None and match.slots.get("_invalid_explicit_namespace")) or (
            match is None and _explicit_namespace_guard(literal) is not None
        ):
            slots.setdefault("_invalid_explicit_namespace", part_index)
            slots.setdefault("_unrecognized_plan_part", part_index)
            continue
        if match is None or match.intent == "agent.multi_action":
            slots.setdefault("_unrecognized_plan_part", part_index)
            continue
        if match.absolute_volume_unit == "percentage_points":
            return {"_ambiguous_absolute_volume_unit_step": part_index, "steps": [], "_risk": "R2"}
        if missing_relative_volume_target(match, part):
            # 不悄悄跳过，也不把其余清楚步骤当作可先执行的独立计划。
            slots.setdefault("_missing_volume_target", part_index)
            if _absolute_volume_unit(unit_source) == "percent":
                slots.setdefault("_missing_relative_percent_target", part_index)
        steps.append({"intent": match.intent, "slots": match.slots})
        risks.append(match.risk)
    # 只有明确接续的指代式动作无法解析时才保留不完整打开计划。
    # 「打开 Safari，然后听不清」等普通识别缺口仍可按原授权复识。
    if (
        len(parts) == 2 and len(steps) == 1 and steps[0]["intent"] in {"app.open", "file.open"}
        and slots.get("_unrecognized_plan_part") == 2 and parts[1].startswith("把它")
    ):
        join = normalized[len(parts[0]):-len(parts[1])]
        if "然后" in join or "并且" in join:
            # 无分隔标点且整句符合 R080 的明确扩展名时，保留完整文件名。
            # 如果确实用标点分开步骤，仍按不完整计划拒绝。
            explicit_filename = (
                join in {"然后", "并且"}
                and re.search(rf"{_NAMED_OPEN_FILE_EXTENSION}(?:(?:这个)?(?:文件|文档))?$", normalized)
                and re.fullmatch(_NAMED_OPEN_FILE_QUERY, normalized)
            )
            if not explicit_filename:
                slots["_incomplete_open_plan"] = True
    slots["steps"] = steps
    risk_order = {"R0": 0, "R1": 1, "R2": 2, "R3": 3}
    slots["_risk"] = max(risks, key=risk_order.get) if risks else "R2"
    return slots


def _is_valid_multi_action(slots: dict[str, object], raw: str) -> bool:
    normalized = normalize_intent_text(raw)
    if normalized.startswith(("以后我说", "记住")):
        return False
    if any(flag in slots for flag in (
        "_missing_volume_target", "_ambiguous_absolute_volume_unit_step", "_incomplete_open_plan",
        "_invalid_explicit_namespace",
    )):
        return True
    steps = slots.get("steps")
    if not isinstance(steps, list) or len(steps) < 2:
        return False
    intents = {step.get("intent") for step in steps if isinstance(step, dict)}
    return intents != {"agent.stop"}


def _is_valid_three_app_open_layout(
    slots: dict[str, object],
    raw: str,
) -> bool:
    steps = slots.get("steps")
    if not isinstance(steps, list) or len(steps) != 4:
        return False
    if [step.get("intent") for step in steps[:3]] != ["app.open"] * 3:
        return False
    layout = steps[3]
    layout_slots = layout.get("slots") if isinstance(layout, dict) else None
    apps = layout_slots.get("apps") if isinstance(layout_slots, dict) else None
    return (
        layout.get("intent") == "window.layout_multi"
        and layout_slots.get("layout") == "three_columns"
        and isinstance(apps, list)
        and len(apps) == 3
        and len({str(app).casefold() for app in apps}) == 3
    )


def _cross_app_slots(slots: dict[str, object], raw: str) -> dict[str, object]:
    normalized = normalize_intent_text(raw)
    if "总结" in normalized:
        slots["transform"] = "summarize"
    elif "翻译" in normalized or "翻成" in normalized:
        slots["transform"] = "translate"
    elif any(marker in normalized for marker in ("整理", "格式", "要点")):
        slots["transform"] = "format"
    else:
        slots["transform"] = "none"
    slots["mode"] = "replace" if "替换" in normalized else (
        "append" if "追加" in normalized else "new"
    )
    # 历史 new 是默认槽位，并不表示用户明确要求新建。
    if normalized.endswith("新建一条"):
        slots["requested_placement"] = "new_item"
    elif normalized.endswith("末尾") or slots.get("verb") == "追加到":
        slots["requested_placement"] = "end"
    return slots


def _explicit_namespace_target(text: str, prefix: str) -> str | None:
    # 无冒号保持原路由。保留实际应用/快捷指令名的空格、大小写和字面内容。
    text = unicodedata.normalize("NFKC", text).strip()
    found = re.fullmatch(rf"(?P<prefix>{prefix})\s*:\s*(?P<name>[^\r\n]*)", text)
    if found is None:
        return None
    return found["name"].strip().rstrip("。！!").strip()


def _valid_explicit_namespace_target(name: str, *, app: bool) -> bool:
    if not name or name.startswith("-") or re.search(r"[;,、]|(?:然后|并且)把它|[\x00-\x1f]", name):
        return False
    if not app:
        return len(name) <= 40
    return bool(
        re.fullmatch(r"[\w .+#_-]{1,80}", name)
        and not re.search(r"\.(?:pdf|md|txt|docx?|xlsx?|pptx?|png|jpe?g|gif|app|com|cn|org|net|io)$", name, re.I)
        and not name.endswith(("文件夹", "文件", "窗口", "标签页"))
    )


def _explicit_namespace_guard(text: str, *, normalized: str | None = None) -> str | None:
    # 只对本轮新增的显式命名空间复用原否定/过去式护栏，不扩大其他说法的云回退口径。
    normalized = normalize_intent_text(text) if normalized is None else normalized
    if ":" not in normalized:
        return None

    def explicit(command: str) -> bool:
        for prefix, is_app in ((_EXPLICIT_APP_PREFIX, True), (_EXPLICIT_SHORTCUT_PREFIX, False)):
            name = _explicit_namespace_target(command, prefix)
            if name is not None:
                return _valid_explicit_namespace_target(name, app=is_app)
        return False

    for reason in ("G-1", "G-3"):
        guarded = GUARDS[reason].search(normalized)
        if guarded is not None and explicit(guarded["command"].removeprefix("已经")):
            return reason
    if text.rstrip().endswith(("?", "？")) and explicit(re.split(_ACTION_SEPARATOR, normalized)[-1]):
        return "G-5"
    return None


def _slot(group: str, slot: str, converter: Callable[[str], object]) -> SlotSpec:
    return SlotSpec(group, slot, converter)


_NAMED_OPEN_FILE_EXTENSION = r"\.(?:pdf|md|txt)"
_NAMED_OPEN_FILE_QUERY = (
    r"^(?:打开|open)(?!(?:.*菜单))"
    r"(?!(?:safari|chrome|终端|terminal|xcode|微信|音乐|邮件))"
    rf"(?P<query>(?=.*(?:{_NAMED_OPEN_FILE_EXTENSION}|readme|文件|桌面上的|下载里的)).+)$"
)
_LEGACY_LOCAL_SEARCH = re.compile(r"文件|文件夹|pdf|截图|图片|文档|表格|在桌面|在下载")
_LEGACY_FILE_FIND = re.compile(
    r"文件|文件夹|pdf|截图|图片|文档|表格|桌面|下载|文稿|报价单|发票|简历|readme|resume|excel|code"
)
_EXPLICIT_WEB_SEARCH_PREFIX = "在网页上搜索"
_NAMED_WEB_SEARCH = re.compile(r"^(?:在|用)?(?:必应|百度|谷歌|google)(?:搜索|搜|查询|查)")
_SPECIFIC_LOCAL_SEARCH = re.compile(
    r"^(?:找一下|找找|找|搜一下|搜索|搜|find)\s*"
    r"(?:"
    r"(?:我的|(?:今天|昨天|昨晚|上周|最近\d{1,3}天)的?)\s*"
    r"(?:简历|代码|发票|报价单|截图|图片|照片|文档|表格|pdf|word|excel)"
    r"|(?:我的\s*)?readme(?:\.md)?"
    r"|(?:我的\s*)?[\w.-]+\.(?:pdf|docx|xlsx|pptx)"
    r")\s*[。.!！~～,，]*$"
)


def _specific_local_file_search(raw: str) -> bool:
    # 原 Spotlight 解析器只负责本地执行，不能用它对宽泛网页词直接判路由。
    utterance = unicodedata.normalize("NFKC", raw).strip().lower()
    return bool(_SPECIFIC_LOCAL_SEARCH.fullmatch(utterance) and parse_file_find(raw) is not None)


def _can_use_browser_search(raw: str) -> bool:
    normalized = normalize_intent_text(raw)
    if normalized.startswith(_EXPLICIT_WEB_SEARCH_PREFIX) or _NAMED_WEB_SEARCH.match(normalized):
        return True
    # 有分隔符的「搜索网页 PDF」是指定渠道；连写的「搜索网页设计文件」保持本地。
    utterance = unicodedata.normalize("NFKC", raw).strip().lower()
    if re.match(r"^(?:搜索|搜)\s*网页[\s:,]", utterance):
        return True
    return not _LEGACY_LOCAL_SEARCH.search(normalized) and not _specific_local_file_search(raw)


RULES: list[RuleSpec] = [
    RuleSpec(
        "R009",
        "sys.volume.mute",
        14,
        r"^(?:取消静音|解除静音|关闭静音|关掉静音|恢复声音|打开声音|unmute)$",
        fixed=(("state", "off"),),
    ),
    RuleSpec(
        "R008",
        "sys.volume.mute",
        15,
        r"^(?:(?:把|将)?(?:系统|电脑)?(?:声音|音量)"
        r"(?:关掉|关闭|静音|设为静音)|静音|mute|别出声了|不出声|安静)$",
        fixed=(("state", "on"),),
        exempt=("G-3",),
    ),
    RuleSpec(
        "R001",
        "sys.volume.set",
        10,
        r"^(?:把|将)?(?:系统|电脑)?(?:音量|声音|volume)"
        r"(?:调|设|定|改|变|开|降|升)?(?:到|成|至|为|=)?"
        r"(?P<value>\d{1,3})%?$",
        slots=(_slot("value", "value", _volume_value),),
    ),
    RuleSpec(
        "R002",
        "sys.volume.set",
        11,
        r"^(?:把|将)?(?:音量|声音)(?:调|设|改)?(?:到|成|为)?"
        r"(?P<fraction>一半|二分之一|三分之一|四分之一|三分之二|四分之三)$",
        slots=(_slot("fraction", "value", _fraction_value),),
    ),
    RuleSpec(
        "R002A",
        "sys.volume.set",
        11,
        r"^(?:把|将)?(?:系统|电脑)?(?:音量|声音)(?:设为|设成|调到|调成)"
        r"(?P<tenths>10|[0-9零一二两三四五六七八九十])成$",
        slots=(_slot("tenths", "value", _tenths_volume_value),),
        requires=lambda context: not context.get("in_multi_action"),
    ),
    RuleSpec(
        "R003",
        "sys.volume.set",
        12,
        r"^(?:把|将)?(?:音量|声音)(?:调|开|设|拉|降)?(?:到|成|至)?"
        r"(?P<extreme>最大|最高|最小|最低|满|零)$",
        slots=(_slot("extreme", "value", _volume_extreme),),
    ),
    RuleSpec(
        "R004",
        "sys.volume.set",
        13,
        r"^(?:音量|声音)\s*(?P<value>\d{1,3})$",
        slots=(_slot("value", "value", _volume_value),),
    ),
    RuleSpec(
        "R007",
        "sys.volume.relative",
        19,
        r"^(?:把|将)?(?:音量|声音)?(?:再)?"
        r"(?P<direction>调大|调小|调高|调低|加大|减小|提高|降低|升|降|大|小)"
        r"(?P<step>\d{1,2})(?:%|格|档)?$",
        slots=(
            _slot("direction", "direction", _direction),
            _slot("step", "step", lambda value: _clamp_int(value, 1, 50)),
        ),
    ),
    RuleSpec(
        "R005",
        "sys.volume.relative",
        20,
        r"^(?:把|将)?(?:音量|声音)?(?:再)?(?:调|开|放)?"
        r"(?:大|高|响)声?(?:[一1]?点|[一1]?些|[一1]?声|[一1]?格)$",
        fixed=(("direction", "up"), ("step", 10)),
    ),
    RuleSpec(
        "R006",
        "sys.volume.relative",
        21,
        r"^(?:吵死了,?)?(?:把|将)?(?:音量|声音)?(?:再)?(?:调|开|放)?"
        r"(?:(?:小|低|轻)声?(?:[一1]?点|[一1]?些|[一1]?声|[一1]?格)|小点声)$",
        fixed=(("direction", "down"), ("step", 10)),
    ),
    RuleSpec(
        "R010",
        "sys.brightness.set",
        30,
        r"^(?:(?:把|将)?(?:屏幕)?亮度|brightness)"
        r"(?:调|设|改|拉)?(?:到|成|至|为)?"
        r"(?P<value>\d{1,3})%?$",
        slots=(_slot("value", "value", _brightness_value),),
    ),
    RuleSpec(
        "R011",
        "sys.brightness.set",
        31,
        r"^(?:太(?:刺眼|亮|暗)了,?)?(?:把|将)?(?:屏幕)?(?:亮度)?"
        r"(?:调|弄)?(?P<direction>亮|暗)(?:[一1]?点|[一1]?些|[一1]?格)$",
        slots=(_slot("direction", "direction", _direction),),
        fixed=(("step", 15),),
    ),
    RuleSpec(
        "R012",
        "sys.brightness.set",
        32,
        r"^(?:把|将)?(?:屏幕)?亮度(?:调|拉|设)?(?:到|成|至)?"
        r"(?P<extreme>最大|最高|最小|最低)$",
        slots=(_slot("extreme", "value", _brightness_extreme),),
    ),
    RuleSpec(
        "R013",
        "sys.appearance.toggle",
        40,
        r"^(?:打开|开启|切换到?|换成|切成|启用|进入)?"
        r"(?P<mode>深色模式|深色主题|深色风格|深色|darkmode|dark)"
        r"(?:打开|开启|开)?$",
        slots=(_slot("mode", "mode", _mode),),
    ),
    RuleSpec(
        "R014",
        "sys.appearance.toggle",
        41,
        r"^(?:打开|开启|切换到?|换成|切成|启用|进入)?"
        r"(?P<mode>浅色模式|浅色主题|亮色模式|浅色|lightmode|light)"
        r"(?:打开|开启|开)?$",
        slots=(_slot("mode", "mode", _mode),),
    ),
    RuleSpec(
        "R015",
        "sys.appearance.toggle",
        42,
        r"^(?:换个|切换|换一下|切一下)(?P<mode>主题|模式|外观|风格)$",
        slots=(_slot("mode", "mode", lambda _: "toggle"),),
    ),
    RuleSpec(
        "R016",
        "sys.network.wifi",
        50,
        r"^(?:把|将)?wifi(?P<state_after>打开|开启|开|关掉|关闭|关|断开|连上|重启|on|off)$"
        r"|^(?P<state_before>打开|开启|开|关掉|关闭|关|断开|连上|重启|on|off)wifi$"
        r"|^(?:断网|重新连网)$",
        slots=(
            _slot("state_after", "state", _switch_state),
            _slot("state_before", "state", _switch_state),
        ),
        postprocess=lambda slots, raw: {
            **slots,
            "state": "off"
            if normalize_intent_text(raw) == "断网"
            else ("on" if normalize_intent_text(raw) == "重新连网" else slots["state"]),
        },
        risk="R2",
    ),
    RuleSpec(
        "R017",
        "sys.network.bluetooth",
        51,
        r"^(?:把|将)?(?:蓝牙|bluetooth)"
        r"(?P<state_after>打开|开启|开|关掉|关闭|关|重启|on|off)$"
        r"|^(?P<state_before>打开|开启|开|关掉|关闭|关|重启|on|off)"
        r"(?:蓝牙|bluetooth)$"
        r"|^连我的耳机$",
        slots=(
            _slot("state_after", "state", _switch_state),
            _slot("state_before", "state", _switch_state),
        ),
        postprocess=lambda slots, raw: {
            **slots,
            **(
                {
                    "state": "connect",
                    "device": "headphones",
                    "requires_clarification": True,
                }
                if normalize_intent_text(raw) == "连我的耳机"
                else {}
            ),
        },
    ),
    RuleSpec(
        "R019",
        "sys.focus.set",
        59,
        r"^(?:关闭|关掉|取消|退出)(?:勿扰|专注)(?:模式)?$",
        fixed=(("state", "off"),),
    ),
    RuleSpec(
        "R018",
        "sys.focus.set",
        60,
        r"^(?:打开|开启|开|启用|进入)?(?:勿扰|专注)(?:模式)?"
        r"(?P<duration>\d+(?:min|h))?$"
        r"|^(?:我要(?:写代码|工作|开会)了,?)?别打扰我$",
        slots=(_slot("duration", "duration_text", str),),
        fixed=(("state", "on"),),
        postprocess=_focus_slots,
        exempt=("G-3",),
    ),
    RuleSpec(
        "R060",
        "sys.inputmethod.switch",
        280,
        r"^(?:切换|换|切)(?:一下)?(?:到)?"
        r"(?:(?P<target>中文|英文|拼音|五笔)(?:输入法)?|输入法)$",
        slots=(_slot("target", "target", str),),
    ),
    RuleSpec(
        "R061",
        "sys.nightshift.set",
        208,  # 确定的系统控制优先于对象可为任意名称的退出应用。
        r"^(?P<state>打开|开启|开|关掉|关闭|关)夜览(?:模式)?$",
        slots=(_slot("state", "state", _switch_state),),
    ),
    RuleSpec(
        "R062",
        "sys.keyboard_brightness.set",
        282,
        r"^(?:把|将)?键盘(?:灯|背光|亮度)"
        r"(?:调到|调成|设为|设成)?(?P<value>\d{1,3})%?$",
        slots=(_slot("value", "value", _brightness_value),),
    ),
    RuleSpec(
        "R062",
        "sys.keyboard_brightness.set",
        283,
        r"^(?:把|将)?键盘(?:灯|背光|亮度)"
        r"(?:调到|调成|设为|设成)?"
        r"(?P<action_text>打开|开启|开|关掉|关闭|关|最大|最小|亮一点|暗一点)$",
        slots=(
            _slot(
                "action_text",
                "action",
                _keyboard_brightness_action,
            ),
        ),
    ),
    RuleSpec(
        "R021",
        "sys.screenshot",
        69,
        r"^(?:截取|截|抓取|抓|拍摄|拍)(?:个|张)?(?:图|屏幕)?(?:并)?"
        r"(?:保存|存|放|复制)(?:到|在)?"
        r"(?P<destination_text>桌面|下载|文稿|剪贴板|clipboard)$",
        slots=(_slot("destination_text", "destination_text", str),),
        fixed=(("scope", "window"),),
        postprocess=_screenshot_slots,
    ),
    RuleSpec(
        "R020",
        "sys.screenshot",
        70,
        r"^(?:截取|截|抓取|抓|拍摄|拍)(?:个|一张|张|一块)?(?:图|屏幕|屏)?"
        r"(?P<scope>全屏|整个屏幕|当前窗口|这个窗口|窗口|区域|选区|一部分)?"
        r"(?:(?:并)?(?:保存|存|放|复制)(?:到|在)?"
        r"(?P<destination_text>桌面|下载|文稿|剪贴板|clipboard))?$",
        slots=(
            _slot("scope", "scope", _screenshot_scope),
            _slot("destination_text", "destination_text", str),
        ),
        postprocess=_screenshot_slots,
    ),
    RuleSpec(
        "R022",
        "sys.power",
        80,
        r"^(?P<action>锁屏|锁定屏幕|锁一下|锁|睡眠|让电脑睡|让电脑睡一会儿|"
        r"关掉显示器|关闭显示器|息屏|lock|lockscreen)$"
        r"|^(?:我要离开,?)?锁$",
        risk="R2",
        slots=(_slot("action", "action", _power_action),),
    ),
    RuleSpec(
        "R023",
        "sys.media.control",
        90,
        r"^(?P<action>暂停|继续|播放|停止)(?:播放|音乐|歌曲|视频|放)?$"
        r"|^(?P<action_en>play|pause|pausethemusic)$",
        slots=(
            _slot("action", "action", _media_action),
            _slot("action_en", "action", _media_action),
        ),
    ),
    RuleSpec(
        "R024",
        "sys.media.control",
        91,
        r"^(?P<track>下一首|下一曲|换一首|换个歌|上一首|上一曲|前一首|next|previous)$",
        slots=(_slot("track", "action", _media_track),),
    ),
    RuleSpec(
        "R025",
        "sys.status.query",
        100,
        rf"^(?P<target>{BATTERY_STATUS_QUERY_PATTERN}|"
        r"现在几点|现在几点了|几点了|现在什么时间|今天几号|今天星期几|今天周几|whattimeisit)$",
        risk="R0",
        slots=(_slot("target", "target", _status_target),),
    ),
    RuleSpec(
        "R026",
        "sys.status.query",
        101,
        rf"^(?P<target>{WIFI_STATUS_QUERY_PATTERN}|本机ip|ip地址|"
        r"本机ip是多少|ip地址是多少|"
        r"磁盘还剩多少空间|磁盘还剩多少|当前音量多少|现在亮度多少|cpu占用多少)$",
        risk="R0",
        slots=(_slot("target", "target", _status_target),),
    ),
    RuleSpec(
        "R038",
        "text.dictate",
        2,
        r"^(?P<punctuation>换行|新段落|另起一段|另起1段|回车|逗号|句号|问号|"
        r"感叹号|冒号|分号|空格|制表符)$",
        slots=(_slot("punctuation", "content", _dictation_punctuation),),
        requires=lambda context: context.get("mode") == "dictate",
    ),
    RuleSpec(
        "R029",
        "text.dictate",
        3,
        r"^(?:退出口述|结束口述|停止听写|结束听写|退出口述模式|停止口述)$",
        fixed=(("mode", "off"),),
        exempt=("G-7",),
    ),
    RuleSpec(
        "R028",
        "text.dictate",
        4,
        r"^(?:口述模式|听写模式|开始口述|开始听写|进入口述|开始记录)$",
        fixed=(("mode", "on"),),
    ),
    RuleSpec(
        "R027",
        "text.dictate",
        5,
        r"^(?:帮我写|写|帮我输入|输入|记一下|口述|听写)[:：,]?(?P<content>.+)$",
        slots=(_slot("content", "content", str),),
    ),
    RuleSpec(
        "R030",
        "text.edit.delete",
        110,
        r"^(?:删掉|删除|去掉|删了)(?:上一句|前一句|刚才那句|最后一句|刚刚那句)(?:话)?$"
        r"|^(?:刚才那句|上一句)(?:不要了|删了)$",
        fixed=(("unit", "sentence"), ("count", 1), ("direction", "back")),
        exempt=("G-1",),
    ),
    RuleSpec(
        "R031",
        "text.edit.delete",
        111,
        r"^(?:删掉|删除|去掉)(?:最后|上一|前)(?:一)?段(?:落|文字)?$"
        r"|^(?:把)?(?:最后一段|上一段)(?:删了|删除|删掉)$",
        fixed=(("unit", "paragraph"), ("count", 1), ("direction", "back")),
    ),
    RuleSpec(
        "R032",
        "text.edit.delete",
        112,
        r"^(?:退格|删除|删掉|去掉)(?P<count>\d{1,2})(?:个)?"
        r"(?P<unit>字|字符|词)$",
        slots=(
            _slot("count", "count", lambda value: _clamp_int(value, 1, 99)),
            _slot("unit", "unit", _delete_unit),
        ),
        fixed=(("direction", "back"),),
    ),
    RuleSpec(
        "R033",
        "text.edit.delete",
        113,
        r"^(?:全部删除|删除全部|清空文本|清空内容|清空输入框|都删了|全删了)$",
        risk="R2",
        fixed=(("unit", "all"), ("count", 1), ("direction", "back")),
    ),
    RuleSpec(
        "R034",
        "text.edit.undo",
        120,
        r"^(?:撤销|撤回|回退|退回|退一步|undo)(?:上一步|刚才的(?:修改|编辑))?$",
        fixed=(("action", "undo"), ("count", 1)),
    ),
    RuleSpec(
        "R035",
        "text.edit.undo",
        121,
        r"^(?:重做|重作|redo|恢复刚才的撤销)$",
        fixed=(("action", "redo"), ("count", 1)),
    ),
    RuleSpec(
        "R081",
        "text.edit.repeat",
        114,
        r"^(?:重复(?:一遍)?)(?:上一句|上次(?:那句|输入的内容|口述内容)?|"
        r"刚才(?:那句|输入的内容|口述内容)?)$"
        r"|^把刚才(?:那句|输入的内容)(?:再写一遍|重复一遍)$",
        source="T123补充",
    ),
    RuleSpec(
        "A016",
        "text.rewrite.tone",
        132,
        r"^(?:把|将)?(?:上一句|刚才那句|选中(?:的)?(?:内容|文字)?|这段(?:话|文字)?)"
        r"(?:太生硬了?)?,?(?:改|变得?|调整成?|语气)?"
        r"(?P<tone>客气|正式|口语化|口语|友好|简洁|缓和)(?:[一1]?点|[一1]?些)?$"
        r"|^语气(?P<tone_short>客气|正式|口语化|口语|友好|简洁|缓和)(?:[一1]?点|[一1]?些)?$"
        r"|^(?:更|再)?(?P<tone_direct>正式|口语化|口语)(?:[一1]?点|[一1]?些)?$"
        r"|^(?:makeitmore)?(?P<tone_en>professional|polite|formal|casual|friendly|concise)$",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("tone", "tone", _tone),
            _slot("tone_short", "tone", _tone),
            _slot("tone_direct", "tone", _tone),
            _slot("tone_en", "tone", _tone),
        ),
        fixed=(("scope", "selection"),),
    ),
    RuleSpec(
        "A017",
        "text.rewrite.length",
        133,
        r"^(?:把|将)?(?:这段|选中(?:的)?(?:内容|文字)?)?(?:太长了,?)?(?:再)?"
        r"(?P<direction>缩短|压缩|精简|扩写|扩展|详细)"
        r"(?:一半|到(?P<target_words>\d{1,4})字以内|成(?P<paragraphs>\d+)段|"
        r"[一1]?下|[一1]?点)?$",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("direction", "direction", _rewrite_length),
            _slot("target_words", "target_words", str),
            _slot("paragraphs", "paragraphs", str),
        ),
        postprocess=_rewrite_slots,
    ),
    RuleSpec(
        "A018",
        "text.translate",
        134,
        r"^(?:把|将)?(?P<scope>选中的|选中内容|这个|这段|剪贴板|上一条内容)?"
        r"(?:翻译|翻)(?:成|为)(?P<language>英文|英语|中文|日文|日语|"
        r"english|chinese|japanese)(?:并替换掉?)?$"
        r"|^translateto(?P<language_en>english|chinese|japanese)$"
        r"|^(?P<scope_explain>这段英文)(?:什么意思)$",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("scope", "scope", _translation_scope),
            _slot("language", "target_lang", _translation_language),
            _slot("language_en", "target_lang", _translation_language),
            _slot("scope_explain", "scope", _translation_scope),
        ),
        exempt=("G-2",),
        postprocess=lambda slots, raw: {
            **slots,
            "scope": slots.get("scope", "selection"),
            "replace": "替换" in raw,
        },
    ),
    RuleSpec(
        "A019",
        "text.format",
        135,
        r"^(?:把)?(?:这些|这段|选中(?:的)?(?:内容|文字)?)?"
        r"(?:改成|整理成|转成|排成|变为)(?P<format>要点列表|列表|三条|"
        r"编号列表|编号|表格|markdown|纯文本)$"
        r"|^去掉格式$",
        path="escalate",
        source="Top50补充",
        slots=(_slot("format", "format", _text_format),),
        postprocess=lambda slots, raw: {
            **slots,
            "format": "plain" if normalize_intent_text(raw) == "去掉格式" else slots["format"],
        },
    ),
    RuleSpec(
        "R036",
        "text.read_aloud",
        130,
        r"^(?:读|念|朗读)(?:一下|一遍)?"
        r"(?P<scope>选中的|选中内容|剪贴板内容|剪贴板|这段|当前内容)"
        r"(?:给我听)?$"
        r"|^readthisoutloud$",
        risk="R0",
        slots=(_slot("scope", "scope", _read_aloud_scope),),
        postprocess=lambda slots, raw: {
            **slots,
            "scope": "selection" if normalize_intent_text(raw) == "readthisoutloud" else slots["scope"],
        },
    ),
    RuleSpec(
        "R037",
        "text.read_aloud",
        131,
        r"^(?:把)?(?P<scope>这段|这个|它)(?:念|读)(?:给我)?(?:听|一遍)$",
        risk="R0",
        slots=(_slot("scope", "scope", _read_aloud_scope),),
    ),
    RuleSpec(
        "A020",
        "text.read_aloud",
        132,
        r"^(?:读|念|朗读)(?:[一1]?下)?(?P<speed>慢一点|快一点|慢点|快点)$"
        r"|^(?P<speed_before>慢一点|快一点|慢点|快点)(?:读|念|朗读)$",
        risk="R0",
        source="Top50补充",
        slots=(
            _slot("speed", "speed", _read_speed),
            _slot("speed_before", "speed", _read_speed),
        ),
    ),
    RuleSpec(
        "R040",
        "app.open",
        199,
        r"^(?:开个|开|来一个|打开一下)"
        r"(?P<app_after>终端|浏览器|编辑器|代码|音乐|邮件|备忘录|微信|飞书|访达)$"
        r"|^把(?P<app_before>终端|浏览器|编辑器|代码|音乐|邮件|备忘录|微信|飞书|访达)"
        r"(?:打开|开|启动)$",
        slots=(
            _slot("app_after", "app", _app_name),
            _slot("app_before", "app", _app_name),
        ),
    ),
    RuleSpec(
        "R039",
        "app.open",
        200,
        r"^(?:打开|开启|启动|运行|open|launch)"
        r"(?!(?:https?://|www\.|夜览|.*\.(?:com|cn|org|net|io|dev|ai|co|me|top|xyz)|"
        r".*(?:文件夹|标签页|窗口|快捷指令|流程|自动化)$|"
        r"brewupdate|brewupgrade|npminstall|npmrunbuild|gitpull|gitfetch))"
        r"(?P<app>[\w\u4e00-\u9fff .+#_-]{1,30})"
        r"(?:这个(?:应用|软件|app))?$",
        slots=(_slot("app", "app", _app_name),),
    ),
    RuleSpec(
        "R042",
        "app.quit",
        209,
        r"^(?:强制(?:退出|关闭)|forcequit|kill)"
        r"(?P<app>[\w\u4e00-\u9fff .+#_-]{1,30})$",
        risk="R2",
        slots=(_slot("app", "app", _app_name),),
        fixed=(("force", True),),
    ),
    RuleSpec(
        "R041",
        "app.quit",
        210,
        r"^(?!(?:.*标签页?$|.*窗口$|.*对话$|.*夜览$))"
        r"(?:退出|关闭|关掉|关了|quit|close)"
        r"(?P<app_after>[\w\u4e00-\u9fff .+#_-]{1,30})"
        r"(?:这个(?:应用|软件))?$"
        r"|^(?:把)?(?P<app_before>[\w\u4e00-\u9fff .+#_-]{1,30})"
        r"(?:关掉|关闭|退出)$",
        risk="R2",
        slots=(
            _slot("app_after", "app", _app_name),
            _slot("app_before", "app", _app_name),
        ),
        fixed=(("force", False),),
    ),
    RuleSpec(
        "R043",
        "app.switch",
        220,
        r"^(?!(?:.*标签页?$|.*窗口$|.*输入法$))"
        r"(?:切到|切换到|回到|跳到|switchto|goto)"
        r"(?P<app>[\w\u4e00-\u9fff .+#_-]{1,30})$"
        r"|^打开刚才那个窗口$",
        slots=(_slot("app", "app", _app_name),),
        postprocess=lambda slots, raw: {
            **slots,
            "app": "previous_window" if normalize_intent_text(raw) == "打开刚才那个窗口" else slots["app"],
        },
    ),
    RuleSpec(
        "R044",
        "app.switch",
        221,
        r"^(?P<direction>下一个|上一个)(?:应用|程序|app)$"
        r"|^切换到?(?P<direction_alt>下一个|上一个)(?:应用|窗口)$",
        slots=(
            _slot("direction", "direction", _app_direction),
            _slot("direction_alt", "direction", _app_direction),
        ),
    ),
    RuleSpec(
        "R045",
        "window.tile",
        230,
        r"^(?:把)?(?:这个)?窗口(?:放|挪|移|靠)(?:到|去)?"
        r"(?P<position>左边|右边|左侧|右侧|左半屏|右半屏|上面|下面|左|右)$"
        r"|^(?P<position_alt>左半屏|右半屏|左分屏|右分屏)$"
        r"|^tile(?P<position_en>left|right)$",
        slots=(
            _slot("position", "position", _window_position),
            _slot("position_alt", "position", _window_position),
            _slot("position_en", "position", _window_position),
        ),
    ),
    RuleSpec(
        "R046",
        "window.tile",
        231,
        r"^(?:把)?(?:这个(?:窗口)?)?(?:丢|放|挪|移)?(?:到)?"
        r"(?P<position>左上|右上|左下|右下|中间|中央|居中)(?:角|显示)?$",
        slots=(_slot("position", "position", _window_position),),
    ),
    RuleSpec(
        "R047",
        "window.size",
        240,
        r"^(?P<action>最大化|最小化|还原窗口|恢复窗口|把窗口收起来|"
        r"收起窗口|maximize|minimize)$"
        r"|^(?P<action_window>最大化|最小化|还原|恢复)(?:这个)?窗口$",
        slots=(
            _slot("action", "action", _window_size_action),
            _slot("action_window", "action", _window_size_action),
        ),
    ),
    RuleSpec(
        "R048",
        "window.size",
        241,
        r"^(?P<action>全屏|全屏显示|进入全屏|退出全屏|fullscreen)$",
        slots=(_slot("action", "action", _window_size_action),),
    ),
    RuleSpec(
        "R049",
        "window.move_display",
        250,
        r"^(?:把)?(?:窗口)?(?:移|挪|放|换)(?:到|去)?"
        r"(?P<target>另一个屏幕|另一块屏|下个显示器|主显示器|主屏|"
        r"外接屏|右边那块屏|第二块屏)$"
        r"|^moveto(?P<target_en>seconddisplay)$",
        slots=(_slot("target", "target", _display_target),),
        postprocess=lambda slots, raw: {
            **slots,
            "target": "next" if normalize_intent_text(raw) == "movetoseconddisplay" else slots["target"],
        },
    ),
    RuleSpec(
        "A043",
        "agent.multi_action",
        256,
        r"^(?:打开|启动).+?[,，](?:从左到右)?(?:三栏|三列)平铺$",
        risk="R1",
        path="escalate",
        source="Top50补充",
        postprocess=_multi_action_slots,
        validate=_is_valid_three_app_open_layout,
    ),
    RuleSpec(
        "A030",
        "window.layout_multi",
        256,
        _NAMED_CORNER_GRID,
        source="Top50补充",
        postprocess=_named_corner_layout_slots,
    ),
    RuleSpec(
        "A030",
        "window.layout_multi",
        256,
        r"^左上放(?P<tl>.+?)[，,、](?:右上|右上方)放(?P<tr>.+?)"
        r"[，,、](?:左下|左下方)放(?P<bl>.+?)[，,、](?:右下|右下方)放(?P<br>.+?)$"
        r"|^(?P<first>.+?)[、,](?P<second>.+?)[、,](?P<third>.+?)"
        r"(?:和|、)(?P<fourth>.+?)(?:四宫格|四格|2x2)平铺?$",
        source="Top50补充",
        slots=(
            _slot("tl", "tl", str),
            _slot("tr", "tr", str),
            _slot("bl", "bl", str),
            _slot("br", "br", str),
            _slot("first", "first", str),
            _slot("second", "second", str),
            _slot("third", "third", str),
            _slot("fourth", "fourth", str),
        ),
        postprocess=_layout_slots,
        validate=_is_valid_four_app_layout,
    ),
    RuleSpec(
        "A028",
        "window.layout_multi",
        257,
        r"^左边放(?P<left>.+?)[，,](?:中间|中)放(?P<middle>.+?)"
        r"[，,](?:右边|右)放(?P<right>.+?)(?:三栏|三列|从左到右)?(?:平铺)?$"
        r"|^(?P<first>.+?)[，,、](?P<second>.+?)和(?P<third>.+?)"
        r"(?:从左到右)?(?:三栏|三列)?平铺$"
        r"|^(?:把)?(?P<first_comma>.+?)[、,](?P<second_comma>.+?)"
        r"[、,](?P<third_comma>.+?)(?:三栏|三列)平铺$",
        source="Top50补充",
        slots=(
            _slot("left", "left", str),
            _slot("middle", "middle", str),
            _slot("right", "right", str),
            _slot("first", "first", str),
            _slot("second", "second", str),
            _slot("third", "third", str),
            _slot("first_comma", "first", str),
            _slot("second_comma", "second", str),
            _slot("third_comma", "third", str),
        ),
        postprocess=_layout_slots,
        validate=_is_valid_three_app_layout,
    ),
    RuleSpec(
        "A027",
        "window.layout_multi",
        258,
        r"^左边放(?P<left>.+?),右边放(?P<right>.+?)(?:左右分屏)?$"
        r"|^(?P<first>.+?)和(?P<second>.+?)(?:左右分屏|并排|平铺)$"
        r"|^上面(?P<top>.+?)下面(?P<bottom>.+?)$"
        r"|^把这?(?P<count>\d)个窗口平铺$"
        r"|^(?P<left_side>.+?)左边,?(?P<right_side>.+?)右边$",
        source="Top50补充",
        slots=(
            _slot("left", "left", str),
            _slot("right", "right", str),
            _slot("first", "first", str),
            _slot("second", "second", str),
            _slot("top", "top", str),
            _slot("bottom", "bottom", str),
            _slot("count", "count", int),
            _slot("left_side", "left", str),
            _slot("right_side", "right", str),
        ),
        postprocess=_layout_slots,
        validate=_is_valid_two_app_layout,
    ),
    RuleSpec(
        "R052",
        "tab.manage",
        259,
        r"^(?:关闭|关掉)(?:其他|其它|别的)(?:所有)?标签页?$",
        risk="R2",
        fixed=(("action", "close_others"),),
    ),
    RuleSpec(
        "R050",
        "tab.manage",
        260,
        r"^(?:新建|新开|开一个|添加)(?:一个)?标签页?$|^newtab$",
        fixed=(("action", "new"),),
    ),
    RuleSpec(
        "R051",
        "tab.manage",
        261,
        r"^(?:关闭|关掉|关了)(?:这个|当前)?标签页?$",
        fixed=(("action", "close"),),
    ),
    RuleSpec(
        "R053",
        "tab.manage",
        262,
        r"^(?:恢复|重新打开)(?:刚(?:才|刚)?关(?:的|掉的)?)(?:那个)?标签页?$",
        fixed=(("action", "reopen"),),
    ),
    RuleSpec(
        "R055",
        "tab.navigate",
        269,
        r"^(?:切到|切换到|跳到|跳转到|转到|打开)?第(?P<index>\d{1,2})(?:个)?标签页?$"
        r"|^(?:跳到|切换到)(?P<title>.+?)(?:那个)?标签页?$",
        slots=(
            _slot("index", "index", lambda value: _clamp_int(value, 1, 99)),
            _slot("title", "title", str),
        ),
    ),
    RuleSpec(
        "R054",
        "tab.navigate",
        270,
        r"^(?P<direction>下一个|上一个|前一个)标签页?$"
        r"|^(?:切|换|回到)(?:到)?(?P<direction_alt>下一个|上一个)标签页?$"
        r"|^nexttab$",
        slots=(
            _slot("direction", "direction", _tab_direction),
            _slot("direction_alt", "direction", _tab_direction),
        ),
        postprocess=lambda slots, raw: {
            **slots,
            "direction": "next" if normalize_intent_text(raw) == "nexttab" else slots["direction"],
        },
    ),
    RuleSpec(
        "A030",
        "app.menu_invoke",
        198,
        r"^(?:点击|点一下|点|触发)(?P<item>.+)$"
        r"|^打开(?P<menu>.+?)菜单(?:里的|中的)(?P<item_after>.+)$"
        r"|^(?:选择|选|点)(?P<menu_alt>.+?)里的(?P<item_alt>.+)$",
        source="Top50补充",
        slots=(
            _slot("item", "item", str),
            _slot("menu", "menu", str),
            _slot("item_after", "item", str),
            _slot("menu_alt", "menu", str),
            _slot("item_alt", "item", str),
        ),
        postprocess=_menu_slots,
    ),
    RuleSpec(
        "R059",
        "browser.search",
        190,
        r"^(?:打开|访问|去|open)?"
        r"(?P<url>(?:https?://)?(?:[a-z0-9-]+\.)+"
        r"(?:com|cn|org|net|io|dev|ai|co|me|top|xyz)(?:/[^\s]*)?)$",
        slots=(_slot("url", "url", lambda value: value if "://" in value else f"https://{value}"),),
        fixed=(("new_tab", True),),
    ),
    RuleSpec(
        "A031",
        "browser.search",
        191,
        r"^(?:(?:在|用)?(?P<engine>必应|百度|谷歌|google)(?>搜索|搜|查询|查)"
        rf"|{_EXPLICIT_WEB_SEARCH_PREFIX}|(?>搜索网页|搜网页|搜索|搜))(?P<query>.+)$",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("engine", "engine", _search_engine),
            _slot("query", "query", str),
        ),
        postprocess=lambda slots, raw: {
            **slots,
            "engine": slots.get("engine", "google"),
            "new_tab": True,
        },
        validate=lambda _slots, raw: _can_use_browser_search(raw),
    ),
    RuleSpec(
        "R056",
        "window.hide_others",
        280,
        r"^(?:隐藏其他(?:窗口|应用)?|只留当前(?:这个)?|hideothers)$",
        fixed=(("action", "hide_others"),),
    ),
    RuleSpec(
        "R057",
        "window.hide_others",
        281,
        r"^(?:显示全部(?:窗口)?|恢复(?:刚才的)?窗口|showall|恢复原样窗口)$",
        fixed=(("action", "show_all"),),
    ),
    RuleSpec(
        "R058",
        "window.hide_others",
        282,
        r"^(?:显示桌面|把窗口都收起来|收起所有窗口|showdesktop)$",
        fixed=(("action", "show_desktop"),),
    ),
    RuleSpec(
        "R063",
        "shortcut.run",
        193,
        r"^(?:跑一下|跑|运行|执行|启动|run)"
        r"(?:我的)?[『「\"']?(?P<name>[^』」\"']{1,40})[』」\"']?"
        r"(?:这个)?(?:快捷指令|流程|自动化)?$",
        risk="R2",
        slots=(_slot("name", "name", _shortcut_name),),
        fixed=(("requires_confirmation", True),),
    ),
    RuleSpec(
        "R064",
        "shortcut.list",
        194,
        r"^(?:我有哪些快捷指令|列一下(?:能跑的)?(?:流程|快捷指令)|"
        r"看看我的自动化|listmyshortcuts)$",
        risk="R0",
    ),
    RuleSpec(
        "R082",
        "custom.alias.create",
        300,
        r"^以后我说(?P<alias_group>.{2,80}?)就(?P<multi_target>.{2,200})$",
        risk="R2",
        path="escalate",
        slots=(
            _slot("alias_group", "alias_group", str),
            _slot("multi_target", "multi_target", str),
        ),
        fixed=(("requires_confirmation", True),),
        postprocess=_multi_alias_slots,
        validate=_is_valid_multi_alias,
    ),
    RuleSpec(
        "R067",
        "custom.alias.create",
        320,
        r"^(?:以后我说)[『「\"']?(?P<alias_spoken>[^』」\"']{1,20})[』」\"']?"
        r"(?:就|叫做)(?P<target_spoken>.{1,60})$"
        r"|^(?:把)[『「\"']?(?P<alias_move>[^』」\"']{1,20})[『」\"']?"
        r"(?:叫做|起个名字叫|设为)(?P<target_move>.{1,60})$"
        r"|^(?:记住,?)?(?P<alias_remember>[^,，]{1,20})"
        r"(?:就是|叫做)(?P<target_remember>.{1,60})$"
        r"|^设置(?:一个|1个)口令叫(?P<alias_password>.{1,20})$",
        risk="R2",
        path="escalate",
        slots=(
            _slot("alias_spoken", "alias", str),
            _slot("target_spoken", "target", str),
            _slot("alias_move", "alias", str),
            _slot("target_move", "target", str),
            _slot("alias_remember", "alias", str),
            _slot("target_remember", "target", str),
            _slot("alias_password", "alias", str),
        ),
        fixed=(("requires_confirmation", True),),
        postprocess=_alias_slots,
    ),
    RuleSpec(
        "A064",
        "shortcut.list",
        302,
        r"^(?:列|列出)(?:能跑的)?(?:流程|快捷指令)$",
        risk="R0",
        source="Top50补充",
    ),
    RuleSpec(
        "A067",
        "custom.alias.create",
        319,
        r"^把(?P<alias_move>.{1,20}?)叫做(?P<target_move>.{1,60})$"
        r"|^(?:记住,?)?(?P<alias_remember>[^,，]{1,20})"
        r"就是(?P<target_remember>.{1,60})$"
        r"|^设置(?:一个|1个)口令叫(?P<alias_password>.{1,20})$",
        risk="R2",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("alias_move", "alias", str),
            _slot("target_move", "target", str),
            _slot("alias_remember", "alias", str),
            _slot("target_remember", "target", str),
            _slot("alias_password", "alias", str),
        ),
        fixed=(("requires_confirmation", True),),
        postprocess=_alias_slots,
    ),
    RuleSpec(
        "A063",
        "shortcut.run",
        193,
        r"^(?:启动|运行|执行|跑)(?:那个)?"
        r"(?P<name>.+?)(?:这个)?(?:快捷指令|流程|自动化)$",
        risk="R2",
        source="Top50补充",
        slots=(_slot("name", "name", str),),
        fixed=(("requires_confirmation", True),),
    ),
    RuleSpec(
        "A039E",
        "app.open",
        192,
        rf"^{_EXPLICIT_APP_PREFIX}(?::.*)?$",
    ),
    RuleSpec(
        "A063E",
        "shortcut.run",
        192,
        rf"^{_EXPLICIT_SHORTCUT_PREFIX}(?::.*)?$",
        risk="R2",
        fixed=(("requires_confirmation", True),),
    ),
    RuleSpec(
        "A039",
        "app.open",
        193,
        r"^(?:打开|启动|运行|open|launch)"
        r"(?P<app>xcode|safari|chrome|终端|terminal|微信|音乐|邮件|备忘录)$",
        source="Top50补充",
        slots=(_slot("app", "app", _app_name),),
    ),
    RuleSpec(
        "A062",
        "shortcut.run",
        193,
        r"^(?:跑一下|跑|运行|执行|启动|run)"
        r"(?!(?:我的)?(?:xcode|safari|chrome|终端|terminal|微信|音乐|邮件|备忘录))"
        r"(?P<name>.+?)(?:这个)?(?:快捷指令|流程|自动化)?$",
        risk="R2",
        source="Top50补充",
        slots=(_slot("name", "name", _shortcut_name),),
        fixed=(("requires_confirmation", True),),
    ),
    RuleSpec(
        "A064",
        "shortcut.list",
        194,
        r"^有没有跟(?P<filter>.+)相关(?:的)?$",
        risk="R0",
        source="Top50补充",
        slots=(_slot("filter", "filter", str),),
    ),
    RuleSpec(
        "A065",
        "shell.run",
        192,
        r"^看看当前目录有什么$",
        risk="R2",
        source="Top50补充",
        fixed=(("command", "ls"), ("shell_enabled", False), ("read_only", True)),
    ),
    RuleSpec(
        "A068",
        "custom.alias.create",
        319,
        r"^给这个快捷指令起个名字叫(?P<alias>.+)$",
        risk="R2",
        path="escalate",
        source="Top50补充",
        slots=(_slot("alias", "alias", str),),
        fixed=(("target", "current_shortcut"), ("requires_confirmation", True)),
    ),
    RuleSpec(
        "R065",
        "shell.run",
        192,
        r"^(?:跑一下|跑|执行|运行)?"
        r"(?P<command>gitstatus|gitdiff|gitlog|ls|pwd|date|whoami|df|uptime)$",
        risk="R2",
        slots=(_slot("command", "command", _shell_command),),
        fixed=(("shell_enabled", False), ("read_only", True)),
    ),
    RuleSpec(
        "R066",
        "shell.run",
        192,
        r"^(?:跑一下|跑|执行|运行)?"
        r"(?P<command>npminstall|npmrunbuild|brewupdate|brewupgrade|"
        r"gitpull|gitfetch)$",
        risk="R2",
        slots=(_slot("command", "command", _shell_command),),
        fixed=(("shell_enabled", False), ("read_only", False)),
    ),
    RuleSpec(
        "R080",
        "file.open",
        195,
        r"^(?:打开|open)(?P<folder>下载文件夹|下载|桌面|文稿|文档文件夹|"
        r"应用程序文件夹|访达|finder|downloads|desktop)$"
        rf"|{_NAMED_OPEN_FILE_QUERY}"
        r"|^把(?P<query_reverse>.+?)(?:打开)$"
        r"|^用(?P<app_name>.+?)打开(?P<query_with_app>.+)$",
        slots=(
            _slot("folder", "folder", str),
            _slot("query", "query", str),
            _slot("query_reverse", "query", str),
            _slot("app_name", "app", str),
            _slot("query_with_app", "query", str),
        ),
        fixed=(("target_type", "file"),),
        postprocess=_open_folder_slots,
    ),
    RuleSpec(
        "A049",
        "file.organize",
        480,
        r"^(?:把)?(?P<location>下载文件夹|下载|桌面|文稿|这些截图|这批文件)?"
        r"(?:按(?P<rule>类型|日期|名称))?(?:整理|归类|重命名)"
        r"(?:成(?P<pattern>.+))?$"
        r"|^(?:整理)(?P<location_alt>下载文件夹|下载|桌面|文稿)$"
        r"|^(?P<location_batch>这些截图|这批文件)(?:按(?P<rule_alt>类型|日期|名称))?"
        r"(?:归类|重命名)(?:成(?P<pattern_alt>.+))?$"
        r"|^organize(?P<location_en>mydownloads)by(?P<rule_en>type|date|name)$",
        risk="R2",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("location", "location", _file_location),
            _slot("rule", "rule", _organize_rule),
            _slot("pattern", "pattern", str),
            _slot("location_alt", "location", _file_location),
            _slot("location_batch", "location", str),
            _slot("rule_alt", "rule", _organize_rule),
            _slot("pattern_alt", "pattern", str),
            _slot("location_en", "location", str),
            _slot("rule_en", "rule", str),
        ),
        fixed=(("requires_confirmation", True),),
        postprocess=lambda slots, raw: {
            **slots,
            **(
                {"location": "downloads", "rule": f"by_{slots['rule']}"}
                if normalize_intent_text(raw).startswith("organize")
                else {}
            ),
        },
    ),
    RuleSpec(
        "A050",
        "file.trash",
        481,
        r"^(?:把)?(?P<target>.+?)(?:扔进|扔到|扔|移入)(?:废纸篓|垃圾桶)$"
        r"|^(?:删掉|删除|清理)(?P<target_after>.+)$"
        r"|^(?:把)?(?P<target_before>.+?)清空$"
        r"|^delete(?P<target_en>.+)$",
        risk="R3",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("target", "target", str),
            _slot("target_after", "target", str),
            _slot("target_before", "target", str),
            _slot("target_en", "target", str),
        ),
        postprocess=_trash_slots,
    ),
    RuleSpec(
        "R079",
        "file.find",
        500,
        r"^(?:找一下|找找|找|搜一下|搜索|搜|find)"
        r"(?P<query>.{1,60})$"
        r"|^(?P<yesterday_file>我昨天存的那个截图在哪)$"
        r"|^桌面上有哪些(?P<desktop_kind>excel)$",
        risk="R0",
        slots=(_slot("query", "query", str),),
        postprocess=lambda slots, raw: {
            **slots,
            **(
                {"query": "截图", "location": "home", "time_range": "yesterday"}
                if "yesterday_file" in slots
                else {}
            ),
            **(
                {"query": slots["desktop_kind"], "location": "desktop", "kind": "doc"}
                if "desktop_kind" in slots
                else {}
            ),
        },
        validate=lambda slots, raw: (
            "location" in slots or bool(_LEGACY_FILE_FIND.search(normalize_intent_text(raw)))
            or _specific_local_file_search(raw)
        ),
    ),
    RuleSpec(
        "R071",
        "screen.explain",
        410,
        r"^(?:这个|这段|屏幕上这个|当前这个)"
        r"(?P<object>报错|错误|函数|词|代码|提示)?"
        r"(?:是什么意思|什么意思|啥意思|是干嘛的|怎么解决)$",
        risk="R0",
        path="escalate",
        slots=(_slot("object", "focus", str),),
        fixed=(("question", None),),
        exempt=("G-2",),
    ),
    RuleSpec(
        "A037",
        "screen.explain",
        409,
        r"^解释(?P<scope>选中的这段|这段|当前窗口|屏幕上的内容)$"
        r"|^whatdoesthiserrormean$",
        risk="R0",
        path="escalate",
        source="Top50补充",
        slots=(_slot("scope", "focus", _screen_scope),),
    ),
    RuleSpec(
        "R072",
        "screen.summarize",
        411,
        r"^(?:总结|概括|归纳)(?:一下)?"
        r"(?P<scope>这个页面|这屏|当前文档|选中内容|选中的)"
        r"(?:讲了啥|讲了什么|的内容)?$",
        risk="R0",
        path="escalate",
        slots=(_slot("scope", "scope", _screen_scope),),
    ),
    RuleSpec(
        "A038",
        "screen.summarize",
        412,
        r"^(?P<scope>这屏|这个页面|当前文档|选中内容|选中的)"
        r"(?:讲了啥|讲了什么|的内容)$"
        r"|^(?:把)?(?P<scope_three>选中内容|当前文档)(?:概括成三点)$"
        r"|^(?:详细)?总结(?P<scope_detail>当前文档|这个页面|这屏)$"
        r"|^summarizethispage$",
        risk="R0",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("scope", "scope", _screen_scope),
            _slot("scope_three", "scope", _screen_scope),
            _slot("scope_detail", "scope", _screen_scope),
        ),
        postprocess=lambda slots, raw: {
            **slots,
            "scope": slots.get("scope", "page"),
        },
    ),
    RuleSpec(
        "R069",
        "screen.extract",
        400,
        r"^(?:提取|复制|抓取)(?:一下)?"
        r"(?:(?P<scope>选中的?|当前窗口|屏幕上)(?:的)?|(?P<this>这段))?"
        r"(?P<type>文字|文本|表格|代码|链接|内容)$"
        r"|^(?:把)?(?P<source>图里的文字|屏幕上的表格|这段代码|这个页面的链接)"
        r"(?:都)?(?:提出来|抓出来|复制)$"
        r"|^ocr(?P<scope_ocr>这块区域|当前窗口|屏幕)?$",
        risk="R0",
        path="escalate",
        slots=(
            _slot("scope", "scope", _screen_scope),
            _slot("type", "type", _extract_type),
            _slot("source", "source", str),
            _slot("scope_ocr", "scope", _screen_scope),
        ),
        postprocess=lambda slots, raw: {
            **slots,
            "scope": slots.get("scope", "window"),
            "type": slots.get("type", "text"),
        },
    ),
    RuleSpec(
        "A040",
        "screen.qa",
        415,
        r"^(?!(?:屏幕上.*看不懂))"
        r"(?P<question>(?:这页里|当前文档|这个表格|屏幕上|这份合同).+)$",
        risk="R0",
        path="escalate",
        source="Top50补充",
        slots=(_slot("question", "question", str),),
        fixed=(("scope", "window"),),
    ),
    RuleSpec(
        "A041",
        "screen.translate",
        402,
        r"^(?:把)?(?P<scope>这页|当前窗口|屏幕|选中的这段)"
        r"(?:翻译|翻)(?:成|一下)?"
        r"(?P<language>中文|英文|日文|english|chinese|japanese)?$"
        r"|^(?:翻译|翻)(?P<scope_after>这页|当前窗口|屏幕|选中的这段)"
        r"(?:成)?(?P<language_after>中文|英文|日文|english|chinese|japanese)?$"
        r"|^屏幕上的英文看不懂$"
        r"|^translatethisscreen$",
        risk="R0",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("scope", "scope", _screen_scope),
            _slot("language", "target_lang", _translation_language),
            _slot("scope_after", "scope", _screen_scope),
            _slot("language_after", "target_lang", _translation_language),
        ),
        postprocess=lambda slots, raw: {
            **slots,
            "scope": slots.get("scope", "window"),
            "target_lang": slots.get("target_lang", "zh"),
        },
    ),
    RuleSpec(
        "R073",
        "agent.stop",
        1,
        r"^(?P<scope>停|停下|停止|别说了|闭嘴|取消|不用做了|stop|cancel)$"
        r"|^(?:停下|停),?(?:不用做了|别做了)$",
        risk="R0",
        fixed=(("scope", "all"),),
        exempt=("G-3", "G-7"),
    ),
    RuleSpec(
        "R074",
        "agent.stop",
        1,
        r"^(?:你别说话了|别念了|停止朗读|别读了)$",
        risk="R0",
        fixed=(("scope", "tts"),),
        exempt=("G-3", "G-7"),
    ),
    RuleSpec(
        "A042",
        "agent.multi_action",
        6,
        r"^(?!(?:左边.*右边|上面.*下面))"
        rf"(?P<actions>{_EXACT_TIME_LOCK_PLAN}|.+(?:,|然后|并且|、).+)$",
        risk="R2",
        path="escalate",
        source="Top50补充",
        slots=(_slot("actions", "actions", str),),
        postprocess=_multi_action_slots,
        validate=_is_valid_multi_action,
    ),
    RuleSpec(
        "R076",
        "agent.undo_last",
        119,
        r"^(?:撤销刚才的(?:操作|动作)|把刚才那一串(?:都)?退回去|"
        r"恢复原样|还原|别改了|undo刚才那步|别改了,?还原)$",
        fixed=(("scope", "last_action"), ("steps", 1)),
        exempt=("G-3",),
    ),
    RuleSpec(
        "R075",
        "session.control",
        420,
        r"^(?:再说一遍|再讲一遍|重复一遍|说一遍|repeat)$",
        risk="R0",
        fixed=(("action", "repeat"),),
    ),
    RuleSpec(
        "R077",
        "session.control",
        114,
        r"^(?:说)?(?P<action>慢一点|快一点|慢点|快点|详细点|详细一点|"
        r"简短一点|简短点|大声点说|小声点说)$",
        risk="R0",
        slots=(_slot("action", "action", _session_action),),
    ),
    RuleSpec(
        "R078",
        "session.control",
        422,
        r"^(?P<action>别出声,?只显示文字|只显示文字|静音模式|退出对话|结束对话|退出|exit)$",
        risk="R0",
        slots=(_slot("action", "action", _session_control_action),),
        exempt=("G-3",),
    ),
    RuleSpec(
        "A043",
        "agent.cross_app_transfer",
        423,
        r"^(?:把)?(?P<source>选中的内容|选中内容|这段|这个页面的要点|邮件正文)"
        r"(?P<transform_text>总结(?:一下)?|(?:翻译|翻)成英文|提炼成待办)?"
        r"(?P<verb>放到|复制到|追加到|整理到|放进)"
        r"(?P<destination>备忘录|微信|numbers|文档|当前文档|提醒事项)"
        r"(?:输入框|新建一条|末尾)?$"
        r"|^(?P<verb_before>复制|放到|整理到)"
        r"(?P<source_before>这段|选中内容|这个页面的要点)"
        r"(?:到)?(?P<destination_before>备忘录|微信|numbers|文档|当前文档|提醒事项)"
        r"(?:输入框|新建一条|末尾)?$",
        risk="R2",
        path="escalate",
        source="Top50补充",
        slots=(
            _slot("source", "source", str),
            _slot("transform_text", "transform_text", str),
            _slot("verb", "verb", str),
            _slot("destination", "destination", str),
            _slot("verb_before", "verb", str),
            _slot("source_before", "source", str),
            _slot("destination_before", "destination", str),
        ),
        postprocess=_cross_app_slots,
    ),
]
RULES.sort(key=lambda rule: (rule.priority, rule.rid))
_NIGHT_SHIFT_RULE = next(rule for rule in RULES if rule.rid == "R061")


def _is_night_shift_question(text: str, normalized: str) -> bool:
    if "夜览" not in normalized:
        return False
    command = re.sub(r"^(?:怎么|如何|怎样|能不能|可不可以|要不要|是不是)", "", normalized, count=1)
    command = re.sub(r"(?:可以吗|行不行|可不可以|吗|么|呢)$", "", command, count=1)
    if command == normalized and not re.search(r"[?？][。.!！?？]*\s*$", text):
        return False
    # 仅确认疑问指向现有的某一条明确夜览命令，不把问句交给退出应用或复识。
    for guard_id in ("G-1", "G-3"):
        guarded = GUARDS[guard_id].fullmatch(command)
        if guarded is not None:
            command = guarded["command"]
            if guard_id == "G-1":
                command = command.removeprefix("已经")
            break
    return _NIGHT_SHIFT_RULE.regex.fullmatch(command) is not None


def _rule_guard_reason(normalized: str, rule: RuleSpec) -> str | None:
    for guard_id, pattern in GUARDS.items():
        if guard_id in rule.exempt:
            continue
        if pattern.search(normalized):
            return guard_id
    return None


def guard_reason(text: str) -> str | None:
    """返回命中的全局护栏 ID，供诊断和定向回归使用。"""
    normalized = normalize_intent_text(text)
    for guard_id, pattern in GUARDS.items():
        if pattern.search(normalized):
            return guard_id
    return None


def _build_slots(rule: RuleSpec, match: re.Match[str], raw: str) -> dict[str, object]:
    slots = dict(rule.fixed)
    for slot_spec in rule.slots:
        value = match.groupdict().get(slot_spec.group)
        if value is not None:
            slots[slot_spec.slot] = slot_spec.converter(value)
    if rule.postprocess is not None:
        slots = rule.postprocess(slots, raw)
    return slots


def match_intent(
    text: str,
    context: Mapping[str, object] | None = None,
) -> IntentMatch | None:
    """返回首个命中意图；红线返回显式 blocked 结果。"""
    return _match_intent(text, context or {})


def resolve_intent(
    text: str,
    context: Mapping[str, object] | None = None,
) -> IntentResolution:
    """在同一套匹配规则上区分可处理意图、明确停止和未匹配。"""
    context = context or {}
    normalized = normalize_intent_text(text)
    match = _match_intent(text, context, normalized=normalized)
    if match is not None:
        return IntentResolution(match=match)
    return IntentResolution(terminal_guard=unmatched_intent_guard(text, context, normalized=normalized))


def unmatched_intent_guard(
    text: str, context: Mapping[str, object] | None = None, *, normalized: str | None = None,
) -> str | None:
    """只对已未命中的文字检查是否应在本机保护性收尾。"""
    context = context or {}
    if _intent_matching_suspended(context) or context.get("mode") == "dictate":
        return None
    if normalized is None:
        normalized = normalize_intent_text(text)
    named_guard = _explicit_namespace_guard(text, normalized=normalized)
    if named_guard is not None:
        return named_guard
    if _is_night_shift_question(text, normalized):
        return "G-2"
    if text.rstrip().endswith(("?", "？")):
        return None
    if is_negated_time_lock_plan(normalized):
        return "G-3"
    # 只保护确切的夜览、绝对音量及带对象的相对百分比。只剥去现有护栏的句式；
    # 内核仍交给相同规则，不能拿否定关键词或含动作的半句当成拦截条件。
    for guard_id in ("G-1", "G-3"):
        guarded = GUARDS[guard_id].search(normalized)
        if guarded is not None:
            command = guarded["command"]
            if guard_id == "G-1":
                # 仅去掉已被 G-1 判为过去式的句子中的一次完成体标记。
                command = command.removeprefix("已经")
            candidate = _match_intent(command, context, normalized=command, volume_unit_source=text)
            if candidate is not None and (
                candidate.rid == "R061"
                or candidate.intent == "sys.volume.set"
                or (
                    candidate.rid == "R007" and _absolute_volume_unit(text) == "percent"
                    and not missing_relative_volume_target(candidate, command)
                )
            ):
                return guard_id
    return None


def _intent_matching_suspended(context: Mapping[str, object]) -> bool:
    return any(context.get(key) for key in ("screen_locked", "secure_input", "pending_confirmation"))


def _match_intent(
    text: str, context: Mapping[str, object], *, normalized: str | None = None,
    volume_unit_source: str | None = None,
) -> IntentMatch | None:
    if not text.strip() or _intent_matching_suspended(context):
        return None

    if normalized is None:
        normalized = normalize_intent_text(text)
    if not normalized:
        return None

    if DENY.search(normalized):
        return IntentMatch(
            intent="blocked",
            slots={"reason": "permanent_redline"},
            rid="DENY",
            risk="R3",
            path="blocked",
            confidence=1.0,
            reason="permanent-redline",
            source="永久拒绝护栏",
        )

    if context.get("mode") == "dictate" and not _is_dictation_control(normalized, text):
        return IntentMatch(
            intent="text.dictate",
            slots={"content": text},
            rid="R027",
            risk="R1",
            path="fast",
            confidence=0.95,
            reason="G-7 dictate-passthrough",
            source="80条规则",
        )

    if text.rstrip().endswith(("?", "？")) or _is_night_shift_question(text, normalized):
        return None

    # 口述前缀优先于其他规则，避免正文里的“打开”“删除”等被误识别。
    dictation_pattern = re.compile(
        r"^(?:帮我写|写|帮我输入|输入|记一下|口述|听写)[:：,]?(?P<content>.+)$"
    )
    dictation_match = dictation_pattern.fullmatch(
        unicodedata.normalize("NFKC", text).strip().lower()
    )
    if dictation_match and normalized not in DICTATION_MODE_COMMANDS:
        if GUARDS["G-2"].search(normalized):
            return None
        return IntentMatch(
            intent="text.dictate",
            slots={"content": dictation_match.group("content").strip()},
            rid="R027",
            risk="R1",
            path="fast",
            confidence=0.95,
            reason="dictation-priority",
            source="80条规则",
        )

    for rule in RULES:
        match = rule.regex.fullmatch(normalized)
        if match is None:
            continue
        if rule.requires is not None and not rule.requires(context):
            continue
        if rule.rid == "R007" and match["direction"] in {"调高", "调低"}:
            # 新话术只表示相对百分比，不把原句里的“百分点”/无单位归一成百分号。
            if _absolute_volume_unit(text if volume_unit_source is None else volume_unit_source) != "percent":
                continue
        guard_reason = _rule_guard_reason(normalized, rule)
        if guard_reason is not None:
            continue
        confidence = 0.95
        if rule.rid in {"R005", "R006"} and not re.search(r"音量|声音", normalized):
            confidence = 0.8
        if float(context.get("asr_conf", 1.0)) < 0.8:
            confidence -= 0.25
        if confidence < 0.75:
            return None
        slots = _build_slots(rule, match, text)
        if rule.validate is not None and not rule.validate(slots, text):
            continue
        risk = str(slots.pop("_risk", rule.risk))
        unit = None
        if rule.rid == "R001":
            slots["requested_value"] = int(match["value"])
            unit = _absolute_volume_unit(text if volume_unit_source is None else volume_unit_source)
        app_target = None
        if rule.rid in {"A039E", "A063E"}:
            app_op = rule.rid == "A039E"
            explicit = _explicit_namespace_target(text, _EXPLICIT_APP_PREFIX if app_op else _EXPLICIT_SHORTCUT_PREFIX)
            if explicit is None:
                continue
            if not _valid_explicit_namespace_target(explicit, app=app_op):
                slots["_invalid_explicit_namespace"] = True
            elif app_op:
                slots.update(app=explicit, _exact_app_name=True)
                app_target = AppOpenTarget(explicit, exact_only=True)
            else:
                slots.update(name=explicit, _exact_shortcut_name=True)
        elif rule.intent == "app.open":
            # 原始名保留实际空格/大小写及完整目标，执行入口不再解析整条命令。
            app_name = parse_app_open_target(text, canonical=False)
            if app_name is not None:
                app_target = AppOpenTarget(app_name)
        return IntentMatch(
            intent=rule.intent,
            slots=slots,
            rid=rule.rid,
            risk=risk,
            path=rule.path,
            confidence=confidence,
            reason="rule-match",
            source=rule.source,
            absolute_volume_unit=unit,
            app_open_target=app_target,
        )
    return None


def _is_dictation_control(normalized: str, raw_text: str) -> bool:
    """口述模式中放行停止、标点和已有文本编辑命令。"""
    body = raw_text.strip()
    # 标点独立口令可有句末句号；字面问句或已分行正文不能借归一变成符号。
    punctuation_word = not (body.endswith(("?", "？")) or "\n" in body or "\r" in body)
    return any(
        rule.rid in DICTATION_CONTROL_RIDS
        and (rule.rid != "R038" or punctuation_word)
        and rule.regex.fullmatch(normalized) is not None
        for rule in RULES
    )


def recognized_intent_notice(match: IntentMatch) -> str:
    """未接入执行时给出明确、简短且不假装执行成功的提示。"""
    if match.intent == "blocked":
        return "这条指令触发安全红线，已拒绝执行"
    if match.intent == "sys.power" and match.slots.get("action") == "lock":
        return "未锁屏。请一次说完整的「现在几点，然后锁屏」，等出现锁屏确认卡后再确认。"
    if match.intent == "file.find":
        return "请说清要找的文件，例如「搜索下载的 PDF」。"
    if match.intent == "sys.keyboard_brightness.set":
        return "不支持控制键盘背光，请使用系统原生操作"
    meta = INTENT_CATALOG[match.intent]
    return f"已识别意图：{meta.name}；该能力当前只完成识别，尚未接入执行"
