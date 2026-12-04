import subprocess
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class LauncherTest(unittest.TestCase):
    def test_system_python_reexecutes_in_project_venv(self) -> None:
        """系统 Python 也应以项目环境启动，并且不进入麦克风录音。"""
        system_python = getattr(sys, "_base_executable", sys.executable)
        result = subprocess.run(
            [system_python, str(PROJECT_ROOT / "main.py"), "--version"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "DaSheng 语音智能体 0.1.0")
        self.assertNotIn("ModuleNotFoundError", result.stderr)


if __name__ == "__main__":
    unittest.main()
