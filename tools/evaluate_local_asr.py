"""离线评测显式提供的标注 WAV；只输出聚合数字。"""

import argparse
from collections import Counter
from collections.abc import Callable
import json
from pathlib import Path
import re
import sys
import unicodedata
import wave

from zhconv import convert


COHORTS = {"quiet", "office55", "cafe65", "mixed"}
TOKENS = re.compile(r"[a-z0-9]+|[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U000323af]")


def _tokens(text: str) -> list[str]:
    # 冻结阈值独立于分词规则；这里沿用中文按字、英文按词的评测口径。
    return TOKENS.findall(convert(unicodedata.normalize("NFKC", text).casefold(), "zh-cn"))


def _distance(reference: list[str], hypothesis: list[str]) -> int:
    previous = list(range(len(hypothesis) + 1))
    for index, expected in enumerate(reference, 1):
        row = [index]
        for pos, actual in enumerate(hypothesis, 1):
            row.append(min(previous[pos] + 1, row[-1] + 1,
                           previous[pos - 1] + (actual != expected)))
        previous = row
    return previous[-1]


def evaluate_manifest(manifest: Path, transcribe: Callable[[Path], str]) -> dict:
    rows = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("评测清单必须是非空 JSON 数组")

    cases = []
    for index, row in enumerate(rows, 1):
        if (not isinstance(row, dict) or not isinstance(row.get("cohort"), str)
                or row["cohort"] not in COHORTS or not isinstance(row.get("wav"), str)
                or Path(row["wav"]).suffix.lower() != ".wav"
                or not isinstance(row.get("reference"), str)
                or not (reference := _tokens(row["reference"]))):
            raise ValueError(f"评测清单第 {index} 项缺少有效的 cohort、wav 或 reference")
        cases.append((manifest.parent / row["wav"], row["cohort"], reference))

    cohorts: dict[str, Counter] = {}
    for wav_path, cohort, reference in cases:
        counts = cohorts.setdefault(cohort, Counter())
        counts["samples"] += 1
        try:
            hypothesis = _tokens(transcribe(wav_path))
        except (OSError, RuntimeError, wave.Error, EOFError, UnicodeError):
            counts["failed"] += 1
            continue
        counts["tokens"] += len(reference)
        counts["errors"] += _distance(reference, hypothesis)

    return {"metric": "zh_char_en_word_error_rate", "cohorts": {
        cohort: {"samples": c["samples"], "failed": c["failed"], "tokens": c["tokens"],
                 "errors": c["errors"], "error_rate": c["errors"] / c["tokens"] if not c["failed"] else None}
        for cohort, c in sorted(cohorts.items())
    }}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="含 wav、reference、cohort 的 JSON 清单")
    args = parser.parse_args()

    from main import transcribe_audio

    try:
        summary = evaluate_manifest(args.manifest, transcribe_audio)
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("无法读取评测清单或 JSON 格式错误", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False))
    return int(any(row["failed"] for row in summary["cohorts"].values()))


if __name__ == "__main__":
    sys.exit(main())
