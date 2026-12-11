"""只读汇总现有本地验收日志中的回合阶段耗时。"""

import argparse
from collections.abc import Iterable
import json
import math
from pathlib import Path
from statistics import median
import sys


STAGES = ("recording_ms", "asr_ms", "reply_ready_ms")


def summarize(lines: Iterable[str]) -> dict:
    samples: dict[str, list[float]] = {name: [] for name in STAGES}
    turns = 0
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError:
            raise ValueError(f"第 {number} 行不是有效的 JSON 事件") from None
        if not isinstance(event, dict):
            raise ValueError(f"第 {number} 行不是 JSON 对象")
        if event.get("type") != "turn_timing":
            continue
        turns += 1
        for name, values in samples.items():
            value = event.get(name)
            if value is None:
                continue
            try:
                valid = type(value) in {int, float} and math.isfinite(value) and value >= 0
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError(f"第 {number} 行的 {name} 不是有效的非负毫秒数")
            values.append(value)

    stages = {}
    for name, values in samples.items():
        values.sort()
        n = len(values)
        stages[name] = {
            "samples": n,
            "missing": turns - n,
            "p50": median(values) if n else None,
            "p95": values[math.ceil(n * 0.95) - 1] if n else None,
        }
    return {"turns": turns, "stages": stages}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="现有 engine-events.jsonl")
    args = parser.parse_args()
    try:
        with args.path.open(encoding="utf-8") as file:
            result = summarize(file)
    except (OSError, UnicodeError):
        print("无法读取本地验收日志", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
