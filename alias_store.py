"""项目私有语音别名的校验、JSON 持久化和精确解析。"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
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


def load_aliases(path: Path = DEFAULT_ALIAS_PATH) -> dict[str, str]:
    if not path.exists():
        return {}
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
    aliases: dict[str, str] = {}
    for alias, target in data["aliases"].items():
        if isinstance(alias, str) and isinstance(target, str):
            aliases[alias] = target
    return aliases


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
    path: Path = DEFAULT_ALIAS_PATH,
) -> str | None:
    aliases = load_aliases(path)
    return aliases.get(normalize_alias_text(text))


def _atomic_write(path: Path, aliases: dict[str, str], *, private_parent: bool = True) -> None:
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
            json.dump(
                {
                    "version": ALIAS_VERSION,
                    "aliases": dict(sorted(aliases.items())),
                },
                stream,
                ensure_ascii=False,
                indent=2,
            )
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        # 替换的是已设 0600 的文件，不在提交后再做可能失败的改权。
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
    path: Path = DEFAULT_ALIAS_PATH,
) -> AliasSaveResult:
    alias, target = validate_alias(alias, target)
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
    path: Path = DEFAULT_ALIAS_PATH,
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
    path: Path = DEFAULT_ALIAS_PATH,
) -> int:
    aliases = load_alias_config(path) if path.exists() else {}
    _atomic_write(destination, aliases, private_parent=False)
    return len(aliases)


def import_alias_config(
    source: Path,
    *,
    path: Path = DEFAULT_ALIAS_PATH,
) -> AliasImportResult:
    incoming = load_alias_config(source)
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
