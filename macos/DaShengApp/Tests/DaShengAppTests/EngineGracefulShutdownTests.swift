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
    @MainActor
    func testSemanticWithdrawalOnBrokenPipeStopsOldOwnedWorker() async throws {
        let root = try makeDirectory()
        defer { try? FileManager.default.removeItem(at: root) }
        let pidFile = root.appendingPathComponent("worker.pid")
        let client = try makeClient(root: root)
        let fixture = launch(in: root, script: #"""
            exec 0<&-
            printf '%s\n' "$$" > "$1"
            exec /bin/sleep 5
            """#, arguments: [pidFile.path])
        defer { client.stop(shutdownGrace: 0.0, terminationGrace: 0.5) }
        client.start(launch: fixture)
        let ready = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            ((try? String(contentsOf: pidFile, encoding: .utf8)) ?? "").contains("\n")
        }, object: nil)
        await fulfillment(of: [ready], timeout: 2)
        let pid = try XCTUnwrap(Int32(try String(contentsOf: pidFile, encoding: .utf8)
            .trimmingCharacters(in: .whitespacesAndNewlines)))
        XCTAssertEqual(Darwin.kill(pid, 0), 0, "The old engine exists before the request.")
        client.disableSemantic()
        XCTAssertEqual(Darwin.kill(pid, 0), -1, "An old engine with failed revocation IPC may not continue.")
        XCTAssertFalse(client.engineReady)
        XCTAssertEqual(client.semanticStatus, "engine_stopped_after_semantic_ipc_failure")
    }

    @MainActor
    func testSemanticConsentFrameRefusesFullKernelPipeWithoutBlocking() throws {
        let pipe = Pipe()
        let writer = pipe.fileHandleForWriting
        let descriptor = writer.fileDescriptor
        let flags = fcntl(descriptor, F_GETFL)
        XCTAssertGreaterThanOrEqual(flags, 0)
        XCTAssertEqual(fcntl(descriptor, F_SETFL, flags | O_NONBLOCK), 0)
        var byte: UInt8 = 0x20
        var written = 0
        while Darwin.write(descriptor, &byte, 1) == 1 { written += 1 }
        XCTAssertEqual(errno, EAGAIN)
        XCTAssertGreaterThan(written, 0)
        XCTAssertEqual(fcntl(descriptor, F_SETFL, flags), 0)
        let entryFlags = fcntl(descriptor, F_GETFL)
        XCTAssertEqual(entryFlags & O_NONBLOCK, flags & O_NONBLOCK)
        let started = ProcessInfo.processInfo.systemUptime
        XCTAssertFalse(EngineClient.writeSemanticControlFrame(
            EngineCommand(type: "configure_semantic", value: false), to: writer
        ))
        XCTAssertLessThan(ProcessInfo.processInfo.systemUptime - started, 0.25)
        XCTAssertEqual(fcntl(descriptor, F_GETFL), entryFlags, "Other IPC must keep its original flags.")
        try writer.close()
        try pipe.fileHandleForReading.close()
    }

    @MainActor
    func testOldEngineIsStoppedIfSwitchEnqueuedWithoutRetirementAcknowledgment() async throws {
        try await assertSemanticSwitch(acknowledgeOldRetirement: false)
    }

    @MainActor
    func testAValidRetirementAckDoesNotRequireTheLaterSampleToMeetTheAckDeadline() async throws {
        try await assertSemanticSwitch(acknowledgeOldRetirement: true)
    }

    @MainActor
    private func assertSemanticSwitch(acknowledgeOldRetirement: Bool) async throws {
        let root = try makeDirectory()
        defer { try? FileManager.default.removeItem(at: root) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: root.lastPathComponent))
        var stored = Set<String>()
        let client = EngineClient(
            historyStore: HistoryStore(fileURL: root.appendingPathComponent("history.json"),
                                       userDefaults: defaults),
            semanticCredentialStore: SemanticCredentialStore(
                save: { _, profile in stored.insert(profile).inserted },
                read: { _ in nil }, remove: { stored.remove($0) }
            ),
            semanticConsentAckTimeout: 0.2
        )
        let pidFile = root.appendingPathComponent("worker.pid")
        let switchFile = root.appendingPathComponent("switch.received")
        let fixture = launch(in: root, script: #"""
            printf '%s\n' "$$" > "$1"
            while IFS= read -r line; do
                case "$line" in
                    *discover_semantic_models*)
                        id=$(printf '%s' "$line" | /usr/bin/sed -n 's/.*"id":"\([^"]*\)".*/\1/p')
                        printf '{"type":"semantic_catalog","code":"listed","id":"%s","models":["fixture-model"]}\n' "$id" ;;
                    *configure_semantic*)
                        printf 'received\n' > "$2"
                        if [ "$3" = "ack" ]; then
                            id=$(printf '%s' "$line" | /usr/bin/sed -n 's/.*"id":"\([^"]*\)".*/\1/p')
                            profile=$(printf '%s' "$line" | /usr/bin/sed -n 's/.*"profile":"\([^"]*\)".*/\1/p')
                            printf '{"type":"semantic_consent_ack","id":"%s","value":"retired"}\n' "$id"
                            /bin/sleep 0.4
                            printf '{"type":"semantic_settings","value":"enabled","code":"applied","token":"%s","active":false}\n' "$profile"
                        fi
                        exec /bin/sleep 5 ;;
                esac
            done
            """#, arguments: [pidFile.path, switchFile.path, acknowledgeOldRetirement ? "ack" : "drop"])
        defer { client.stop(shutdownGrace: 0.0, terminationGrace: 0.5) }
        client.start(launch: fixture)
        client.engineReady = true
        client.discoverSemantic(endpoint: "https://fixture.invalid/v1", key: "synthetic-key")
        for _ in 0..<100 where client.semanticModels.isEmpty {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTAssertEqual(client.semanticModels, ["fixture-model"])
        client.configureSemantic(model: "fixture-model", thinking: false,
                                 control: .reasoningEffort, consent: true, noTraining: true)
        for _ in 0..<100 where !client.semanticEnabled &&
            client.semanticStatus != "engine_stopped_after_semantic_ipc_failure" {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        let pid = try XCTUnwrap(Int32(try String(contentsOf: pidFile, encoding: .utf8)
            .trimmingCharacters(in: .whitespacesAndNewlines)))
        XCTAssertTrue(FileManager.default.fileExists(atPath: switchFile.path), "As opposed to a broken write, the old process read the request.")
        if acknowledgeOldRetirement {
            XCTAssertEqual(Darwin.kill(pid, 0), 0)
            XCTAssertTrue(client.semanticEnabled)
            XCTAssertEqual(client.semanticStatus, "applied")
            XCTAssertEqual(stored.count, 1)
            client.disableSemantic()
        } else {
            XCTAssertEqual(Darwin.kill(pid, 0), -1)
            XCTAssertFalse(client.engineReady)
            XCTAssertFalse(client.semanticEnabled)
            XCTAssertTrue(stored.isEmpty, "Failed switch must remove the fresh draft key.")
            XCTAssertEqual(client.semanticStatus, "engine_stopped_after_semantic_ipc_failure")
        }
    }

}
