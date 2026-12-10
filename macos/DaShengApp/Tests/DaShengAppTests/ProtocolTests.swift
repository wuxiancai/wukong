import AppKit
import Foundation
import XCTest
@testable import DaShengApp

final class ProtocolTests: XCTestCase {
    func testConfirmationCountdownRoundsUpAndExpiresAtDeadline() {
        let confirmation = ConfirmationState(
            index: 1,
            message: "确认执行？",
            risk: "R2",
            token: "token",
            expiresAt: Date(timeIntervalSince1970: 115)
        )

        XCTAssertEqual(
            confirmation.remainingSeconds(at: Date(timeIntervalSince1970: 114.9)),
            1
        )
        XCTAssertEqual(
            confirmation.remainingSeconds(at: Date(timeIntervalSince1970: 115)),
            0
        )
    }

    @MainActor
    func testEngineClientAutomaticallyCancelsExpiredConfirmation() async throws {
        let client = EngineClient()
        let event = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"confirmation_required","index":1,"risk":"R2","token":"short-lived","timeout_seconds":0.05,"message":"确认执行？"}"#
                    .utf8
            )
        )

        client.handle(event)
        XCTAssertEqual(client.confirmation?.token, "short-lived")
        let recording = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(#"{"type":"recording","active":true}"#.utf8)
        )
        client.handle(recording)
        XCTAssertNil(client.confirmation)
        try await Task.sleep(nanoseconds: 150_000_000)
        XCTAssertNil(client.confirmation)
        XCTAssertEqual(client.errorMessage, "确认超时，待执行步骤已自动取消")
    }

    private func makeHistoryDefaults() -> UserDefaults {
        let suite = "DaShengAppTests.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defaults.removePersistentDomain(forName: suite)
        return defaults
    }

    func testCommandEncodingOmitsNilFields() throws {
        let command = EngineCommand(id: "c1", type: "start_recording")
        let data = try JSONEncoder().encode(command)
        let object = try XCTUnwrap(
            JSONSerialization.jsonObject(with: data) as? [String: Any]
        )

        XCTAssertEqual(object["id"] as? String, "c1")
        XCTAssertEqual(object["type"] as? String, "start_recording")
        XCTAssertNil(object["text"])
        XCTAssertNil(object["value"])
    }

    func testCommandEncodingIncludesVolume() throws {
        let command = EngineCommand(type: "set_volume", volume: 35)
        let data = try JSONEncoder().encode(command)
        let object = try XCTUnwrap(
            JSONSerialization.jsonObject(with: data) as? [String: Any]
        )

        XCTAssertEqual(object["volume"] as? Int, 35)
    }

    func testCommandEncodingIncludesCloudConsent() throws {
        let command = EngineCommand(type: "set_cloud_consent", value: true)
        let data = try JSONEncoder().encode(command)
        let object = try XCTUnwrap(
            JSONSerialization.jsonObject(with: data) as? [String: Any]
        )

        XCTAssertEqual(object["value"] as? Bool, true)
    }

    @MainActor
    func testCloudASRHasNoDefaultModelAndIgnoresUnmatchedCatalog() throws {
        let client = EngineClient()
        XCTAssertEqual(client.asrModel, "")
        XCTAssertEqual(client.asrModels, [])
        let data = #"{"type":"asr_catalog","id":"stale","models":["qwen-audio-3.1-asr-flash"],"code":"listed"}"#
        client.handle(try JSONDecoder().decode(EngineEvent.self, from: Data(data.utf8)))
        XCTAssertEqual(client.asrModel, "")
        XCTAssertEqual(client.asrModels, [])
    }

    @MainActor
    func testASRSettingsEventsShowAppliedModeAndQuotaOffline() throws {
        let client = EngineClient()
        XCTAssertEqual(client.asrMode, .offline)
        let decoder = JSONDecoder()
        let applying = #"{"type":"asr_settings","value":"offline","text":"qwen-audio-3.1-asr-flash","code":"testing","active":true}"#
        client.handle(try decoder.decode(EngineEvent.self, from: Data(applying.utf8)))
        XCTAssertTrue(client.asrTesting)
        XCTAssertEqual(client.asrMode, .offline)
        let enabled = #"{"type":"asr_settings","value":"local_repair","text":"qwen-audio-3.0-asr-flash","code":"applied","active":false}"#
        client.handle(try decoder.decode(EngineEvent.self, from: Data(enabled.utf8)))
        XCTAssertFalse(client.asrTesting)
        XCTAssertEqual(client.asrMode, .localRepair)
        XCTAssertEqual(client.asrModel, "qwen-audio-3.0-asr-flash")
        let quota = #"{"type":"asr_settings","value":"offline","text":"qwen-audio-3.0-asr-flash","code":"quota"}"#
        client.handle(try decoder.decode(EngineEvent.self, from: Data(quota.utf8)))
        XCTAssertEqual(client.asrMode, .offline)
        XCTAssertEqual(client.asrStatus, "quota")
    }

    @MainActor
    func testLegacyASRSettingsRetainModelWithoutEnablingCloudRetry() throws {
        let client = EngineClient()
        let data = #"{"type":"asr_settings","value":"cloud_first","text":"vendor/custom-asr","code":"applied"}"#
        client.handle(try JSONDecoder().decode(EngineEvent.self, from: Data(data.utf8)))
        XCTAssertEqual(client.asrModel, "vendor/custom-asr")
        XCTAssertEqual(client.asrMode, .offline)
    }

    func testCommandEncodingIncludesGuiConfirmationProof() throws {
        let command = EngineCommand(
            type: "confirm_execution",
            index: 2,
            token: "opaque-token"
        )
        let data = try JSONEncoder().encode(command)
        let object = try XCTUnwrap(
            JSONSerialization.jsonObject(with: data) as? [String: Any]
        )

        XCTAssertEqual(object["type"] as? String, "confirm_execution")
        XCTAssertEqual(object["index"] as? Int, 2)
        XCTAssertEqual(object["token"] as? String, "opaque-token")
        XCTAssertNil(object["text"])
    }

    func testCommandEncodingMarksHistoryRerunAsNewTurn() throws {
        let command = EngineCommand(
            type: "rerun_text",
            text: "音量调到30%，锁屏"
        )
        let data = try JSONEncoder().encode(command)
        let object = try XCTUnwrap(
            JSONSerialization.jsonObject(with: data) as? [String: Any]
        )

        XCTAssertEqual(object["type"] as? String, "rerun_text")
        XCTAssertEqual(object["text"] as? String, "音量调到30%，锁屏")
        XCTAssertNil(object["index"])
        XCTAssertNil(object["token"])
    }

    func testEngineEventDecodesTranscript() throws {
        let data = #"{"type":"transcript","text":"开个终端","final":true}"#
            .data(using: .utf8)!
        let event = try JSONDecoder().decode(EngineEvent.self, from: data)

        XCTAssertEqual(event.type, "transcript")
        XCTAssertEqual(event.text, "开个终端")
        XCTAssertEqual(event.final, true)
    }

    func testEngineEventDecodesAudioLevel() throws {
        let data = #"{"type":"audio_level","level":0.37}"#
            .data(using: .utf8)!
        let event = try JSONDecoder().decode(EngineEvent.self, from: data)

        XCTAssertEqual(event.type, "audio_level")
        XCTAssertEqual(event.level, 0.37)
    }

    @MainActor
    func testEngineClientPausesForRuntimeSafety() throws {
        let client = EngineClient()
        let event = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"safety_paused","reason":"secure_input","message":"检测到安全输入，已暂停麦克风与听写"}"#
                    .utf8
            )
        )

        client.handle(event)

        XCTAssertEqual(event.reason, "secure_input")
        XCTAssertEqual(client.status, .paused)
        XCTAssertFalse(client.microphoneActive)
        XCTAssertEqual(client.errorMessage, "检测到安全输入，已暂停麦克风与听写")
    }

    @MainActor
    func testEngineClientPausesWhenMicrophoneIsBusy() throws {
        let client = EngineClient()
        let event = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"microphone_busy","message":"麦克风正在被其他 App 使用，请稍后重试"}"#
                    .utf8
            )
        )

        client.handle(event)

        XCTAssertEqual(client.status, .paused)
        XCTAssertFalse(client.microphoneActive)
        XCTAssertEqual(
            client.errorMessage,
            "麦克风正在被其他 App 使用，请稍后重试"
        )
    }

    @MainActor
    func testUnavailableMicrophoneReportsWithoutEndingEngineOrInventingRecording() throws {
        let client = EngineClient()
        client.engineReady = true
        let decoder = JSONDecoder()
        func event(_ json: String) throws -> EngineEvent {
            try decoder.decode(EngineEvent.self, from: Data(json.utf8))
        }
        client.handle(try event(#"{"type":"microphone_unavailable","code":"no_device"}"#))
        XCTAssertTrue(client.engineReady)
        XCTAssertEqual(client.status, .idle)
        XCTAssertFalse(client.microphoneActive)
        XCTAssertEqual(client.errorMessage, "找不到默认麦克风，请检查输入设备后重试。")
        XCTAssertEqual(client.visibleErrorMessage(language: .english), "No default microphone found. Check your input device and try again.")

        client.handle(try event(#"{"type":"microphone_unavailable","code":"unknown","message":"不应显示的替身细节"}"#))
        XCTAssertEqual(client.errorMessage, "暂时无法确认麦克风可用，请检查输入设备后重试。")
        client.startRecording()
        XCTAssertNil(client.errorMessage)
        client.handle(try event(#"{"type":"recording","active":true}"#))
        client.handle(try event(#"{"type":"microphone_unavailable","code":"unknown"}"#))
        XCTAssertTrue(client.microphoneActive)
        XCTAssertEqual(client.status, .listening)
        XCTAssertNil(client.errorMessage)
    }

    func testHUDOrbSettingsLoadLightMistPreset() throws {
        let settings = try HUDOrbSettings.loadBundled()

        XCTAssertEqual(settings.orb.particleCount, 1800)
        XCTAssertEqual(settings.orb.gpuPartyResolution, 64)
        XCTAssertEqual(settings.orb.intensity, 0.13)
        XCTAssertEqual(settings.orb.glow, 0.72)
        XCTAssertEqual(settings.gpuParty["thinking"]?.shape, "disc")
        XCTAssertEqual(settings.environment.glowColor, "#294c70")
    }

    func testHUDOrbUsesOriginalWebGLSizeWithoutNativeBackdrop() {
        XCTAssertEqual(
            HUDOrbPresentation.webGLScaleMultiplier,
            1.0,
            accuracy: 0.001
        )
    }

    func testHUDOrbEmbeddedPageKeepsCanvasTransparent() throws {
        let htmlURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .appendingPathComponent("../../Resources/HUDOrbWebView.html")
            .standardizedFileURL
        let html = try String(contentsOf: htmlURL, encoding: .utf8)

        XCTAssertTrue(
            html.contains("html,body,#root,.demo-shell,.orb-stage{background:transparent!important")
        )
        XCTAssertTrue(html.contains(".orb-stage canvas{background:transparent!important"))
    }

    func testHistoryRowsExposeAccessibilityActions() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .appendingPathComponent("../../Sources/DaShengApp/HistoryView.swift")
            .standardizedFileURL
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains("ScrollView"))
        XCTAssertTrue(source.contains("LazyVStack"))
        XCTAssertTrue(source.contains(".accessibilityAction("))
        XCTAssertTrue(source.contains("language.text(\"复制\", \"Copy\")"))
        XCTAssertTrue(source.contains("language.text(\"重跑\", \"Rerun\")"))
        XCTAssertTrue(source.contains("language.text(\"删除\", \"Delete\")"))
    }

    @MainActor
    func testEngineTracksTranscribingStateAndAudioLevel() throws {
        let client = EngineClient()
        let transcribing = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(#"{"type":"transcribing","active":true}"#.utf8)
        )
        let level = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(#"{"type":"audio_level","level":0.42}"#.utf8)
        )
        let spectrum = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"audio_spectrum","bass":0.6,"mid":0.3,"high":0.12}"#
                    .utf8
            )
        )

        client.handle(transcribing)
        client.handle(level)
        client.handle(spectrum)

        XCTAssertTrue(client.isTranscribing)
        XCTAssertEqual(client.status, .thinking)
        XCTAssertEqual(client.audioLevel, 0.42, accuracy: 0.001)
        XCTAssertEqual(client.audioBass, 0.6, accuracy: 0.001)
        XCTAssertEqual(client.audioMid, 0.3, accuracy: 0.001)
        XCTAssertEqual(client.audioHigh, 0.12, accuracy: 0.001)
    }

    func testEngineEventDecodesNestedIntentEvent() throws {
        let data = #"{"type":"intent","intent":{"intent":"sys.status.query","rid":"R025","risk":"R0","path":"fast"}}"#
            .data(using: .utf8)!
        let event = try JSONDecoder().decode(EngineEvent.self, from: data)

        XCTAssertEqual(event.intent?.intent, "sys.status.query")
        XCTAssertEqual(event.intent?.rid, "R025")
    }

    func testAgentStatusUsesPresentationLabelsNotOnlyColor() {
        XCTAssertEqual(
            AgentStatus.listening.title(language: .simplifiedChinese),
            "正在聆听"
        )
        XCTAssertEqual(AgentStatus.listening.title(language: .english), "Listening")
        XCTAssertEqual(AgentStatus.listening.symbol, "mic.fill")
    }

    @MainActor
    func testThinkingFeedbackAppearsAfterDelayAndClearsOnStateChange() async throws {
        let client = EngineClient(thinkingFeedbackDelaySeconds: 0.01)

        client.status = .thinking
        XCTAssertFalse(client.thinkingFeedbackVisible)

        try await Task.sleep(for: .milliseconds(50))
        XCTAssertTrue(client.thinkingFeedbackVisible)

        client.status = .idle
        XCTAssertFalse(client.thinkingFeedbackVisible)
    }

    func testAutoHideCanBeDisabled() {
        XCTAssertFalse(
            HUDVisibilityDetector.shouldHide(
                autoHideDuringScreenShare: false,
                screen: nil
            )
        )
    }

    func testPermissionKindsExposeSettingsURLs() {
        for kind in PermissionKind.allCases {
            XCTAssertNotNil(kind.settingsURL)
            XCTAssertFalse(kind.title(language: .simplifiedChinese).isEmpty)
            XCTAssertFalse(kind.purpose(language: .english).isEmpty)
        }
    }

    @MainActor
    func testLanguageStorePersistsSelection() {
        let suite = "DaShengTests.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defer {
            defaults.removePersistentDomain(forName: suite)
        }
        let store = AppLanguageStore(defaults: defaults)
        store.language = .english
        store.textSize = .large

        let restored = AppLanguageStore(defaults: defaults)
        XCTAssertEqual(restored.language, .english)
        XCTAssertEqual(restored.textSize, .large)
        XCTAssertEqual(restored.text("你好", "Hello"), "Hello")
    }

    func testHotKeyMapping() throws {
        let escape = try XCTUnwrap(
            NSEvent.keyEvent(
                with: .keyDown,
                location: .zero,
                modifierFlags: [],
                timestamp: 0,
                windowNumber: 0,
                context: nil,
                characters: "\u{1b}",
                charactersIgnoringModifiers: "\u{1b}",
                isARepeat: false,
                keyCode: 53
            )
        )
        let optionSpace = try XCTUnwrap(
            NSEvent.keyEvent(
                with: .keyDown,
                location: .zero,
                modifierFlags: [.option],
                timestamp: 0,
                windowNumber: 0,
                context: nil,
                characters: " ",
                charactersIgnoringModifiers: " ",
                isARepeat: false,
                keyCode: 49
            )
        )

        XCTAssertEqual(HotKeyAction.resolve(event: escape), .abort)
        XCTAssertEqual(HotKeyAction.resolve(event: optionSpace), .toggleRecording)
    }

    @MainActor
    func testUnavailableGlobalHotKeyOffersLocalControlsWithoutChangingEngineState() {
        let client = EngineClient()
        client.engineReady = true
        XCTAssertNil(client.globalHotKeyNotice(language: .simplifiedChinese))
        client.updateGlobalHotKeyRegistration(succeeded: false)

        XCTAssertEqual(
            client.globalHotKeyNotice(language: .simplifiedChinese),
            "无法启用 Option+Space。请从菜单栏大圣菜单选择「开始说话」，或点击 HUD 球。"
        )
        let english = client.globalHotKeyNotice(language: .english)
        XCTAssertTrue(english?.contains("Start speaking") ?? false)
        XCTAssertTrue(english?.contains("HUD orb") ?? false)
        XCTAssertTrue(client.engineReady)
        XCTAssertEqual(client.status, .idle)
        XCTAssertNil(client.errorMessage)
        client.errorMessage = "Another test notice"
        client.errorMessage = nil
        XCTAssertNotNil(client.globalHotKeyNotice(language: .english))

        client.updateGlobalHotKeyRegistration(succeeded: true)
        XCTAssertNil(client.globalHotKeyNotice(language: .english))
    }

    @MainActor
    func testGlobalRecordingHotKeyRequiresHandlerAndRegistration() {
        let engine = EngineClient()
        let monitor = GlobalHotKeyMonitor(engine: engine)
        for (handler, registration, expected) in [
            (-50, 0, ["handler", "cleanup"]),
            (0, -50, ["handler", "registration", "cleanup"]),
            (0, 0, ["handler", "registration"]),
        ] {
            var calls: [String] = []
            let available = monitor.setupRecordingHotKey(
                installHandler: { calls.append("handler"); return OSStatus(handler) },
                registerHotKey: { calls.append("registration"); return OSStatus(registration) },
                cleanup: { calls.append("cleanup") }
            )
            XCTAssertEqual(calls, expected)
            XCTAssertEqual(available, handler == 0 && registration == 0)
            XCTAssertEqual(engine.globalHotKeyNotice(language: .english) == nil, available)
        }
    }

    @MainActor
    func testLocalEscapeWorksWhenGlobalRecordingHotKeyIsUnavailable() throws {
        let name = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let unusedHistory = FileManager.default.temporaryDirectory.appendingPathComponent(name)
        let engine = EngineClient(historyStore: HistoryStore(fileURL: unusedHistory, userDefaults: defaults))
        let monitor = GlobalHotKeyMonitor(engine: engine)
        for (handler, registration, expected) in [
            (-50, 0, ["handler", "cleanup", "local-esc"]),
            (0, -50, ["handler", "registration", "cleanup", "local-esc"]),
            (0, 0, ["handler", "registration", "global-esc", "local-esc"]),
        ] {
            var calls: [String] = []
            monitor.startControls(
                installHandler: { calls.append("handler"); return OSStatus(handler) },
                registerHotKey: { calls.append("registration"); return OSStatus(registration) },
                cleanup: { calls.append("cleanup") },
                startGlobalEscape: { calls.append("global-esc") },
                startLocalEscape: { calls.append("local-esc") }
            )
            XCTAssertEqual(calls, expected)
            XCTAssertEqual(engine.globalHotKeyNotice(language: .english) == nil, handler == 0 && registration == 0)
        }
    }

    @MainActor
    func testOptionSpaceInSpeakingStateDoesNotSendStopRecordingForStaleFlag() {
        XCTAssertFalse(GlobalHotKeyMonitor.shouldStopRecording(status: .speaking, microphoneActive: true))
        XCTAssertFalse(GlobalHotKeyMonitor.shouldStopRecording(status: .speaking, microphoneActive: false))
        XCTAssertTrue(GlobalHotKeyMonitor.shouldStopRecording(status: .listening, microphoneActive: true))
        XCTAssertFalse(GlobalHotKeyMonitor.shouldStopRecording(status: .idle, microphoneActive: false))
    }

    @MainActor
    func testGlobalEscapeUsesSafeStateMatrix() {
        XCTAssertTrue(
            GlobalHotKeyMonitor.requiresGlobalEscape(
                status: .listening,
                hasPendingConfirmation: false
            )
        )
        XCTAssertTrue(
            GlobalHotKeyMonitor.requiresGlobalEscape(
                status: .thinking,
                hasPendingConfirmation: false
            )
        )
        XCTAssertTrue(
            GlobalHotKeyMonitor.requiresGlobalEscape(
                status: .speaking,
                hasPendingConfirmation: false
            )
        )
        XCTAssertTrue(
            GlobalHotKeyMonitor.requiresGlobalEscape(
                status: .idle,
                hasPendingConfirmation: true
            )
        )
        XCTAssertTrue(
            GlobalHotKeyMonitor.requiresGlobalEscape(
                status: .error,
                hasPendingConfirmation: false
            )
        )
        XCTAssertTrue(
            GlobalHotKeyMonitor.requiresGlobalEscape(
                status: .permissionNeeded,
                hasPendingConfirmation: false
            )
        )
        XCTAssertFalse(
            GlobalHotKeyMonitor.requiresGlobalEscape(
                status: .idle,
                hasPendingConfirmation: false
            )
        )
        XCTAssertFalse(
            GlobalHotKeyMonitor.requiresGlobalEscape(
                status: .paused,
                hasPendingConfirmation: false
            )
        )
    }

    @MainActor
    func testHUDDefaultOriginAlignsToVisibleTopRight() {
        let frame = NSRect(x: -1280, y: 40, width: 1280, height: 720)
        let origin = HUDController.defaultOrigin(in: frame, size: NSSize(width: 360, height: 330))
        XCTAssertEqual(origin, NSPoint(x: -380, y: 410))
    }

    @MainActor
    func testHUDDefaultOriginKeepsMarginFromPushingPanelOutsideSmallScreen() {
        let frame = NSRect(x: 100, y: 40, width: 365, height: 335)
        let origin = HUDController.defaultOrigin(in: frame, size: NSSize(width: 360, height: 330))
        XCTAssertEqual(origin, frame.origin)
    }

    @MainActor
    func testHUDPanelIsBorderlessNonactivatingAndNonkey() {
        let engine = EngineClient()
        let controller = HUDController(engine: engine)

        XCTAssertTrue(controller.usesNonactivatingStyle)
        XCTAssertFalse(controller.panel.canBecomeKey)
        XCTAssertFalse(controller.panel.canBecomeMain)
        XCTAssertFalse(controller.panel.hasShadow)
        XCTAssertEqual(controller.panel.level, .normal)
        XCTAssertFalse(controller.panel.isFloatingPanel)
        XCTAssertEqual(controller.panel.frame.width, 360, accuracy: 0.5)
        XCTAssertGreaterThanOrEqual(controller.panel.frame.height, 330)
        XCTAssertTrue(controller.panel.collectionBehavior.contains(.fullScreenAuxiliary))
    }

    @MainActor
    func testHUDTextAppearanceAdaptsToBackgroundLuminance() {
        let appearance = HUDTextAppearance()

        XCTAssertTrue(appearance.usesLightText)

        appearance.update(backgroundLuminance: 0.12)
        XCTAssertTrue(appearance.usesLightText)

        appearance.update(backgroundLuminance: 0.88)
        XCTAssertFalse(appearance.usesLightText)
    }

    func testHUDContrastSamplerMeasuresBlackAndWhiteImages() throws {
        let colorSpace = CGColorSpaceCreateDeviceRGB()
        let blackContext = try XCTUnwrap(
            CGContext(
                data: nil,
                width: 2,
                height: 2,
                bitsPerComponent: 8,
                bytesPerRow: 8,
                space: colorSpace,
                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
            )
        )
        blackContext.setFillColor(NSColor.black.cgColor)
        blackContext.fill(CGRect(x: 0, y: 0, width: 2, height: 2))
        let black = try XCTUnwrap(blackContext.makeImage())

        let whiteContext = try XCTUnwrap(
            CGContext(
                data: nil,
                width: 2,
                height: 2,
                bitsPerComponent: 8,
                bytesPerRow: 8,
                space: colorSpace,
                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
            )
        )
        whiteContext.setFillColor(NSColor.white.cgColor)
        whiteContext.fill(CGRect(x: 0, y: 0, width: 2, height: 2))
        let white = try XCTUnwrap(whiteContext.makeImage())

        XCTAssertLessThan(
            try XCTUnwrap(HUDContrastSampler.averageLuminance(of: black)),
            0.1
        )
        XCTAssertGreaterThan(
            try XCTUnwrap(HUDContrastSampler.averageLuminance(of: white)),
            0.9
        )
    }

    @MainActor
    func testPermissionCenterChecksAllPermissionKinds() {
        let center = PermissionCenter()
        center.refresh()

        XCTAssertEqual(
            Set(center.states.keys),
            Set(PermissionKind.allCases)
        )
    }

    @MainActor
    func testHistoryStoreTrimsPersistsAndRestores() {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        let store = HistoryStore(fileURL: file, userDefaults: defaults)

        for index in 0..<105 {
            store.add(
                HistoryEntry(
                    transcript: "命令 \(index)",
                    intent: "test.intent",
                    result: "成功",
                    duration: 0.1
                )
            )
        }

        XCTAssertEqual(store.entries.count, 100)
        XCTAssertEqual(store.entries.first?.transcript, "命令 104")
        let restored = HistoryStore(fileURL: file, userDefaults: defaults)
        XCTAssertEqual(
            restored.entries.map(\.id),
            store.entries.map(\.id)
        )
        XCTAssertEqual(
            restored.entries.map(\.transcript),
            store.entries.map(\.transcript)
        )

        restored.clear()
        XCTAssertTrue(restored.entries.isEmpty)
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testHistoryStoreNoSaveModeClearsAndDoesNotWrite() {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        let store = HistoryStore(fileURL: file, userDefaults: defaults)

        store.add(
            HistoryEntry(
                transcript: "应被清除",
                intent: "test.intent",
                result: "成功",
                duration: 0.1
            )
        )
        XCTAssertTrue(FileManager.default.fileExists(atPath: file.path))

        store.setRetention(.off)
        XCTAssertEqual(store.retention, .off)
        XCTAssertTrue(store.entries.isEmpty)
        XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))

        store.add(
            HistoryEntry(
                transcript: "不保存",
                intent: "test.intent",
                result: "成功",
                duration: 0.1
            )
        )
        XCTAssertTrue(store.entries.isEmpty)
        XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))

        let restored = HistoryStore(fileURL: file, userDefaults: defaults)
        XCTAssertEqual(restored.retention, .off)
        XCTAssertTrue(restored.entries.isEmpty)
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testHistoryStoreDropsEntriesOlderThanSevenDays() throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        try FileManager.default.createDirectory(
            at: directory,
            withIntermediateDirectories: true
        )
        let old = HistoryEntry(
            timestamp: Date().addingTimeInterval(-8 * 24 * 60 * 60),
            transcript: "过期",
            intent: "test.intent",
            result: "旧结果",
            duration: 0.1
        )
        let recent = HistoryEntry(
            timestamp: Date().addingTimeInterval(-24 * 60 * 60),
            transcript: "近期",
            intent: "test.intent",
            result: "新结果",
            duration: 0.1
        )
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .millisecondsSince1970
        try encoder.encode([old, recent]).write(to: file)

        let store = HistoryStore(fileURL: file, userDefaults: defaults)

        XCTAssertEqual(store.retention, .days)
        XCTAssertEqual(store.entries.map(\.transcript), ["近期"])
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .millisecondsSince1970
        let persisted = try decoder.decode(
            [HistoryEntry].self,
            from: Data(contentsOf: file)
        )
        XCTAssertEqual(persisted.map(\.transcript), ["近期"])
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testHistoryStorePersistsRetentionChoice() {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        let store = HistoryStore(fileURL: file, userDefaults: defaults)

        store.setRetention(.off)
        let restored = HistoryStore(fileURL: file, userDefaults: defaults)

        XCTAssertEqual(restored.retention, .off)
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testHistoryStoreDropsEntriesOlderThanConfiguredDays() throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        try FileManager.default.createDirectory(
            at: directory,
            withIntermediateDirectories: true
        )
        let now = Date()
        let entries = [
            HistoryEntry(
                timestamp: now.addingTimeInterval(-4 * 24 * 60 * 60),
                transcript: "超出三天",
                intent: "test.intent",
                result: "旧结果",
                duration: 0.1
            ),
            HistoryEntry(
                timestamp: now.addingTimeInterval(-2 * 24 * 60 * 60),
                transcript: "三天内",
                intent: "test.intent",
                result: "新结果",
                duration: 0.1
            ),
        ]
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .millisecondsSince1970
        try encoder.encode(entries).write(to: file)
        let store = HistoryStore(fileURL: file, userDefaults: defaults, now: { now })

        store.setRetentionDays(3)

        XCTAssertEqual(store.retention, .days)
        XCTAssertEqual(store.retentionDays, 3)
        XCTAssertEqual(store.entries.map(\.transcript), ["三天内"])
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .millisecondsSince1970
        let persisted = try decoder.decode(
            [HistoryEntry].self,
            from: Data(contentsOf: file)
        )
        XCTAssertEqual(persisted.map(\.transcript), ["三天内"])
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testHistoryStorePersistsConfiguredDays() {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        let store = HistoryStore(fileURL: file, userDefaults: defaults)

        store.setRetentionDays(14)
        let restored = HistoryStore(fileURL: file, userDefaults: defaults)

        XCTAssertEqual(restored.retention, .days)
        XCTAssertEqual(restored.retentionDays, 14)
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testHistoryStoreClampsConfiguredDaysToSupportedRange() {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        let store = HistoryStore(fileURL: file, userDefaults: defaults)

        store.setRetentionDays(0)
        XCTAssertEqual(store.retentionDays, 1)

        store.setRetentionDays(366)
        XCTAssertEqual(store.retentionDays, 365)

        defaults.set(0, forKey: "DaSheng.historyRetentionDays")
        let restored = HistoryStore(fileURL: file, userDefaults: defaults)
        XCTAssertEqual(restored.retentionDays, 7)
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testHistoryStoreMigratesLegacySevenDayRetention() {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        defaults.set("seven_days", forKey: "DaSheng.historyRetention")

        let store = HistoryStore(fileURL: file, userDefaults: defaults)

        XCTAssertEqual(store.retention, .days)
        XCTAssertEqual(store.retentionDays, 7)
        XCTAssertEqual(
            defaults.string(forKey: "DaSheng.historyRetention"),
            HistoryRetention.days.rawValue
        )
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testEngineClientUpdatesConfiguredHistoryDays() {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        let store = HistoryStore(fileURL: file, userDefaults: defaults)
        let client = EngineClient(historyStore: store)

        client.setHistoryRetentionDays(14)

        XCTAssertEqual(client.historyRetentionDays, 14)
        XCTAssertEqual(store.retentionDays, 14)
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testHistoryStoreReportsStorageSizeAndClears() {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let defaults = makeHistoryDefaults()
        let store = HistoryStore(fileURL: file, userDefaults: defaults)
        store.add(
            HistoryEntry(
                transcript: "记录",
                intent: "test.intent",
                result: "结果",
                duration: 0.1
            )
        )

        XCTAssertGreaterThan(store.storageSizeBytes, 0)
        store.clear()
        XCTAssertEqual(store.storageSizeBytes, 0)
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testOnlyPublicSuspendNotificationsAreObserved() {
        XCTAssertEqual(Set(EngineClient.systemPauseNotifications), [
            NSWorkspace.willSleepNotification,
            NSWorkspace.screensDidSleepNotification,
            NSWorkspace.sessionDidResignActiveNotification,
        ])
        XCTAssertFalse(EngineClient.systemPauseNotifications.contains(NSWorkspace.didWakeNotification))
        XCTAssertFalse(EngineClient.systemPauseNotifications.contains(NSWorkspace.sessionDidBecomeActiveNotification))
    }

    @MainActor
    func testHUDUndoUsesOnlyTheRemainingTimeOfTheEngineDeadline() throws {
        let decoder = JSONDecoder()
        let offer = try decoder.decode(EngineEvent.self, from: Data(
            #"{"type":"undo_available","token":"fixture","undo_deadline_uptime_ns":110000000000}"#.utf8
        ))
        var now: UInt64? = 107_000_000_000 // 模拟 IPC 迟到七秒。
        let client = EngineClient(hudUndoUptimeNS: { now })
        XCTAssertEqual(client.hudUndoRemainingNS(until: offer.undoDeadlineUptimeNS), 3_000_000_000)
        client.handle(offer)
        XCTAssertEqual(client.hudUndoToken, "fixture")
        client.undoLast(token: "different")
        XCTAssertEqual(client.hudUndoToken, "fixture")

        now = 110_000_000_000
        client.undoLast(token: "fixture")
        XCTAssertFalse(client.undoAvailable)
        client.handle(offer)
        XCTAssertFalse(client.undoAvailable)
        now = 110_000_000_001
        client.handle(offer)
        XCTAssertFalse(client.undoAvailable)
        now = nil
        client.handle(offer)
        XCTAssertFalse(client.undoAvailable)
    }

    @MainActor
    func testLegacyHUDUndoOfferHasFiveSecondsWithoutTheSharedClock() throws {
        let legacy = try JSONDecoder().decode(EngineEvent.self, from: Data(
            #"{"type":"undo_available","token":"fixture"}"#.utf8
        ))
        let client = EngineClient(hudUndoUptimeNS: { nil })
        XCTAssertEqual(client.hudUndoRemainingNS(until: legacy.undoDeadlineUptimeNS), 5_000_000_000)
        client.handle(legacy)
        XCTAssertTrue(client.undoAvailable)
    }

    @MainActor
    func testExternalLockOrUnknownClearsConfirmationAndUndo() throws {
        for reason in ["screen_locked", "screen_lock_unknown", "state_check_failed", "system_session_suspended"] {
            let client = EngineClient()
            let decoder = JSONDecoder()
            func event(_ json: String) throws -> EngineEvent {
                try decoder.decode(EngineEvent.self, from: Data(json.utf8))
            }
            client.handle(try event(#"{"type":"confirmation_required","index":1,"risk":"R3","token":"old","message":"确认执行"}"#))
            client.handle(try event(#"{"type":"undo_available","token":"fixture"}"#))
            XCTAssertNotNil(client.confirmation)
            XCTAssertTrue(client.undoAvailable)
            client.handle(try event("{\"type\":\"safety_blocked\",\"reason\":\"\(reason)\"}"))

            XCTAssertNil(client.confirmation)
            XCTAssertFalse(client.undoAvailable)
            XCTAssertEqual(client.status, .paused)
        }
    }

    @MainActor
    func testEngineClientStaysReadyAfterOwnLockWithoutOfferingUndo() throws {
        let client = EngineClient()
        let decoder = JSONDecoder()
        func event(_ json: String) throws -> EngineEvent {
            try decoder.decode(EngineEvent.self, from: Data(json.utf8))
        }
        client.handle(try event(#"{"type":"engine_ready"}"#))
        client.handle(try event(#"{"type":"undo_available","token":"fixture"}"#))
        client.handle(try event(#"{"type":"safety_blocked","reason":"lock_resume_required"}"#))

        XCTAssertTrue(client.engineReady)
        XCTAssertFalse(client.microphoneActive)
        XCTAssertFalse(client.undoAvailable)
        XCTAssertNil(client.confirmation)
        XCTAssertEqual(client.status, .paused)
        XCTAssertTrue(client.errorMessage?.contains("Option + 空格") == true)
    }

    @MainActor
    func testEngineClientDecodesPrivacyStats() throws {
        let client = EngineClient()
        let event = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"privacy_stats","privacy_total":3,"privacy_days":7,"privacy_categories":{"conversation":2,"screen_context":1},"privacy_bytes":120,"privacy_action_audit_bytes":17,"privacy_risk_audit_bytes":23}"#
                    .utf8
            )
        )

        client.handle(event)

        XCTAssertEqual(client.privacyUsage.total, 3)
        XCTAssertEqual(client.privacyUsage.days, 7)
        XCTAssertEqual(
            client.privacyUsage.categories,
            ["conversation": 2, "screen_context": 1]
        )
        XCTAssertEqual(client.privacyUsage.fileBytes, 120)
        XCTAssertEqual(client.privacyUsage.actionAuditBytes, 17)
        XCTAssertEqual(client.privacyUsage.riskAuditBytes, 23)
        XCTAssertEqual(
            client.privacyUsage.categorySummary(language: .english),
            "Conversation 2 · Screen context 1"
        )
    }

    @MainActor
    func testStoppedPlanPreservesDispatchedResultAndFreshPlanStartsPending() throws {
        let client = EngineClient()
        let decoder = JSONDecoder()
        let plan = #"{"type":"plan","steps":[{"index":1,"description":"查询状态","risk":"R0"},{"index":2,"description":"设置音量","risk":"R1"},{"index":3,"description":"静音","risk":"R1"}],"waiting":false}"#
        func send(_ message: String) throws {
            client.handle(try decoder.decode(EngineEvent.self, from: Data(message.utf8)))
        }

        try send(plan)
        XCTAssertEqual(client.actions.map(\.status), ["pending", "pending", "pending"])
        try send(#"{"type":"action_started","index":1}"#)
        XCTAssertEqual(client.actions.map(\.status), ["running", "pending", "pending"])
        try send(#"{"type":"action_finished","index":1,"status":"success","message":"实际执行回执"}"#)
        try send(#"{"type":"plan_stopped"}"#)
        XCTAssertEqual(client.actions.map(\.status), ["success", "cancelled", "cancelled"])
        XCTAssertEqual(client.actions.first?.message, "实际执行回执")
        XCTAssertNil(client.confirmation)

        try send(#"{"type":"transcript","text":"合成新计划","final":true,"continues_plan":false}"#)
        try send(plan)
        XCTAssertEqual(client.actions.map(\.id), [1, 2, 3])
        XCTAssertEqual(client.actions.map(\.status), ["pending", "pending", "pending"])
        XCTAssertTrue(client.actions.allSatisfy { $0.message == nil })
        XCTAssertNil(client.confirmation)
    }

    @MainActor
    func testEngineClientTracksPlanAndConfirmation() throws {
        let client = EngineClient()
        let plan = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"plan","steps":[{"index":1,"description":"打开终端","risk":"R1"}]}"#
                    .utf8
            )
        )
        let confirmation = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"confirmation_required","index":1,"risk":"R3","token":"opaque-token","message":"确认执行？"}"#
                    .utf8
            )
        )

        client.handle(plan)
        client.handle(confirmation)

        XCTAssertEqual(client.actions.count, 1)
        XCTAssertEqual(client.actions.first?.status, "waiting_confirmation")
        XCTAssertEqual(client.confirmation?.message, "确认执行？")
        XCTAssertEqual(client.confirmation?.risk, "R3")
        XCTAssertEqual(client.confirmation?.token, "opaque-token")
        let remaining = client.confirmation?.remainingSeconds(at: Date()) ?? 0
        XCTAssertGreaterThan(remaining, 29)
        XCTAssertLessThanOrEqual(remaining, 30)
    }

    @MainActor
    func testTurnCompletedKeepsPendingConfirmation() throws {
        let client = EngineClient()
        let plan = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"plan","steps":[{"index":1,"description":"设定音量","risk":"R1"},{"index":2,"description":"电源与锁屏","risk":"R3"}]}"#
                    .utf8
            )
        )
        let confirmation = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"confirmation_required","index":2,"message":"是否锁定屏幕？"}"#
                    .utf8
            )
        )
        let started = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"action_started","index":1,"description":"设定音量","risk":"R1","status":"running"}"#
                    .utf8
            )
        )
        let finished = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"action_finished","index":1,"description":"设定音量","status":"success","message":"已设为30%"}"#
                    .utf8
            )
        )
        let completed = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"turn_completed","transcript":"音量调到30%，锁屏","reply":"等待确认","duration":1.0}"#
                    .utf8
            )
        )

        client.handle(plan)
        client.handle(started)
        client.handle(finished)
        client.handle(plan)
        client.handle(confirmation)
        client.handle(completed)

        XCTAssertEqual(client.confirmation?.index, 2)
        XCTAssertEqual(client.actions[0].status, "success")
        XCTAssertEqual(client.actions[0].message, "已设为30%")
        XCTAssertEqual(client.actions[1].status, "waiting_confirmation")
    }

    @MainActor
    func testDictationTurnCompletedDoesNotPersistHistory() throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = directory.appendingPathComponent("history.json")
        let store = HistoryStore(
            fileURL: file,
            userDefaults: makeHistoryDefaults()
        )
        let client = EngineClient(historyStore: store)
        let event = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"turn_completed","transcript":"私密正文","reply":"已写入","history_eligible":false}"#
                    .utf8
            )
        )

        client.handle(event)

        XCTAssertTrue(client.historyStore.entries.isEmpty)
        XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
        try? FileManager.default.removeItem(at: directory)
    }

    @MainActor
    func testConfirmationCancelledClearsPendingAction() throws {
        let client = EngineClient()
        let plan = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"plan","steps":[{"index":1,"description":"电源与锁屏","risk":"R3"}]}"#
                    .utf8
            )
        )
        let confirmation = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"confirmation_required","index":1,"risk":"R3","token":"opaque-token","message":"确认执行？"}"#
                    .utf8
            )
        )
        let cancelled = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"confirmation_cancelled","index":1,"token":"opaque-token","message":"播报已打断，待确认任务和原倒计时已取消"}"#
                    .utf8
            )
        )

        client.handle(plan)
        client.handle(confirmation)
        client.handle(cancelled)

        XCTAssertNil(client.confirmation)
        XCTAssertEqual(client.actions.first?.status, "cancelled")
        XCTAssertEqual(client.errorMessage, "播报已打断，待确认任务和原倒计时已取消")
    }

    @MainActor
    func testAbortCancelsPendingConfirmationAndTimer() async throws {
        let client = EngineClient()
        let plan = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"plan","steps":[{"index":1,"description":"退出 Notes","risk":"R2"}]}"#
                    .utf8
            )
        )
        let confirmation = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"confirmation_required","index":1,"risk":"R2","token":"short-lived","timeout_seconds":0.05,"message":"确认执行？"}"#
                    .utf8
            )
        )
        client.handle(plan)
        client.handle(confirmation)
        XCTAssertEqual(client.confirmation?.token, "short-lived")

        client.abort()
        try await Task.sleep(nanoseconds: 100_000_000)

        XCTAssertNil(client.confirmation)
        XCTAssertEqual(client.actions.first?.status, "cancelled")
        XCTAssertNil(client.errorMessage)
    }

    @MainActor
    func testNewFinalTranscriptDoesNotShowPriorReplyDuringThinking() throws {
        let client = EngineClient()
        let decoder = JSONDecoder()
        func send(_ message: String) throws {
            client.handle(try decoder.decode(EngineEvent.self, from: Data(message.utf8)))
        }

        try send(#"{"type":"assistant_reply","text":"上轮合成回答"}"#)
        client.rerun("新的合成问题")
        try send(#"{"type":"transcribing","active":true}"#)
        try send(#"{"type":"transcribing","active":false}"#)
        try send(#"{"type":"transcript","text":"新的合成问题","final":true,"continues_plan":false}"#)
        XCTAssertEqual(client.status, .thinking)
        XCTAssertEqual(client.transcript, "新的合成问题")
        XCTAssertEqual(client.reply, "")
        try send(#"{"type":"assistant_reply","text":"新一轮完整答复"}"#)
        XCTAssertEqual(client.reply, "新一轮完整答复")

        client.abort()
        try send(#"{"type":"transcript","text":"取消后晚到","final":true,"continues_plan":false}"#)
        XCTAssertEqual(client.reply, "新一轮完整答复", "已停止的 idle 回合不应把旧内容当新答复清理")

        try send(#"{"type":"confirmation_required","index":2,"risk":"R2","token":"current","timeout_seconds":25}"#)
        try send(#"{"type":"assistant_reply","text":"本轮待确认说明"}"#)
        try send(#"{"type":"transcript","text":"确认执行","final":true,"continues_plan":true}"#)
        XCTAssertEqual(client.reply, "本轮待确认说明")
        XCTAssertEqual(client.confirmation?.token, "current")
    }

    @MainActor
    func testRerunClearsPreviousPlanState() throws {
        let client = EngineClient()
        let plan = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"plan","steps":[{"index":1,"description":"设定音量","risk":"R1"}]}"#
                    .utf8
            )
        )
        let confirmation = try JSONDecoder().decode(
            EngineEvent.self,
            from: Data(
                #"{"type":"confirmation_required","index":1,"message":"确认执行？"}"#
                    .utf8
            )
        )

        client.handle(plan)
        client.handle(confirmation)
        client.rerun("音量调到30%，锁屏")

        XCTAssertTrue(client.actions.isEmpty)
        XCTAssertNil(client.confirmation)
        XCTAssertFalse(client.undoAvailable)
    }
}
