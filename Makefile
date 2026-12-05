PYTHON := .venv/bin/python
SWIFT_COMPILER := /usr/bin/swiftc
BUILD_DIR := .build
PERMISSION_HELPER := $(BUILD_DIR)/dasheng-permissions
AX_FIXTURE := $(BUILD_DIR)/dasheng-ax-fixture
SWIFT_TARGET := $(shell uname -m)-apple-macosx14.0

.PHONY: build-permissions test permission-spike-ax permission-status clean-build

build-permissions: $(PERMISSION_HELPER) $(AX_FIXTURE)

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

test: build-permissions
	$(PYTHON) -m pytest -q

permission-spike-ax: build-permissions
	$(PYTHON) spikes/permission_spike.py accessibility

permission-status: build-permissions
	$(PYTHON) main.py --permission-status

clean-build:
	rm -rf $(BUILD_DIR)
