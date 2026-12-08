from __future__ import annotations

import unittest
from unittest.mock import patch

from audio_input import resolve_input_device


class AudioInputTest(unittest.TestCase):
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
