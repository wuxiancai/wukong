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
