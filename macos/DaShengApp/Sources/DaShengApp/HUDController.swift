import AppKit
import Combine
import SwiftUI

final class HUDWindow: NSPanel {
    override var canBecomeKey: Bool {
        false
    }

    override var canBecomeMain: Bool {
        false
    }
}

@MainActor
final class HUDController {
    private(set) var panel: HUDWindow
    private let engine: EngineClient
    private let hostingView: NSHostingView<HUDView>
    private let textAppearance = HUDTextAppearance()
    private var isVisible = false
    private var wantsVisible = false
    private var visibilityTimer: Timer?
    private var moveObserver: NSObjectProtocol?
    private var contentCancellable: AnyCancellable?
    private var resizeTask: Task<Void, Never>?
    private var contrastTimer: Timer?

    init(engine: EngineClient) {
        self.engine = engine
        let content = HUDView(engine: engine, appearance: textAppearance)
        let hostingView = NSHostingView(rootView: content)
        self.hostingView = hostingView
        hostingView.frame = NSRect(x: 0, y: 0, width: 360, height: 330)

        panel = HUDWindow(
            contentRect: hostingView.frame,
            styleMask: [.borderless, .nonactivatingPanel],
            backing: .buffered,
            defer: false
        )
        panel.contentView = hostingView
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = false
        panel.level = .normal
        panel.collectionBehavior = [
            .canJoinAllSpaces,
            .fullScreenAuxiliary,
            .ignoresCycle,
        ]
        panel.hidesOnDeactivate = false
        panel.isMovableByWindowBackground = true
        panel.isReleasedWhenClosed = false
        panel.animationBehavior = .utilityWindow
        panel.isFloatingPanel = false
        panel.worksWhenModal = true

        restorePosition()
        moveObserver = NotificationCenter.default.addObserver(
            forName: NSWindow.didMoveNotification,
            object: panel,
            queue: .main
        ) { [weak self] _ in
            Task { @MainActor in
                self?.savePosition()
            }
        }
        visibilityTimer = Timer.scheduledTimer(
            withTimeInterval: 1,
            repeats: true
        ) { [weak self] _ in
            Task { @MainActor in
                self?.refreshVisibility()
            }
        }
        contentCancellable = engine.objectWillChange
            .receive(on: RunLoop.main)
            .sink { [weak self] _ in
                self?.resizeTask?.cancel()
                self?.resizeTask = Task { [weak self] in
                    try? await Task.sleep(for: .milliseconds(120))
                    guard !Task.isCancelled else {
                        return
                    }
                    self?.resizeToFit()
                }
            }
    }

    func toggle() {
        if wantsVisible {
            hide()
        } else {
            show()
        }
    }

    func show() {
        wantsVisible = true
        refreshVisibility()
        if isVisible {
            panel.orderFrontRegardless()
        }
        startContrastTimer()
    }

    func hide() {
        wantsVisible = false
        panel.orderOut(nil)
        isVisible = false
        stopContrastTimer()
    }

    var usesNonactivatingStyle: Bool {
        panel.styleMask.contains(.nonactivatingPanel)
            && panel.styleMask.contains(.borderless)
    }

    deinit {
        resizeTask?.cancel()
        contrastTimer?.invalidate()
        visibilityTimer?.invalidate()
        if let moveObserver {
            NotificationCenter.default.removeObserver(moveObserver)
        }
    }

    private func refreshVisibility() {
        // 面板隐藏后仍按保存的窗口位置选屏，不跟随其他 App 的焦点屏。
        let screens = NSScreen.screens
        let index = HUDVisibilityDetector.hudScreenIndex(for: panel.frame, frames: screens.map(\.frame))
        let target = index.map { screens[$0] } ?? panel.screen ?? NSScreen.main
        let shouldHide = HUDVisibilityDetector.shouldHide(
            autoHideDuringScreenShare: engine.autoHideDuringScreenShare,
            screen: target
        )
        if shouldHide {
            if isVisible {
                panel.orderOut(nil)
                isVisible = false
            }
            return
        }
        guard wantsVisible, !isVisible else {
            return
        }
        panel.orderFrontRegardless()
        isVisible = true
    }

    private func resizeToFit() {
        hostingView.layoutSubtreeIfNeeded()
        let fitting = hostingView.fittingSize
        guard fitting.width > 0, fitting.height > 0 else {
            return
        }
        let oldTop = panel.frame.maxY
        let size = NSSize(width: 360, height: max(330, fitting.height))
        panel.setContentSize(size)
        let clampedOrigin = clampedOrigin(
            panel.frame.origin,
            size: size
        )
        panel.setFrameOrigin(clampedOrigin)
        if isVisible {
            panel.setFrameOrigin(
                NSPoint(x: clampedOrigin.x, y: oldTop - size.height)
            )
        }
    }

    private func startContrastTimer() {
        guard contrastTimer == nil else {
            refreshContrast()
            return
        }
        refreshContrast()
        contrastTimer = Timer.scheduledTimer(
            withTimeInterval: 0.75,
            repeats: true
        ) { [weak self] _ in
            Task { @MainActor in
                self?.refreshContrast()
            }
        }
    }

    private func stopContrastTimer() {
        contrastTimer?.invalidate()
        contrastTimer = nil
    }

    private func refreshContrast() {
        let luminance = HUDContrastSampler.sampleBackgroundLuminance(
            behind: panel
        )
        textAppearance.update(backgroundLuminance: luminance)
    }

    static func defaultOrigin(in frame: NSRect, size: NSSize) -> NSPoint {
        let inset: CGFloat = 20
        return NSPoint(
            x: max(frame.minX, frame.maxX - size.width - inset),
            y: max(frame.minY, frame.maxY - size.height - inset)
        )
    }

    private func savePosition() {
        UserDefaults.standard.set(panel.frame.origin.x, forKey: "hud.origin.x")
        UserDefaults.standard.set(panel.frame.origin.y, forKey: "hud.origin.y")
    }

    private func restorePosition() {
        guard UserDefaults.standard.object(forKey: "hud.origin.x") != nil,
              UserDefaults.standard.object(forKey: "hud.origin.y") != nil else {
            if let frame = NSScreen.main?.visibleFrame {
                panel.setFrameOrigin(Self.defaultOrigin(in: frame, size: panel.frame.size))
            }
            return
        }
        let origin = NSPoint(
            x: UserDefaults.standard.double(forKey: "hud.origin.x"),
            y: UserDefaults.standard.double(forKey: "hud.origin.y")
        )
        panel.setFrameOrigin(clampedOrigin(origin, size: panel.frame.size))
    }

    private func clampedOrigin(_ origin: NSPoint, size: NSSize) -> NSPoint {
        let matchingScreen = NSScreen.screens.first {
            $0.visibleFrame.contains(
                NSPoint(x: origin.x + 20, y: origin.y + 20)
            )
        }
        guard let frame = matchingScreen?.visibleFrame else {
            return NSScreen.main.map { Self.defaultOrigin(in: $0.visibleFrame, size: size) } ?? origin
        }
        return NSPoint(
            x: min(max(origin.x, frame.minX), frame.maxX - size.width),
            y: min(max(origin.y, frame.minY), frame.maxY - size.height)
        )
    }
}
