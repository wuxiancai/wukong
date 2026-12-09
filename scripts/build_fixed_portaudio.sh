#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOURCE="$ROOT/.build/portaudio-fixed-src"
BUILD="$ROOT/.build/portaudio-fixed-build"
COMMIT="1240f06f0227ae3d0b4967f41012221c3d7cb6cf"
LIBRARY="$BUILD/lib/.libs/libportaudio.2.dylib"
BUILD_INFO="$BUILD/portaudio-build-info.txt"

if [ ! -d "$SOURCE/.git" ]; then
    mkdir -p "$SOURCE"
    git -C "$SOURCE" init
    git -C "$SOURCE" remote add origin https://github.com/PortAudio/portaudio.git
fi

origin="$(git -C "$SOURCE" remote get-url origin)"
if [ "$origin" != "https://github.com/PortAudio/portaudio.git" ]; then
    echo "Unexpected PortAudio source: $origin" >&2
    exit 1
fi

if ! git -C "$SOURCE" cat-file -e "$COMMIT^{commit}" 2>/dev/null; then
    git -C "$SOURCE" fetch --depth 1 origin "$COMMIT"
fi
git -C "$SOURCE" checkout --force --detach "$COMMIT"
test "$(git -C "$SOURCE" rev-parse HEAD)" = "$COMMIT"
printf '#define PA_GIT_REVISION %s\n' "${COMMIT:0:7}" \
    > "$SOURCE/src/common/pa_gitrevision.h"

library_sha256=""
if [ -f "$LIBRARY" ] && [ -f "$BUILD_INFO" ] \
    && grep -Fqx "commit=$COMMIT" "$BUILD_INFO" \
    && grep -Fqx "runtime_revision=${COMMIT:0:7}" "$BUILD_INFO"; then
    library_sha256="$(shasum -a 256 "$LIBRARY" | awk '{print $1}')"
    if ! grep -Fqx "sha256=$library_sha256" "$BUILD_INFO"; then
        library_sha256=""
    fi
    if [ -n "$library_sha256" ] \
        && ! lipo "$LIBRARY" -verify_arch arm64 x86_64 >/dev/null 2>&1; then
        library_sha256=""
    fi
    if [ -n "$library_sha256" ] \
        && ! strings "$LIBRARY" | grep -F "revision ${COMMIT:0:7}" >/dev/null; then
        library_sha256=""
    fi
fi

if [ -z "$library_sha256" ]; then
    rm -rf "$BUILD"
    mkdir -p "$BUILD"
    (
        cd "$BUILD"
        CC=clang \
        CFLAGS="-arch arm64 -arch x86_64 -DPA_GIT_REVISION=${COMMIT:0:7}" \
        LDFLAGS="-arch arm64 -arch x86_64" \
            "$SOURCE/configure" \
                --prefix="$BUILD/install" \
                --disable-static \
                --enable-shared
        make -j"$(sysctl -n hw.ncpu)" lib/libportaudio.la
    )
    test -f "$LIBRARY"
    lipo "$LIBRARY" -verify_arch arm64 x86_64
    install_name_tool -id @rpath/libportaudio.dylib "$LIBRARY"
    strings "$LIBRARY" | grep -F "revision ${COMMIT:0:7}" >/dev/null
    library_sha256="$(shasum -a 256 "$LIBRARY" | awk '{print $1}')"
    {
        printf 'commit=%s\n' "$COMMIT"
        printf 'sha256=%s\n' "$library_sha256"
        printf 'runtime_revision=%s\n' "${COMMIT:0:7}"
        printf 'architectures=arm64,x86_64\n'
    } > "$BUILD_INFO"
fi

installed=0
for environment in "$ROOT/.venv" "$ROOT/.build/app-build-venv"; do
    python="$environment/bin/python"
    if [ ! -x "$python" ]; then
        continue
    fi

    data_dir="$("$python" -c 'from pathlib import Path; import _sounddevice_data; print(Path(_sounddevice_data.__file__).parent / "portaudio-binaries")')"
    test -f "$data_dir/libportaudio.dylib"

    install -m 755 "$LIBRARY" "$data_dir/libportaudio.dylib.tmp.$$"
    mv "$data_dir/libportaudio.dylib.tmp.$$" "$data_dir/libportaudio.dylib"
    printf 'commit=%s\nbuild_sha256=%s\nsha256=%s\nruntime_revision=%s\nbuild_architectures=arm64,x86_64\narchitectures=arm64,x86_64\n' \
        "$COMMIT" "$library_sha256" \
        "$library_sha256" \
        "${COMMIT:0:7}" \
        > "$data_dir/portaudio-build-info.txt.tmp.$$"
    mv "$data_dir/portaudio-build-info.txt.tmp.$$" \
        "$data_dir/portaudio-build-info.txt"
    installed=$((installed + 1))
    printf 'Installed PortAudio %s in %s\n' "$COMMIT" "$environment"
done

if [ "$installed" -eq 0 ]; then
    echo "No Python environment with sounddevice was found" >&2
    exit 1
fi

printf 'PortAudio commit: %s\nSHA-256: %s\n' "$COMMIT" "$library_sha256"
