import Foundation
import XCTest
@testable import DaShengApp

final class PrivacyClearResultTests: XCTestCase {
    @MainActor
    private func fixture(_ body: (EngineClient, HistoryStore, URL) throws -> Void) throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let file = dir.appendingPathComponent("history.json")
        let suite = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer {
            try? FileManager.default.removeItem(at: dir)
            defaults.removePersistentDomain(forName: suite)
        }
        let history = HistoryStore(fileURL: file, userDefaults: defaults)
        history.add(HistoryEntry(transcript: "Synthetic prompt", intent: "fixture", result: "Synthetic reply", duration: 0))
        let client = EngineClient(historyStore: history)
        try event(#"{"type":"privacy_stats","privacy_total":4,"privacy_bytes":21,"privacy_action_audit_bytes":6,"privacy_risk_audit_bytes":10}"#, to: client)
        try body(client, history, file)
    }

    @MainActor
    private func event(_ json: String, to client: EngineClient) throws {
        client.handle(try JSONDecoder().decode(EngineEvent.self, from: Data(json.utf8)))
    }

    @MainActor
    func testHistorySuccessDoesNotImplyStatsClearedWithNoEngineOrFailure() throws {
        try fixture { client, history, file in
            client.clearPrivacyData()
            XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
            XCTAssertTrue(history.entries.isEmpty)
            XCTAssertEqual(client.privacyHistoryClearResult, .cleared)
            XCTAssertEqual(client.privacyUsageClearResult, .notSent)
            XCTAssertEqual(client.privacyUsage.total, 4)

            var request: EngineCommand?
            client.clearPrivacyData(sendUsageClear: { request = $0; return true })
            let id = try XCTUnwrap(request?.id)
            XCTAssertEqual(client.privacyUsageClearResult, .unconfirmed)
            try event(#"{"type":"privacy_clear_result","value":"cleared"}"#, to: client)
            XCTAssertEqual(client.privacyUsageClearResult, .unconfirmed)
            try event("""
                {"type":"privacy_clear_result","id":"\(id)","value":"failed"}
                """, to: client)
            XCTAssertEqual(client.privacyUsageClearResult, .failed)
            XCTAssertEqual(client.privacyHistoryClearResult, .cleared)
            XCTAssertEqual(client.privacyUsage.total, 4)
        }
    }

    @MainActor
    func testHistoryErrorIsPreservedAndOnlyTheMatchingStatsReceiptReportsSuccess() throws {
        try fixture { client, history, file in
            let original = history.entries
            try FileManager.default.removeItem(at: file)
            try FileManager.default.createDirectory(at: file, withIntermediateDirectories: false)

            var requests: [EngineCommand] = []
            let fakeSend: (EngineCommand) -> Bool = { requests.append($0); return true }
            client.clearPrivacyData(sendUsageClear: fakeSend)
            client.clearPrivacyData(sendUsageClear: fakeSend)
            XCTAssertEqual(requests.map(\.type), ["clear_privacy_usage", "clear_privacy_usage"])
            XCTAssertEqual(client.privacyHistoryClearResult, .failed)
            XCTAssertTrue(history.hasDeletionError)
            XCTAssertEqual(history.entries, original)

            try event(#"{"type":"privacy_stats","privacy_total":0,"privacy_action_audit_bytes":6,"privacy_risk_audit_bytes":10}"#, to: client)
            try event("""
                {"type":"privacy_clear_result","id":"\(requests[0].id)","value":"cleared"}
                """, to: client)
            XCTAssertEqual(client.privacyUsage.total, 0)
            XCTAssertEqual(client.privacyUsageClearResult, .unconfirmed)
            try event("""
                {"type":"privacy_clear_result","id":"\(requests[1].id)","value":"cleared"}
                """, to: client)
            XCTAssertEqual(client.privacyUsageClearResult, .cleared)
            XCTAssertEqual(client.privacyHistoryClearResult, .failed)
            XCTAssertEqual(client.privacyUsage.actionAuditBytes, 6)
            XCTAssertEqual(client.privacyUsage.riskAuditBytes, 10)
        }
    }

    @MainActor
    func testSafetyBlockAndMissingEngineReceiptNeverBecomeSuccess() throws {
        try fixture { client, _, _ in
            var request: EngineCommand?
            let fakeSend: (EngineCommand) -> Bool = { request = $0; return true }
            client.clearPrivacyData(sendUsageClear: fakeSend)
            let blockedID = try XCTUnwrap(request?.id)
            try event("""
                {"type":"privacy_clear_result","id":"\(blockedID)","value":"blocked"}
                """, to: client)
            XCTAssertEqual(client.privacyUsageClearResult, .blocked)
            XCTAssertEqual(client.privacyUsage.total, 4)

            client.clearPrivacyData(sendUsageClear: fakeSend)
            let stoppedID = try XCTUnwrap(request?.id)
            try event(#"{"type":"engine_stopped"}"#, to: client)
            try event("""
                {"type":"privacy_clear_result","id":"\(stoppedID)","value":"cleared"}
                """, to: client)
            XCTAssertEqual(client.privacyUsageClearResult, .unconfirmed)
        }
    }
}
