from __future__ import annotations

import io
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

import main
from alias_store import AliasImportResult


class AliasConfigCliTest(TestCase):
    def test_export_cli_uses_given_path_and_reports_count(self) -> None:
        output = io.StringIO()
        with (
            patch.object(main, "export_alias_config", return_value=2) as export,
            patch.object(
                sys,
                "argv",
                ["main.py", "--export-aliases", "/tmp/aliases.json"],
            ),
            patch("sys.stdout", output),
        ):
            main.main()

        export.assert_called_once_with(Path("/tmp/aliases.json"))
        self.assertIn("已导出语音别名：2 条", output.getvalue())

    def test_import_cli_reports_imported_and_overwritten_counts(self) -> None:
        output = io.StringIO()
        with (
            patch.object(
                main,
                "import_alias_config",
                return_value=AliasImportResult(3, 1),
            ) as import_config,
            patch.object(
                sys,
                "argv",
                ["main.py", "--import-aliases", "/tmp/aliases.json"],
            ),
            patch("sys.stdout", output),
        ):
            main.main()

        import_config.assert_called_once_with(Path("/tmp/aliases.json"))
        self.assertIn("已导入语音别名：3 条，覆盖 1 条", output.getvalue())


def test_cli_can_list_and_forget_exactly_one_learned_alias_without_leaking_path(monkeypatch, tmp_path, capsys):
    import alias_store

    database = tmp_path / "voice-aliases.json"
    monkeypatch.setattr(alias_store, "DEFAULT_ALIAS_PATH", database)
    monkeypatch.delenv("DASHENG_RESOURCE_ROOT", raising=False)
    asset = alias_store.LearnedAppAlias("TextEdit", Path("/System/Applications/TextEdit.app"), "com.apple.TextEdit")
    alias_store.save_alias("我的终端", "打开终端", path=database)
    alias_store.save_learned_app_alias("打开文本编辑机", asset, path=database)
    alias_store.save_learned_app_alias("打开文字编辑机", asset, path=database)
    monkeypatch.setattr(main, "ensure_transcription_ready", lambda *_: (_ for _ in ()).throw(AssertionError("no recording")))
    monkeypatch.setattr(sys, "argv", ["main.py", "--list-learned-app-aliases"])
    main.main()
    listing = capsys.readouterr().out
    assert "打开文本编辑机" in listing and "打开文字编辑机" in listing
    assert str(asset.path) not in listing and asset.bundle_id not in listing and "我的终端" not in listing
    monkeypatch.setattr(sys, "argv", ["main.py", "--forget-learned-app-alias", "打开文本编辑机"])
    main.main()
    assert "已忘记" in capsys.readouterr().out
    assert alias_store.load_learned_app_aliases(database) == {"打开文字编辑机": asset}
    assert alias_store.load_aliases(database) == {"我的终端": "打开终端"}
