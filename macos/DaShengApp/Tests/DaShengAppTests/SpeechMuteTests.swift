import Foundation
import XCTest
@testable import DaShengApp

final class SpeechMuteTests: XCTestCase {
    @MainActor
    func testSystemOutputMuteDoesNotSetSpeechMuteOrClearIt() throws {
        let client = EngineClient()
        let decoder = JSONDecoder()
        client.handle(try decoder.decode(EngineEvent.self, from: Data(
            #"{"type":"audio_state","volume":30,"muted":true}"#.utf8
        )))
        XCTAssertFalse(client.isMuted)
        XCTAssertEqual(client.volume, 30)

        client.handle(try decoder.decode(EngineEvent.self, from: Data(
            #"{"type":"muted","active":true}"#.utf8
        )))
        client.handle(try decoder.decode(EngineEvent.self, from: Data(
            #"{"type":"audio_state","volume":45,"muted":false}"#.utf8
        )))
        XCTAssertTrue(client.isMuted)
        XCTAssertEqual(client.volume, 45)
    }
}
