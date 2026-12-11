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

    @MainActor
    func testHUDStateTranscriptAndReplyComeFromDistinctEngineEvents() throws {
        let client = EngineClient()
        let decoder = JSONDecoder()
        func receive(_ json: String) throws {
            client.handle(try decoder.decode(EngineEvent.self, from: Data(json.utf8)))
        }

        try receive(#"{"type":"recording","active":true}"#)
        try receive(#"{"type":"audio_level","level":0.6}"#)
        XCTAssertEqual(client.status, .listening)
        XCTAssertEqual(client.transcript, "")
        XCTAssertEqual(client.reply, "")

        try receive(#"{"type":"recording","active":false}"#)
        try receive(#"{"type":"transcribing","active":true}"#)
        XCTAssertTrue(client.isTranscribing)
        XCTAssertEqual(client.transcript, "")
        XCTAssertEqual(client.reply, "")

        try receive(#"{"type":"transcribing","active":false}"#)
        try receive(#"{"type":"transcript","text":"合成转写","final":true}"#)
        XCTAssertFalse(client.isTranscribing)
        XCTAssertEqual(client.status, .thinking)
        XCTAssertEqual(client.transcript, "合成转写")
        XCTAssertEqual(client.reply, "")

        try receive(#"{"type":"assistant_reply","text":"合成回复"}"#)
        XCTAssertEqual(client.transcript, "合成转写")
        XCTAssertEqual(client.reply, "合成回复")

        try receive(#"{"type":"recording","active":true}"#)
        XCTAssertEqual(client.status, .listening)
        XCTAssertEqual(client.transcript, "")
        XCTAssertEqual(client.reply, "")
    }

    @MainActor
    func testThinkingFeedbackStartsAfterTranscriptionAndClearsOnExit() async throws {
        let domain = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: domain))
        defer { defaults.removePersistentDomain(forName: domain) }
        let history = HistoryStore(
            fileURL: FileManager.default.temporaryDirectory.appendingPathComponent(domain),
            userDefaults: defaults
        )
        let client = EngineClient(thinkingFeedbackDelaySeconds: 0.03, historyStore: history)
        func handle(_ json: String) throws {
            client.handle(try JSONDecoder().decode(EngineEvent.self, from: Data(json.utf8)))
        }
        try handle(#"{"type":"transcribing","active":true}"#)
        try await Task.sleep(for: .milliseconds(80))
        XCTAssertFalse(client.thinkingFeedbackVisible, "Recognizing is not elapsed Thinking")

        try handle(#"{"type":"transcribing","active":false}"#)
        XCTAssertFalse(client.thinkingFeedbackVisible, "Thinking starts a new interval")
        try await Task.sleep(for: .milliseconds(80))
        XCTAssertTrue(client.thinkingFeedbackVisible)
        try handle(#"{"type":"confirmation_required","index":1,"risk":"R3","token":"fixture-wait"}"#)
        XCTAssertFalse(client.thinkingFeedbackVisible, "Approval waiting is not Thinking")
        try await Task.sleep(for: .milliseconds(60))
        XCTAssertFalse(client.thinkingFeedbackVisible)
        try handle(#"{"type":"safety_paused","reason":"secure_input"}"#)
        XCTAssertFalse(client.thinkingFeedbackVisible)
        try await Task.sleep(for: .milliseconds(60))
        XCTAssertFalse(client.thinkingFeedbackVisible)
    }

    @MainActor
    private final class FeedbackClock {
        var sleepers: [(Double, CheckedContinuation<Void, Never>)] = []

        func wait(_ seconds: Double) async {
            await withCheckedContinuation { continuation in
                sleepers.append((seconds, continuation))
            }
        }

        func advanceNext() {
            if !sleepers.isEmpty {
                sleepers.removeFirst().1.resume()
            }
        }
    }

    @MainActor
    func testCanceledThinkingTimerCannotShowForTheNextTurn() async throws {
        let domain = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: domain))
        defer { defaults.removePersistentDomain(forName: domain) }
        let history = HistoryStore(
            fileURL: FileManager.default.temporaryDirectory.appendingPathComponent(domain),
            userDefaults: defaults
        )
        let clock = FeedbackClock()
        defer {
            while !clock.sleepers.isEmpty { clock.advanceNext() }
        }
        let client = EngineClient(historyStore: history, waitForThinkingFeedback: clock.wait)
        func letTasksRun() async {
            for _ in 0..<40 { await Task.yield() }
        }

        client.status = .thinking
        await letTasksRun()
        XCTAssertEqual(clock.sleepers.map(\.0), [3], "Only the unmodified default delay is scheduled")
        client.status = .idle
        client.status = .thinking
        await letTasksRun()
        XCTAssertEqual(clock.sleepers.count, 2)

        clock.advanceNext()
        await letTasksRun()
        XCTAssertFalse(client.thinkingFeedbackVisible)
        clock.advanceNext()
        await letTasksRun()
        XCTAssertTrue(client.thinkingFeedbackVisible)
        client.status = .speaking
        XCTAssertFalse(client.thinkingFeedbackVisible)
    }

    func testProtectionAndPermissionsAreNotIdleEvenWithoutTranscribing() {
        for status in [AgentStatus.paused, .permissionNeeded] {
            let phase = HUDOrbPhase.resolve(status: status, isTranscribing: false)
            XCTAssertNotEqual(phase, .idle)
            XCTAssertEqual(phase.title(language: .english), status.title(language: .english))
        }
    }
}
