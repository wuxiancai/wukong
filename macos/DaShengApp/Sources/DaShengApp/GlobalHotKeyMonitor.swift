import AppKit

enum HotKeyAction: Equatable {
    case abort
    case toggleRecording
    case none

    static func resolve(event: NSEvent) -> HotKeyAction {
        if event.keyCode == 53 {
            return .abort
        }
        let relevantModifiers = event.modifierFlags.intersection(
            .deviceIndependentFlagsMask
        )
        if relevantModifiers.contains(.option), event.keyCode == 49 {
            return .toggleRecording
        }
        return .none
    }
}

@MainActor
final class GlobalHotKeyMonitor {
    private let engine: EngineClient
    private var globalMonitor: Any?
    private var localMonitor: Any?

    init(engine: EngineClient) {
        self.engine = engine
    }

    func start() {
        guard globalMonitor == nil, localMonitor == nil else {
            return
        }
        globalMonitor = NSEvent.addGlobalMonitorForEvents(
            matching: .keyDown
        ) { [weak self] event in
            Task { @MainActor in
                self?.handle(event)
            }
        }
        localMonitor = NSEvent.addLocalMonitorForEvents(
            matching: .keyDown
        ) { [weak self] event in
            self?.handle(event)
            return event
        }
    }

    func stop() {
        if let globalMonitor {
            NSEvent.removeMonitor(globalMonitor)
        }
        if let localMonitor {
            NSEvent.removeMonitor(localMonitor)
        }
        globalMonitor = nil
        localMonitor = nil
    }

    private func handle(_ event: NSEvent) {
        switch HotKeyAction.resolve(event: event) {
        case .abort:
            engine.abort()
        case .toggleRecording:
            if engine.microphoneActive {
                engine.stopRecording()
            } else if engine.engineReady {
                engine.startRecording()
            }
        case .none:
            break
        }
    }
}
