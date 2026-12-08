from __future__ import annotations

import queue
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

import app_engine
import main


class FakeInputStream:
    callback = None
    last_kwargs: dict[str, object] = {}

    def __init__(self, **kwargs: object) -> None:
        FakeInputStream.last_kwargs = dict(kwargs)
        FakeInputStream.callback = kwargs["callback"]

    def __enter__(self) -> "FakeInputStream":
        samples = np.zeros((main.SAMPLE_RATE * 180, main.CHANNELS), dtype=np.int16)
        samples[0, 0] = 111
        samples[-1, 0] = 222
        assert callable(FakeInputStream.callback)
        FakeInputStream.callback(samples, len(samples), None, None)
        return self

    def __exit__(self, *args: object) -> None:
        return None


def assert_180_second_wav(test: unittest.TestCase, path: Path) -> None:
    with wave.open(str(path), "rb") as wav_file:
        test.assertEqual(wav_file.getframerate(), main.SAMPLE_RATE)
        test.assertEqual(wav_file.getnchannels(), main.CHANNELS)
        test.assertEqual(wav_file.getsampwidth(), 2)
        test.assertEqual(wav_file.getnframes(), main.SAMPLE_RATE * 180)
        frames = wav_file.readframes(wav_file.getnframes())
    samples = np.frombuffer(frames, dtype=np.int16)
    test.assertEqual(int(samples[0]), 111)
    test.assertEqual(int(samples[-1]), 222)


class LongDictationRecordingTest(unittest.TestCase):
    def test_terminal_recorder_keeps_all_180_seconds_and_last_sample(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "long.wav"
            with (
                patch.object(
                    main.sd,
                    "query_devices",
                    return_value={"name": "测试麦克风", "index": 3},
                ),
                patch.object(main.sd, "InputStream", FakeInputStream),
                patch("builtins.input", side_effect=["", ""]),
                patch("builtins.print"),
            ):
                main.record_audio(output)

            assert_180_second_wav(self, output)
            self.assertEqual(FakeInputStream.last_kwargs["device"], 3)

    def test_app_recorder_keeps_all_180_seconds_and_last_sample(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "app-long.wav"
            engine = app_engine.HeadlessEngine(speech_enabled=False)
            engine.running = True
            engine.commands.put(app_engine.parse_command(
                '{"type":"start_recording"}'
            ))
            engine.commands.put(app_engine.parse_command(
                '{"type":"stop_recording"}'
            ))
            with (
                patch.object(
                    app_engine.permissions,
                    "runtime_safety_state",
                    return_value=app_engine.permissions.RuntimeSafetyState(
                        screen_locked=False,
                        secure_input=False,
                    ),
                ),
                patch.object(app_engine.main, "ensure_microphone_available"),
                patch.object(
                    app_engine.main.sd,
                    "query_devices",
                    return_value={"name": "测试麦克风", "index": 4},
                ),
                patch.object(app_engine.main.sd, "InputStream", FakeInputStream),
                patch.object(app_engine, "microphone_level", return_value=0.0),
                patch.object(
                    app_engine,
                    "microphone_spectrum",
                    return_value=(0.0, 0.0, 0.0),
                ),
                patch.object(app_engine, "emit_event"),
            ):
                engine._record_audio(output)

            assert_180_second_wav(self, output)
            self.assertEqual(FakeInputStream.last_kwargs["device"], 4)


if __name__ == "__main__":
    unittest.main()
