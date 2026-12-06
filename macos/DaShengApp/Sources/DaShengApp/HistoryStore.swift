import Combine
import Foundation

@MainActor
final class HistoryStore: ObservableObject {
    @Published private(set) var entries: [HistoryEntry] = []
    @Published private(set) var retention: HistoryRetention

    private let fileURL: URL
    private let userDefaults: UserDefaults
    private let now: () -> Date
    private let encoder: JSONEncoder
    private let decoder: JSONDecoder
    private static let retentionKey = "DaSheng.historyRetention"

    init(
        fileURL: URL? = nil,
        userDefaults: UserDefaults = .standard,
        now: @escaping () -> Date = Date.init
    ) {
        let baseURL = fileURL ?? Self.defaultFileURL()
        self.fileURL = baseURL
        self.userDefaults = userDefaults
        self.now = now
        retention = HistoryRetention(
            rawValue: userDefaults.string(forKey: Self.retentionKey) ?? ""
        ) ?? .sevenDays
        encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .millisecondsSince1970
        decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .millisecondsSince1970
        load()
    }

    func add(_ entry: HistoryEntry) {
        guard retention != .off else {
            entries = []
            deleteHistoryFile()
            return
        }
        entries.insert(entry, at: 0)
        if entries.count > 100 {
            entries.removeLast(entries.count - 100)
        }
        enforceRetention(persistChanges: false)
        persist()
    }

    func setRetention(_ next: HistoryRetention) {
        guard retention != next else {
            return
        }
        retention = next
        userDefaults.set(next.rawValue, forKey: Self.retentionKey)
        enforceRetention()
    }

    func delete(id: UUID) {
        entries.removeAll { $0.id == id }
        persist()
    }

    func clear() {
        entries.removeAll()
        deleteHistoryFile()
    }

    private func load() {
        do {
            let data = try Data(contentsOf: fileURL)
            entries = Array(try decoder.decode([HistoryEntry].self, from: data).prefix(100))
        } catch {
            entries = []
        }
        enforceRetention(persistChanges: true)
    }

    private func enforceRetention(persistChanges: Bool = true) {
        guard let days = retention.retentionDays else {
            entries = []
            deleteHistoryFile()
            return
        }
        let cutoff = now().addingTimeInterval(-Double(days) * 24 * 60 * 60)
        let before = entries.count
        entries.removeAll { $0.timestamp < cutoff }
        if persistChanges && before != entries.count {
            persist()
        }
    }

    private func persist() {
        guard retention != .off else {
            entries = []
            deleteHistoryFile()
            return
        }
        do {
            let directory = fileURL.deletingLastPathComponent()
            try FileManager.default.createDirectory(
                at: directory,
                withIntermediateDirectories: true,
                attributes: [.posixPermissions: 0o700]
            )
            let data = try encoder.encode(entries)
            try data.write(to: fileURL, options: .atomic)
            try FileManager.default.setAttributes(
                [.posixPermissions: 0o600],
                ofItemAtPath: fileURL.path
            )
        } catch {
            return
        }
    }

    private func deleteHistoryFile() {
        try? FileManager.default.removeItem(at: fileURL)
    }

    private static func defaultFileURL() -> URL {
        let support = FileManager.default.urls(
            for: .applicationSupportDirectory,
            in: .userDomainMask
        ).first ?? FileManager.default.homeDirectoryForCurrentUser
        return support
            .appendingPathComponent("DaSheng", isDirectory: true)
            .appendingPathComponent("history.json")
    }
}
