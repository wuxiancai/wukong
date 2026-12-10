import AppKit
import Carbon.HIToolbox
import Combine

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
    private var abortHotKeyRef: EventHotKeyRef?
    private var eventHandlerRef: EventHandlerRef?
    private var statusCancellable: AnyCancellable?

    private static let toggleHotKeyID: UInt32 = 1
    private static let abortHotKeyID: UInt32 = 2

    init(engine: EngineClient) {
        self.engine = engine
    }

    static func requiresGlobalEscape(
        status: AgentStatus,
        hasPendingConfirmation: Bool
    ) -> Bool {
        if hasPendingConfirmation {
            return true
        }
        switch status {
        case .listening, .thinking, .speaking, .error, .permissionNeeded:
            return true
        case .idle, .paused:
            return false
        }
    }

    func start() {
        guard hotKeyRef == nil, localMonitor == nil else {
            return
        }
        startControls(
            installHandler: installRecordingEventHandler,
            registerHotKey: registerRecordingHotKey,
            cleanup: stop,
            startGlobalEscape: observeGlobalEscape,
            startLocalEscape: installLocalEscape
        )
    }

    func startControls(
        installHandler: () -> OSStatus,
        registerHotKey: () -> OSStatus,
        cleanup: () -> Void,
        startGlobalEscape: () -> Void,
        startLocalEscape: () -> Void
    ) {
        if setupRecordingHotKey(
            installHandler: installHandler,
            registerHotKey: registerHotKey,
            cleanup: cleanup
        ) {
            startGlobalEscape()
        }
        // 菜单或 HUD 仍可使用，应用内 Esc 不依赖全局录音键。
        startLocalEscape()
    }

    private func observeGlobalEscape() {
        statusCancellable = engine.$status
            .combineLatest(engine.$confirmation)
            .receive(on: RunLoop.main)
            .sink { [weak self] status, confirmation in
                Task { @MainActor in
                    self?.updateEscapeHotKey(
                        status: status,
                        hasPendingConfirmation: confirmation != nil
                    )
                }
            }
    }

    private func installLocalEscape() {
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

    // 处理器与快捷键必须都就绪；处理器失败时不能预占系统快捷键。
    func setupRecordingHotKey(
        installHandler: () -> OSStatus,
        registerHotKey: () -> OSStatus,
        cleanup: () -> Void
    ) -> Bool {
        guard installHandler() == noErr, registerHotKey() == noErr else {
            cleanup()
            engine.updateGlobalHotKeyRegistration(succeeded: false)
            return false
        }
        engine.updateGlobalHotKeyRegistration(succeeded: true)
        return true
    }

    private func installRecordingEventHandler() -> OSStatus {
        var eventType = EventTypeSpec(
            eventClass: OSType(kEventClassKeyboard),
            eventKind: UInt32(kEventHotKeyPressed)
        )
        return InstallEventHandler(
            GetApplicationEventTarget(),
            { _, event, userData in
                guard let userData else {
                    return OSStatus(eventNotHandledErr)
                }
                let hotKeyID = GlobalHotKeyMonitor.eventHotKeyID(
                    from: event
                )
                guard hotKeyID != 0 else {
                    return OSStatus(eventNotHandledErr)
                }
                let monitor = Unmanaged<GlobalHotKeyMonitor>
                    .fromOpaque(userData)
                    .takeUnretainedValue()
                Task { @MainActor in
                    monitor.handleHotKey(hotKeyID)
                }
                return noErr
            },
            1,
            &eventType,
            Unmanaged.passUnretained(self).toOpaque(),
            &eventHandlerRef
        )
    }

    private func registerRecordingHotKey() -> OSStatus {
        let hotKeyID = EventHotKeyID(
            signature: OSType(0x44534847),
            id: Self.toggleHotKeyID
        )
        return RegisterEventHotKey(
            UInt32(kVK_Space),
            UInt32(optionKey),
            hotKeyID,
            GetApplicationEventTarget(),
            0,
            &hotKeyRef
        )
    }

    func stop() {
        if let hotKeyRef {
            UnregisterEventHotKey(hotKeyRef)
        }
        removeEscapeHotKey()
        if let localMonitor {
            NSEvent.removeMonitor(localMonitor)
        }
        if let eventHandlerRef {
            RemoveEventHandler(eventHandlerRef)
        }
        hotKeyRef = nil
        eventHandlerRef = nil
        localMonitor = nil
        statusCancellable?.cancel()
        statusCancellable = nil
    }

    private func handleHotKey(_ hotKeyID: UInt32) {
        switch hotKeyID {
        case Self.toggleHotKeyID:
            toggleRecording()
        case Self.abortHotKeyID:
            engine.abort()
        default:
            break
        }
    }

    static func shouldStopRecording(status: AgentStatus, microphoneActive: Bool) -> Bool {
        // 正在朗读时，Option+空格走引擎的停播后交接，不继承上一轮录音标志。
        microphoneActive && status != .speaking
    }

    private func toggleRecording() {
        if Self.shouldStopRecording(status: engine.status, microphoneActive: engine.microphoneActive) {
            engine.stopRecording()
        } else if engine.engineReady {
            engine.startRecording()
        }
    }

    private func updateEscapeHotKey(
        status: AgentStatus,
        hasPendingConfirmation: Bool
    ) {
        if Self.requiresGlobalEscape(
            status: status,
            hasPendingConfirmation: hasPendingConfirmation
        ) {
            guard abortHotKeyRef == nil else {
                return
            }
            let hotKeyID = EventHotKeyID(
                signature: OSType(0x44534847),
                id: Self.abortHotKeyID
            )
            let result = RegisterEventHotKey(
                UInt32(kVK_Escape),
                0,
                hotKeyID,
                GetApplicationEventTarget(),
                0,
                &abortHotKeyRef
            )
            if result != noErr {
                abortHotKeyRef = nil
            }
        } else {
            removeEscapeHotKey()
        }
    }

    private func removeEscapeHotKey() {
        if let abortHotKeyRef {
            UnregisterEventHotKey(abortHotKeyRef)
        }
        abortHotKeyRef = nil
    }

    private nonisolated static func eventHotKeyID(
        from event: EventRef?
    ) -> UInt32 {
        guard let event else {
            return 0
        }
        var hotKeyID = EventHotKeyID()
        let result = GetEventParameter(
            event,
            EventParamName(kEventParamDirectObject),
            EventParamType(typeEventHotKeyID),
            nil,
            MemoryLayout<EventHotKeyID>.size,
            nil,
            &hotKeyID
        )
        return result == noErr ? hotKeyID.id : 0
    }
}
