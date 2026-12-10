import AppKit
import Combine
import Foundation
import XCTest
@testable import DaShengApp

final class HistoryExpiryTests: XCTestCase {
    @MainActor
    private final class Clock {
        var now = Date(timeIntervalSince1970: 1_800_000_000)
        private struct Job {
            let id = UUID()
            let deadline: Date
            let action: @MainActor () -> Void
        }
        private var jobs: [Job] = []

        var deadlines: [Date] { jobs.map(\.deadline) }

        func schedule(_ deadline: Date, _ action: @escaping @MainActor () -> Void) -> AnyCancellable {
            let job = Job(deadline: deadline, action: action)
            jobs.append(job)
            return AnyCancellable { [weak self] in
                MainActor.assumeIsolated { self?.jobs.removeAll { $0.id == job.id } }
            }
        }

        func fire() throws {
            let job = try XCTUnwrap(jobs.first)
            jobs.removeFirst()
            job.action()
        }
    }

    private let day: TimeInterval = 86_400

    private func entry(at timestamp: Date) -> HistoryEntry {
        HistoryEntry(timestamp: timestamp, transcript: "测试", intent: "test", result: "好", duration: 0)
    }

    private func persisted(_ file: URL) throws -> [HistoryEntry] {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .millisecondsSince1970
        return try decoder.decode([HistoryEntry].self, from: Data(contentsOf: file))
    }

    @MainActor
    private func withHistory(_ test: (HistoryStore, URL, Clock) throws -> Void) throws {
        let defaultsName = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: defaultsName))
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(defaultsName)
        let file = directory.appendingPathComponent("history.json")
        defer {
            try? FileManager.default.setAttributes([.immutable: false], ofItemAtPath: file.path)
            try? FileManager.default.removeItem(at: directory)
            defaults.removePersistentDomain(forName: defaultsName)
        }
        let clock = Clock()
        let store = HistoryStore(
            fileURL: file,
            userDefaults: defaults,
            now: { clock.now },
            scheduleExpiry: clock.schedule
        )
        try test(store, file, clock)
    }

    @MainActor
    func testOneShotPurgesAtDeadlineWithoutNewConversation() throws {
        try withHistory { store, file, clock in
            store.setRetentionDays(1)
            let start = clock.now
            let old = entry(at: start - day / 2)
            let fresh = entry(at: start)
            store.add(fresh)
            store.add(old) // 不能依赖数组顺序计算最早到期点。
            XCTAssertEqual(clock.deadlines, [start + day / 2])

            clock.now = start + day / 2
            try clock.fire()
            XCTAssertEqual(store.entries, [fresh])
            XCTAssertEqual(try persisted(file), [fresh])
            XCTAssertEqual(clock.deadlines, [start + day])

            clock.now = start + day
            try clock.fire()
            XCTAssertTrue(store.entries.isEmpty)
            XCTAssertEqual(try persisted(file), [])
            XCTAssertEqual(clock.deadlines, [])
        }
    }

    @MainActor
    func testWakePurgesOverdueRowsAndReschedulesBeforeTimerFires() throws {
        try withHistory { store, file, clock in
            let source = NotificationCenter()
            store.observeRetentionWake(on: source)
            let start = clock.now
            let old = entry(at: start - day)
            let fresh = entry(at: start)
            store.setRetentionDays(2)
            store.add(old)
            store.add(fresh)
            clock.now = start + day * 1.5
            source.post(name: NSWorkspace.didWakeNotification, object: nil)

            XCTAssertEqual(store.entries, [fresh])
            XCTAssertEqual(try persisted(file), [fresh])
            XCTAssertEqual(clock.deadlines, [start + day * 2])
        }
    }

    @MainActor
    func testLoadedHistorySchedulesItsFirstDeadline() throws {
        try withHistory { store, file, clock in
            let start = clock.now
            let row = entry(at: start)
            store.add(row)

            let defaultsName = file.deletingLastPathComponent().lastPathComponent
            let defaults = try XCTUnwrap(UserDefaults(suiteName: defaultsName))
            let reopenedClock = Clock()
            let reopened = HistoryStore(
                fileURL: file,
                userDefaults: defaults,
                now: { reopenedClock.now },
                scheduleExpiry: reopenedClock.schedule
            )
            XCTAssertEqual(reopened.entries, [row])
            XCTAssertEqual(reopenedClock.deadlines, [start + day * 7])
        }
    }

    @MainActor
    func testReopeningWithNoRetentionRemovesLeftoverWithoutReadingIt() throws {
        try withHistory { store, file, clock in
            store.setRetention(.off)
            try FileManager.default.createDirectory(
                at: file.deletingLastPathComponent(),
                withIntermediateDirectories: true
            )
            try Data("synthetic transcript from previous run".utf8).write(to: file)

            let defaults = try XCTUnwrap(
                UserDefaults(suiteName: file.deletingLastPathComponent().lastPathComponent)
            )
            var reads = 0
            let reopened = HistoryStore(
                fileURL: file,
                userDefaults: defaults,
                now: { clock.now },
                scheduleExpiry: clock.schedule,
                readHistory: { url in
                    reads += 1
                    return try Data(contentsOf: url)
                }
            )
            XCTAssertEqual(reads, 0, "Disabling history also skips reading old transcripts")
            XCTAssertTrue(reopened.entries.isEmpty)
            XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
            XCTAssertFalse(reopened.hasDeletionError)
        }
    }

    @MainActor
    func testReopeningWithNoRetentionReportsDeletionFailureWithoutReading() throws {
        try withHistory { store, file, clock in
            store.setRetention(.off)
            let sentinel = file.appendingPathComponent("synthetic-sentinel")
            try FileManager.default.createDirectory(at: file, withIntermediateDirectories: true)
            try Data("synthetic".utf8).write(to: sentinel)

            let defaults = try XCTUnwrap(
                UserDefaults(suiteName: file.deletingLastPathComponent().lastPathComponent)
            )
            var reads = 0
            let reopened = HistoryStore(
                fileURL: file,
                userDefaults: defaults,
                now: { clock.now },
                scheduleExpiry: clock.schedule,
                readHistory: { _ in
                    reads += 1
                    throw CocoaError(.fileReadUnknown)
                }
            )
            XCTAssertEqual(reads, 0)
            XCTAssertTrue(reopened.entries.isEmpty)
            XCTAssertTrue(reopened.hasDeletionError)
            XCTAssertTrue(FileManager.default.fileExists(atPath: sentinel.path))
        }
    }

    @MainActor
    func testSettingsAndRemovalReplaceOrCancelTheOnlyDeadline() throws {
        try withHistory { store, _, clock in
            let start = clock.now
            let old = entry(at: start - day)
            let fresh = entry(at: start)
            store.add(old)
            store.add(fresh)
            XCTAssertEqual(store.retentionDays, 7)
            XCTAssertEqual(clock.deadlines, [start + day * 6])
            store.setRetentionDays(3)
            XCTAssertEqual(clock.deadlines, [start + day * 2])
            store.delete(id: old.id)
            XCTAssertEqual(clock.deadlines, [start + day * 3])
            store.clear()
            XCTAssertEqual(clock.deadlines, [])
            store.add(fresh)
            XCTAssertEqual(clock.deadlines, [start + day * 3])
            store.setRetention(.off)
            XCTAssertTrue(store.entries.isEmpty)
            XCTAssertEqual(clock.deadlines, [])
        }
    }

    @MainActor
    func testExpiryWriteFailurePreservesRowsAndRetriesOnWakeWithoutSpinning() throws {
        try withHistory { store, file, clock in
            let source = NotificationCenter()
            store.observeRetentionWake(on: source)
            let start = clock.now
            let old = entry(at: start)
            store.setRetentionDays(1)
            store.add(old)
            let size = store.storageSizeBytes
            try FileManager.default.setAttributes([.immutable: true], ofItemAtPath: file.path)

            clock.now += day
            try clock.fire()
            XCTAssertEqual(store.entries, [old])
            XCTAssertEqual(try persisted(file), [old])
            XCTAssertEqual(store.storageSizeBytes, size)
            XCTAssertTrue(store.hasDeletionError)
            XCTAssertEqual(clock.deadlines, [])

            try FileManager.default.setAttributes([.immutable: false], ofItemAtPath: file.path)
            source.post(name: NSWorkspace.didWakeNotification, object: nil)
            XCTAssertTrue(store.entries.isEmpty)
            XCTAssertEqual(try persisted(file), [])
            XCTAssertFalse(store.hasDeletionError)
            XCTAssertEqual(clock.deadlines, [])
        }
    }
}
