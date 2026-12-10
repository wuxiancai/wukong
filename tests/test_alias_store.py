import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from alias_store import (
    AliasError,
    export_alias_config,
    import_alias_config,
    load_alias_config,
    load_aliases,
    resolve_alias,
    save_alias,
    save_aliases,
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

    def test_binds_many_phrases_to_one_target_atomically(self) -> None:
        save_alias("时间", "现在几点", path=self.path)

        result = save_aliases(
            ["收工", "下班", "回家"],
            "打开终端和Safari",
            path=self.path,
        )

        self.assertEqual(result.aliases, ("收工", "下班", "回家"))
        self.assertEqual(result.target, "打开终端和Safari")
        self.assertEqual(result.overwritten, 0)
        self.assertEqual(
            resolve_alias("下班", path=self.path),
            "打开终端和Safari",
        )
        self.assertEqual(load_aliases(self.path)["时间"], "现在几点")

    def test_batch_alias_validation_never_partially_writes(self) -> None:
        save_alias("时间", "现在几点", path=self.path)
        original = self.path.read_bytes()

        for aliases in (
            ["收工", "退出对话"],
            ["收工", "“收工”"],
        ):
            with self.subTest(aliases=aliases):
                with self.assertRaises(AliasError):
                    save_aliases(
                        aliases,
                        "打开终端",
                        path=self.path,
                    )
                self.assertEqual(self.path.read_bytes(), original)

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

    def test_exports_private_round_trip_configuration(self) -> None:
        save_alias("开会", "打开终端", path=self.path)
        exported = Path(self.temp) / "export" / "aliases.json"

        count = export_alias_config(exported, path=self.path)

        self.assertEqual(count, 1)
        self.assertEqual(load_alias_config(exported), {"开会": "打开终端"})
        self.assertEqual(exported.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(exported.stat().st_mode & 0o777, 0o600)

    def test_import_merges_validated_config_and_reports_overwrites(self) -> None:
        save_alias("时间", "现在几点", path=self.path)
        save_alias("日期", "今天几号", path=self.path)
        incoming = Path(self.temp) / "incoming.json"
        incoming.write_text(
            json.dumps(
                {
                    "version": 1,
                    "aliases": {
                        "日期": "现在几点",
                        "音量": "音量调到30%",
                    },
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        result = import_alias_config(incoming, path=self.path)

        self.assertEqual(result.imported, 2)
        self.assertEqual(result.overwritten, 1)
        self.assertEqual(
            load_aliases(self.path),
            {
                "时间": "现在几点",
                "日期": "现在几点",
                "音量": "音量调到30%",
            },
        )

    def test_import_rejects_duplicate_and_incomplete_batches_without_writing(self) -> None:
        save_alias("时间", "现在几点", path=self.path)
        original = self.path.read_bytes()
        incoming = Path(self.temp) / "invalid.json"
        valid_prefix = '{"version":1,"aliases":{"时间":"今天几号",'
        for body in (
            valid_prefix + '"时间":"调高音量"}}',
            valid_prefix + '"「时间」":"调高音量"}}',
            valid_prefix + '"退出对话":"今天几号"}}',
            valid_prefix,
            '{"version":1,"aliases":{"时间":"今天几号"},"aliases":{"音量":"调高音量"}}',
        ):
            with self.subTest(body=body):
                self.path.write_bytes(original)
                incoming.write_text(body, encoding="utf-8")
                with self.assertRaises(AliasError):
                    import_alias_config(incoming, path=self.path)
                self.assertEqual(self.path.read_bytes(), original)
                self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_failed_atomic_replace_leaves_original_file_untouched(self) -> None:
        save_alias("时间", "现在几点", path=self.path)
        original = self.path.read_bytes()
        incoming = Path(self.temp) / "replacement.json"
        incoming.write_text('{"version":1,"aliases":{"时间":"今天几号"}}', encoding="utf-8")
        with patch("alias_store.os.replace", side_effect=OSError("blocked before replace")):
            with self.assertRaisesRegex(AliasError, "保存失败"):
                import_alias_config(incoming, path=self.path)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_invalid_import_does_not_change_existing_config(self) -> None:
        save_alias("时间", "现在几点", path=self.path)
        original = self.path.read_bytes()
        incoming = Path(self.temp) / "invalid.json"
        incoming.write_text(
            json.dumps(
                {
                    "version": 1,
                    "aliases": {
                        "退出对话": "现在几点",
                    },
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(AliasError, "保留词"):
            import_alias_config(incoming, path=self.path)

        self.assertEqual(self.path.read_bytes(), original)


def test_export_does_not_change_existing_destination_directory_permissions(tmp_path):
    import os

    source = tmp_path / "internal" / "aliases.json"
    save_alias("开会", "打开终端", path=source)
    public = tmp_path / "shared"
    public.mkdir()
    public.chmod(0o750)
    unrelated = public / "fixture.txt"
    unrelated.write_text("synthetic")
    destination = public / "aliases.json"

    assert export_alias_config(destination, path=source) == 1
    assert os.stat(public).st_mode & 0o777 == 0o750
    assert os.stat(destination).st_mode & 0o777 == 0o600
    assert unrelated.read_text() == "synthetic"
    assert load_alias_config(destination) == {"开会": "打开终端"}


def test_alias_import_does_not_have_a_post_commit_chmod_failure(tmp_path, monkeypatch):
    import os

    destination = tmp_path / "internal" / "aliases.json"
    source = tmp_path / "incoming" / "aliases.json"
    save_alias("开会", "打开备忘录", path=destination)
    save_alias("开会", "打开终端", path=source)
    chmod = os.chmod

    def forbid_destination_chmod(path, mode):
        if path == destination:
            raise OSError("synthetic chmod failure after rename")
        return chmod(path, mode)

    monkeypatch.setattr(os, "chmod", forbid_destination_chmod)
    result = import_alias_config(source, path=destination)
    assert (result.imported, result.overwritten) == (1, 1)
    assert load_alias_config(destination) == {"开会": "打开终端"}
    assert destination.stat().st_mode & 0o777 == 0o600


if __name__ == "__main__":
    unittest.main()
