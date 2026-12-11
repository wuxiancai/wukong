#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SECURITY_BIN="${DASHENG_SECURITY:-/usr/bin/security}"
CONFIG="${DASHENG_SIGNING_CONFIG:-$ROOT/.signing/codesign-identity}"
EXPLICIT="${DASHENG_CODESIGN_IDENTITY:-}"

if ! LISTING="$("$SECURITY_BIN" find-identity -v -p codesigning 2>/dev/null)"; then
    echo "Unable to query code signing identities" >&2
    exit 1
fi

has_identity() {
    printf '%s\n' "$LISTING" | grep -Fq -- "$1"
}

if [ -n "$EXPLICIT" ]; then
    if [ "$EXPLICIT" = "-" ] || [ "$EXPLICIT" = "adhoc" ]; then
        printf '%s\n' "-"
        exit 0
    fi
    if has_identity "$EXPLICIT"; then
        printf '%s\n' "$EXPLICIT"
        exit 0
    fi
    printf 'Code signing identity not found: %s\n' "$EXPLICIT" >&2
    exit 1
fi

if [ -f "$CONFIG" ]; then
    STORED="$(tr -d '[:space:]' <"$CONFIG")"
    if [ -n "$STORED" ] && has_identity "$STORED"; then
        printf '%s\n' "$STORED"
        exit 0
    fi
fi

IDENTITY="$(
    printf '%s\n' "$LISTING" |
        awk '/"Apple Development:/ && match($0, /[0-9A-Fa-f]{40}/) {
            print substr($0, RSTART, RLENGTH)
            exit
        }'
)"

if [ -z "$IDENTITY" ]; then
    echo "No Apple Development identity found; falling back to ad-hoc signing" >&2
    printf '%s\n' "-"
    exit 0
fi

mkdir -p "$(dirname "$CONFIG")"
umask 077
printf '%s\n' "$IDENTITY" >"$CONFIG"
chmod 600 "$CONFIG"
printf '%s\n' "$IDENTITY"
