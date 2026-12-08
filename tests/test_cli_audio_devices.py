from __future__ import annotations

import io
import json
import sys
from unittest import TestCase
from unittest.mock import patch

import main


class AudioDeviceCliTest(TestCase):
    def test_list_input_devices_prints_json_without_starting_recording(self) -> None:
        output = io.StringIO()
        devices = (
            {"index": 1, "name": "Built-in Microphone"},
            {"index": 2, "name": "USB Microphone"},
        )
        with (
            patch.object(main, "list_input_devices", return_value=devices) as listed,
            patch.object(main, "record_audio") as record,
            patch.object(main, "run_conversation") as conversation,
            patch.object(sys, "argv", ["main.py", "--list-input-devices"]),
            patch("sys.stdout", output),
        ):
            main.main()

        listed.assert_called_once_with()
        record.assert_not_called()
        conversation.assert_not_called()
        self.assertEqual(
            json.loads(output.getvalue().splitlines()[-1]),
            [
                {"index": 1, "name": "Built-in Microphone"},
                {"index": 2, "name": "USB Microphone"},
            ],
        )
