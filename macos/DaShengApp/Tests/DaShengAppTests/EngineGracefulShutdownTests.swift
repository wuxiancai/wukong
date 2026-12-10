import Darwin
import Foundation
import XCTest
@testable import DaShengApp

final class EngineGracefulShutdownTests: XCTestCase {
    private func makeDirectory() throws -> URL {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        return root
    }

    @MainActor
    private func makeClient(root: URL) throws -> EngineClient {
        let defaults = try XCTUnwrap(UserDefaults(suiteName: root.lastPathComponent))
        return EngineClient(historyStore: HistoryStore(fileURL: root.appendingPathComponent("history.json"),
                                                       userDefaults: defaults))
    }

    private func launch(in root: URL, script: String, arguments: [String] = []) -> EngineLaunch {
        EngineLaunch(executable: URL(fileURLWithPath: "/bin/sh"),
                     arguments: ["-c", script, "fixture"] + arguments, workingDirectory: root, resourceRoot: nil)
    }

    @MainActor
    func testStoppingWaitsForOwnedWorkerCleanup() throws {
        let root = try makeDirectory()
        defer { try? FileManager.default.removeItem(at: root) }
        let audio = root.appendingPathComponent("fixture.wav")
        try Data([0x52, 0x49, 0x46, 0x46]).write(to: audio)
        let client = try makeClient(root: root)
        let script = #"""
        IFS= read -r line || exit 9
        case "$line" in *shutdown*) ;; *) exit 10;; esac
        /bin/sleep 0.12
        /bin/rm -f -- "$1"
        """#
        client.start(launch: launch(in: root, script: script, arguments: [audio.path]))
        client.stop()
        XCTAssertFalse(FileManager.default.fileExists(atPath: audio.path))
        XCTAssertEqual(client.status, .idle)
    }

    @MainActor
    func testUnresponsiveWorkerGetsTerminationOnlyAfterGrace() async throws {
        let root = try makeDirectory()
        defer { try? FileManager.default.removeItem(at: root) }
        let pidFile = root.appendingPathComponent("worker.pid")
        let client = try makeClient(root: root)
        client.start(launch: launch(in: root, script: #"""
            printf '%s\n' "$$" > "$1"
            exec /bin/sleep 4
            """#, arguments: [pidFile.path]))

        let ready = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            ((try? String(contentsOf: pidFile, encoding: .utf8)) ?? "").contains("\n")
        }, object: nil)
        await fulfillment(of: [ready], timeout: 2)
        let pid = try XCTUnwrap(Int32(String(contentsOf: pidFile, encoding: .utf8)
            .trimmingCharacters(in: .whitespacesAndNewlines)))
        let started = ProcessInfo.processInfo.systemUptime
        client.stop(shutdownGrace: 0.15, terminationGrace: 0.8)

        XCTAssertGreaterThanOrEqual(ProcessInfo.processInfo.systemUptime - started, 0.13)
        XCTAssertEqual(Darwin.kill(pid, 0), -1)
        XCTAssertEqual(client.status, .idle)
    }

    @MainActor
    func testIndicatorRemainsActiveUntilOwnedWorkerActuallyExits() async throws {
        let root = try makeDirectory()
        defer { try? FileManager.default.removeItem(at: root) }
        let release = root.appendingPathComponent("release")
        let fixture = launch(in: root, script: #"""
            trap '' TERM
            printf '%s\n' '{"type":"recording","active":true}'
            i=0
            while [ ! -f "$1" ] && [ "$i" -lt 200 ]; do
                i=$((i+1))
                /bin/sleep 0.02
            done
            """#, arguments: [release.path])
        let client = try makeClient(root: root)
        let label = RecordingMenuBarLabel(engine: client, idleLabel: "idle", recordingLabel: "recording")
        defer {
            try? Data().write(to: release)
            client.stop(shutdownGrace: 0.4, terminationGrace: 0.2)
        }
        client.start(launch: fixture)
        for _ in 0..<100 where !client.microphoneActive {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTAssertEqual(label.iconName, "mic.fill")

        client.stop(shutdownGrace: 0.05, terminationGrace: 0.05)
        XCTAssertEqual(client.status, .error, "The test worker is still running")
        XCTAssertTrue(client.microphoneActive)
        XCTAssertEqual(label.iconName, "mic.fill")
        XCTAssertEqual(label.statusLabel, "recording")

        try Data().write(to: release)
        for _ in 0..<100 where client.microphoneActive {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTAssertFalse(client.microphoneActive)
        XCTAssertEqual(label.iconName, "waveform")
    }

    @MainActor
    func testOldWorkerOutputCannotAffectReplacement() async throws {
        let root = try makeDirectory()
        defer { try? FileManager.default.removeItem(at: root) }
        let client = try makeClient(root: root)
        let old = launch(in: root, script: #"""
            printf '%s\n' '{"type":"assistant_reply","text":"old initial"}'
            IFS= read -r line || exit 1
            printf '%s\n' '{"type":"assistant_reply","text":"old late"}'
            """#)
        let next = launch(in: root, script: #"""
            printf '%s\n' '{"type":"assistant_reply","text":"new reply"}'
            IFS= read -r line
            """#)
        client.start(launch: old)
        for _ in 0..<100 where client.reply != "old initial" {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTAssertEqual(client.reply, "old initial")
        client.stop()
        client.start(launch: next)
        defer { client.stop() }

        for _ in 0..<100 where client.reply != "new reply" {
            XCTAssertNotEqual(client.reply, "old late")
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTAssertEqual(client.reply, "new reply")
    }
}
