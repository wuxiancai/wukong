#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IDENTITY="${DASHENG_CODESIGN_IDENTITY:-}"
PROFILE="${DASHENG_NOTARY_PROFILE:-}"
APP="${DASHENG_APP_PATH:-$ROOT/.build/macos-app/DaSheng.app}"
DMG="${DASHENG_DMG_PATH:-$ROOT/.build/macos-app/DaSheng.dmg}"

if [ -z "$IDENTITY" ]; then
    echo "DASHENG_CODESIGN_IDENTITY is required" >&2
    exit 2
fi
if [ -z "$PROFILE" ]; then
    echo "DASHENG_NOTARY_PROFILE is required" >&2
    exit 2
fi
if ! security find-identity -v -p codesigning | grep -F "$IDENTITY" >/dev/null; then
    echo "Developer ID identity was not found in Keychain: $IDENTITY" >&2
    exit 3
fi

DASHENG_CODESIGN_IDENTITY="$IDENTITY" \
    "$ROOT/scripts/build_macos_app.sh"

if [ -e "$DMG" ]; then
    echo "Refusing to overwrite existing DMG: $DMG" >&2
    exit 4
fi

hdiutil create \
    -volname DaSheng \
    -srcfolder "$APP" \
    -ov \
    -format UDZO \
    "$DMG"

codesign --force --timestamp --sign "$IDENTITY" "$DMG"
xcrun notarytool submit "$DMG" \
    --keychain-profile "$PROFILE" \
    --wait \
    --output-format json
xcrun stapler staple "$DMG"
xcrun stapler validate "$DMG"
spctl --assess --type open --context context:primary-signature -vv "$DMG"

printf 'Notarized: %s\n' "$DMG"
