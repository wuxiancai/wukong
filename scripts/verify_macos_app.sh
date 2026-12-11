#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="${1:-$ROOT/.build/macos-app/DaSheng.app}"
RESOURCES="$APP/Contents/Resources"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

test -d "$APP"
test -x "$APP/Contents/MacOS/DaSheng"
test -x "$RESOURCES/engine/dasheng-engine"
test -x "$RESOURCES/helpers/dasheng-permissions"
test -d "$RESOURCES/helpers/DaShengBargeIn.app"
test -f "$RESOURCES/HUDOrbSettings.json"
test -f "$RESOURCES/HUDOrbWebView.html"
test -f "$RESOURCES/models/whisper/ggml-small.bin"
test -x "$RESOURCES/whisper/bin/whisper-cli"

PORTAUDIO_DIR="$RESOURCES/engine/_internal/_sounddevice_data/portaudio-binaries"
PORTAUDIO_INFO="$PORTAUDIO_DIR/portaudio-build-info.txt"
PORTAUDIO_LIB="$PORTAUDIO_DIR/libportaudio.dylib"
PORTAUDIO_COMMIT="1240f06f0227ae3d0b4967f41012221c3d7cb6cf"
test -f "$PORTAUDIO_INFO"
test -f "$PORTAUDIO_LIB"
grep -Fqx "commit=$PORTAUDIO_COMMIT" "$PORTAUDIO_INFO"
grep -Fqx "runtime_revision=${PORTAUDIO_COMMIT:0:7}" "$PORTAUDIO_INFO"
portaudio_sha256="$(shasum -a 256 "$PORTAUDIO_LIB" | awk '{print $1}')"
grep -Fqx "sha256=$portaudio_sha256" "$PORTAUDIO_INFO"
portaudio_arches="$(lipo "$PORTAUDIO_LIB" -archs | tr ' ' '\n' | sort | paste -sd, -)"
grep -Fqx "architectures=$portaudio_arches" "$PORTAUDIO_INFO"
strings "$PORTAUDIO_LIB" | grep -F "revision ${PORTAUDIO_COMMIT:0:7}" >/dev/null

plutil -lint "$APP/Contents/Info.plist"
codesign --verify --deep --strict --verbose=2 "$APP"

entitlements="$(codesign -d --entitlements :- "$APP" 2>/dev/null)"
if printf '%s' "$entitlements" | grep -q "disable-library-validation"; then
    echo "Unexpected disable-library-validation entitlement" >&2
    exit 1
fi

absolute_homebrew="$(
    find "$APP/Contents" -type f -print0 |
    while IFS= read -r -d '' file; do
        if file "$file" | grep -q "Mach-O"; then
            otool -L "$file"
        fi
    done |
    grep "/opt/homebrew" || true
)"
if [ -n "$absolute_homebrew" ]; then
    echo "$absolute_homebrew" >&2
    exit 1
fi

wait_for_engine_event() {
    local expected="$1"
    local deadline=$((SECONDS + 20))
    while (( SECONDS < deadline )); do
        if [ -f "$TMP/engine.jsonl" ] \
            && grep -Fq "$expected" "$TMP/engine.jsonl"; then
            return 0
        fi
        sleep 0.1
    done
    cat "$TMP/engine.jsonl" >&2 2>/dev/null || true
    echo "Timed out waiting for engine event: $expected" >&2
    return 1
}

{
    printf '%s\n' '{"id":"c1","type":"submit_text","text":"现在几点"}'
    wait_for_engine_event '"type":"transcript","text":"现在几点"'
    wait_for_engine_event '"type":"assistant_reply"'
    printf '%s\n' '{"id":"c2","type":"shutdown"}'
} | DASHENG_ENGINE_DISABLE_SPEECH=1 \
    DASHENG_RESOURCE_ROOT="$RESOURCES" \
    DASHENG_DATA_ROOT="$TMP/data" \
    "$RESOURCES/engine/dasheng-engine" >"$TMP/engine.jsonl"

grep -q '"type":"engine_ready"' "$TMP/engine.jsonl"
grep -q '"type":"transcript","text":"现在几点"' "$TMP/engine.jsonl"
grep -q '"type":"assistant_reply"' "$TMP/engine.jsonl"

/usr/bin/say -v Tingting -o "$TMP/asr.aiff" \
    "你好，我是大圣，现在测试中文语音转写。"
/usr/bin/afconvert \
    -f WAVE \
    -d LEI16@16000 \
    -c 1 \
    "$TMP/asr.aiff" \
    "$TMP/asr.wav"
"$RESOURCES/whisper/bin/whisper-cli" \
    -m "$RESOURCES/models/whisper/ggml-small.bin" \
    -f "$TMP/asr.wav" \
    -l zh \
    -nt \
    -otxt \
    -of "$TMP/transcript" \
    -np >/dev/null
test -s "$TMP/transcript.txt"

printf 'Verified: %s\n' "$APP"
