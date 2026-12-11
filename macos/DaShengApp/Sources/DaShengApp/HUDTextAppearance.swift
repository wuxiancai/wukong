import AppKit
import SwiftUI

@MainActor
final class HUDTextAppearance: ObservableObject {
    @Published private(set) var usesLightText = true
    @Published private(set) var hasBackgroundSample = false

    var primaryColor: Color {
        usesLightText ? .white : .black
    }

    var secondaryColor: Color {
        usesLightText
            ? .white.opacity(0.78)
            : .black.opacity(0.72)
    }

    var shadowColor: Color {
        usesLightText
            ? .black.opacity(0.72)
            : .white.opacity(0.72)
    }

    func update(backgroundLuminance: Double?) {
        guard let backgroundLuminance else {
            usesLightText = true
            hasBackgroundSample = false
            return
        }
        usesLightText = backgroundLuminance < 0.58
        hasBackgroundSample = true
    }
}

enum HUDContrastSampler {
    static func sampleBackgroundLuminance(
        behind panel: NSWindow
    ) -> Double? {
        guard panel.isVisible,
              CGPreflightScreenCaptureAccess(),
              let screen = panel.screen ?? NSScreen.main else {
            return nil
        }
        let primaryHeight = NSScreen.screens.first?.frame.maxY
            ?? screen.frame.maxY
        let sampleHeight = min(120, panel.frame.height)
        let rect = CGRect(
            x: panel.frame.minX,
            y: primaryHeight - panel.frame.minY - sampleHeight,
            width: panel.frame.width,
            height: sampleHeight
        )
        guard let image = CGWindowListCreateImage(
            rect,
            .optionOnScreenBelowWindow,
            CGWindowID(panel.windowNumber),
            .bestResolution
        ) else {
            return nil
        }
        return averageLuminance(of: image)
    }

    static func averageLuminance(of image: CGImage) -> Double? {
        let bitmap = NSBitmapImageRep(cgImage: image)
        let stepX = max(1, bitmap.pixelsWide / 24)
        let stepY = max(1, bitmap.pixelsHigh / 24)
        var total = 0.0
        var count = 0
        for y in stride(from: 0, to: bitmap.pixelsHigh, by: stepY) {
            for x in stride(from: 0, to: bitmap.pixelsWide, by: stepX) {
                guard let color = bitmap.colorAt(x: x, y: y)?
                    .usingColorSpace(.sRGB) else {
                    continue
                }
                total += 0.2126 * color.redComponent
                    + 0.7152 * color.greenComponent
                    + 0.0722 * color.blueComponent
                count += 1
            }
        }
        guard count > 0 else {
            return nil
        }
        return total / Double(count)
    }
}
