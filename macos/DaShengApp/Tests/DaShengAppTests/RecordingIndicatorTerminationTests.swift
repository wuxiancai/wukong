import Foundation
import XCTest
@testable import DaShengApp

final class RecordingIndicatorTerminationTests: XCTestCase {
    @MainActor
    func testPauseAndAbortWaitForCaptureRelease() throws {
        for pause in [true, false] {
            let engine = EngineClient()
            let decoder = JSONDecoder()
            engine.handle(try decoder.decode(EngineEvent.self, from: Data(#"{"type":"recording","active":true}"#.utf8)))
            if pause { engine.pauseMicrophone(seconds: 900) } else { engine.abort() }
            XCTAssertTrue(engine.microphoneActive)
            engine.handle(try decoder.decode(EngineEvent.self, from: Data(#"{"type":"recording","active":false}"#.utf8)))
            XCTAssertFalse(engine.microphoneActive)
        }
    }

    @MainActor
    func testPauseNotificationsDoNotHideAnOpenCapture() throws {
        for message in [#"{"type":"safety_blocked","reason":"system_session_suspended"}"#,
                        #"{"type":"microphone_busy"}"#] {
            let engine = EngineClient()
            let decoder = JSONDecoder()
            engine.handle(try decoder.decode(EngineEvent.self, from: Data(#"{"type":"recording","active":true}"#.utf8)))
            engine.handle(try decoder.decode(EngineEvent.self, from: Data(message.utf8)))
            XCTAssertEqual(engine.status, .paused)
            XCTAssertTrue(engine.microphoneActive)
            engine.handle(try decoder.decode(EngineEvent.self, from: Data(#"{"type":"recording","active":false}"#.utf8)))
            XCTAssertFalse(engine.microphoneActive)
        }
    }

    @MainActor
    func testRecordingEndsOnTerminalEventNotUnrelatedError() throws {
        let engine = EngineClient()
        func deliver(_ json: String) throws {
            engine.handle(try JSONDecoder().decode(EngineEvent.self, from: Data(json.utf8)))
        }
        try deliver(#"{"type":"recording","active":true}"#)
        try deliver(#"{"type":"error","code":"INVALID_PAUSE"}"#)
        XCTAssertTrue(engine.microphoneActive)
        try deliver(#"{"type":"engine_stopped"}"#)
        XCTAssertFalse(engine.microphoneActive)
    }
}
