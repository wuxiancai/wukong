"""只读检查一组延迟记录的有效样本数；不判断发布阈值是否通过。"""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys


def summarize(rows, metric, configuration):
    seen, values = set(), []
    failures = 0
    required = {"metric", "configuration", "sample_id", "outcome", "elapsed_ms"}
    for row in rows:
        if None in row or any(row.get(key) is None for key in required):
            raise ValueError("记录列数不符")
        if row["metric"] != metric or row["configuration"] != configuration:
            continue
        sample_id = row["sample_id"].strip()
        if not sample_id or sample_id in seen:
            raise ValueError("空白或重复样本编号")
        seen.add(sample_id)
        outcome = row["outcome"]
        if outcome == "failed":
            failures += 1
        elif outcome == "ok":
            value = float(row["elapsed_ms"])
            if not math.isfinite(value) or value < 0:
                raise ValueError("耗时须为有限非负毫秒数")
            values.append(value)
        else:
            raise ValueError("结果必须为 ok 或 failed")
    values.sort()
    n = len(values)
    return {
        "n": n, "failed": failures, "sample_gate_met": n >= 100,
        "p50_ms": median(values) if n >= 100 else None,
        "p95_ms": values[math.ceil(n * 0.95) - 1] if n >= 100 else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="字段：metric,configuration,sample_id,outcome,elapsed_ms")
    parser.add_argument("--metric", required=True)
    parser.add_argument("--configuration", required=True)
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as f:
            rows = csv.DictReader(f)
            if not {"metric", "configuration", "sample_id", "outcome", "elapsed_ms"} <= set(rows.fieldnames or ()):
                raise ValueError("缺少必填字段")
            result = summarize(rows, args.metric, args.configuration)
    except (OSError, ValueError, TypeError) as exc:
        print(f"无法核对样本：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0 if result["sample_gate_met"] else 1


if __name__ == "__main__":
    sys.exit(main())
