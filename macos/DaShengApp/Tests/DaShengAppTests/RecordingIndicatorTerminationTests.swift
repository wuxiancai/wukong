import Foundation
import XCTest
@testable import DaShengApp

final class RecordingIndicatorTerminationTests: XCTestCase {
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
