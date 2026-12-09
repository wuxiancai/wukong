import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAUDIO_COMMIT = "1240f06f0227ae3d0b4967f41012221c3d7cb6cf"
PORTAUDIO_DIR = (
    ROOT
    / ".venv/lib/python3.12/site-packages/_sounddevice_data/portaudio-binaries"
)


def test_project_venv_uses_the_fixed_universal_portaudio_build() -> None:
    library = PORTAUDIO_DIR / "libportaudio.dylib"
    info = PORTAUDIO_DIR / "portaudio-build-info.txt"
    metadata = dict(
        line.split("=", maxsplit=1)
        for line in info.read_text(encoding="utf-8").splitlines()
    )

    assert metadata["commit"] == PORTAUDIO_COMMIT
    assert metadata["runtime_revision"] == PORTAUDIO_COMMIT[:7]
    library_sha256 = hashlib.sha256(library.read_bytes()).hexdigest()
    assert metadata["build_sha256"] == library_sha256
    assert metadata["sha256"] == library_sha256
    assert metadata["build_architectures"] == "arm64,x86_64"
    assert metadata["architectures"] == "arm64,x86_64"
    import sounddevice

    assert Path(sounddevice._libname) == library
    assert f"revision {PORTAUDIO_COMMIT[:7]}" in sounddevice.get_portaudio_version()[1]
    subprocess.run(
        ["lipo", str(library), "-verify_arch", "arm64", "x86_64"],
        check=True,
    )
