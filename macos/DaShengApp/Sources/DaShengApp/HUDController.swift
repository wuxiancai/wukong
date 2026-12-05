import AppKit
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
    private var isVisible = false
    private var wantsVisible = false
    private var visibilityTimer: Timer?
    private var moveObserver: NSObjectProtocol?

    init(engine: EngineClient) {
        self.engine = engine
        let content = HUDView(engine: engine)
        let hostingView = NSHostingView(rootView: content)
        hostingView.frame = NSRect(x: 0, y: 0, width: 360, height: 190)

        panel = HUDWindow(
            contentRect: hostingView.frame,
            styleMask: [.borderless, .nonactivatingPanel],
            backing: .buffered,
            defer: false
        )
        panel.contentView = hostingView
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = true
        panel.level = .floating
        panel.collectionBehavior = [
            .canJoinAllSpaces,
            .fullScreenAuxiliary,
            .ignoresCycle,
        ]
        panel.hidesOnDeactivate = false
        panel.isMovableByWindowBackground = true
        panel.isReleasedWhenClosed = false
        panel.animationBehavior = .utilityWindow
        panel.isFloatingPanel = true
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
    }

    func hide() {
        wantsVisible = false
        panel.orderOut(nil)
        isVisible = false
    }

    var usesNonactivatingStyle: Bool {
        panel.styleMask.contains(.nonactivatingPanel)
            && panel.styleMask.contains(.borderless)
    }

    deinit {
        visibilityTimer?.invalidate()
        if let moveObserver {
            NotificationCenter.default.removeObserver(moveObserver)
        }
    }

    private func refreshVisibility() {
        let shouldHide = HUDVisibilityDetector.shouldHide(
            autoHideDuringScreenShare: engine.autoHideDuringScreenShare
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

    private func positionAtTopCenter() {
        guard let screen = NSScreen.main else {
            return
        }
        let frame = screen.visibleFrame
        let origin = NSPoint(
            x: frame.midX - panel.frame.width / 2,
            y: frame.maxY - panel.frame.height - 20
        )
        panel.setFrameOrigin(origin)
    }

    private func savePosition() {
        UserDefaults.standard.set(panel.frame.origin.x, forKey: "hud.origin.x")
        UserDefaults.standard.set(panel.frame.origin.y, forKey: "hud.origin.y")
    }

    private func restorePosition() {
        guard UserDefaults.standard.object(forKey: "hud.origin.x") != nil,
              UserDefaults.standard.object(forKey: "hud.origin.y") != nil else {
            positionAtTopCenter()
            return
        }
        let origin = NSPoint(
            x: UserDefaults.standard.double(forKey: "hud.origin.x"),
            y: UserDefaults.standard.double(forKey: "hud.origin.y")
        )
        panel.setFrameOrigin(origin)
    }
}
