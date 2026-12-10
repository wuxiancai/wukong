"""可逆步骤快照与逆序恢复。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping
from uuid import uuid4

from fastpath import apply_appearance_mode, read_output_audio_state, restore_output_audio_state
from permissions import set_window_frame


@dataclass(frozen=True)
class UndoRecord:
    label: str
    snapshots: tuple[Mapping[str, object], ...]
    hud_token: str = field(default_factory=lambda: uuid4().hex, compare=False, repr=False)


@dataclass(frozen=True)
class UndoResult:
    success: bool
    message: str
    restored: tuple[str, ...] = ()
    safety_block_reason: str | None = None


def _restore_volume(snapshot: Mapping[str, object]) -> None:
    volume = snapshot.get("volume")
    muted = snapshot.get("muted")
    if not isinstance(volume, int) or not isinstance(muted, bool):
        raise RuntimeError("音量撤销快照无效")
    restore_output_audio_state(volume, muted)
    actual_volume, actual_muted = read_output_audio_state()
    if actual_volume != volume or actual_muted != muted:
        raise RuntimeError("音量恢复校验失败")


def _restore_window(snapshot: Mapping[str, object]) -> None:
    pid, window_id = snapshot.get("pid"), snapshot.get("window_id")
    if type(pid) is not int or pid <= 0 or type(window_id) is not int or window_id <= 0:
        raise RuntimeError("无法确认原窗口，未恢复窗口位置")
    frame = {key: snapshot.get(key) for key in ("x", "y", "width", "height")}
    if not all(type(value) is int for value in frame.values()):
        raise RuntimeError("窗口撤销快照无效")
    restored = set_window_frame(pid=pid, window_id=window_id, **frame)
    actual = restored.get("window")
    if restored.get("pid") != pid or not isinstance(actual, dict) or any(
        actual.get(key) != value for key, value in frame.items()
    ):
        raise RuntimeError("窗口恢复校验失败")


def _restore_snapshot(snapshot: Mapping[str, object]) -> None:
    kind = snapshot.get("kind")
    if kind == "volume":
        _restore_volume(snapshot)
        return
    if kind == "window":
        _restore_window(snapshot)
        return
    if kind == "appearance":
        mode = snapshot.get("mode")
        if mode not in ("dark", "light"):
            raise RuntimeError("外观撤销快照无效")
        apply_appearance_mode(mode)
        return
    raise RuntimeError("不支持撤销该步骤")


def undo_last(
    record: UndoRecord | None,
    *,
    before_restore: Callable[[], str | None] | None = None,
) -> UndoResult:
    if record is None or not record.snapshots:
        return UndoResult(False, "还没有可撤销的智能体动作")

    restored: list[str] = []
    snapshots = list(reversed(record.snapshots))
    for position, snapshot in enumerate(snapshots, start=1):
        kind = snapshot.get("kind")
        last_error: RuntimeError | None = None
        # 窗口恢复可能已执行但回执未收到；不在未知的桌面状态下自动再移动。
        for _ in range(1 if kind == "window" else 2):
            if before_restore is not None and (reason := before_restore()) is not None:
                completed_text = "、".join(restored) or "无"
                return UndoResult(
                    False,
                    f"撤销已暂停：安全状态不允许继续。已恢复：{completed_text}；其余未确认恢复。",
                    tuple(restored),
                    reason,
                )
            try:
                _restore_snapshot(snapshot)
                last_error = None
                break
            except (RuntimeError, OSError) as exc:
                last_error = exc if isinstance(exc, RuntimeError) else RuntimeError("撤销失败")
        label = "外观" if kind == "appearance" else ("音量" if kind == "volume" else "窗口")
        if last_error is not None:
            completed_text = "、".join(restored) or "无"
            return UndoResult(
                False,
                (
                    f"撤销已停止：恢复第 {position} 个{label}状态失败。"
                    f"已完成：{completed_text}。"
                    f"原因：{last_error}"
                    + ("。请检查目标窗口后再决定是否重试" if kind == "window" else "")
                ),
                tuple(restored),
            )
        restored.append(label)

    return UndoResult(
        True,
        f"已按逆序恢复 {len(restored)} 个动作：{'、'.join(restored)}",
        tuple(restored),
    )
