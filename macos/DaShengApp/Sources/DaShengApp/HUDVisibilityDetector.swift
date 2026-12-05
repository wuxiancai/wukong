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

    static func hasFullscreenWindow(on screen: NSScreen?) -> Bool {
        guard let screen else {
            return false
        }
        guard let info = CGWindowListCopyWindowInfo(
            [.optionOnScreenOnly, .excludeDesktopElements],
            kCGNullWindowID
        ) as? [[String: Any]] else {
            return false
        }

        let ownPID = Int(ProcessInfo.processInfo.processIdentifier)
        let targetWidth = screen.frame.width
        let targetHeight = screen.frame.height
        for window in info {
            guard (window[kCGWindowOwnerPID as String] as? Int) != ownPID,
                  (window[kCGWindowLayer as String] as? Int) == 0,
                  let bounds = window[kCGWindowBounds as String]
                    as? [String: Any],
                  let width = bounds["Width"] as? NSNumber,
                  let height = bounds["Height"] as? NSNumber else {
                continue
            }
            if abs(width.doubleValue - targetWidth) <= 2,
               abs(height.doubleValue - targetHeight) <= 2 {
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
