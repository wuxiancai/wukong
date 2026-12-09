PYTHON := .venv/bin/python
SWIFT_COMPILER := /usr/bin/swiftc
CODESIGN := /usr/bin/codesign
BUILD_DIR := .build
PERMISSION_HELPER := $(BUILD_DIR)/dasheng-permissions
AX_FIXTURE := $(BUILD_DIR)/dasheng-ax-fixture
BARGE_IN_APP := $(BUILD_DIR)/DaShengBargeIn.app
BARGE_IN_HELPER := $(BARGE_IN_APP)/Contents/MacOS/dasheng-barge-in
SWIFT_TARGET := $(shell uname -m)-apple-macosx14.0
SWIFT_PACKAGE_DIR := macos/DaShengApp

.PHONY: build-permissions build-barge-in portaudio-fixed test test-swift build-app verify-app package-local notarize-app permission-spike-ax permission-status clean-build

build-permissions: $(PERMISSION_HELPER) $(AX_FIXTURE)
build-barge-in: $(BARGE_IN_HELPER)

$(PERMISSION_HELPER): native/permission_helper.swift
	@mkdir -p $(BUILD_DIR)
	$(SWIFT_COMPILER) -O -parse-as-library -target $(SWIFT_TARGET) \
		-framework AppKit -framework ApplicationServices -framework Carbon \
		-framework CoreGraphics -framework ScreenCaptureKit -framework Vision \
		native/permission_helper.swift -o $(PERMISSION_HELPER)

$(AX_FIXTURE): native/accessibility_fixture.swift
	@mkdir -p $(BUILD_DIR)
	$(SWIFT_COMPILER) -O -target $(SWIFT_TARGET) \
		-framework AppKit native/accessibility_fixture.swift -o $(AX_FIXTURE)

$(BARGE_IN_HELPER): native/barge_in_helper.swift native/barge_in_info.plist
	@mkdir -p $(BARGE_IN_APP)/Contents/MacOS
	install -m 644 native/barge_in_info.plist $(BARGE_IN_APP)/Contents/Info.plist
	$(SWIFT_COMPILER) -O -parse-as-library -target $(SWIFT_TARGET) \
		-framework AVFoundation -framework Speech \
		-Xlinker -sectcreate -Xlinker __TEXT -Xlinker __info_plist \
		-Xlinker native/barge_in_info.plist \
		native/barge_in_helper.swift -o $(BARGE_IN_HELPER)
	$(CODESIGN) --force --deep --sign - $(BARGE_IN_APP)

portaudio-fixed:
	scripts/build_fixed_portaudio.sh

test: portaudio-fixed build-permissions build-barge-in test-swift
	$(PYTHON) -m pytest -q

test-swift:
	swift test --package-path $(SWIFT_PACKAGE_DIR)

build-app:
	scripts/build_macos_app.sh

verify-app:
	scripts/verify_macos_app.sh

package-local:
	scripts/package_local_app.sh

notarize-app:
	scripts/notarize_macos_app.sh

permission-spike-ax: build-permissions
	$(PYTHON) spikes/permission_spike.py accessibility

permission-status: build-permissions
	$(PYTHON) main.py --permission-status

clean-build:
	rm -rf $(BUILD_DIR)
