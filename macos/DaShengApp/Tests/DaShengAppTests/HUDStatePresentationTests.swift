import Foundation
import XCTest
@testable import DaShengApp

final class HUDStatePresentationTests: XCTestCase {
    @MainActor
    func testProtectionAndPermissionsOverrideStaleTranscribingPresentation() throws {
        let domain = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: domain))
        defer { defaults.removePersistentDomain(forName: domain) }
        let unusedHistory = FileManager.default.temporaryDirectory.appendingPathComponent(domain)
        let client = EngineClient(historyStore: HistoryStore(fileURL: unusedHistory, userDefaults: defaults))

        func handle(_ json: String) throws {
            client.handle(try JSONDecoder().decode(EngineEvent.self, from: Data(json.utf8)))
        }
        func phase() -> HUDOrbPhase {
            HUDOrbPhase.resolve(status: client.status, isTranscribing: client.isTranscribing)
        }

        try handle(#"{"type":"transcribing","active":true}"#)
        XCTAssertEqual(phase(), .recognizing)
        try handle(#"{"type":"safety_blocked","reason":"screen_locked"}"#)
        XCTAssertEqual(phase().title(language: .simplifiedChinese), "麦克风已暂停")
        XCTAssertEqual(phase().title(language: .english), "Microphone paused")
        XCTAssertEqual(phase().webState, "idle")
        XCTAssertFalse(phase().prompt(language: .english).contains("Click the orb"))

        try handle(#"{"type":"state","value":"permission_needed"}"#)
        XCTAssertEqual(phase().title(language: .simplifiedChinese), "需要权限")
        XCTAssertEqual(phase().title(language: .english), "Permission needed")
        XCTAssertEqual(phase().webState, "idle")

        try handle(#"{"type":"state","value":"speaking"}"#)
        XCTAssertEqual(phase(), .speaking)
        try handle(#"{"type":"error","code":"synthetic"}"#)
        XCTAssertEqual(phase(), .error)
        try handle(#"{"type":"state","value":"idle"}"#)
        XCTAssertEqual(phase(), .idle)
        try handle(#"{"type":"recording","active":true}"#)
        XCTAssertEqual(phase(), .listening)
        try handle(#"{"type":"transcribing","active":true}"#)
        XCTAssertEqual(phase(), .recognizing)
        try handle(#"{"type":"transcribing","active":false}"#)
        XCTAssertEqual(phase(), .thinking)
        try handle(#"{"type":"confirmation_required","index":1,"risk":"R3","token":"synthetic"}"#)
        XCTAssertEqual(client.confirmation?.token, "synthetic")
        XCTAssertEqual(phase(), .thinking)
    }

    func testProtectionAndPermissionsAreNotIdleEvenWithoutTranscribing() {
        for status in [AgentStatus.paused, .permissionNeeded] {
            let phase = HUDOrbPhase.resolve(status: status, isTranscribing: false)
            XCTAssertNotEqual(phase, .idle)
            XCTAssertEqual(phase.title(language: .english), status.title(language: .english))
        }
    }
}
