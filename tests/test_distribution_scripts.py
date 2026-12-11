import plistlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESOURCES = ROOT / "macos" / "DaShengApp" / "Resources"
RESOLVE_SIGNING_IDENTITY = ROOT / "scripts" / "resolve_codesign_identity.sh"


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


def write_fake_security(path: Path, output: str) -> Path:
    path.write_text(
        "#!/bin/bash\nprintf '%s\\n' " + shlex_quote(output),
        encoding="utf-8",
    )
    path.chmod(0o755)
    return path


def shlex_quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"


def run_identity_resolver(
    tmp_path: Path,
    security_listing: str,
    *,
    explicit_identity: str | None = None,
    config_path: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    security = write_fake_security(
        tmp_path / "security",
        security_listing,
    )
    config = config_path or tmp_path / "codesign-identity"
    env = {
        "DASHENG_SECURITY": str(security),
        "DASHENG_SIGNING_CONFIG": str(config),
        "PATH": "/usr/bin:/bin",
    }
    if explicit_identity is not None:
        env["DASHENG_CODESIGN_IDENTITY"] = explicit_identity
    return subprocess.run(
        [str(RESOLVE_SIGNING_IDENTITY)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_signing_identity_resolver_persists_first_apple_development_identity(
    tmp_path: Path,
) -> None:
    first_identity = "C42DE378377CC52771C812F6C2BA699261C9F56A"
    second_identity = "5B3BEEEB8D74C143F82930CEB4BF53BEA3F2213D"
    config = tmp_path / "codesign-identity"
    listing = "\n".join(
        [
            f'  1) {first_identity} "Apple Development: first"',
            f'  2) {second_identity} "Apple Development: second"',
        ]
    )

    result = run_identity_resolver(tmp_path, listing, config_path=config)
    reused = run_identity_resolver(
        tmp_path,
        "\n".join(
            [
                f'  1) {second_identity} "Apple Development: second"',
                f'  2) {first_identity} "Apple Development: first"',
            ]
        ),
        config_path=config,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == first_identity
    assert config.read_text(encoding="utf-8").strip() == first_identity
    assert reused.returncode == 0
    assert reused.stdout.strip() == first_identity


def test_signing_identity_resolver_supports_explicit_adhoc(
    tmp_path: Path,
) -> None:
    config = tmp_path / "codesign-identity"

    result = run_identity_resolver(
        tmp_path,
        '  1) C42DE378377CC52771C812F6C2BA699261C9F56A "Apple Development: first"',
        explicit_identity="adhoc",
        config_path=config,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "-"
    assert not config.exists()


def test_signing_identity_resolver_rejects_missing_explicit_identity(
    tmp_path: Path,
) -> None:
    result = run_identity_resolver(
        tmp_path,
        "  0 valid identities found",
        explicit_identity="C42DE378377CC52771C812F6C2BA699261C9F56A",
    )

    assert result.returncode != 0
    assert "not found" in result.stderr


def test_signing_identity_resolver_falls_back_to_adhoc_without_development_identity(
    tmp_path: Path,
) -> None:
    config = tmp_path / "codesign-identity"

    result = run_identity_resolver(
        tmp_path,
        "  0 valid identities found",
        config_path=config,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "-"
    assert "ad-hoc" in result.stderr
    assert not config.exists()
