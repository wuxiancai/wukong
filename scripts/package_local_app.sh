#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/.build/macos-app/DaSheng.app"
OUT="$ROOT/.build/local-dist"
STAGE="$OUT/DaSheng-local"
ZIP="$OUT/DaSheng-local.zip"
CHECKSUM="$ZIP.sha256"

if [ ! -d "$APP" ]; then
    "$ROOT/scripts/build_macos_app.sh"
fi

mkdir -p "$OUT"
if [ -e "$STAGE" ]; then
    mv "$STAGE" "$STAGE.previous.$(date +%Y%m%d%H%M%S)"
fi
mkdir -p "$STAGE"

ditto "$APP" "$STAGE/DaSheng.app"
cp "$ROOT/docs/安装大圣（自用版）.md" "$STAGE/INSTALL.md"
if [ -e "$ZIP" ]; then
    mv "$ZIP" "$ZIP.previous.$(date +%Y%m%d%H%M%S)"
fi
ditto -c -k --sequesterRsrc --keepParent "$STAGE" "$ZIP"
shasum -a 256 "$ZIP" >"$CHECKSUM"

printf 'Local package: %s\n' "$ZIP"
printf 'Checksum: %s\n' "$CHECKSUM"
