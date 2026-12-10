import AppKit
import CoreGraphics

enum HUDVisibilityDetector {
    private static let screenShareNames = [
        "zoom",
        "microsoft teams",
        "webex",
        "facetime",
        "tencent meeting",
        "tencentmeeting",
        "腾讯会议",
        "screen sharing",
    ]

    static func shouldHide(
        autoHideDuringScreenShare: Bool,
        screen: NSScreen? = NSScreen.main
    ) -> Bool {
        guard autoHideDuringScreenShare else {
            return false
        }
        return hasFullscreenWindow(on: screen) || isKnownScreenShareAppRunning()
    }

    static func hudScreenIndex(for frame: CGRect, frames: [CGRect]) -> Int? {
        var largest: CGFloat = 0
        var target: Int?
        for (index, screen) in frames.enumerated() {
            let overlap = frame.intersection(screen)
            guard !overlap.isEmpty else { continue }
            let area = overlap.width * overlap.height
            if area > largest {
                largest = area
                target = index
            }
        }
        return target
    }

    static func hasFullscreenWindow(on screen: NSScreen?) -> Bool {
        guard let display = screen?.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber,
              let info = CGWindowListCopyWindowInfo(
                [.optionOnScreenOnly, .excludeDesktopElements],
                kCGNullWindowID
              ) as? [[String: Any]] else {
            return false
        }
        return containsFullscreenWindow(
            info,
            on: CGDisplayBounds(display.uint32Value),
            excluding: Int(ProcessInfo.processInfo.processIdentifier)
        )
    }

    static func containsFullscreenWindow(_ info: [[String: Any]], on display: CGRect, excluding ownPID: Int) -> Bool {
        guard !display.isEmpty else { return false }
        // CG 窗口和显示器边界共享左上角全局坐标；不能拿 AppKit 的原点直接比。
        for window in info {
            guard (window[kCGWindowOwnerPID as String] as? Int) != ownPID,
                  (window[kCGWindowLayer as String] as? Int) == 0,
                  let raw = window[kCGWindowBounds as String] as? [String: Any],
                  let rect = CGRect(dictionaryRepresentation: raw as CFDictionary) else {
                continue
            }
            if abs(rect.minX - display.minX) <= 2,
               abs(rect.minY - display.minY) <= 2,
               abs(rect.width - display.width) <= 2,
               abs(rect.height - display.height) <= 2 {
                return true
            }
        }
        return false
    }

    static func isKnownScreenShareAppRunning() -> Bool {
        NSWorkspace.shared.runningApplications.contains { application in
            let candidates = [
                application.localizedName,
                application.bundleIdentifier,
            ].compactMap { $0?.lowercased() }
            return candidates.contains { candidate in
                screenShareNames.contains { candidate.contains($0) }
            }
        }
    }
}
