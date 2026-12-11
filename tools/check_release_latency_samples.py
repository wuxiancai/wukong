"""只读检查发布延迟或资源样本；不判断发布阈值是否通过。"""

import argparse
import csv
import json
import math
from pathlib import Path
import re
from statistics import median
import sys


BASE_FIELDS = {"metric", "configuration", "sample_id", "outcome"}
RELEASE_GROUP_FIELDS = {"candidate_sha", "machine", "macos_version"}
RESOURCE_FIELDS = BASE_FIELDS | RELEASE_GROUP_FIELDS | {
    "process_scope", "process_count", "checkpoint", "value",
}
RESOURCE_CHECKPOINTS = {
    "idle_cpu_pct": "idle_no_wake",
    "resident_rss_mib": "resident_stable",
    "gui_cold_start_ms": "launch_to_gui_ready_and_first_local_reply",
}


def _matching_rows(rows, metric, configuration, required):
    seen = set()
    for row in rows:
        if None in row or any(row.get(key) is None for key in required):
            raise ValueError("记录列数不符")
        if row["metric"] != metric or row["configuration"] != configuration:
            continue
        sample_id = row["sample_id"].strip()
        if not sample_id or sample_id in seen:
            raise ValueError("空白或重复样本编号")
        seen.add(sample_id)
        if row["outcome"] not in {"ok", "failed"}:
            raise ValueError("结果必须为 ok 或 failed")
        yield row


def _value(raw):
    value = float(raw)
    if not math.isfinite(value) or value < 0:
        raise ValueError("测量值须为有限非负数")
    return value


def _check_release_group(row, identity):
    candidate = row["candidate_sha"].strip().lower()
    machine = row["machine"].strip()
    macos = row["macos_version"].strip()
    if re.fullmatch(r"[0-9a-f]{40}", candidate) is None or not machine or not macos:
        raise ValueError("需要完整候选提交 SHA、设备代号与 macOS 版本")
    group = (candidate, machine, macos)
    if identity is not None and identity != group:
        raise ValueError("不可混用不同候选、设备或系统版本")
    return group


def summarize(rows, metric, configuration, *, check_group=False):
    identity, values, failures = None, [], 0
    required = BASE_FIELDS | {"elapsed_ms"}
    if check_group:
        required |= RELEASE_GROUP_FIELDS
    for row in _matching_rows(rows, metric, configuration, required):
        if check_group:
            identity = _check_release_group(row, identity)
        if row["outcome"] == "failed":
            failures += 1
        else:
            values.append(_value(row["elapsed_ms"]))
    values.sort()
    n = len(values)
    return {
        "n": n, "failed": failures, "sample_gate_met": n >= 100,
        "p50_ms": median(values) if n >= 100 else None,
        "p95_ms": values[math.ceil(n * 0.95) - 1] if n >= 100 else None,
    }


def summarize_resource(rows, metric, configuration):
    identity, process_counts, values = None, [], []
    failures = 0
    for row in _matching_rows(rows, metric, configuration, RESOURCE_FIELDS):
        identity = _check_release_group(row, identity)
        if row["process_scope"] != "app_and_own_children":
            raise ValueError("进程分母须包含桌面 App、引擎及自己的运行中子进程")
        count = int(row["process_count"])
        minimum = 0 if row["outcome"] == "failed" else 2
        if count < minimum:
            raise ValueError("成功样本至少包含 App 与引擎；失败样本记录已观察到的进程")
        if row["checkpoint"] != RESOURCE_CHECKPOINTS[metric]:
            raise ValueError("测量边界不符；不能用引擎就绪或 Whisper 单独替代 GUI 冷启动")
        if row["outcome"] == "failed":
            if row["value"].strip():
                raise ValueError("失败样本测量值须留空")
            failures += 1
        else:
            values.append(_value(row["value"]))
            process_counts.append(count)
    if identity is None:
        raise ValueError("未找到选定口径的资源样本")
    return {
        "metric": metric, "configuration": configuration,
        "candidate_sha": identity[0], "machine": identity[1], "macos_version": identity[2],
        "process_scope": "app_and_own_children", "checkpoint": RESOURCE_CHECKPOINTS[metric],
        "n": len(values), "failed": failures,
        "min_process_count": min(process_counts, default=None),
        "max_process_count": max(process_counts, default=None),
        "median": median(values) if values else None, "max": max(values, default=None),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="普通延迟用 elapsed_ms；资源模式见 docs/release-resource-sampling.md")
    parser.add_argument("--metric", required=True)
    parser.add_argument("--configuration", required=True)
    args = parser.parse_args()
    is_resource = args.metric in RESOURCE_CHECKPOINTS
    required = RESOURCE_FIELDS if is_resource else BASE_FIELDS | {"elapsed_ms"}
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as f:
            rows = csv.DictReader(f)
            fields = rows.fieldnames or []
            if len(fields) != len(set(fields)):
                kind = "资源" if is_resource else "延迟"
                raise ValueError(f"{kind} CSV 表头不能有重复字段")
            if not required <= set(fields):
                raise ValueError("缺少必填字段")
            if is_resource:
                result = summarize_resource(rows, args.metric, args.configuration)
            else:
                provided = RELEASE_GROUP_FIELDS.intersection(fields)
                if provided and provided != RELEASE_GROUP_FIELDS:
                    raise ValueError("延迟分组字段不完整，须同时提供候选提交 SHA、设备代号与 macOS 版本")
                result = summarize(rows, args.metric, args.configuration, check_group=bool(provided))
    except (OSError, ValueError, TypeError) as exc:
        print(f"无法核对样本：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0 if is_resource or result["sample_gate_met"] else 1


if __name__ == "__main__":
    sys.exit(main())
