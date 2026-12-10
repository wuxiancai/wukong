import Foundation
import XCTest
@testable import DaShengApp

final class RecordingMenuBarLabelTests: XCTestCase {
    @MainActor
    func testMenuBarLabelTracksRecordingEventsWithoutOpeningTheHUD() throws {
        let engine = EngineClient()
        let label = RecordingMenuBarLabel(engine: engine, idleLabel: "idle", recordingLabel: "recording")
        let decoder = JSONDecoder()
        XCTAssertEqual(label.iconName, "waveform")
        XCTAssertEqual(label.statusLabel, "idle")

        engine.handle(try decoder.decode(EngineEvent.self, from: Data(
            #"{"type":"recording","active":true}"#.utf8
        )))
        XCTAssertEqual(label.iconName, "mic.fill")
        XCTAssertEqual(label.statusLabel, "recording")

        engine.handle(try decoder.decode(EngineEvent.self, from: Data(
            #"{"type":"recording","active":false}"#.utf8
        )))
        XCTAssertEqual(label.iconName, "waveform")
        XCTAssertEqual(label.statusLabel, "idle")
    }
}
