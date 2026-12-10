import Foundation
import XCTest
@testable import DaShengApp

final class HistoryDeletionTests: XCTestCase {
    @MainActor
    private func withHistory(_ test: (HistoryStore, URL, UserDefaults) throws -> Void) throws {
        let id = UUID().uuidString
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(id, isDirectory: true)
        let file = dir.appendingPathComponent("history.json")
        let defaults = try XCTUnwrap(UserDefaults(suiteName: id))
        defer {
            try? FileManager.default.setAttributes([.immutable: false], ofItemAtPath: file.path)
            try? FileManager.default.removeItem(at: dir)
            defaults.removePersistentDomain(forName: id)
        }
        let store = HistoryStore(fileURL: file, userDefaults: defaults)
        for text in ["一", "二"] {
            store.add(HistoryEntry(transcript: text, intent: "test", result: "好", duration: 0))
        }
        try test(store, file, defaults)
    }

    @MainActor
    func testDeletePreservesRowsAndSizeOnWriteFailureThenRetries() throws {
        try withHistory { store, file, defaults in
            let ids = store.entries.map(\.id)
            let removed = try XCTUnwrap(ids.first)
            let bytes = try Data(contentsOf: file)
            try FileManager.default.setAttributes([.immutable: true], ofItemAtPath: file.path)
            store.delete(id: removed)
            XCTAssertTrue(store.hasDeletionError)
            XCTAssertEqual(store.entries.map(\.id), ids)
            XCTAssertEqual(store.storageSizeBytes, Int64(bytes.count))
            XCTAssertEqual(try Data(contentsOf: file), bytes)
            XCTAssertEqual(HistoryStore(fileURL: file, userDefaults: defaults).entries.map(\.id), ids)

            XCTAssertEqual(
                try FileManager.default.contentsOfDirectory(atPath: file.deletingLastPathComponent().path),
                ["history.json"]
            )

            try FileManager.default.setAttributes([.immutable: false], ofItemAtPath: file.path)
            store.delete(id: removed)
            XCTAssertFalse(store.hasDeletionError)
            let remaining = Array(ids.dropFirst())
            XCTAssertEqual(store.entries.map(\.id), remaining)
            XCTAssertEqual(HistoryStore(fileURL: file, userDefaults: defaults).entries.map(\.id), remaining)
            XCTAssertEqual(store.storageSizeBytes, Int64(try Data(contentsOf: file).count))
            let attributes = try FileManager.default.attributesOfItem(atPath: file.path)
            XCTAssertEqual((attributes[.posixPermissions] as? NSNumber)?.intValue, 0o600)
        }
    }

    @MainActor
    func testClearPreservesRowsAndSizeOnRemovalFailureThenRetries() throws {
        try withHistory { store, file, defaults in
            let ids = store.entries.map(\.id)
            let bytes = try Data(contentsOf: file)
            try FileManager.default.setAttributes([.immutable: true], ofItemAtPath: file.path)
            store.clear()
            XCTAssertTrue(store.hasDeletionError)
            XCTAssertEqual(store.entries.map(\.id), ids)
            XCTAssertEqual(store.storageSizeBytes, Int64(bytes.count))
            XCTAssertEqual(try Data(contentsOf: file), bytes)
            XCTAssertEqual(HistoryStore(fileURL: file, userDefaults: defaults).entries.map(\.id), ids)

            try FileManager.default.setAttributes([.immutable: false], ofItemAtPath: file.path)
            store.clear()
            XCTAssertFalse(store.hasDeletionError)
            XCTAssertTrue(store.entries.isEmpty)
            XCTAssertEqual(store.storageSizeBytes, 0)
            XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
            XCTAssertTrue(HistoryStore(fileURL: file, userDefaults: defaults).entries.isEmpty)
        }
    }

    @MainActor
    func testClearAlreadyMissingFileSucceeds() throws {
        try withHistory { store, file, _ in
            try FileManager.default.removeItem(at: file)
            store.clear()
            XCTAssertFalse(store.hasDeletionError)
            XCTAssertTrue(store.entries.isEmpty)
            XCTAssertEqual(store.storageSizeBytes, 0)
            XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
        }
    }
}
