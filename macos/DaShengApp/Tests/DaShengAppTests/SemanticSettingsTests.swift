import Foundation
import XCTest
@testable import DaShengApp

final class SemanticSettingsTests: XCTestCase {
    func testPurposeSeparatedFromSpeechKeychainServiceWithoutOpeningKeychain() {
        XCTAssertEqual(CloudConnectionPurpose.speechRecognition.service(bundleIdentifier: "synthetic.app"),
                       "synthetic.app.asr")
        XCTAssertEqual(CloudConnectionPurpose.semanticInterpretation.service(bundleIdentifier: "synthetic.app"),
                       "synthetic.app.semantic")
    }

    func testNeverUsePreviousConnectionKeyAtNewEndpoint() {
        let saved = ASRConnection(endpoint: "https://previous.invalid/v1", apiKey: "test-key")
        XCTAssertEqual(SemanticConnectionDraft.resolve(endpoint: " https://previous.invalid/v1/ ",
                                                      explicitKey: "", saved: saved)?.apiKey, "test-key")
        XCTAssertNil(SemanticConnectionDraft.resolve(endpoint: "https://next.invalid/v1", explicitKey: "", saved: saved))
        XCTAssertNil(SemanticConnectionDraft.resolve(endpoint: "https://next.invalid/v1", explicitKey: "", saved: nil))
    }

    func testOffNeverClaimsProviderDefaultStopsThinking() {
        XCTAssertFalse(SemanticThinkingControl.providerDefault.supportsDisabling)
        XCTAssertTrue(SemanticThinkingControl.reasoningEffort.supportsDisabling)
        XCTAssertTrue(SemanticThinkingControl.enableThinking.supportsDisabling)
    }

    func testSemanticConsentHasIndependentProtocolFieldsAndDecodesOnlyNonSecretSettings() throws {
        let request = EngineCommand(type: "configure_semantic", value: true, token: "synthetic-model",
                                    profile: "synthetic-uid", catalog: "synthetic-catalog",
                                    thinking: false, thinkingControl: "reasoning_effort",
                                    consent: true, noTraining: true)
        let wire = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(request))
                                      as? [String: Any])
        XCTAssertEqual(wire["thinking"] as? Bool, false)
        XCTAssertEqual(wire["thinkingControl"] as? String, "reasoning_effort")
        XCTAssertEqual(wire["consent"] as? Bool, true)
        XCTAssertEqual(wire["noTraining"] as? Bool, true)
        XCTAssertNil(wire["apiKey"])

        let metadata = #"{"type":"semantic_settings","value":"enabled","text":"synthetic-model","thinking":false,"thinking_control":"reasoning_effort","endpoint":"https://synthetic.invalid/v1"}"#
        let event = try JSONDecoder().decode(EngineEvent.self, from: Data(metadata.utf8))
        XCTAssertEqual(event.thinking, false)
        XCTAssertEqual(event.thinkingControl, "reasoning_effort")
        XCTAssertEqual(event.endpoint, "https://synthetic.invalid/v1")
    }
}
