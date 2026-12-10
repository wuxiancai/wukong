import CoreGraphics
import XCTest
@testable import DaShengApp

final class HUDVisibilityDetectorTests: XCTestCase {
    private let primary = CGRect(x: 0, y: 0, width: 1440, height: 900)

    func testSameSizeWindowOnAnotherDisplayDoesNotHideTarget() {
        let left = primary.offsetBy(dx: -1440, dy: 0)
        let below = primary.offsetBy(dx: 0, dy: 900)
        XCTAssertFalse(hidden(on: primary, windows: [window(left), window(below)]))
        XCTAssertTrue(hidden(on: left, windows: [window(left), window(below)]))
        XCTAssertTrue(hidden(on: below, windows: [window(left), window(below)]))
    }

    func testFullscreenToleranceAndWindowFiltersAreUnchanged() {
        XCTAssertTrue(hidden(on: primary, windows: [window(primary.offsetBy(dx: 1, dy: -2))]))
        XCTAssertFalse(hidden(on: primary, windows: [window(primary.offsetBy(dx: 3, dy: 0))]))
        XCTAssertFalse(hidden(on: primary, windows: [
            window(primary, pid: 99),
            window(primary, layer: 1),
            window(CGRect(x: 0, y: 0, width: 1440, height: 888)),
            [kCGWindowOwnerPID as String: 1, kCGWindowLayer as String: 0],
        ]))
        XCTAssertFalse(hidden(on: .zero, windows: [window(.zero)]))
        XCTAssertFalse(hidden(on: primary, windows: []))
    }

    func testHiddenPanelFrameKeepsItsDisplayAndUsesLargestOverlap() {
        let screens = [primary, CGRect(x: 1440, y: -120, width: 1280, height: 720)]
        XCTAssertEqual(HUDVisibilityDetector.hudScreenIndex(
            for: CGRect(x: 1560, y: 100, width: 360, height: 330), frames: screens), 1)
        XCTAssertEqual(HUDVisibilityDetector.hudScreenIndex(
            for: CGRect(x: 1300, y: 20, width: 360, height: 330), frames: screens), 1)
        XCTAssertEqual(HUDVisibilityDetector.hudScreenIndex(
            for: CGRect(x: 1200, y: 20, width: 360, height: 330), frames: screens), 0)
        XCTAssertNil(HUDVisibilityDetector.hudScreenIndex(
            for: CGRect(x: 2880, y: 100, width: 360, height: 330), frames: screens))
    }

    private func hidden(on display: CGRect, windows: [[String: Any]]) -> Bool {
        HUDVisibilityDetector.containsFullscreenWindow(windows, on: display, excluding: 99)
    }

    private func window(_ frame: CGRect, pid: Int = 1, layer: Int = 0) -> [String: Any] {
        [
            kCGWindowOwnerPID as String: pid,
            kCGWindowLayer as String: layer,
            kCGWindowBounds as String: frame.dictionaryRepresentation,
        ]
    }
}
