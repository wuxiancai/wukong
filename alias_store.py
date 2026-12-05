"""项目私有语音别名的校验、JSON 持久化和精确解析。"""

from __future__ import annotations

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


def resolve_alias(
    text: str,
    *,
    path: Path = DEFAULT_ALIAS_PATH,
) -> str | None:
    aliases = load_aliases(path)
    return aliases.get(normalize_alias_text(text))


def _atomic_write(path: Path, aliases: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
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
        os.replace(temp_path, path)
        os.chmod(path, 0o600)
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
