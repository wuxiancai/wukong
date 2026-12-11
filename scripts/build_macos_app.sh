#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="$ROOT/.build/macos-app"
PYENV="$ROOT/.build/app-build-venv"
APP="$BUILD/DaSheng.app"
CONTENTS="$APP/Contents"
RESOURCES="$CONTENTS/Resources"
PYTHON_BIN="/opt/homebrew/opt/python@3.12/bin/python3.12"
SIGN_IDENTITY="$("$ROOT/scripts/resolve_codesign_identity.sh")"
if [ "$SIGN_IDENTITY" = "-" ]; then
    TIMESTAMP_ARG=(--timestamp=none)
else
    TIMESTAMP_ARG=(--timestamp)
fi

if [ ! -x "$PYENV/bin/python" ]; then
    "$PYTHON_BIN" -m venv "$PYENV"
fi
if [ ! -x "$PYENV/bin/pyinstaller" ]; then
    "$PYENV/bin/python" -m pip install \
        --disable-pip-version-check \
        -r "$ROOT/requirements.txt" \
        pyinstaller==6.16.0
fi

"$ROOT/scripts/build_fixed_portaudio.sh"
PORTAUDIO_BUILD_INFO="$("$PYENV/bin/python" -c 'from pathlib import Path; import _sounddevice_data; print(Path(_sounddevice_data.__file__).parent / "portaudio-binaries" / "portaudio-build-info.txt")')"
test -f "$PORTAUDIO_BUILD_INFO"

rm -rf "$BUILD" || true
mkdir -p "$CONTENTS/MacOS" "$RESOURCES"

make -C "$ROOT" build-permissions build-barge-in

"$PYENV/bin/pyinstaller" \
    --noconfirm \
    --clean \
    --onedir \
    --name dasheng-engine \
    --paths "$ROOT" \
    --collect-data zhconv \
    --add-data "$PORTAUDIO_BUILD_INFO:_sounddevice_data/portaudio-binaries" \
    --distpath "$BUILD/pyinstaller-dist" \
    --workpath "$BUILD/pyinstaller-work" \
    --specpath "$BUILD/pyinstaller-spec" \
    "$ROOT/app_engine.py"

swift build -c release \
    --package-path "$ROOT/macos/DaShengApp"

install -m 755 \
    "$ROOT/macos/DaShengApp/.build/release/DaShengApp" \
    "$CONTENTS/MacOS/DaSheng"
install -m 644 \
    "$ROOT/macos/DaShengApp/Resources/Info.plist" \
    "$CONTENTS/Info.plist"
install -m 444 \
    "$ROOT/macos/DaShengApp/Resources/HUDOrbSettings.json" \
    "$RESOURCES/HUDOrbSettings.json"
install -m 444 \
    "$ROOT/macos/DaShengApp/Resources/HUDOrbWebView.html" \
    "$RESOURCES/HUDOrbWebView.html"

cp -R "$BUILD/pyinstaller-dist/dasheng-engine" "$RESOURCES/engine"
mkdir -p "$RESOURCES/models/whisper"
install -m 444 \
    "$ROOT/models/whisper/ggml-small.bin" \
    "$RESOURCES/models/whisper/ggml-small.bin"

mkdir -p "$RESOURCES/helpers"
install -m 755 \
    "$ROOT/.build/dasheng-permissions" \
    "$RESOURCES/helpers/dasheng-permissions"
cp -R \
    "$ROOT/.build/DaShengBargeIn.app" \
    "$RESOURCES/helpers/DaShengBargeIn.app"

mkdir -p "$RESOURCES/whisper/bin" "$RESOURCES/whisper/lib"
install -m 755 /opt/homebrew/bin/whisper-cli "$RESOURCES/whisper/bin/whisper-cli"
install -m 755 \
    /opt/homebrew/opt/whisper.cpp/lib/libwhisper.1.9.6.dylib \
    "$RESOURCES/whisper/lib/libwhisper.1.dylib"
install -m 755 \
    /opt/homebrew/opt/ggml/lib/libggml.1.1.1.dylib \
    "$RESOURCES/whisper/lib/libggml.1.dylib"
install -m 755 \
    /opt/homebrew/opt/ggml/lib/libggml-base.1.1.1.dylib \
    "$RESOURCES/whisper/lib/libggml-base.1.dylib"
install -m 755 \
    /opt/homebrew/opt/libomp/lib/libomp.dylib \
    "$RESOURCES/whisper/lib/libomp.dylib"

install_name_tool \
    -change /opt/homebrew/opt/ggml/lib/libggml.1.dylib \
    @executable_path/../lib/libggml.1.dylib \
    -change /opt/homebrew/opt/ggml/lib/libggml-base.1.dylib \
    @executable_path/../lib/libggml-base.1.dylib \
    "$RESOURCES/whisper/bin/whisper-cli"
install_name_tool \
    -id @rpath/libwhisper.1.dylib \
    -change /opt/homebrew/opt/ggml/lib/libggml.1.dylib \
    @loader_path/libggml.1.dylib \
    -change /opt/homebrew/opt/ggml/lib/libggml-base.1.dylib \
    @loader_path/libggml-base.1.dylib \
    "$RESOURCES/whisper/lib/libwhisper.1.dylib"
install_name_tool \
    -id @rpath/libggml.1.dylib \
    -change @rpath/libggml-base.1.dylib \
    @loader_path/libggml-base.1.dylib \
    "$RESOURCES/whisper/lib/libggml.1.dylib"
install_name_tool \
    -id @rpath/libggml-base.1.dylib \
    -change /opt/homebrew/opt/libomp/lib/libomp.dylib \
    @loader_path/libomp.dylib \
    "$RESOURCES/whisper/lib/libggml-base.1.dylib"
install_name_tool \
    -id @rpath/libomp.dylib \
    "$RESOURCES/whisper/lib/libomp.dylib"

sign_macho() {
    local target="$1"
    local entitlements="${2:-}"
    if file "$target" | grep -q "Mach-O"; then
        if [ -n "$entitlements" ]; then
            codesign --force --options runtime "${TIMESTAMP_ARG[@]}" \
                --entitlements "$entitlements" --sign "$SIGN_IDENTITY" "$target"
        else
            codesign --force --options runtime "${TIMESTAMP_ARG[@]}" \
                --sign "$SIGN_IDENTITY" "$target"
        fi
    fi
}

while IFS= read -r -d '' file; do
    sign_macho "$file"
done < <(find "$RESOURCES/engine" -type f -print0)

PORTAUDIO_DIR="$RESOURCES/engine/_internal/_sounddevice_data/portaudio-binaries"
PORTAUDIO_LIB="$PORTAUDIO_DIR/libportaudio.dylib"
PORTAUDIO_INFO="$PORTAUDIO_DIR/portaudio-build-info.txt"
PORTAUDIO_SHA256="$(shasum -a 256 "$PORTAUDIO_LIB" | awk '{print $1}')"
PORTAUDIO_ARCHES="$(lipo "$PORTAUDIO_LIB" -archs | tr ' ' '\n' | sort | paste -sd, -)"
awk -F= -v sha256="$PORTAUDIO_SHA256" -v arches="$PORTAUDIO_ARCHES" \
    '$1 == "sha256" { print "sha256=" sha256; next }
     $1 == "architectures" { print "architectures=" arches; next }
     { print }' "$PORTAUDIO_INFO" > "$PORTAUDIO_INFO.tmp"
mv "$PORTAUDIO_INFO.tmp" "$PORTAUDIO_INFO"

sign_macho \
    "$RESOURCES/engine/dasheng-engine" \
    "$ROOT/macos/DaShengApp/Resources/DaSheng.entitlements"
sign_macho \
    "$RESOURCES/helpers/dasheng-permissions" \
    "$ROOT/macos/DaShengApp/Resources/DaSheng.entitlements"
sign_macho \
    "$RESOURCES/helpers/DaShengBargeIn.app/Contents/MacOS/dasheng-barge-in" \
    "$ROOT/macos/DaShengApp/Resources/BargeIn.entitlements"
codesign --force --options runtime "${TIMESTAMP_ARG[@]}" \
    --entitlements "$ROOT/macos/DaShengApp/Resources/BargeIn.entitlements" \
    --sign "$SIGN_IDENTITY" "$RESOURCES/helpers/DaShengBargeIn.app"

for file in \
    "$RESOURCES/whisper/bin/whisper-cli" \
    "$RESOURCES/whisper/lib/libwhisper.1.dylib" \
    "$RESOURCES/whisper/lib/libggml.1.dylib" \
    "$RESOURCES/whisper/lib/libggml-base.1.dylib" \
    "$RESOURCES/whisper/lib/libomp.dylib"; do
    sign_macho "$file"
done

sign_macho \
    "$CONTENTS/MacOS/DaSheng" \
    "$ROOT/macos/DaShengApp/Resources/DaSheng.entitlements"
codesign --force --options runtime "${TIMESTAMP_ARG[@]}" \
    --entitlements "$ROOT/macos/DaShengApp/Resources/DaSheng.entitlements" \
    --sign "$SIGN_IDENTITY" "$APP"

codesign --verify --deep --strict --verbose=2 "$APP"

printf 'Signed with: %s\n' "$SIGN_IDENTITY"
printf 'Built: %s\n' "$APP"
