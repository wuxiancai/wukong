import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(shutil.which("swift") is None, reason="needs Swift")
def test_device_activity_does_not_imply_active_microphone_input(tmp_path):
    native = Path(__file__).resolve().parents[1] / "native" / "permission_helper.swift"
    source = native.read_text()
    start = source.find("func classifyMicrophoneBusy(")
    if start < 0:
        # Baseline: the native probe treats the device's aggregate activity as input.
        classifier = "func classifyMicrophoneBusy(deviceBusy: Bool, inputStates: [Bool?]?) -> Bool { deviceBusy }"
    else:
        classifier = source[start:source.index("\n}\n", start) + 2]
    fixture = tmp_path / "occupancy.swift"
    fixture.write_text(classifier + """
    print(classifyMicrophoneBusy(deviceBusy: true, inputStates: [false, false]))
    print(classifyMicrophoneBusy(deviceBusy: true, inputStates: [false, true]))
    print(classifyMicrophoneBusy(deviceBusy: true, inputStates: [false, nil]))
    print(classifyMicrophoneBusy(deviceBusy: true, inputStates: []))
    print(classifyMicrophoneBusy(deviceBusy: true, inputStates: nil))
    print(classifyMicrophoneBusy(deviceBusy: false, inputStates: nil))
    """)
    output = subprocess.run(["swift", str(fixture)], capture_output=True, text=True,
                            check=True, timeout=60)
    assert output.stdout.splitlines() == ["false", "true", "true", "true", "true", "false"]
