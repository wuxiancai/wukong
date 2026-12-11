"""只处理音量控制的三条快路径。"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
from tempfile import NamedTemporaryFile
import unicodedata
from urllib.parse import quote_plus, urlsplit

from alias_store import LearnedAppAlias
from asr_normalize import (
    WIFI_STATUS_QUERY_PATTERN,
    canonicalize_unique,
    find_best_match,
    normalize_asr_text,
    rank_phonetic_matches,
)
from permissions import (
    PermissionUnavailable,
    accessibility_message,
    read_exact_app_state,
    send_media_control,
    select_input_source,
)
from operation_timeout import effective_command_timeout


OSASCRIPT = Path("/usr/bin/osascript")
DEFAULTS = Path("/usr/bin/defaults")
OPEN = Path("/usr/bin/open")
PMSET = Path("/usr/bin/pmset")
ROUTE = Path("/sbin/route")
IPCONFIG = Path("/usr/sbin/ipconfig")
TOP = Path("/usr/bin/top")
MDFIND = Path("/usr/bin/mdfind")
CODESIGN = Path("/usr/bin/codesign")
INSTALLED_APPLICATIONS = Path("/Applications")
NETWORKSETUP = Path("/usr/sbin/networksetup")
SHORTCUTS = Path("/usr/bin/shortcuts")
BATTERY_STATUS_QUERY_PATTERN = (
    r"(?:还剩多少电|电量多少|电量还有多少|电池还剩多少|查询电池电量|现在电量多少|查询电量)"
)
WIFI_CONTROL_DISABLED_MESSAGE = (
    "已识别 Wi-Fi 控制请求；当前仅完成识别，未执行网络切换。"
)
SEARCH_URLS = {
    "google": "https://www.google.com/search?q={}",
    "bing": "https://www.bing.com/search?q={}",
    "baidu": "https://www.baidu.com/s?wd={}",
}
SEARCH_ENGINE_LABELS = {
    "google": "Google",
    "bing": "必应",
    "baidu": "百度",
}
DEFAULT_SEARCH_ENGINE = "google"
FILE_OPEN_ROOTS = (Path.home(), Path("/Applications"))
FOLDER_TARGETS = {
    "downloads": Path.home() / "Downloads",
    "desktop": Path.home() / "Desktop",
    "documents": Path.home() / "Documents",
    "applications": Path("/Applications"),
    "finder": Path("/System/Library/CoreServices/Finder.app"),
}
APP_ALIASES = {
    "终端": "Terminal",
    "命令行": "Terminal",
    "terminal": "Terminal",
    "文本编辑": "TextEdit",
    "文本编辑器": "TextEdit",
    "textedit": "TextEdit",
    "备忘录": "Notes",
    "笔记": "Notes",
    "notes": "Notes",
    "访达": "Finder",
    "finder": "Finder",
    "代码": "Visual Studio Code",
    "代码编辑器": "Visual Studio Code",
    "编辑器": "Visual Studio Code",
    "visual studio code": "Visual Studio Code",
    "safari": "Safari",
    "chrome": "Google Chrome",
    "谷歌浏览器": "Google Chrome",
    "google chrome": "Google Chrome",
    "xcode": "Xcode",
    "微信": "WeChat",
    "wechat": "WeChat",
    "音乐": "Music",
    "music": "Music",
    "邮件": "Mail",
    "mail": "Mail",
}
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
VOLUME_NUMBER_PATTERN = r"[零一二两三四五六七八九十百]+|\d+"
VOLUME_MARKERS = ("音量", "声音", "volume")
VOLUME_ACTION_PATTERN = re.compile(
    r"\d|[零一二两三四五六七八九十百]|调|设|定|改|变|开|关|降|升|"
    r"静音|大|小|高|低"
)
SET_VOLUME_PATTERN = re.compile(
    r"^(?:把|将)?(?:系统|电脑)?(?:音量|声音|volume)"
    r"(?:调|设|定|改|变|开|降|升)?(?:到|成|至|为|=)?"
    r"(?P<value>\d{1,3})%?$"
)
RAISE_VOLUME_PATTERN = re.compile(
    r"^(?:把|将)?(?:音量|声音)?(?:再)?(?:调|开|放)?"
    r"(?:大|高|响)声?(?:一?点|一?些|一?声|一?格)$"
)
LOWER_VOLUME_PATTERN = re.compile(
    r"^(?:把|将)?(?:音量|声音)?(?:再)?(?:调|开|放)?"
    r"(?:小|低|轻)声?(?:一?点|一?些|一?声|一?格)$"
)
UNMUTE_PATTERN = re.compile(
    r"^(?:取消静音|解除静音|关闭静音|关掉静音|恢复声音|打开声音|unmute)$"
)
MUTE_PATTERN = re.compile(
    r"^(?:(?:把|将)?(?:系统|电脑)?(?:声音|音量)"
    r"(?:关掉|关闭|静音|设为静音)|静音|mute)$"
)


@dataclass(frozen=True)
class VolumeCommand:
    action: str
    value: int | None = None
    direction: str | None = None
    muted: bool | None = None
    requested_value: int | None = None
    step: int = 10


@dataclass(frozen=True)
class FileSearch:
    location: Path
    query: str
    kind: str = "any"
    time_range: str | None = None


@dataclass(frozen=True)
class AppOpenTarget:
    name: str
    exact_only: bool = False


@dataclass(frozen=True)
class AppResolution:
    path: Path | None
    match_count: int


@dataclass(frozen=True)
class InstalledApp:
    name: str
    path: Path


# 进程内缓存已安装 App 目录，避免每条命令都做一次 broad Spotlight 查询。
_INSTALLED_APPS_CACHE: dict[Path, tuple[InstalledApp, ...]] = {}


def list_installed_apps(*, mdfind_command: Path = MDFIND) -> tuple[InstalledApp, ...]:
    """只做一次 broad Spotlight 应用查询，返回去重后的已安装 App 目录。"""
    cached = _INSTALLED_APPS_CACHE.get(mdfind_command)
    if cached is not None:
        return cached
    output = run_readonly_command(
        [str(mdfind_command), "kMDItemContentType == 'com.apple.application-bundle'"],
        failure_prefix="应用查找失败",
    )
    apps: dict[Path, InstalledApp] = {}
    for line in output.splitlines():
        path = Path(line.strip())
        if path.is_absolute() and path.suffix.casefold() == ".app" and path.is_dir():
            apps[path] = InstalledApp(name=path.stem, path=path)
    catalog = tuple(apps.values())
    _INSTALLED_APPS_CACHE[mdfind_command] = catalog
    return catalog


def chinese_number_to_int(value: str) -> int | None:
    if value.isdigit():
        return int(value)

    if value == "十":
        return 10
    if value == "一百":
        return 100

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


def normalize_text(text: str) -> str:
    normalized = normalize_asr_text(text).lower()
    normalized = normalized.replace("wi-fi", "wifi")

    def replace_percent(match: re.Match[str]) -> str:
        number = chinese_number_to_int(match.group("number"))
        return f"{number}%" if number is not None else match.group(0)

    normalized = re.sub(
        rf"百分之(?P<number>{VOLUME_NUMBER_PATTERN})",
        replace_percent,
        normalized,
    )

    def replace_volume_number(match: re.Match[str]) -> str:
        number = chinese_number_to_int(match.group("number"))
        if number is None:
            return match.group(0)
        return f"{match.group('prefix')}{number}{match.group('percent')}"

    normalized = re.sub(
        rf"(?P<prefix>(?:音量|声音|volume).*?)"
        rf"(?P<number>{VOLUME_NUMBER_PATTERN})(?P<percent>%?)$",
        replace_volume_number,
        normalized,
    )

    for filler in ("给我", "帮我", "麻烦", "请", "一下", "吧", "呗", "呀", "啊", "哦", "嘛"):
        normalized = normalized.replace(filler, "")

    # 命令匹配需要无空格形式；全局归一化只折叠空白，这里按旧规则删除。
    normalized = re.sub(r"\s+", "", normalized)
    return re.sub(r"[。.!！?？~～,，]+$", "", normalized)


def parse_app_open_target(text: str, *, canonical: bool = True) -> str | None:
    """解析明确的应用打开命令，拒绝网址、文件和文件夹目标。"""
    normalized = unicodedata.normalize("NFKC", text).strip()
    normalized = re.sub(r"\s+", " ", normalized)
    normalized = re.sub(r"[。.!！?？~～,，]+$", "", normalized)
    if not normalized:
        return None

    patterns = (
        r"^(?:请|帮我|麻烦)?\s*(?:打开一下|打开|开启|启动|运行|open|launch)"
        r"\s*(?P<app>.+?)(?:\s*这个(?:应用|软件|app))?$",
        r"^(?:请|帮我|麻烦)?\s*(?:开个|开一下|开一个|来一个)"
        r"\s*(?P<app>.+?)(?:\s*这个(?:应用|软件|app))?$",
        r"^(?:请|帮我|麻烦)?\s*把\s*(?P<app>.+?)\s*"
        r"(?:开一下|打开|启动|运行)$",
    )
    target = None
    for pattern in patterns:
        match = re.fullmatch(pattern, normalized, flags=re.IGNORECASE)
        if match:
            target = match.group("app").strip()
            break
    if not target:
        return None
    target = re.sub(r"^(?:一个|个)\s*", "", target)
    if not target:
        return None

    lowered = target.casefold()
    if re.search(
        r"https?://|www\.|[/\\\"']|"
        r"\b[a-z0-9-]+\.(?:com|cn|org|net|io|dev|ai|co|me|top|xyz)\b|"
        r"\.(?:pdf|txt|md|docx?|xlsx?|pptx?|png|jpe?g|gif|app)$|"
        r"(?:文件夹|文件|窗口|标签页?)$",
        lowered,
    ):
        return None
    return APP_ALIASES.get(lowered, target) if canonical else target


def resolve_app_path(
    app_name: str,
    *,
    mdfind_command: Path = MDFIND,
) -> AppResolution:
    """只接受唯一、绝对且存在的 .app 路径。"""
    normalized = unicodedata.normalize("NFKC", app_name).strip()
    if normalized.casefold().endswith(".app"):
        normalized = normalized[:-4].rstrip()
    if (
        not re.fullmatch(r"[\w .+#_-]{1,80}", normalized)
        or normalized.startswith("-")
    ):
        return AppResolution(path=None, match_count=0)

    query = (
        "kMDItemContentType == 'com.apple.application-bundle' && "
        f"kMDItemFSName == '{normalized}.app'cd"
    )
    output = run_readonly_command(
        [str(mdfind_command), query],
        failure_prefix="应用查找失败",
    )
    paths = {
        Path(line.strip())
        for line in output.splitlines()
        if line.strip()
    }
    valid_paths = {
        path
        for path in paths
        if path.is_absolute() and path.suffix.casefold() == ".app" and path.is_dir()
    }
    if len(valid_paths) == 1:
        return AppResolution(path=next(iter(valid_paths)), match_count=1)
    return AppResolution(path=None, match_count=len(valid_paths))


def open_app_path(app_path: Path, *, open_command: Path = OPEN) -> None:
    """只打开已解析的绝对 .app 路径。"""
    try:
        completed = subprocess.run(
            [str(open_command), str(app_path)],
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(10),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("打开应用失败") from exc
    except OSError as exc:
        raise RuntimeError("打开应用失败") from exc
    if completed.returncode != 0:
        raise RuntimeError("打开应用失败")


def _verified_app_signature(path: Path, bundle_id: str) -> str | None:
    """只接受可离线核验的 Apple 授信签名；升级或更换 Bundle 后须重新确认。"""
    def read_signature() -> str | None:
        displayed = subprocess.run(
            [str(CODESIGN), "--display", "--verbose=4", "--", str(path)],
            capture_output=True, text=True, timeout=effective_command_timeout(5), check=False,
        )
        fields = dict(line.split("=", 1) for line in displayed.stderr.splitlines() if "=" in line)
        team, digest = fields.get("TeamIdentifier", ""), fields.get("CDHash", "")
        if (displayed.returncode == 0 and fields.get("Identifier") == bundle_id
                and re.fullmatch(r"[A-Z0-9]{10}", team) and re.fullmatch(r"[a-f0-9]{40}", digest)):
            return f"{team}:{digest}"
        return None

    try:
        signature = read_signature()
        if signature is None:
            return None
        result = subprocess.run(
            [str(CODESIGN), "--verify", "--strict",
             f'-R=anchor apple generic and identifier "{bundle_id}"', "--", str(path)],
            capture_output=True, text=True, timeout=effective_command_timeout(5), check=False,
        )
        return signature if result.returncode == 0 and read_signature() == signature else None
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        return None


def read_learnable_app_identity(name: str, path: Path) -> LearnedAppAlias | None:
    """绑定唯一已安装的系统 App，或具有稳定签名身份的 /Applications App。"""
    system_app_roots = {
        Path("/System/Applications"), Path("/System/Applications/Utilities"),
        Path("/System/Library/CoreServices"),
    }
    if path.suffix.lower() != ".app" or (path.parent not in system_app_roots
                                           and path.parent != INSTALLED_APPLICATIONS):
        return None
    plist = path / "Contents" / "Info.plist"
    try:
        if path.resolve(strict=True) != path or plist.resolve(strict=True) != plist:
            return None
        with plist.open("rb") as stream:
            fields = plistlib.load(stream)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None
    bundle_id = fields.get("CFBundleIdentifier") if isinstance(fields, dict) else None
    if not isinstance(bundle_id, str) or not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", bundle_id):
        return None
    if path.parent in system_app_roots:
        return LearnedAppAlias(name, path, bundle_id) if bundle_id.startswith("com.apple.") else None
    signature = _verified_app_signature(path, bundle_id)
    return LearnedAppAlias(name, path, bundle_id, signature) if signature else None


def handle_app_open(
    text: str | AppOpenTarget,
    *,
    mdfind_command: Path = MDFIND,
    open_command: Path = OPEN,
    on_suggestion: Callable[[str, str, LearnedAppAlias], str | None] | None = None,
) -> str | None:
    """解析明确应用名，并仅在唯一真实路径时打开。"""
    app_name = text.name if isinstance(text, AppOpenTarget) else parse_app_open_target(text)
    if app_name is None:
        return None

    try:
        resolution = resolve_app_path(app_name, mdfind_command=mdfind_command)
        if resolution.match_count == 0 and isinstance(text, AppOpenTarget):
            canonical_name = APP_ALIASES.get(app_name.casefold())
            if canonical_name is not None and canonical_name.casefold() != app_name.casefold():
                app_name = canonical_name
                resolution = resolve_app_path(app_name, mdfind_command=mdfind_command)
    except RuntimeError:
        return "查找应用失败，请稍后重试"
    if resolution.match_count == 0:
        if isinstance(text, AppOpenTarget) and text.exact_only:
            return f"没有找到 {app_name}，可能未安装"
        return open_app_by_phonetic(
            app_name,
            mdfind_command=mdfind_command,
            open_command=open_command,
            on_suggestion=on_suggestion,
        )
    if resolution.match_count > 1 or resolution.path is None:
        return f"找到多个 {app_name} 应用，暂未打开"

    try:
        open_app_path(resolution.path, open_command=open_command)
    except RuntimeError:
        return f"打开 {app_name} 失败"
    return f"已打开 {app_name}"


def open_app_by_phonetic(
    app_name: str,
    *,
    mdfind_command: Path,
    open_command: Path,
    on_suggestion: Callable[[str, str, LearnedAppAlias], str | None] | None = None,
) -> str:
    """精确查询失败后，动态 App 同音只提示；保留固定别名纠错。"""
    try:
        apps = list_installed_apps(mdfind_command=mdfind_command)
    except RuntimeError:
        return "查找应用失败，请稍后重试"
    candidates = sorted({app.name for app in apps} | set(APP_ALIASES))
    match = canonicalize_unique(app_name, candidates)

    if on_suggestion is not None and match.confidence in ("high", "low") and match.candidate is not None:
        name = APP_ALIASES.get(match.candidate, match.candidate)
        try:
            resolution = resolve_app_path(name, mdfind_command=mdfind_command)
        except RuntimeError:
            return "查找应用失败，请稍后重试"
        if resolution.match_count == 1 and resolution.path is not None:
            identity = read_learnable_app_identity(name, resolution.path)
            if identity is not None:
                reply = on_suggestion(app_name, match.candidate, identity)
                if reply is not None:
                    return reply
        # 在支持确认学习的交互中，模糊候选不是打开授权。
        return f"你是要打开 {match.candidate} 吗？请再说一次完整应用名"

    if match.confidence == "exact" or (
        match.confidence == "high" and match.candidate in APP_ALIASES
    ):
        resolved_name = APP_ALIASES.get(match.candidate, match.candidate)
        try:
            resolution = resolve_app_path(
                resolved_name,
                mdfind_command=mdfind_command,
            )
        except RuntimeError:
            return "查找应用失败，请稍后重试"
        if resolution.match_count == 1 and resolution.path is not None:
            try:
                open_app_path(resolution.path, open_command=open_command)
            except RuntimeError:
                return f"打开 {resolved_name} 失败"
            return f"已打开 {resolved_name}"
        if resolution.match_count > 1:
            return f"找到多个 {resolved_name} 应用，暂未打开"
        return f"没有找到 {app_name}，可能未安装"

    if match.confidence in ("high", "low"):
        return f"你是要打开 {match.candidate} 吗？请再说一次完整应用名"

    same_pinyin_count = sum(
        1
        for ranked in rank_phonetic_matches(app_name, candidates)
        if ranked.exact_pinyin
    )
    if same_pinyin_count > 1:
        return f"找到多个 {app_name} 应用，暂未打开"
    return f"没有找到 {app_name}，可能未安装"


def build_search_url(engine: str, query: str) -> str:
    """把受限搜索词编码为固定 HTTPS 搜索引擎 URL。"""
    normalized = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", query)).strip()
    if not normalized or len(normalized) > 200:
        raise RuntimeError("搜索词无效")
    template = SEARCH_URLS.get(engine, SEARCH_URLS[DEFAULT_SEARCH_ENGINE])
    return template.format(quote_plus(normalized))


def validate_browser_url(url: str) -> str:
    """只接受不含凭据和用户信息的安全 HTTP(S) URL。"""
    normalized = url.strip()
    if not normalized or len(normalized) > 2048:
        raise RuntimeError("网址无效")
    if any(ord(character) < 32 for character in normalized):
        raise RuntimeError("网址无效")
    parsed = urlsplit(normalized)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise RuntimeError("网址无效")
    if parsed.username is not None or parsed.password is not None:
        raise RuntimeError("网址无效")
    try:
        parsed.port
    except ValueError as exc:
        raise RuntimeError("网址无效") from exc
    return normalized


def open_browser_url(url: str, *, open_command: Path = OPEN) -> None:
    """使用系统默认浏览器打开已验证 URL。"""
    safe_url = validate_browser_url(url)
    try:
        completed = subprocess.run(
            [str(open_command), safe_url],
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(10),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("打开浏览器失败") from exc
    except OSError as exc:
        raise RuntimeError("打开浏览器失败") from exc
    if completed.returncode != 0:
        raise RuntimeError("打开浏览器失败")


def handle_browser_search(
    intent_match: object | None,
    *,
    open_command: Path = OPEN,
) -> str | None:
    """执行已识别的网址打开或搜索引擎查询。"""
    if getattr(intent_match, "intent", None) != "browser.search":
        return None
    slots = getattr(intent_match, "slots", None)
    if not isinstance(slots, dict):
        return "浏览器搜索参数无效"

    url = slots.get("url")
    try:
        if isinstance(url, str) and url:
            open_browser_url(url, open_command=open_command)
            return "已打开网址"
        query = slots.get("query")
        if not isinstance(query, str):
            return "浏览器搜索参数无效"
        engine = str(slots.get("engine") or DEFAULT_SEARCH_ENGINE)
        open_browser_url(
            build_search_url(engine, query),
            open_command=open_command,
        )
    except RuntimeError:
        return "浏览器搜索失败，请稍后重试"
    label = SEARCH_ENGINE_LABELS.get(engine, SEARCH_ENGINE_LABELS[DEFAULT_SEARCH_ENGINE])
    return f"已在 {label} 搜索"


def resolve_open_path(path: Path) -> Path:
    """解析并限制在用户目录或 Applications 下的存在路径。"""
    try:
        resolved = path.expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise RuntimeError("目标不存在") from exc
    if not any(
        resolved == root or root in resolved.parents
        for root in FILE_OPEN_ROOTS
    ):
        raise RuntimeError("目标路径不在允许范围")
    if not (resolved.is_file() or resolved.is_dir()):
        raise RuntimeError("目标类型不支持")
    return resolved


def open_local_path(path: Path, *, open_command: Path = OPEN) -> None:
    resolved = resolve_open_path(path)
    try:
        completed = subprocess.run(
            [str(open_command), str(resolved)],
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(10),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("打开文件失败") from exc
    except OSError as exc:
        raise RuntimeError("打开文件失败") from exc
    if completed.returncode != 0:
        raise RuntimeError("打开文件失败")


def _direct_open_path(text: str) -> Path | None:
    normalized = unicodedata.normalize("NFKC", text).strip()
    normalized = re.sub(r"^(?:打开|open)\s*", "", normalized, flags=re.IGNORECASE)
    normalized = normalized.strip("『」「\"'‘’“” ")
    if not normalized.startswith("/"):
        return None
    return Path(normalized)


def _find_unique_open_path(query: str) -> tuple[Path | None, int]:
    term = re.sub(
        r"(?:文件|文件夹|文档)$",
        "",
        normalize_text(query),
    ).strip()
    if not term or term in {"刚才找到的", "刚才那个", "刚才的"}:
        return None, 0
    output = run_readonly_command(
        [
            str(MDFIND),
            "-onlyin",
            str(Path.home()),
            "-name",
            term,
        ],
        failure_prefix="文件查找失败",
    )
    candidates: set[Path] = set()
    for line in output.splitlines():
        raw = line.strip()
        if not raw:
            continue
        path = Path(raw)
        try:
            resolved = resolve_open_path(path)
        except RuntimeError:
            continue
        candidates.add(resolved)
    if len(candidates) == 1:
        return next(iter(candidates)), 1
    return None, len(candidates)


def handle_file_open(
    intent_match: object | None,
    text: str,
    *,
    open_command: Path = OPEN,
) -> str | None:
    if getattr(intent_match, "intent", None) != "file.open":
        return None
    slots = getattr(intent_match, "slots", None)
    if not isinstance(slots, dict):
        return "文件打开参数无效"
    if slots.get("app"):
        return "暂不支持指定 App 打开文件"

    if slots.get("target_type") == "folder":
        target = FOLDER_TARGETS.get(str(slots.get("path") or ""))
        if target is None:
            return "不支持的文件夹目标"
    else:
        target = _direct_open_path(text)
        if target is None:
            query = slots.get("query")
            if not isinstance(query, str) or not query.strip():
                return "请说出要打开的完整文件路径"
            target, count = _find_unique_open_path(query)
            if target is None:
                if count > 1:
                    return "找到多个匹配文件，请说出完整路径"
                return "没有找到要打开的文件"

    try:
        open_local_path(target, open_command=open_command)
    except RuntimeError:
        return "打开文件失败，请检查路径或默认 App"
    return f"已打开 {target.name}"


def is_guarded(text: str) -> bool:
    if re.fullmatch(r"^(?:我)?(?:昨天|刚才|之前|上次|前天|已经).*?(?:了|过)$", text):
        return True
    if re.search(r"(?:怎么做|怎么弄|怎么设置|怎么说|如何|怎样|什么意思|用英语|用英文)", text):
        return True
    if re.match(r"^(?:别|不要|不用|不想|不必|先不|千万别)", text):
        return True
    return False


def match_volume_command(text: str) -> VolumeCommand | None:
    normalized = normalize_text(text)
    if not normalized or is_guarded(normalized):
        return None

    match = SET_VOLUME_PATTERN.fullmatch(normalized)
    if match:
        requested = int(match.group("value"))
        return VolumeCommand(
            action="set",
            value=max(0, min(100, requested)),
            requested_value=requested,
        )

    if RAISE_VOLUME_PATTERN.fullmatch(normalized):
        return VolumeCommand(action="relative", direction="up")
    if LOWER_VOLUME_PATTERN.fullmatch(normalized):
        return VolumeCommand(action="relative", direction="down")
    if UNMUTE_PATTERN.fullmatch(normalized):
        return VolumeCommand(action="mute", muted=False)
    if MUTE_PATTERN.fullmatch(normalized):
        return VolumeCommand(action="mute", muted=True)
    return None


def is_probable_volume_command(text: str) -> bool:
    """未命中规则时，判断是否明显在说音量指令。"""
    normalized = normalize_text(text)
    if not normalized or is_guarded(normalized):
        return False
    if re.search(
        r"搜索|搜|查找|教程|怎么|如何|什么|模板|讲|介绍|技巧|方法|原理|区别|知识|"
        r"最佳实践|https?://|www\.",
        normalized,
    ):
        return False
    if match_volume_command(text) is not None:
        return False
    if VOLUME_ACTION_PATTERN.search(normalized) is None:
        return False
    return find_best_match(normalized, VOLUME_MARKERS).candidate is not None


def run_osascript(expression: str) -> str:
    try:
        completed = subprocess.run(
            [str(OSASCRIPT), "-e", expression],
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(10),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("音量操作失败：系统命令超时，请重试") from exc

    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip() or "系统命令执行失败"
        raise RuntimeError(
            "音量操作失败：请检查当前终端是否有控制系统音量的权限。"
            f"系统信息：{detail}"
        )
    return completed.stdout.strip()


def lock_screen() -> None:
    """用 macOS 的 Control-Command-Q 快捷键锁定当前屏幕。"""
    expression = (
        'tell application "System Events" to key code 12 '
        "using {control down, command down}"
    )
    try:
        run_osascript(expression)
    except (OSError, RuntimeError) as exc:
        raise RuntimeError("锁屏失败，请检查 System Events 自动化与辅助功能权限") from exc


def read_system_appearance() -> str:
    try:
        completed = subprocess.run(
            [str(DEFAULTS), "read", "-g", "AppleInterfaceStyle"],
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(5),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("读取外观模式失败：系统命令超时") from exc
    except (FileNotFoundError, OSError) as exc:
        raise RuntimeError("读取外观模式失败：找不到系统命令") from exc

    if completed.returncode == 0:
        return "dark" if completed.stdout.strip().casefold() == "dark" else "light"
    detail = f"{completed.stderr}\n{completed.stdout}".casefold()
    if "does not exist" in detail or "doesn’t exist" in detail:
        return "light"
    raise RuntimeError("读取外观模式失败，请稍后重试")


def set_system_appearance(mode: str) -> None:
    if mode not in {"dark", "light"}:
        raise ValueError("外观模式必须是 dark 或 light")
    dark_value = "true" if mode == "dark" else "false"
    expression = (
        'tell application "System Events" to tell appearance preferences '
        f"to set dark mode to {dark_value}"
    )
    try:
        completed = subprocess.run(
            [str(OSASCRIPT), "-e", expression],
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(15),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            "切换外观失败：自动化操作超时，请检查系统权限后重试"
        ) from exc
    except (FileNotFoundError, OSError) as exc:
        raise RuntimeError("切换外观失败：找不到系统命令") from exc
    if completed.returncode != 0:
        raise RuntimeError(
            "切换外观失败：请在系统设置 → 隐私与安全性 → 自动化权限中"
            "允许当前终端控制 System Events"
        )


def handle_appearance_command(intent_match: object, *,
                              before_write: Callable[[], None] | None = None,
                              after_verified_change: Callable[[], None] | None = None) -> str | None:
    if getattr(intent_match, "intent", None) != "sys.appearance.toggle":
        return None
    slots = getattr(intent_match, "slots", None)
    mode = slots.get("mode") if isinstance(slots, dict) else None
    if mode not in ("dark", "light", "toggle"):
        return "外观模式参数无效"
    reply, previous = (apply_appearance_mode(mode) if before_write is None
                       else apply_appearance_mode(mode, before_write=before_write))
    if previous is not None and after_verified_change is not None:
        after_verified_change()
    return reply


def apply_appearance_mode(mode: str, *,
                          before_write: Callable[[], None] | None = None) -> tuple[str, str | None]:
    """报告校验结果；确实改变后才返回同一次操作读取的原外观。"""
    if mode not in ("dark", "light", "toggle"):
        raise ValueError("外观模式参数无效")
    current = read_system_appearance()
    target = (
        ("light" if current == "dark" else "dark")
        if mode == "toggle"
        else mode
    )
    target_label = "深色" if target == "dark" else "浅色"
    if current == target:
        return f"已经是{target_label}模式", None

    if before_write is not None:
        before_write()
    try:
        set_system_appearance(target)
    except RuntimeError as exc:
        raise RuntimeError(
            "切换外观失败：请在系统设置 → 隐私与安全性 → 自动化权限中"
            "允许当前终端控制 System Events"
        ) from exc
    if read_system_appearance() != target:
        raise RuntimeError("外观切换失败：系统回读结果与目标模式不一致")
    return f"已切换到{target_label}模式", current


def handle_media_control(intent_match: object) -> str | None:
    if getattr(intent_match, "intent", None) != "sys.media.control":
        return None
    slots = getattr(intent_match, "slots", None)
    action = slots.get("action") if isinstance(slots, dict) else None
    if action not in {"play", "pause", "next", "prev"}:
        return "媒体控制参数无效"
    try:
        send_media_control(action)
    except PermissionUnavailable as exc:
        return accessibility_message(exc)
    except RuntimeError:
        return "媒体控制失败，请检查辅助功能权限后重试"
    if action in {"play", "pause"}:
        return "已发送媒体播放/暂停键"
    if action == "next":
        return "已发送下一首指令"
    return "已发送上一首指令"


def read_current_volume() -> int:
    output = run_osascript("get volume settings")
    match = re.search(r"output volume:\s*(-?\d+)", output)
    if not match:
        raise RuntimeError("音量操作失败：读取不到当前音量，请重试")
    return max(0, min(100, int(match.group(1))))


def read_output_audio_state() -> tuple[int, bool]:
    output = run_osascript("get volume settings")
    volume_match = re.search(r"output volume:\s*(-?\d+)", output)
    muted_match = re.search(r"output muted:\s*(true|false)", output, re.IGNORECASE)
    if not volume_match or not muted_match:
        raise RuntimeError("音量操作失败：读取不到完整输出状态")
    return (
        max(0, min(100, int(volume_match.group(1)))),
        muted_match.group(1).casefold() == "true",
    )


def restore_output_audio_state(volume: int, muted: bool) -> None:
    volume = max(0, min(100, int(volume)))
    run_osascript(f"set volume output volume {volume}")
    run_osascript(
        f"set volume output muted {'true' if muted else 'false'}"
    )


def run_readonly_command(command: list[str], *, failure_prefix: str) -> str:
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(5),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{failure_prefix}：系统命令超时") from exc
    except (FileNotFoundError, OSError) as exc:
        raise RuntimeError(f"{failure_prefix}：找不到系统命令") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip() or "系统命令执行失败"
        raise RuntimeError(f"{failure_prefix}：{detail}")
    return completed.stdout.strip()


def run_status_command(command: list[str]) -> str:
    return run_readonly_command(command, failure_prefix="状态查询失败")


def query_battery() -> str:
    output = run_status_command([str(PMSET), "-g", "batt"])
    match = re.search(r"(\d+)%", output)
    if not match:
        raise RuntimeError("状态查询失败：读取不到电池电量")
    state = "使用电池" if "discharging" in output else "已接通电源"
    return f"电量 {match.group(1)}%，{state}"


def query_local_ip() -> str:
    route_output = run_status_command([str(ROUTE), "-n", "get", "default"])
    match = re.search(r"interface:\s*(\S+)", route_output)
    if not match:
        raise RuntimeError("状态查询失败：找不到默认网络接口")
    interface = match.group(1)
    address = run_status_command([str(IPCONFIG), "getifaddr", interface])
    if not address:
        raise RuntimeError("状态查询失败：读取不到本机 IP")
    return f"本机 IP {address}"


def query_cpu_usage() -> str:
    output = run_status_command([str(TOP), "-l", "1", "-n", "0"])
    match = re.search(r"([\d.]+)% idle", output)
    if not match:
        raise RuntimeError("状态查询失败：读取不到 CPU 使用率")
    usage = round(100 - float(match.group(1)))
    return f"CPU 占用 {usage}%"


def discover_wifi_interface() -> str:
    ports = run_status_command([str(NETWORKSETUP), "-listallhardwareports"])
    match = re.search(
        r"Hardware Port:\s*Wi-Fi\s*\nDevice:\s*(\S+)",
        ports,
        re.IGNORECASE,
    )
    if not match:
        raise RuntimeError("状态查询失败：找不到 Wi-Fi 设备")
    return match.group(1)


def read_wifi_power(interface: str) -> str:
    power = run_status_command(
        [str(NETWORKSETUP), "-getairportpower", interface]
    )
    if re.search(r":\s*Off\b", power, re.IGNORECASE):
        return "off"
    if re.search(r":\s*On\b", power, re.IGNORECASE):
        return "on"
    raise RuntimeError("Wi-Fi 状态读取失败")


def query_wifi_ssid() -> str:
    interface = discover_wifi_interface()
    power = read_wifi_power(interface)
    if power == "off":
        return "Wi-Fi 已关闭"

    output = run_status_command(
        [str(NETWORKSETUP), "-getairportnetwork", interface]
    )
    if "not associated" in output.lower():
        # 此输出在当前 macOS 上可能与接口实际状态矛盾；不要把读不到 SSID 当断网。
        try:
            link = run_status_command(["/sbin/ifconfig", interface])
            if re.search(r"^\s*status:\s*inactive\s*$", link, re.MULTILINE):
                return "当前没有连接 Wi-Fi"
            if re.search(r"^\s*status:\s*active\s*$", link, re.MULTILINE):
                route = run_status_command([str(ROUTE), "-n", "get", "default"])
                if re.search(rf"^\s*interface:\s*{re.escape(interface)}\s*$", route, re.MULTILINE):
                    return "Wi-Fi 已连接，但无法读取网络名称"
        except RuntimeError:
            pass
        return "Wi-Fi 已开启，但无法确认连接状态"
    if "wi-fi is off" in output.lower() or "airport is off" in output.lower():
        return "Wi-Fi 已关闭"

    network = re.search(
        r"Current (?:Wi-Fi|AirPort) Network:\s*(.+)",
        output,
        re.IGNORECASE,
    )
    if network:
        return f"当前 Wi-Fi：{network.group(1).strip()}"
    raise RuntimeError(f"状态查询失败：无法识别 Wi-Fi 状态：{output}")


class ClockReadError(RuntimeError):
    """本机报时读取失败，区别于会话取消或安全闸。"""


def query_current_time(*, now: datetime | None = None) -> str:
    try:
        now = now or datetime.now().astimezone()
        return f"现在是 {now:%H:%M}"
    except (OSError, OverflowError, ValueError) as exc:
        raise ClockReadError("状态查询失败：无法读取本机时间") from exc


def handle_status_query(
    text: str,
    *,
    now: datetime | None = None,
) -> str | None:
    normalized = normalize_text(text)
    if normalized in {
        "现在几点",
        "现在几点了",
        "几点了",
        "现在什么时间",
        "whattimeisit",
    }:
        return query_current_time(now=now)
    now = now or datetime.now().astimezone()
    weekdays = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日")
    if normalized in {"今天几号"}:
        return f"今天是 {now.month}月{now.day}日"
    if normalized in {"今天星期几", "今天周几"}:
        return f"今天是 {now.month}月{now.day}日，{weekdays[now.weekday()]}"
    if re.fullmatch(BATTERY_STATUS_QUERY_PATTERN, normalized):
        return query_battery()
    if normalized in {"磁盘还剩多少空间", "磁盘还剩多少"}:
        try:
            free_gb = shutil.disk_usage(Path.home()).free / 1024**3
        except OSError as exc:
            raise RuntimeError("状态查询失败：读取不到磁盘空间") from exc
        return f"磁盘剩余 {free_gb:.0f} GB"
    if normalized in {"本机ip", "ip地址", "本机ip是多少", "ip地址是多少"}:
        return query_local_ip()
    if re.fullmatch(WIFI_STATUS_QUERY_PATTERN, normalized):
        return query_wifi_ssid()
    if normalized == "当前音量多少":
        try:
            volume = read_current_volume()
        except RuntimeError as exc:
            raise RuntimeError(f"状态查询失败：{exc}") from exc
        return f"当前音量 {volume}%"
    if normalized == "cpu占用多少":
        return query_cpu_usage()
    return None


def parse_file_find(
    text: str,
    *,
    now: datetime | None = None,
) -> FileSearch | None:
    normalized = unicodedata.normalize("NFKC", text).strip().lower()
    normalized = re.sub(r"[。.!！?？~～,，]+$", "", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    if re.search(
        r"https?://|www\.|怎么|如何|教程|模板|最佳实践|技巧",
        normalized,
    ):
        return None

    match = re.fullmatch(
        r"(?:找一下|找找|找|搜索|搜一下|搜|find)\s*(?P<query>.+)",
        normalized,
    )
    if not match:
        return None

    hints = (
        "文件",
        "文件夹",
        "pdf",
        "docx",
        "xlsx",
        "pptx",
        "文档",
        "表格",
        "图片",
        "截图",
        "照片",
        "代码",
        "桌面",
        "下载",
        "文稿",
        "报价单",
        "发票",
        "简历",
        "readme",
        "resume",
        "word",
        "excel",
        "code",
    )
    if not any(hint in normalized for hint in hints):
        return None

    query = match.group("query")
    query = re.sub(r"(?:文件夹里(?:的)?|里的)", "", query)
    location = Path.home()
    if "桌面" in query or "desktop" in query:
        location = Path.home() / "Desktop"
        query = re.sub(r"桌面|desktop|上的|里的|中的|的", "", query)
    elif "下载" in query or "downloads" in query:
        location = Path.home() / "Downloads"
        query = re.sub(r"下载|downloads|上的|里的|中的|的", "", query)
    elif "文稿" in query or "文档文件夹" in query:
        location = Path.home() / "Documents"
        query = re.sub(r"文稿|文档文件夹|上的|里的|中的|的", "", query)

    time_range = None
    recent_days = re.search(r"最近(\d{1,3})天", query)
    if recent_days:
        days = max(1, min(365, int(recent_days.group(1))))
        time_range = f"days:{days}"
        query = query.replace(recent_days.group(0), "")
    elif "今天" in query:
        time_range = "today"
        query = query.replace("今天", "")
    elif "昨天" in query:
        time_range = "yesterday"
        query = query.replace("昨天", "")
    elif "上周" in query:
        current = now or datetime.now().astimezone()
        weekday = current.weekday()
        time_range = f"prev_week:{weekday + 7}:{weekday}"
        query = query.replace("上周", "")

    if time_range is not None:
        query = re.sub(r"(?:修改|更新|新建)(?:的)?", "", query)

    kind = "any"
    kind_patterns = (
        ("pdf", r"pdf"),
        ("image", r"图片|截图|照片|image"),
        ("code", r"代码|源码|code"),
        ("doc", r"文档|表格|word|excel|docx|xlsx|pptx"),
    )
    for kind_name, pattern in kind_patterns:
        if re.search(pattern, query):
            kind = kind_name
            query = re.sub(pattern, "", query)
            break

    query = re.sub(r"的", "", query)
    query = re.sub(r"\s+", " ", query).strip()
    query = re.sub(r"(?:文件|文件夹)$", "", query).strip()
    if not query and kind == "any" and time_range is None:
        return None
    return FileSearch(location, query, kind, time_range)


def build_spotlight_query(search: FileSearch) -> str:
    conditions = []
    if search.query:
        escaped = search.query.replace("\\", "\\\\").replace('"', '\\"')
        conditions.append(f'kMDItemFSName == "*{escaped}*"c')

    kind_conditions = {
        "pdf": 'kMDItemContentTypeTree == "public.pdf"',
        "image": 'kMDItemContentTypeTree == "public.image"',
        "code": 'kMDItemContentTypeTree == "public.source-code"',
        "doc": (
            '(kMDItemFSName == "*.doc"c || kMDItemFSName == "*.docx"c '
            '|| kMDItemFSName == "*.xls"c || kMDItemFSName == "*.xlsx"c '
            '|| kMDItemFSName == "*.ppt"c || kMDItemFSName == "*.pptx"c '
            '|| kMDItemFSName == "*.rtf"c || kMDItemFSName == "*.txt"c)'
        ),
    }
    if search.kind in kind_conditions:
        conditions.append(kind_conditions[search.kind])

    if search.time_range == "today":
        conditions.append("kMDItemFSContentChangeDate >= $time.today(0)")
    elif search.time_range == "yesterday":
        conditions.append("kMDItemFSContentChangeDate >= $time.today(-1)")
        conditions.append("kMDItemFSContentChangeDate < $time.today(0)")
    elif search.time_range and search.time_range.startswith("prev_week:"):
        _, start, end = search.time_range.split(":", 2)
        conditions.append(f"kMDItemFSContentChangeDate >= $time.today(-{start})")
        conditions.append(f"kMDItemFSContentChangeDate < $time.today(-{end})")
    elif search.time_range and search.time_range.startswith("days:"):
        days = search.time_range.split(":", 1)[1]
        conditions.append(f"kMDItemFSContentChangeDate >= $time.today(-{days})")

    if not conditions:
        raise RuntimeError("文件查找失败：缺少搜索条件")
    return " && ".join(conditions)


def handle_file_find(
    text: str,
    *,
    now: datetime | None = None,
) -> str | None:
    parsed = parse_file_find(text, now=now)
    if parsed is None:
        return None
    if parsed.kind == "any" and parsed.time_range is None:
        command = [
            str(MDFIND),
            "-onlyin",
            str(parsed.location),
            "-name",
            parsed.query,
        ]
    else:
        command = [
            str(MDFIND),
            "-onlyin",
            str(parsed.location),
            build_spotlight_query(parsed),
        ]
    output = run_readonly_command(
        command,
        failure_prefix="文件查找失败",
    )
    paths = [line.strip() for line in output.splitlines() if line.strip()]
    if not paths:
        return "没有找到相关文件"
    if len(paths) > 10:
        names = "、".join(Path(path).name for path in paths[:3])
        return f"找到 10 个以上，前三个是 {names}"
    first_name = Path(paths[0]).name
    return f"找到 {len(paths)} 个，第一个是 {first_name}"


def list_shortcut_names(
    *,
    shortcuts_command: Path = SHORTCUTS,
) -> tuple[str, ...]:
    output = run_readonly_command(
        [str(shortcuts_command), "list"],
        failure_prefix="快捷指令查询失败",
    )
    return tuple(line.strip() for line in output.splitlines() if line.strip())


class ShortcutRunTimeout(RuntimeError):
    """Shortcuts CLI did not return within its existing deadline."""


def run_shortcut(
    name: str,
    *,
    shortcuts_command: Path = SHORTCUTS,
    input_text: str | None = None,
) -> None:
    arguments = [str(shortcuts_command), "run", name]
    input_file = None
    try:
        if input_text is not None:
            input_file = NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                prefix="dasheng-shortcut-",
                suffix=".txt",
            )
            input_file.write(input_text)
            input_file.flush()
            arguments.extend(["--input-path", input_file.name])
        completed = subprocess.run(
            arguments,
            capture_output=True,
            text=True,
            timeout=effective_command_timeout(60),
            check=False,
            # 快捷指令的业务输入只从 --input-path 传入，不继承引擎命令管道。
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired as exc:
        raise ShortcutRunTimeout("运行快捷指令超时") from exc
    except OSError as exc:
        raise RuntimeError("运行快捷指令失败") from exc
    finally:
        if input_file is not None:
            input_file.close()
    if completed.returncode != 0:
        raise RuntimeError("运行快捷指令失败")


def shortcut_name_candidates(
    text: str,
    fallback: str | None = None,
) -> tuple[str, ...]:
    """按原始命令生成精确名称候选，优先保留名称中的“快捷指令”等词。"""
    normalized = unicodedata.normalize("NFKC", text).strip()
    normalized = re.sub(r"[。.!！?？~～,，]+$", "", normalized)
    body = re.sub(
        r"^(?:跑一下|跑|运行|执行|启动|run)(?:我的)?",
        "",
        normalized,
        flags=re.IGNORECASE,
    ).strip("『」「\"'‘’ ")
    without_this = re.sub(r"^那个", "", body).strip()
    without_suffix = re.sub(
        r"(?:这个)?(?:快捷指令|流程|自动化)$",
        "",
        body,
    ).strip()
    without_this_suffix = re.sub(
        r"(?:这个)?(?:快捷指令|流程|自动化)$",
        "",
        without_this,
    ).strip()
    candidates = [body, without_this, without_suffix, without_this_suffix, fallback]
    return tuple(
        dict.fromkeys(
            candidate.strip()
            for candidate in candidates
            if isinstance(candidate, str) and candidate.strip()
        )
    )


def handle_shortcut_run(
    intent_match: object | None,
    *,
    shortcuts_command: Path = SHORTCUTS,
    text: str | None = None,
) -> str | None:
    if getattr(intent_match, "intent", None) != "shortcut.run":
        return None
    slots = getattr(intent_match, "slots", None)
    fallback_name = slots.get("name") if isinstance(slots, dict) else None
    if not isinstance(fallback_name, str) or not fallback_name.strip():
        return "快捷指令名称无效"
    try:
        names = list_shortcut_names(shortcuts_command=shortcuts_command)
    except RuntimeError:
        return "快捷指令查询失败"
    candidates = ((fallback_name,) if slots.get("_exact_shortcut_name") is True
                  else shortcut_name_candidates(text or fallback_name, fallback=fallback_name))
    name = next((candidate for candidate in candidates if candidate in names), None)
    if name is None:
        return f"没有找到快捷指令 {candidates[0]}"
    if names.count(name) > 1:
        return f"有多个同名快捷指令：{name}。请先重命名，再重试。"
    try:
        run_shortcut(name, shortcuts_command=shortcuts_command)
    except RuntimeError:
        return "运行快捷指令失败"
    return f"已运行快捷指令：{name}"


def handle_brightness_shortcut(
    intent_match: object | None,
    *,
    shortcuts_command: Path = SHORTCUTS,
    environ: Mapping[str, str] | None = None,
) -> str | None:
    if getattr(intent_match, "intent", None) != "sys.brightness.set":
        return None
    slots = getattr(intent_match, "slots", None)
    value = slots.get("value") if isinstance(slots, Mapping) else None
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 0 <= value <= 100
    ):
        return "屏幕亮度必须是 0–100 的整数"
    environment = environ if environ is not None else os.environ
    name = (environment.get("DASHENG_BRIGHTNESS_SHORTCUT") or "").strip()
    if not name:
        return "未配置屏幕亮度快捷指令；请设置 DASHENG_BRIGHTNESS_SHORTCUT"
    try:
        names = list_shortcut_names(shortcuts_command=shortcuts_command)
    except RuntimeError:
        return "快捷指令查询失败"
    if name not in names:
        return f"没有找到快捷指令 {name}"
    try:
        run_shortcut(
            name,
            shortcuts_command=shortcuts_command,
            input_text=str(value),
        )
    except RuntimeError:
        return "运行亮度快捷指令失败"
    return f"已通过快捷指令设置屏幕亮度为 {value}%"


def handle_focus_shortcut(
    intent_match: object | None,
    *,
    shortcuts_command: Path = SHORTCUTS,
    environ: Mapping[str, str] | None = None,
) -> str | None:
    if getattr(intent_match, "intent", None) != "sys.focus.set":
        return None
    slots = getattr(intent_match, "slots", None)
    if not isinstance(slots, Mapping):
        return "专注模式参数无效"
    state = slots.get("state")
    if state not in {"on", "off"}:
        return "专注模式状态无效"
    duration = slots.get("duration")
    if duration is not None and (
        not isinstance(duration, int)
        or isinstance(duration, bool)
        or duration <= 0
    ):
        return "专注时长必须是正整数分钟"
    environment = environ if environ is not None else os.environ
    variable = (
        "DASHENG_FOCUS_ON_SHORTCUT"
        if state == "on"
        else "DASHENG_FOCUS_OFF_SHORTCUT"
    )
    name = (environment.get(variable) or "").strip()
    if not name:
        return f"未配置专注模式快捷指令；请设置 {variable}"
    try:
        names = list_shortcut_names(shortcuts_command=shortcuts_command)
    except RuntimeError:
        return "快捷指令查询失败"
    if name not in names:
        return f"没有找到快捷指令 {name}"
    input_text = str(duration) if state == "on" and duration is not None else None
    try:
        run_shortcut(
            name,
            shortcuts_command=shortcuts_command,
            input_text=input_text,
        )
    except ShortcutRunTimeout:
        if state == "off":
            return "关闭勿扰超时，未能确认状态，请在控制中心检查"
        return "运行专注模式快捷指令失败"
    except RuntimeError:
        return "运行专注模式快捷指令失败"
    if state == "off":
        return "已通过快捷指令关闭专注模式"
    if duration is None:
        return "已通过快捷指令开启专注模式"
    return f"已通过快捷指令开启专注模式（{duration} 分钟）"


def handle_extended_system_shortcut(
    intent_match: object | None,
    *,
    shortcuts_command: Path = SHORTCUTS,
    environ: Mapping[str, str] | None = None,
    input_switcher: Callable[[str], dict[str, object]] = select_input_source,
    before_run: Callable[[], None] | None = None,
    after_run: Callable[[], None] | None = None,
) -> str | None:
    intent = getattr(intent_match, "intent", None)
    if intent not in {"sys.inputmethod.switch", "sys.nightshift.set"}:
        return None
    slots = getattr(intent_match, "slots", None)
    if not isinstance(slots, Mapping):
        return "系统控制参数无效"

    if intent == "sys.inputmethod.switch":
        target = slots.get("target")
        if target is not None:
            if not isinstance(target, str) or not target.strip():
                return "输入法目标无效"
            target = target.strip()
        variable = "DASHENG_INPUT_METHOD_SHORTCUT"
        input_text = target
        success_message = (
            f"已通过快捷指令切换到{target}输入法"
            if target is not None
            else "已通过快捷指令切换输入法"
        )
    else:
        state = slots.get("state")
        if state not in {"on", "off"}:
            return "夜览状态无效"
        variable = (
            "DASHENG_NIGHT_SHIFT_ON_SHORTCUT"
            if state == "on"
            else "DASHENG_NIGHT_SHIFT_OFF_SHORTCUT"
        )
        input_text = None
        if state == "on":
            success_message = "已通过快捷指令开启夜览"
        else:
            success_message = "已通过快捷指令关闭夜览"
    environment = environ if environ is not None else os.environ
    name = (environment.get(variable) or "").strip()
    if not name:
        if (
            intent == "sys.inputmethod.switch"
            and input_text in {"中文", "英文", "拼音", "五笔"}
            and environment.get("DASHENG_NATIVE_INPUT_SOURCE") == "1"
        ):
            try:
                result = input_switcher(input_text)
            except PermissionUnavailable as exc:
                return exc.message
            except (OSError, RuntimeError, ValueError):
                return "系统未确认输入法状态，请检查菜单栏"
            if result.get("changed") is True:
                return f"已通过系统切换到{input_text}输入法"
            if result.get("changed") is False:
                return f"当前已经是{input_text}输入法，未切换"
            return "系统未确认输入法状态，请检查菜单栏"
        return f"未配置系统控制快捷指令；请设置 {variable}"
    try:
        names = list_shortcut_names(shortcuts_command=shortcuts_command)
    except RuntimeError:
        return "快捷指令查询失败"
    if name not in names:
        return f"没有找到快捷指令 {name}"
    if before_run is not None:
        before_run()
    try:
        run_shortcut(
            name,
            shortcuts_command=shortcuts_command,
            input_text=input_text,
        )
    except RuntimeError:
        return "运行系统控制快捷指令失败"
    if after_run is not None:
        after_run()
    return success_message


def handle_shortcut_list(text: str) -> str | None:
    normalized = normalize_text(text)
    list_phrases = {
        "我有哪些快捷指令",
        "列出能跑的流程",
        "列一下能跑的流程",
        "列能跑的流程",
        "listmyshortcuts",
        "看看我的自动化",
        "列出快捷指令",
    }
    filter_match = re.fullmatch(r"有没有跟(.+)相关(?:的)?", normalized)
    if normalized not in list_phrases and filter_match is None:
        return None

    names = list(list_shortcut_names())
    if filter_match:
        keyword = filter_match.group(1).casefold()
        names = [name for name in names if keyword in name.casefold()]
        if not names:
            return "没有找到相关快捷指令"
        shown = [name[:40] for name in names[:5]]
        return f"找到 {len(names)} 个：{'、'.join(shown)}"

    if not names:
        return "没有可用的快捷指令"
    shown = [name[:40] for name in names[:5]]
    return f"共有 {len(names)} 个，前五个是 {'、'.join(shown)}"


class VolumeReadbackError(RuntimeError):
    """系统已收到写入请求，但明确绝对音量未能回验。"""


def execute_volume_command(command: VolumeCommand, *, verify_absolute: bool = False) -> str:
    if command.action == "set":
        assert command.value is not None
        run_osascript(f"set volume output volume {command.value}")
        limit = "（已到上限）" if command.requested_value is not None and command.requested_value > 100 else ""
        if verify_absolute:
            # 只读一次，既不重发写入也不恢复旧状态。编排原本已在外层回读。
            try:
                actual = read_current_volume()
            except (RuntimeError, OSError):
                raise VolumeReadbackError(
                    f"已请求设为 {command.value}%{limit}，但无法确认实际音量"
                ) from None
            if actual != command.value:
                raise VolumeReadbackError(
                    f"系统回读音量为 {actual}%，未达到目标 {command.value}%{limit}"
                )
        return f"音量 {command.value}%{limit}"

    if command.action == "relative":
        if command.direction not in ("up", "down") or type(command.step) is not int or not 1 <= command.step <= 50:
            raise RuntimeError("音量操作失败：相对音量参数无效")
        current = read_current_volume()
        step = command.step if command.direction == "up" else -command.step
        target = max(0, min(100, current + step))
        if target == current:
            return f"音量已经是 {current}%"
        run_osascript(f"set volume output volume {target}")
        return f"音量 {target}%"

    if command.action == "mute":
        muted = "true" if command.muted else "false"
        run_osascript(f"set volume output muted {muted}")
        return "已静音" if command.muted else "已取消静音"

    raise RuntimeError("音量操作失败：不支持的音量指令")


def handle_volume_command(text: str) -> str | None:
    """命中音量快路径时执行并返回确认，否则返回 None。"""
    command = match_volume_command(text)
    if command is None:
        return None
    return execute_volume_command(command)
