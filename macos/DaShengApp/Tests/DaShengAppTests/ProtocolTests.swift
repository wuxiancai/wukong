import Foundation
import XCTest
@testable import DaShengApp

final class ProtocolTests: XCTestCase {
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

    func testEngineEventDecodesTranscript() throws {
        let data = #"{"type":"transcript","text":"开个终端","final":true}"#
            .data(using: .utf8)!
        let event = try JSONDecoder().decode(EngineEvent.self, from: data)

        XCTAssertEqual(event.type, "transcript")
        XCTAssertEqual(event.text, "开个终端")
        XCTAssertEqual(event.final, true)
    }

    func testAgentStatusUsesPresentationLabelsNotOnlyColor() {
        XCTAssertEqual(AgentStatus.listening.title, "正在聆听")
        XCTAssertEqual(AgentStatus.listening.symbol, "mic.fill")
    }
}
