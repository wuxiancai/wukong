#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$ROOT/scripts/owner_prompt.swift"
TASK_ID=""
NODE_ID=""
TITLE=""
BODY_FILE=""
EVIDENCE_DIR=""

while (($#)); do
    key="$1"
    shift
    if (($# == 0)); then
        echo "缺少 $key 的参数值" >&2
        exit 2
    fi
    value="$1"
    shift
    case "$key" in
        --task-id) TASK_ID="$value" ;;
        --node-id) NODE_ID="$value" ;;
        --title) TITLE="$value" ;;
        --body-file) BODY_FILE="$value" ;;
        --evidence-dir) EVIDENCE_DIR="$value" ;;
        *) echo "未知参数：$key" >&2; exit 2 ;;
    esac
done

for name in TASK_ID NODE_ID TITLE BODY_FILE EVIDENCE_DIR; do
    if [[ -z "${!name}" ]]; then
        echo "缺少必需参数：$name" >&2
        exit 2
    fi
done

if [[ ! -r "$BODY_FILE" ]]; then
    echo "弹窗正文文件不可读：$BODY_FILE" >&2
    exit 2
fi
if [[ "$EVIDENCE_DIR" != evidence/"$TASK_ID"/* || "$EVIDENCE_DIR" == *"/../"* ]]; then
    echo "证据目录必须位于 evidence/$TASK_ID/ 下" >&2
    exit 2
fi

python3 - "$ROOT" "$EVIDENCE_DIR" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
target = (root / sys.argv[2]).resolve()
evidence_root = (root / "evidence").resolve()
if target != evidence_root and evidence_root not in target.parents:
    raise SystemExit("证据目录越出了项目 evidence/ 目录")
PY

mkdir -p "$ROOT/$EVIDENCE_DIR"
python3 - "$ROOT" "$EVIDENCE_DIR" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
evidence_root = (root / "evidence").resolve()
target = (root / sys.argv[2]).resolve()
for directory in (evidence_root, *reversed(target.parents)):
    if directory == evidence_root or evidence_root in directory.parents:
        if directory.exists():
            directory.chmod(0o700)
target.chmod(0o700)
PY
printf '%s\n' "弹窗标题：$TITLE" "条目：$TASK_ID / $NODE_ID" "正文：" >&2
cat "$BODY_FILE" >&2

exec swift "$SCRIPT" \
    --task-id "$TASK_ID" \
    --node-id "$NODE_ID" \
    --title "$TITLE" \
    --body-file "$BODY_FILE" \
    --evidence-dir "$ROOT/$EVIDENCE_DIR"
