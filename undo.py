"""可逆步骤快照与逆序恢复。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping

from fastpath import apply_appearance_mode, read_output_audio_state, restore_output_audio_state
from permissions import frontmost_window_info, set_window_frame


@dataclass(frozen=True)
class UndoRecord:
    label: str
    snapshots: tuple[Mapping[str, object], ...]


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
    values = {
        name: snapshot.get(name)
        for name in ("pid", "x", "y", "width", "height")
    }
    if not all(isinstance(value, int) for value in values.values()):
        raise RuntimeError("窗口撤销快照无效")
    set_window_frame(
        pid=int(values["pid"]),
        x=int(values["x"]),
        y=int(values["y"]),
        width=int(values["width"]),
        height=int(values["height"]),
    )
    info = frontmost_window_info(pid=int(values["pid"]))
    windows = info.get("windows")
    if not isinstance(windows, list) or not windows or not isinstance(windows[0], dict):
        raise RuntimeError("窗口恢复校验失败")
    actual = windows[0]
    try:
        actual_values = {
            name: int(actual.get(name))
            for name in ("x", "y", "width", "height")
        }
    except (TypeError, ValueError) as exc:
        raise RuntimeError("窗口恢复校验失败") from exc
    for name in ("x", "y", "width", "height"):
        if actual_values[name] != values[name]:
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
        last_error: RuntimeError | None = None
        for _ in range(2):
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
        kind = snapshot.get("kind")
        label = "外观" if kind == "appearance" else ("音量" if kind == "volume" else "窗口")
        if last_error is not None:
            completed_text = "、".join(restored) or "无"
            return UndoResult(
                False,
                (
                    f"撤销已停止：恢复第 {position} 个{label}状态失败。"
                    f"已完成：{completed_text}。"
                    f"原因：{last_error}"
                ),
                tuple(restored),
            )
        restored.append(label)

    return UndoResult(
        True,
        f"已按逆序恢复 {len(restored)} 个动作：{'、'.join(restored)}",
        tuple(restored),
    )
