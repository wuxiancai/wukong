import AppKit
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
            XCTAssertFalse(kind.title.isEmpty)
            XCTAssertFalse(kind.purpose.isEmpty)
        }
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
    func testHUDPanelIsBorderlessNonactivatingAndNonkey() {
        let engine = EngineClient()
        let controller = HUDController(engine: engine)

        XCTAssertTrue(controller.usesNonactivatingStyle)
        XCTAssertFalse(controller.panel.canBecomeKey)
        XCTAssertFalse(controller.panel.canBecomeMain)
        XCTAssertTrue(controller.panel.collectionBehavior.contains(.fullScreenAuxiliary))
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
}
