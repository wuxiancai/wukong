"""Only manage this runtime's leased, temporary speech artifacts."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
import fcntl
from functools import lru_cache
import os
from pathlib import Path
import re
import stat
from uuid import uuid4


ROOT_NAME = "dasheng-audio-v1"
LEASE_MARKER = b"DaSheng recording workspace v1\n"
_DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_RECORDING = "recording.wav"
_ARTIFACTS = {_RECORDING, "transcript.txt"}
_LEASE = ".lease"
_active_recording: ContextVar[tuple[Path, int] | None] = ContextVar("active_recording", default=None)


def _plain_owned_file(info: os.stat_result) -> bool:
    return stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1


def _owns_directory(info: os.stat_result, *, private: bool) -> bool:
    mode = stat.S_IMODE(info.st_mode)
    return info.st_uid == os.geteuid() and (mode == 0o700 if private else not mode & 0o022)


@contextmanager
def _open_root(parent: Path, *, create: bool = False) -> Iterator[int]:
    # Never resolve or sweep existing recording/project directories.
    parent_fd = os.open(parent, _DIRECTORY)
    try:
        if not _owns_directory(os.fstat(parent_fd), private=False):
            raise PermissionError("录音临时目录的父目录不可安全使用")
        if create:
            try:
                os.mkdir(ROOT_NAME, 0o700, dir_fd=parent_fd)
            except FileExistsError:
                pass
        directory = os.open(ROOT_NAME, _DIRECTORY, dir_fd=parent_fd)
        try:
            if not _owns_directory(os.fstat(directory), private=True):
                raise PermissionError("录音临时目录不是本机当前用户的私有目录")
            yield directory
        finally:
            os.close(directory)
    finally:
        os.close(parent_fd)


def _reclaim_one(root: int, name: str) -> None:
    if re.fullmatch(r"take-[0-9a-f]{32}", name) is None:
        return
    try:
        directory = os.open(name, _DIRECTORY, dir_fd=root)
        try:
            directory_info = os.fstat(directory)
            if not _owns_directory(directory_info, private=True):
                return
            # A marker by itself is not a lease: independently acquire its exclusive lock.
            lease = os.open(_LEASE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            try:
                lease_info = os.fstat(lease)
                if not _plain_owned_file(lease_info) or stat.S_IMODE(lease_info.st_mode) != 0o600:
                    return
                fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
                if os.read(lease, len(LEASE_MARKER) + 1) != LEASE_MARKER:
                    return
                members = set(os.listdir(directory))
                if not {_LEASE} <= members <= (_ARTIFACTS | {_LEASE}):
                    return
                if not os.path.samestat(directory_info, os.stat(name, dir_fd=root, follow_symlinks=False)):
                    return
                if not os.path.samestat(lease_info, os.stat(_LEASE, dir_fd=directory, follow_symlinks=False)):
                    return
                artifacts = members & _ARTIFACTS
                # 先检查所有文件；任意一项归属不明，整个回合都留原状。
                for item in artifacts:
                    if not _plain_owned_file(os.stat(item, dir_fd=directory, follow_symlinks=False)):
                        return
                for item in artifacts:
                    os.unlink(item, dir_fd=directory)
                os.unlink(_LEASE, dir_fd=directory)
                os.rmdir(name, dir_fd=root)
            finally:
                os.close(lease)
        finally:
            os.close(directory)
    except OSError:
        # Active lease, races, unreadable or unexpected paths are never forced.
        return


def recover_abandoned_recordings(parent: Path) -> None:
    """Make one pass over the current version namespace; never walk siblings."""
    try:
        with _open_root(parent) as root:
            for name in os.listdir(root):
                _reclaim_one(root, name)
    except OSError:
        return


@lru_cache(maxsize=16)
def _first_use(parent: Path) -> None:
    recover_abandoned_recordings(parent)


@contextmanager
def recording_workspace(parent: Path) -> Iterator[Path]:
    _first_use(parent)
    with _open_root(parent, create=True) as root:
        name = f"take-{uuid4().hex}"
        os.mkdir(name, 0o700, dir_fd=root)
        directory = os.open(name, _DIRECTORY, dir_fd=root)
        try:
            lease = os.open(_LEASE, os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600, dir_fd=directory)
            try:
                fcntl.flock(lease, fcntl.LOCK_EX)
                if os.write(lease, LEASE_MARKER) != len(LEASE_MARKER):
                    raise OSError("录音临时文件的所有权标记写入失败")
                # Write the ownership marker before letting any microphone input reach disk.
                os.fsync(lease)
                path = parent / ROOT_NAME / name / _RECORDING
                token = _active_recording.set((path, lease))
                try:
                    yield path
                finally:
                    _active_recording.reset(token)
            finally:
                os.close(lease)
        finally:
            os.close(directory)
            # Reopen the lease separately. A surviving Whisper child may still hold it.
            _reclaim_one(root, name)


def whisper_recording_lease(audio_path: Path) -> dict[str, tuple[int, ...]]:
    active = _active_recording.get()
    if active is None or audio_path != active[0]:
        return {}
    return {"pass_fds": (active[1],)}
