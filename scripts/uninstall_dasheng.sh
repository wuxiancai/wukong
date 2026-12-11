#!/bin/bash
set -euo pipefail

APPLY=0
RESET_PERMISSIONS=0
for argument in "$@"; do
    case "$argument" in
        --yes)
            APPLY=1
            ;;
        --reset-permissions)
            RESET_PERMISSIONS=1
            ;;
        *)
            echo "Unknown option: $argument" >&2
            exit 2
            ;;
    esac
done

paths=(
    "$HOME/Library/Application Support/DaSheng"
    "$HOME/Library/Preferences/com.dasheng.voice-agent.plist"
    "$HOME/Library/Saved Application State/com.dasheng.voice-agent.savedState"
    "$HOME/Library/Logs/DaSheng"
)

printf 'DaSheng uninstall targets:\n'
for path in "${paths[@]}"; do
    if [ -e "$path" ]; then
        printf '  remove %s\n' "$path"
    fi
done

if [ "$APPLY" -ne 1 ]; then
    printf '\nDry run only. Re-run with --yes to remove these files.\n'
    exit 0
fi

for path in "${paths[@]}"; do
    if [ -e "$path" ]; then
        /bin/rm -rf "$path"
    fi
done

if [ "$RESET_PERMISSIONS" -eq 1 ]; then
    tccutil reset Microphone com.dasheng.voice-agent || true
    tccutil reset Accessibility com.dasheng.voice-agent || true
    tccutil reset ScreenCapture com.dasheng.voice-agent || true
    tccutil reset AppleEvents com.dasheng.voice-agent || true
    tccutil reset SpeechRecognition com.dasheng.voice-agent || true
fi

printf 'DaSheng local data removed.\n'
