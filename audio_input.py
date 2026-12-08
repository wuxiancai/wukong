"""系统输入设备的精确名称解析。"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import os
from typing import Any


DeviceQuery = Callable[..., Any]


@dataclass(frozen=True)
class InputDeviceSelection:
    index: int | None
    name: str


def _entries(raw: object) -> list[Mapping[str, object]]:
    if isinstance(raw, Mapping):
        return [raw]
    if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
        return [
            item
            for item in raw
            if isinstance(item, Mapping)
        ]
    return []


def list_input_devices(
    *,
    query_devices: DeviceQuery | None = None,
) -> tuple[dict[str, object], ...]:
    if query_devices is None:
        import sounddevice as sd

        query_devices = sd.query_devices
    devices = _entries(query_devices())
    listed: list[dict[str, object]] = []
    for index, device in enumerate(devices):
        name = device.get("name")
        channels = device.get("max_input_channels", 1)
        if not isinstance(name, str) or not name.strip():
            continue
        if not isinstance(channels, int) or isinstance(channels, bool) or channels < 1:
            continue
        listed.append({"index": index, "name": name.strip()})
    return tuple(listed)


def _default_input(query_devices: DeviceQuery) -> InputDeviceSelection:
    raw = query_devices(kind="input")
    name = raw.get("name") if isinstance(raw, Mapping) else None
    index = raw.get("index") if isinstance(raw, Mapping) else None
    if not isinstance(name, str) or not name.strip():
        raise RuntimeError("无法读取系统默认麦克风")
    return InputDeviceSelection(
        index=index if isinstance(index, int) and not isinstance(index, bool) else None,
        name=name.strip(),
    )


def resolve_input_device(
    configured: str | None = None,
    *,
    query_devices: DeviceQuery | None = None,
) -> InputDeviceSelection:
    if query_devices is None:
        import sounddevice as sd

        query_devices = sd.query_devices
    requested = configured
    if requested is None:
        requested = os.environ.get("DASHENG_INPUT_DEVICE")
    if requested is None or not requested.strip():
        return _default_input(query_devices)

    wanted = requested.strip().casefold()
    devices = _entries(query_devices())
    matches = [
        (index, device)
        for index, device in enumerate(devices)
        if str(device.get("name", "")).strip().casefold() == wanted
        and (
            "max_input_channels" not in device
            or (
                isinstance(device.get("max_input_channels"), int)
                and device["max_input_channels"] > 0
            )
        )
    ]
    if not matches:
        raise RuntimeError(f"找不到输入设备：{requested.strip()}")
    if len(matches) > 1:
        raise RuntimeError(f"找到多个同名输入设备：{requested.strip()}")
    index, device = matches[0]
    return InputDeviceSelection(index=index, name=str(device["name"]).strip())
