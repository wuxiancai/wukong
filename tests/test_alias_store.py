import json
import tempfile
import unittest
from pathlib import Path

from alias_store import (
    AliasError,
    load_aliases,
    resolve_alias,
    save_alias,
    validate_alias,
)


class AliasStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(self.temp) / ".dasheng" / "aliases.json"

    def test_saves_private_json_and_resolves_exact_alias(self) -> None:
        result = save_alias("“开会”", "打开终端", path=self.path)

        self.assertEqual(result.alias, "开会")
        self.assertEqual(result.target, "打开终端")
        self.assertFalse(result.overwritten)
        self.assertEqual(resolve_alias("开会", path=self.path), "打开终端")
        self.assertIsNone(resolve_alias("开 会", path=self.path))
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 1)

    def test_overwrites_existing_alias_and_reports_previous_target(self) -> None:
        save_alias("测试", "现在几点", path=self.path)

        result = save_alias("测试", "今天几号", path=self.path)

        self.assertTrue(result.overwritten)
        self.assertEqual(result.previous_target, "现在几点")
        self.assertEqual(load_aliases(self.path)["测试"], "今天几号")

    def test_preserves_unrelated_aliases(self) -> None:
        save_alias("时间", "现在几点", path=self.path)
        save_alias("日期", "今天几号", path=self.path)

        self.assertEqual(
            load_aliases(self.path),
            {"时间": "现在几点", "日期": "今天几号"},
        )

    def test_rejects_invalid_or_protected_aliases(self) -> None:
        cases = [
            ("短", "现在几点"),
            ("退出对话", "现在几点"),
            ("测试", "测试"),
            ("测试", "有\n换行"),
        ]
        for alias, target in cases:
            with self.subTest(alias=alias, target=target):
                with self.assertRaises(AliasError):
                    validate_alias(alias, target)

    def test_invalid_json_does_not_silently_reset_aliases(self) -> None:
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{broken", encoding="utf-8")

        with self.assertRaisesRegex(AliasError, "无法读取"):
            load_aliases(self.path)


if __name__ == "__main__":
    unittest.main()
