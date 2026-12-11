from __future__ import annotations

import unittest
from unittest.mock import patch

from audio_input import list_input_devices, resolve_input_device


class AudioInputTest(unittest.TestCase):
    def test_lists_only_input_capable_devices_with_original_indexes(self) -> None:
        devices = [
            {"name": "Output Only", "max_input_channels": 0},
            {"name": "Built-in Microphone", "max_input_channels": 1},
            {"name": "USB Microphone", "max_input_channels": 2},
        ]

        listed = list_input_devices(query_devices=lambda: devices)

        self.assertEqual(
            listed,
            (
                {"index": 1, "name": "Built-in Microphone"},
                {"index": 2, "name": "USB Microphone"},
            ),
        )

    def test_selects_exact_input_device_name_by_casefold(self) -> None:
        devices = [
            {"name": "Built-in Microphone", "max_input_channels": 1},
            {"name": "USB Microphone", "max_input_channels": 1},
        ]

        selection = resolve_input_device(
            "usb microphone",
            query_devices=lambda **_: devices,
        )

        self.assertEqual(selection.name, "USB Microphone")
        self.assertEqual(selection.index, 1)

    def test_missing_or_ambiguous_configured_device_is_rejected(self) -> None:
        for configured, devices, message in (
            (
                "missing",
                [{"name": "Built-in Microphone", "max_input_channels": 1}],
                "找不到",
            ),
            (
                "same",
                [
                    {"name": "Same", "max_input_channels": 1},
                    {"name": "same", "max_input_channels": 1},
                ],
                "多个",
            ),
        ):
            with self.subTest(configured=configured):
                with self.assertRaisesRegex(RuntimeError, message):
                    resolve_input_device(
                        configured,
                        query_devices=lambda **_: devices,
                    )

    def test_unconfigured_device_uses_system_default(self) -> None:
        selection = resolve_input_device(
            None,
            query_devices=lambda **_: {"name": "Default Microphone", "index": 3},
        )

        self.assertEqual(selection.name, "Default Microphone")
        self.assertEqual(selection.index, 3)

    def test_environment_device_name_is_used_when_argument_is_absent(self) -> None:
        devices = [{"name": "Environment Mic", "max_input_channels": 1}]
        with patch.dict("os.environ", {"DASHENG_INPUT_DEVICE": "environment mic"}):
            selection = resolve_input_device(
                query_devices=lambda **_: devices,
            )

        self.assertEqual(selection.name, "Environment Mic")
        self.assertEqual(selection.index, 0)

    def test_device_index_selects_input_device_and_checks_name_match(self) -> None:
        devices = [
            {"name": "Output Only", "max_input_channels": 0},
            {"name": "USB Microphone", "max_input_channels": 1},
        ]
        with patch.dict("os.environ", {"DASHENG_INPUT_DEVICE_INDEX": "1"}):
            selection = resolve_input_device(
                "usb microphone",
                query_devices=lambda **_: devices,
            )
        self.assertEqual(selection.name, "USB Microphone")
        self.assertEqual(selection.index, 1)

        with patch.dict("os.environ", {"DASHENG_INPUT_DEVICE_INDEX": "1"}):
            with self.assertRaisesRegex(RuntimeError, "不一致"):
                resolve_input_device(
                    "Built-in Microphone",
                    query_devices=lambda **_: devices,
                )

    def test_invalid_or_output_device_index_is_rejected(self) -> None:
        devices = [
            {"name": "Output Only", "max_input_channels": 0},
            {"name": "USB Microphone", "max_input_channels": 1},
        ]
        for value in ("0", "2", "not-a-number"):
            with self.subTest(value=value):
                with patch.dict(
                    "os.environ",
                    {"DASHENG_INPUT_DEVICE_INDEX": value},
                ):
                    with self.assertRaises(RuntimeError):
                        resolve_input_device(query_devices=lambda **_: devices)
