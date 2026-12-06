import plistlib
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESOURCES = ROOT / "macos" / "DaShengApp" / "Resources"


def test_distribution_shell_scripts_parse() -> None:
    scripts = [
        ROOT / "scripts" / "build_macos_app.sh",
        ROOT / "scripts" / "verify_macos_app.sh",
        ROOT / "scripts" / "package_local_app.sh",
        ROOT / "scripts" / "notarize_macos_app.sh",
        ROOT / "scripts" / "uninstall_dasheng.sh",
    ]
    subprocess.run(
        ["bash", "-n", *map(str, scripts)],
        check=True,
    )


def test_app_info_contains_required_privacy_descriptions() -> None:
    with (RESOURCES / "Info.plist").open("rb") as stream:
        info = plistlib.load(stream)

    assert info["CFBundleIdentifier"] == "com.dasheng.voice-agent"
    assert info["LSUIElement"] is True
    assert info["LSMinimumSystemVersion"] == "14.0"
    for key in (
        "NSMicrophoneUsageDescription",
        "NSAppleEventsUsageDescription",
        "NSScreenCaptureUsageDescription",
        "NSSpeechRecognitionUsageDescription",
    ):
        assert info[key]


def test_main_entitlements_are_minimal_and_not_sandboxed() -> None:
    with (RESOURCES / "DaSheng.entitlements").open("rb") as stream:
        entitlements = plistlib.load(stream)

    assert entitlements == {
        "com.apple.security.automation.apple-events": True,
        "com.apple.security.device.audio-input": True,
    }
    assert "com.apple.security.app-sandbox" not in entitlements
    assert "com.apple.security.cs.disable-library-validation" not in entitlements


def test_notarization_script_uses_developer_id_and_notarytool() -> None:
    script = (ROOT / "scripts" / "notarize_macos_app.sh").read_text(
        encoding="utf-8"
    )

    assert "DASHENG_CODESIGN_IDENTITY" in script
    assert "DASHENG_NOTARY_PROFILE" in script
    assert "notarytool submit" in script
    assert "stapler staple" in script
    assert "stapler validate" in script


def test_local_package_uses_ascii_install_name() -> None:
    script = (ROOT / "scripts" / "package_local_app.sh").read_text(
        encoding="utf-8"
    )
    install_guide = ROOT / "docs" / "安装大圣（自用版）.md"

    assert "INSTALL.md" in script
    assert install_guide.is_file()
