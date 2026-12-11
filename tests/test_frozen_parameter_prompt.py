from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "render_frozen_parameter_prompt.py"
SPEC = importlib.util.spec_from_file_location("render_frozen_parameter_prompt", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
prompt_renderer = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = prompt_renderer
SPEC.loader.exec_module(prompt_renderer)


class FrozenParameterPromptTests(unittest.TestCase):
    def test_prompt_keeps_draft_reference_separate_from_frozen_value(self) -> None:
        row = prompt_renderer.load_parameter("F-24")
        body = prompt_renderer.render(row)
        self.assertIn("冻结值=部分：不明确则结束本次确认，未执行；需继续时重新发起", body)
        self.assertNotIn("30 秒", row["冻结值"])
        self.assertIn("未关闭项=只剩正式词表、时限与签署", body)
        self.assertIn("草案参考值=30 秒（临时交互值/非冻结值/待签字）", body)
        self.assertIn("草案参考值不转为冻结值", body)
        for section in prompt_renderer.SECTION_LABELS:
            self.assertIn(section, body)


if __name__ == "__main__":
    unittest.main()
