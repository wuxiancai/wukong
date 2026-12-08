"""单个明确目标的安全废纸篓移动。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import re
import unicodedata

from permissions import PermissionUnavailable, trash_path


PROJECT_ROOT = Path(__file__).resolve().parent
PROTECTED_DIRECTORIES = frozenset(
    {
        Path("/"),
        Path("/Applications"),
        Path("/Library"),
        Path("/System"),
        Path("/Users"),
        Path("/Volumes"),
        Path("/bin"),
        Path("/etc"),
        Path("/private"),
        Path("/sbin"),
        Path("/tmp"),
        Path("/usr"),
        Path("/var"),
    }
)
GLOB_CHARACTERS = frozenset("*?[]{}")
TrashMover = Callable[[str], object]


class TrashTargetError(ValueError):
    pass


@dataclass(frozen=True)
class TrashOutcome:
    success: bool
    message: str


def parse_trash_target(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).strip()
    patterns = (
        r"^(?:把)?\s*(?P<target>.+?)\s*(?:扔进|扔到|扔|移入)\s*(?:废纸篓|垃圾桶)$",
        r"^(?:删掉|删除|清理)\s*(?P<target>.+)$",
        r"^(?:把)?\s*(?P<target>.+?)\s*清空$",
        r"^delete\s+(?P<target>.+)$",
    )
    for pattern in patterns:
        match = re.fullmatch(pattern, normalized, flags=re.IGNORECASE)
        if match:
            target = match.group("target").strip().strip("“”‘’「」『』\"' ")
            if target:
                return target
    raise TrashTargetError("请说出一个明确、完整的文件路径")


def _home_roots(home: Path) -> set[Path]:
    return {
        home,
        home / "Applications",
        home / "Desktop",
        home / "Documents",
        home / "Downloads",
        home / "Library",
        home / "Movies",
        home / "Music",
        home / "Pictures",
        home / "Public",
        PROJECT_ROOT,
    }


def validate_trash_target(raw_target: str, *, home: Path | None = None) -> Path:
    if not raw_target or "\x00" in raw_target:
        raise TrashTargetError("目标路径无效")
    if any(character in raw_target for character in GLOB_CHARACTERS):
        raise TrashTargetError("不支持通配符或批量删除")
    if ".." in Path(raw_target).parts:
        raise TrashTargetError("目标路径不能包含上级目录跳转")

    home_root = (home or Path.home()).expanduser().resolve()
    target = Path(raw_target).expanduser()
    if not target.is_absolute():
        raise TrashTargetError("请使用当前用户主目录内的完整路径")
    if target.is_symlink():
        raise TrashTargetError("不删除符号链接目标")
    if not target.exists():
        raise TrashTargetError("目标不存在")

    resolved = target.resolve(strict=True)
    if not resolved.is_relative_to(home_root):
        raise TrashTargetError("只能删除当前用户主目录内的目标")
    if resolved in PROTECTED_DIRECTORIES or resolved in _home_roots(home_root):
        raise TrashTargetError("不能删除受保护的目录")

    parent = resolved.parent
    while parent != home_root and parent.is_relative_to(home_root):
        if parent.is_symlink():
            raise TrashTargetError("目标路径包含符号链接")
        parent = parent.parent
    return resolved


def trash_target(
    raw_target: str,
    *,
    mover: TrashMover = trash_path,
) -> TrashOutcome:
    try:
        target = validate_trash_target(raw_target)
    except TrashTargetError as exc:
        return TrashOutcome(False, str(exc))
    try:
        mover(str(target))
    except PermissionUnavailable as exc:
        return TrashOutcome(False, exc.message)
    except (OSError, RuntimeError):
        return TrashOutcome(False, "移动到废纸篓失败")
    return TrashOutcome(True, "已将目标移到废纸篓")
