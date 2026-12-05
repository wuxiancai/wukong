import unittest

import numpy as np

from streaming_asr import StreamingTranscript, WhisperChunkedBackend


class WhisperChunkedBackendTest(unittest.TestCase):
    def test_emits_partial_after_chunk_and_final_for_remainder(self) -> None:
        calls: list[int] = []

        def transcribe(samples: np.ndarray) -> str:
            calls.append(len(samples))
            return "打开" if len(calls) == 1 else "打开终端"

        backend = WhisperChunkedBackend(
            transcribe,
            sample_rate=10,
            chunk_seconds=1.0,
            overlap_seconds=0.2,
        )
        backend.start()

        self.assertIsNone(backend.feed(np.zeros(5, dtype=np.float32)))
        partial = backend.feed(np.ones(5, dtype=np.float32))
        final = backend.finish()

        self.assertEqual(partial, StreamingTranscript("打开"))
        self.assertEqual(final, StreamingTranscript("打开终端", final=True))
        self.assertEqual(calls[0], 10)

    def test_requires_start_before_feed(self) -> None:
        backend = WhisperChunkedBackend(
            lambda samples: "",
            sample_rate=10,
            chunk_seconds=1.0,
            overlap_seconds=0.1,
        )

        with self.assertRaisesRegex(RuntimeError, "尚未启动"):
            backend.feed(np.zeros(1, dtype=np.float32))

    def test_rejects_invalid_overlap(self) -> None:
        with self.assertRaisesRegex(ValueError, "重叠"):
            WhisperChunkedBackend(
                lambda samples: "",
                chunk_seconds=1.0,
                overlap_seconds=1.0,
            )


if __name__ == "__main__":
    unittest.main()
