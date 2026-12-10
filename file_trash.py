"""单个明确目标的安全废纸篓移动。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import re
import stat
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
class TrashIdentity:
    device: int
    inode: int
    created: int | float


@dataclass(frozen=True)
class TrashOutcome:
    success: bool
    message: str


def parse_trash_target(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).strip()
    patterns = (
        r"^(?:把)?\s*(?P<target>.+?)\s*(?:扔进|扔到|扔|移入)\s*(?:废纸篓|垃圾桶)$",
        r"^(?:删掉|删除|清理)\s*(?P<target>.+)$",
        r"^delete\s+(?P<target>.+)$",
    )
    for pattern in patterns:
        match = re.fullmatch(pattern, normalized, flags=re.IGNORECASE)
        if match:
            target = match.group("target").strip().strip("“”‘’「」『』\"' ")
            if target:
                return target
    if re.fullmatch(r"(?:把)?\s*.+?\s*清空", normalized):
        raise TrashTargetError("不支持清空目录内容；可明确指定一个目标移到废纸篓")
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
    # resolve 会折叠链接，必须先按输入路径从外到内检查。
    if any(parent.is_symlink() for parent in reversed(target.parents)):
        raise TrashTargetError("目标路径包含符号链接")
    if target.is_symlink():
        raise TrashTargetError("不删除符号链接目标")
    if not target.exists():
        raise TrashTargetError("目标不存在")

    resolved = target.resolve(strict=True)
    if not resolved.is_relative_to(home_root):
        raise TrashTargetError("只能删除当前用户主目录内的目标")
    if resolved in PROTECTED_DIRECTORIES or resolved in _home_roots(home_root):
        raise TrashTargetError("不能删除受保护的目录")

    return resolved


def identify_trash_target(raw_target: str) -> tuple[Path, TrashIdentity]:
    """Record/recheck the object behind a validated path without reading its contents."""
    try:
        target = validate_trash_target(raw_target)
        info = target.lstat()
    except (OSError, RuntimeError) as exc:
        raise TrashTargetError("无法核对废纸篓目标，未移动任何文件") from exc
    if stat.S_ISLNK(info.st_mode):
        raise TrashTargetError("不删除符号链接目标")
    if info.st_ino <= 0:
        raise TrashTargetError("无法核对废纸篓目标，未移动任何文件")
    # Creation time distinguishes a reused inode on macOS; use a conservative
    # metadata-change fallback on filesystems without a creation timestamp.
    created = getattr(info, "st_birthtime_ns", getattr(info, "st_birthtime", info.st_ctime_ns))
    return target, TrashIdentity(info.st_dev, info.st_ino, created)


def trash_target(
    raw_target: str,
    *,
    expected_identity: TrashIdentity | None = None,
    mover: TrashMover = trash_path,
) -> TrashOutcome:
    try:
        target, identity = identify_trash_target(raw_target)
    except TrashTargetError as exc:
        return TrashOutcome(False, str(exc))
    if expected_identity is None or expected_identity != identity:
        return TrashOutcome(False, "目标身份已变化或无法核对，未移动任何文件；请重新发起")
    # This recheck is immediately before dispatch; FileManager.trashItem still
    # operates by path and is not atomic with the identity check.
    try:
        mover(str(target))
    except PermissionUnavailable as exc:
        return TrashOutcome(False, exc.message)
    except (OSError, RuntimeError):
        return TrashOutcome(False, "移动到废纸篓失败")
    return TrashOutcome(True, "已将目标移到废纸篓")
