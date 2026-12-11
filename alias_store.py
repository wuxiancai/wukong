"""项目私有语音别名的校验、JSON 持久化和精确解析。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_ALIAS_PATH = PROJECT_ROOT / ".dasheng" / "aliases.json"
ALIAS_VERSION = 1
PROTECTED_ALIASES = frozenset(
    {
        "退出",
        "退出对话",
        "结束对话",
        "静音",
        "取消静音",
        "全读",
        "不读",
        "停",
        "停止",
        "取消",
    }
)



def _alias_path(path: Path | None) -> Path:
    if path is not None:
        return path
    # PyInstaller 的资源目录是临时解包路径，不是持久别名位置。
    if os.getenv("DASHENG_RESOURCE_ROOT", "").strip():
        root = os.getenv("DASHENG_DATA_ROOT", "").strip()
        data_root = Path(root) if root else Path.home() / "Library" / "Application Support" / "DaSheng"
        return data_root / ".dasheng" / "aliases.json"
    return DEFAULT_ALIAS_PATH


class AliasError(RuntimeError):
    """别名无效或存储失败。"""


@dataclass(frozen=True)
class AliasSaveResult:
    alias: str
    target: str
    overwritten: bool
    previous_target: str | None


@dataclass(frozen=True)
class AliasBatchSaveResult:
    aliases: tuple[str, ...]
    target: str
    overwritten: int


@dataclass(frozen=True)
class AliasImportResult:
    imported: int
    overwritten: int


def normalize_alias_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).strip()
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip("“”‘’「」『』\"' ")


def validate_alias(alias: str, target: str) -> tuple[str, str]:
    if any(ord(character) < 32 for character in alias + target):
        raise AliasError("语音别名不能包含控制字符")
    alias = normalize_alias_text(alias)
    target = normalize_alias_text(target)
    if not 2 <= len(alias) <= 40:
        raise AliasError("语音别名长度必须为 2–40 个字符")
    if not 2 <= len(target) <= 200:
        raise AliasError("别名目标长度必须为 2–200 个字符")
    if alias == target:
        raise AliasError("语音别名不能与目标命令完全相同")
    if alias in PROTECTED_ALIASES:
        raise AliasError("该口令属于会话控制保留词")
    return alias, target


@dataclass(frozen=True)
class LearnedAppAlias:
    name: str
    path: Path
    bundle_id: str
    signature: str | None = None


@contextmanager
def _private_alias_writer(path: Path):
    """序列化同一目录中的别名读改写；原子更换文件时不锁即将消失的 inode。"""
    descriptor = None
    try:
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        fcntl.flock(descriptor, fcntl.LOCK_EX)
    except OSError as exc:
        if descriptor is not None:
            os.close(descriptor)
        raise AliasError("语音别名文件无法锁定") from exc
    try:
        yield
    finally:
        os.close(descriptor)


def _load_alias_document(path: Path) -> dict[str, object]:
    if not path.exists():
        return {"version": ALIAS_VERSION, "aliases": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AliasError("语音别名文件无法读取") from exc
    if (
        not isinstance(data, dict)
        or data.get("version") != ALIAS_VERSION
        or not isinstance(data.get("aliases"), dict)
    ):
        raise AliasError("语音别名文件格式无效")
    return data


def _manual_aliases(data: dict[str, object]) -> dict[str, str]:
    return {
        alias: target for alias, target in data["aliases"].items()
        if isinstance(alias, str) and isinstance(target, str)
    }


def load_aliases(path: Path | None = None) -> dict[str, str]:
    return _manual_aliases(_load_alias_document(_alias_path(path)))


def _check_learned_app_alias(command: str, app: LearnedAppAlias) -> str:
    command = normalize_alias_text(command)
    if not 2 <= len(command) <= 40 or command in PROTECTED_ALIASES or any(ord(c) < 32 for c in command):
        raise AliasError("应用说法无效")
    if (
        not 1 <= len(app.name) <= 80 or any(ord(c) < 32 for c in app.name)
        or not app.path.is_absolute() or app.path.suffix.lower() != ".app"
        or (app.signature is None
            and not re.fullmatch(r"com\.apple\.[A-Za-z0-9.-]+", app.bundle_id))
        or (app.signature is not None and (
            not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", app.bundle_id)
            or not re.fullmatch(r"[A-Z0-9]{10}:[a-f0-9]{40}", app.signature)
        ))
    ):
        raise AliasError("应用身份无效")
    return command


def _learned_app_aliases(data: dict[str, object]) -> dict[str, LearnedAppAlias]:
    entries = data.get("learned_apps", {})
    if not isinstance(entries, dict):
        raise AliasError("已记住的应用说法格式无效")
    result: dict[str, LearnedAppAlias] = {}
    for command, fields in entries.items():
        if command in data["aliases"]:
            continue
        if not isinstance(fields, dict) or not all(isinstance(fields.get(key), str) for key in ("name", "path", "bundle_id")):
            raise AliasError("已记住的应用身份无效")
        signature = fields.get("signature")
        if signature is not None and not isinstance(signature, str):
            raise AliasError("已记住的应用签名无效")
        app = LearnedAppAlias(fields["name"], Path(fields["path"]), fields["bundle_id"], signature)
        if _check_learned_app_alias(command, app) != command:
            raise AliasError("已记住的应用说法格式无效")
        result[command] = app
    return result


def load_learned_app_aliases(path: Path | None = None) -> dict[str, LearnedAppAlias]:
    return _learned_app_aliases(_load_alias_document(_alias_path(path)))


def save_learned_app_alias(
    command: str, app: LearnedAppAlias, *, path: Path | None = None,
    before_replace: Callable[[], None] | None = None,
) -> None:
    command = _check_learned_app_alias(command, app)
    path = _alias_path(path)
    with _private_alias_writer(path):
        data = _load_alias_document(path)
        manual = _manual_aliases(data)
        learned = _learned_app_aliases(data)
        if command in manual or (command in learned and learned[command] != app):
            raise AliasError("此说法已存在，未覆盖")
        _write_learned_app_aliases(path, manual, {**learned, command: app}, before_replace=before_replace)

def delete_learned_app_alias(command: str, *, path: Path | None = None) -> bool:
    path = _alias_path(path)
    with _private_alias_writer(path):
        data = _load_alias_document(path)
        learned = _learned_app_aliases(data)
        if learned.pop(normalize_alias_text(command), None) is None:
            return False
        _write_learned_app_aliases(path, _manual_aliases(data), learned)
        return True

def _write_learned_app_aliases(
    path: Path, manual: dict[str, str], learned: dict[str, LearnedAppAlias], *,
    before_replace: Callable[[], None] | None = None,
) -> None:
    _atomic_write(path, manual, learned_apps={
        alias: {"name": app.name, "path": str(app.path), "bundle_id": app.bundle_id,
                **({"signature": app.signature} if app.signature is not None else {})}
        for alias, app in sorted(learned.items())
    }, before_replace=before_replace)


def _reject_duplicate_json_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    # 默认 JSON 解码会只保留同名字段中的最后一个，导入不能静默接受这种歧义。
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise AliasError("语音别名配置包含重复字段或别名")
        result[key] = value
    return result


def load_alias_config(path: Path) -> dict[str, str]:
    """读取导入/导出配置，拒绝任何无效或规范化后冲突的条目。"""
    if not path.exists():
        raise AliasError("语音别名配置不存在")
    try:
        data = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=_reject_duplicate_json_keys,
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AliasError("语音别名配置无法读取") from exc
    if (
        not isinstance(data, dict)
        or data.get("version") != ALIAS_VERSION
        or not isinstance(data.get("aliases"), dict)
    ):
        raise AliasError("语音别名配置格式无效")
    aliases: dict[str, str] = {}
    for raw_alias, raw_target in data["aliases"].items():
        if not isinstance(raw_alias, str) or not isinstance(raw_target, str):
            raise AliasError("语音别名配置包含无效条目")
        alias, target = validate_alias(raw_alias, raw_target)
        if alias in aliases:
            raise AliasError("语音别名配置包含重复别名")
        aliases[alias] = target
    return aliases


def resolve_alias(
    text: str,
    *,
    path: Path | None = None,
) -> str | None:
    data = _load_alias_document(_alias_path(path))
    phrase = normalize_alias_text(text)
    manual = _manual_aliases(data)
    return manual.get(phrase) or _learned_commands(data).get(phrase.rstrip("。.!！"))


def _learned_commands(data: dict[str, object]) -> dict[str, str]:
    commands = data.get("learned_commands", {})
    if not isinstance(commands, dict) or not all(isinstance(v, str) for v in commands.values()):
        raise AliasError("已记住的命令说法格式无效")
    return commands


def load_learned_commands() -> dict[str, str]:
    return _learned_commands(_load_alias_document(_alias_path(None)))


def delete_learned_command(expression: str) -> bool:
    path = _alias_path(None)
    with _private_alias_writer(path):
        data = _load_alias_document(path)
        commands = _learned_commands(data)
        if commands.pop(normalize_alias_text(expression).rstrip("。.!！"), None) is None:
            return False
        _atomic_write(path, _manual_aliases(data), learned_commands=commands)
        return True


def save_learned_command(expression: str, target: str, *, before_replace: Callable[[], None]) -> None:
    phrase, target = validate_alias(normalize_alias_text(expression).rstrip("。.!！"), target)
    path = _alias_path(None)
    with _private_alias_writer(path):
        data = _load_alias_document(path)
        manual = _manual_aliases(data)
        commands = _learned_commands(data)
        if (any(key.rstrip("。.!！") == phrase for key in manual) or phrase in _learned_app_aliases(data)
                or commands.get(phrase, target) != target):
            raise AliasError("此说法已存在，未覆盖")
        _atomic_write(path, manual, learned_commands={**commands, phrase: target}, before_replace=before_replace)


def _atomic_write(
    path: Path, aliases: dict[str, str], *,
    private_parent: bool = True, learned_apps: dict[str, object] | None = None,
    learned_commands: dict[str, str] | None = None,
    before_replace: Callable[[], None] | None = None,
) -> None:
    document: dict[str, object] = {"version": ALIAS_VERSION, "aliases": dict(sorted(aliases.items()))}
    if private_parent:
        existing = _load_alias_document(path)
        commands = _learned_commands(existing) if learned_commands is None else learned_commands
        manual_phrases = {alias.rstrip("。.!！") for alias in aliases}
        commands = {phrase: target for phrase, target in commands.items() if phrase not in manual_phrases}
        if commands:
            document["learned_commands"] = commands
        previous = existing.get("learned_apps") if learned_apps is None else learned_apps
        if isinstance(previous, dict):
            previous = {alias: value for alias, value in previous.items() if alias not in aliases}
        if previous:
            document["learned_apps"] = previous
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    # 项目内部目录保持受保护；用户指定的既有导出目录不归别名存储管理。
    if private_parent:
        os.chmod(path.parent, 0o700)
    descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        dir=path.parent,
    )
    temp_path = Path(temp_name)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            descriptor = -1
            json.dump(document, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        # 替换的是已设 0600 的文件；调用方可在真正落盘之前再查一次授权。
        if before_replace is not None:
            before_replace()
        os.replace(temp_path, path)
    except (OSError, UnicodeError, TypeError) as exc:
        raise AliasError("语音别名保存失败") from exc
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        if temp_path.exists():
            temp_path.unlink()


def save_alias(
    alias: str,
    target: str,
    *,
    path: Path | None = None,
) -> AliasSaveResult:
    alias, target = validate_alias(alias, target)
    path = _alias_path(path)
    with _private_alias_writer(path):
        aliases = load_aliases(path)
        previous = aliases.get(alias)
        aliases[alias] = target
        _atomic_write(path, aliases)
        return AliasSaveResult(
            alias=alias,
            target=target,
            overwritten=previous is not None and previous != target,
            previous_target=previous,
        )

def save_aliases(
    aliases: Sequence[str],
    target: str,
    *,
    path: Path | None = None,
) -> AliasBatchSaveResult:
    if not 2 <= len(aliases) <= 10:
        raise AliasError("一次语音别名创建必须包含 2–10 条说法")
    normalized_aliases: list[str] = []
    normalized_target = ""
    seen: set[str] = set()
    for alias in aliases:
        if not isinstance(alias, str):
            raise AliasError("语音别名必须是非空文本")
        normalized_alias, normalized_target = validate_alias(alias, target)
        if normalized_alias in seen:
            raise AliasError("一次语音别名创建包含重复说法")
        seen.add(normalized_alias)
        normalized_aliases.append(normalized_alias)

    path = _alias_path(path)
    with _private_alias_writer(path):
        existing = load_aliases(path)
        overwritten = sum(
            alias in existing and existing[alias] != normalized_target
            for alias in normalized_aliases
        )
        for alias in normalized_aliases:
            existing[alias] = normalized_target
        _atomic_write(path, existing)
        return AliasBatchSaveResult(
            aliases=tuple(normalized_aliases),
            target=normalized_target,
            overwritten=overwritten,
        )

def export_alias_config(
    destination: Path,
    *,
    path: Path | None = None,
) -> int:
    path = _alias_path(path)
    aliases = load_alias_config(path) if path.exists() else {}
    _atomic_write(destination, aliases, private_parent=False)
    return len(aliases)


def import_alias_config(
    source: Path,
    *,
    path: Path | None = None,
) -> AliasImportResult:
    incoming = load_alias_config(source)
    path = _alias_path(path)
    with _private_alias_writer(path):
        existing = load_alias_config(path) if path.exists() else {}
        overwritten = sum(
            alias in existing and existing[alias] != target
            for alias, target in incoming.items()
        )
        merged = {**existing, **incoming}
        _atomic_write(path, merged)
        return AliasImportResult(
            imported=len(incoming),
            overwritten=overwritten,
        )
