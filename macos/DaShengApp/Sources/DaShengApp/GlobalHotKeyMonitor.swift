import AppKit
import Carbon.HIToolbox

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
    private var localMonitor: Any?
    private var hotKeyRef: EventHotKeyRef?
    private var eventHandlerRef: EventHandlerRef?

    init(engine: EngineClient) {
        self.engine = engine
    }

    func start() {
        guard hotKeyRef == nil, localMonitor == nil else {
            return
        }
        var eventType = EventTypeSpec(
            eventClass: OSType(kEventClassKeyboard),
            eventKind: UInt32(kEventHotKeyPressed)
        )
        InstallEventHandler(
            GetApplicationEventTarget(),
            { _, _, userData in
                guard let userData else {
                    return OSStatus(eventNotHandledErr)
                }
                let monitor = Unmanaged<GlobalHotKeyMonitor>
                    .fromOpaque(userData)
                    .takeUnretainedValue()
                Task { @MainActor in
                    monitor.toggleRecording()
                }
                return noErr
            },
            1,
            &eventType,
            Unmanaged.passUnretained(self).toOpaque(),
            &eventHandlerRef
        )

        let hotKeyID = EventHotKeyID(
            signature: OSType(0x44534847),
            id: 1
        )
        let status = RegisterEventHotKey(
            UInt32(kVK_Space),
            UInt32(optionKey),
            hotKeyID,
            GetApplicationEventTarget(),
            0,
            &hotKeyRef
        )
        guard status == noErr else {
            stop()
            return
        }
        localMonitor = NSEvent.addLocalMonitorForEvents(
            matching: .keyDown
        ) { [weak self] event in
            if HotKeyAction.resolve(event: event) == .abort {
                Task { @MainActor in
                    self?.engine.abort()
                }
                return nil
            }
            return event
        }
    }

    func stop() {
        if let hotKeyRef {
            UnregisterEventHotKey(hotKeyRef)
        }
        if let localMonitor {
            NSEvent.removeMonitor(localMonitor)
        }
        if let eventHandlerRef {
            RemoveEventHandler(eventHandlerRef)
        }
        hotKeyRef = nil
        eventHandlerRef = nil
        localMonitor = nil
    }

    private func toggleRecording() {
        if engine.microphoneActive {
            engine.stopRecording()
        } else if engine.engineReady {
            engine.startRecording()
        }
    }
}
