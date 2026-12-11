import Foundation
import XCTest
@testable import DaShengApp

final class HistoryWriteTests: XCTestCase {
    @MainActor
    func testFailedAddDoesNotEvictSavedEntryAndSuccessfulAddKeepsLatestHundred() throws {
        let id = UUID().uuidString
        let fs = FileManager.default
        let root = fs.temporaryDirectory.appendingPathComponent(id, isDirectory: true)
        let file = root.appendingPathComponent("history.json")
        let originalFile = root.appendingPathComponent("saved.json")
        let defaults = try XCTUnwrap(UserDefaults(suiteName: id))
        defer {
            try? fs.removeItem(at: root)
            defaults.removePersistentDomain(forName: id)
        }
        let date = Date(timeIntervalSince1970: 1_700_000_000)
        let store = HistoryStore(fileURL: file, userDefaults: defaults, now: { date })
        for i in 1...100 {
            store.add(HistoryEntry(timestamp: date, transcript: "fixture-\(i)", intent: "test", result: "", duration: 0))
        }
        let original = try Data(contentsOf: file)
        let before = store.entries.map(\.id)
        XCTAssertEqual(store.entries.map(\.transcript), (1...100).reversed().map { "fixture-\($0)" })

        // 用临时目录占用目标以模拟原子替换失败，无需改权限。
        try fs.moveItem(at: file, to: originalFile)
        try fs.createDirectory(at: file, withIntermediateDirectories: false)
        let failed = HistoryEntry(timestamp: date, transcript: "fixture-101", intent: "test", result: "", duration: 0)
        store.add(failed)
        XCTAssertTrue(store.hasWriteError)
        XCTAssertFalse(store.hasDeletionError)
        XCTAssertEqual(store.entries.map(\.id), before)
        XCTAssertEqual(store.storageSizeBytes, Int64(original.count))
        XCTAssertTrue(try Data(contentsOf: originalFile) == original)

        try fs.removeItem(at: file)
        try fs.moveItem(at: originalFile, to: file)
        let latest = HistoryEntry(timestamp: date, transcript: "fixture-102", intent: "test", result: "", duration: 0)
        store.add(latest)
        XCTAssertFalse(store.hasWriteError)
        let expected = [latest.id] + before.dropLast()
        XCTAssertEqual(store.entries.map(\.id), expected)
        XCTAssertEqual(
            HistoryStore(fileURL: file, userDefaults: defaults, now: { date }).entries.map(\.id), expected
        )
    }
}
