import unittest
from unittest.mock import call, patch

from undo import UndoRecord, undo_last


class UndoTest(unittest.TestCase):
    def test_undo_without_snapshots_is_explicit(self) -> None:
        result = undo_last(None)

        self.assertFalse(result.success)
        self.assertIn("还没有可撤销", result.message)

    def test_restores_volume_and_verifies(self) -> None:
        record = UndoRecord(
            label="测试",
            snapshots=(
                {"kind": "volume", "volume": 40, "muted": False},
            ),
        )

        with (
            patch("undo.restore_output_audio_state") as restore,
            patch(
                "undo.read_output_audio_state",
                return_value=(40, False),
            ),
        ):
            result = undo_last(record)

        self.assertTrue(result.success)
        restore.assert_called_once_with(40, False)
        self.assertEqual(result.restored, ("音量",))

    def test_window_undo_without_identity_does_not_move_another_window(self) -> None:
        snapshot = {
            "kind": "window", "pid": 123, "x": 10, "y": 20, "width": 800, "height": 600,
        }
        with patch("undo.set_window_frame") as restore:
            result = undo_last(UndoRecord("测试", (snapshot,)))
        restore.assert_not_called()
        self.assertFalse(result.success)
        self.assertIn("无法确认原窗口", result.message)

    def test_restores_window_frame_and_verifies(self) -> None:
        snapshot = {
            "kind": "window",
            "pid": 123,
            "window_id": 225,
            "x": 10,
            "y": 20,
            "width": 800,
            "height": 600,
        }

        with patch("undo.set_window_frame", return_value={
            "pid": 123, "window": {"x": 10, "y": 20, "width": 800, "height": 600},
        }) as restore:
            result = undo_last(UndoRecord("测试", (snapshot,)))

        self.assertTrue(result.success)
        restore.assert_called_once_with(
            pid=123,
            window_id=225,
            x=10,
            y=20,
            width=800,
            height=600,
        )

    def test_restores_in_reverse_order(self) -> None:
        calls: list[str] = []

        def restore_volume(volume: int, muted: bool) -> None:
            calls.append(f"volume:{volume}")

        def restore_window(**kwargs: int) -> dict[str, object]:
            calls.append(f"window:{kwargs['x']}")
            return {"pid": kwargs["pid"], "window": dict(kwargs)}

        record = UndoRecord(
            "测试",
            (
                {"kind": "window", "pid": 1, "window_id": 9, "x": 1, "y": 2, "width": 300, "height": 300},
                {"kind": "volume", "volume": 30, "muted": False},
            ),
        )
        with (
            patch("undo.restore_output_audio_state", side_effect=restore_volume),
            patch("undo.read_output_audio_state", return_value=(30, False)),
            patch("undo.set_window_frame", side_effect=restore_window),
        ):
            result = undo_last(record)

        self.assertTrue(result.success)
        self.assertEqual(calls, ["volume:30", "window:1"])

    def test_unconfirmed_window_undo_is_not_repeated(self) -> None:
        record = UndoRecord("测试", (
            {"kind": "volume", "volume": 40, "muted": False},
            {"kind": "window", "pid": 123, "window_id": 225, "x": 10, "y": 20, "width": 800, "height": 600},
            {"kind": "volume", "volume": 30, "muted": False},
        ))
        for failure in ("interrupted_receipt", "frame_mismatch"):
            with (
                self.subTest(failure=failure),
                patch("undo.restore_output_audio_state") as volume,
                patch("undo.read_output_audio_state", return_value=(30, False)),
                patch("undo.set_window_frame", return_value={
                    "pid": 123, "window": {"x": 999, "y": 20, "width": 800, "height": 600},
                }, side_effect=RuntimeError("窗口恢复回执中断") if failure == "interrupted_receipt" else None) as window,
            ):
                result = undo_last(record)
                self.assertFalse(result.success)
                self.assertEqual(result.restored, ("音量",))
                volume.assert_called_once_with(30, False)
                window.assert_called_once()
                self.assertIn("请检查目标窗口", result.message)

    def test_restores_appearance_with_other_actions_in_reverse_order(self) -> None:
        calls = []
        record = UndoRecord("测试", (
            {"kind": "volume", "volume": 30, "muted": False},
            {"kind": "appearance", "mode": "light"},
        ))
        with (
            patch("fastpath.read_system_appearance", side_effect=["dark", "light"]),
            patch("fastpath.set_system_appearance", side_effect=lambda mode: calls.append(mode)),
            patch("undo.restore_output_audio_state", side_effect=lambda *_: calls.append("volume")),
            patch("undo.read_output_audio_state", return_value=(30, False)),
        ):
            result = undo_last(record)
        self.assertTrue(result.success)
        self.assertEqual(calls, ["light", "volume"])
        self.assertEqual(result.restored, ("外观", "音量"))

    def test_appearance_readback_failure_stops_remaining_undo(self) -> None:
        record = UndoRecord("测试", (
            {"kind": "volume", "volume": 30, "muted": False},
            {"kind": "appearance", "mode": "light"},
        ))
        with (
            patch("fastpath.read_system_appearance", return_value="dark"),
            patch("fastpath.set_system_appearance") as change,
            patch("undo.restore_output_audio_state") as volume,
        ):
            result = undo_last(record)
        self.assertFalse(result.success)
        self.assertIn("恢复第 1 个外观状态失败", result.message)
        self.assertEqual(change.call_count, 2)
        volume.assert_not_called()

    def test_failed_restore_retries_once_and_stops(self) -> None:
        record = UndoRecord(
            "测试",
            ({"kind": "volume", "volume": 40, "muted": False},),
        )
        with patch(
            "undo.restore_output_audio_state",
            side_effect=RuntimeError("failed"),
        ) as restore:
            result = undo_last(record)

        self.assertFalse(result.success)
        self.assertEqual(restore.call_count, 2)
        self.assertIn("撤销已停止", result.message)

    def test_unsupported_snapshot_fails_explicitly(self) -> None:
        result = undo_last(
            UndoRecord("测试", ({"kind": "web_search"},))
        )

        self.assertFalse(result.success)
        self.assertIn("不支持撤销", result.message)


if __name__ == "__main__":
    unittest.main()
