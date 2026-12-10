import Combine
import Foundation
import Darwin

@MainActor
final class HistoryStore: ObservableObject {
    @Published private(set) var entries: [HistoryEntry] = []
    @Published private(set) var retention: HistoryRetention
    @Published private(set) var retentionDays: Int
    @Published private(set) var storageSizeBytes: Int64 = 0
    @Published private(set) var hasDeletionError = false

    private let fileURL: URL
    private let userDefaults: UserDefaults
    private let now: () -> Date
    private let encoder: JSONEncoder
    private let decoder: JSONDecoder
    private static let retentionKey = "DaSheng.historyRetention"
    private static let retentionDaysKey = "DaSheng.historyRetentionDays"
    static let defaultRetentionDays = 7
    static let retentionDayRange = 1...365

    init(
        fileURL: URL? = nil,
        userDefaults: UserDefaults = .standard,
        now: @escaping () -> Date = Date.init
    ) {
        let baseURL = fileURL ?? Self.defaultFileURL()
        self.fileURL = baseURL
        self.userDefaults = userDefaults
        self.now = now
        let storedRetention = userDefaults.string(forKey: Self.retentionKey)
        retention = HistoryRetention(storedValue: storedRetention)
        if storedRetention == "seven_days" {
            userDefaults.set(HistoryRetention.days.rawValue, forKey: Self.retentionKey)
        }
        let storedDays = (userDefaults.object(forKey: Self.retentionDaysKey) as? NSNumber)?
            .intValue
        if let storedDays, Self.retentionDayRange.contains(storedDays) {
            retentionDays = storedDays
        } else {
            retentionDays = Self.defaultRetentionDays
            userDefaults.set(
                Self.defaultRetentionDays,
                forKey: Self.retentionDaysKey
            )
        }
        encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .millisecondsSince1970
        decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .millisecondsSince1970
        load()
        refreshStorageSize()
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
        try? write(entries)
    }

    func setRetention(_ next: HistoryRetention) {
        guard retention != next else {
            return
        }
        retention = next
        userDefaults.set(next.rawValue, forKey: Self.retentionKey)
        enforceRetention()
    }

    func setRetentionDays(_ next: Int) {
        let clamped = min(
            Self.retentionDayRange.upperBound,
            max(Self.retentionDayRange.lowerBound, next)
        )
        guard retentionDays != clamped else {
            return
        }
        retentionDays = clamped
        userDefaults.set(clamped, forKey: Self.retentionDaysKey)
        enforceRetention()
    }

    func delete(id: UUID) {
        let remaining = entries.filter { $0.id != id }
        guard remaining.count != entries.count else { return }
        do {
            try write(remaining)
            entries = remaining
            hasDeletionError = false
        } catch {
            hasDeletionError = true
        }
    }

    func clear() {
        if deleteHistoryFile() {
            entries.removeAll()
        }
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
        guard retention != .off else {
            entries = []
            deleteHistoryFile()
            return
        }
        let cutoff = now().addingTimeInterval(
            -Double(retentionDays) * 24 * 60 * 60
        )
        let before = entries.count
        entries.removeAll { $0.timestamp < cutoff }
        if persistChanges && before != entries.count {
            try? write(entries)
        }
    }

    private func write(_ next: [HistoryEntry]) throws {
        let data = try encoder.encode(next)
        let directory = fileURL.deletingLastPathComponent()
        try FileManager.default.createDirectory(
            at: directory,
            withIntermediateDirectories: true,
            attributes: [.posixPermissions: 0o700]
        )
        // 临时文件从创建时就是 0600；写入和关闭都成功后才原子替换旧记录。
        var path = Array(directory.appendingPathComponent(".history-XXXXXX").path.utf8CString)
        let fd = mkstemp(&path)
        guard fd >= 0 else { throw POSIXError(.init(rawValue: errno) ?? .EIO) }
        defer { _ = unlink(path) }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        try handle.write(contentsOf: data)
        try handle.close()
        guard rename(path, fileURL.path) == 0 else {
            throw POSIXError(.init(rawValue: errno) ?? .EIO)
        }
        storageSizeBytes = Int64(data.count)
    }

    @discardableResult
    private func deleteHistoryFile() -> Bool {
        // 只移除历史文件，不递归处理意外出现在该位置的目录。
        guard unlink(fileURL.path) == 0 || errno == ENOENT else {
            hasDeletionError = true
            return false
        }
        storageSizeBytes = 0
        hasDeletionError = false
        return true
    }

    private func refreshStorageSize() {
        let attributes = try? FileManager.default.attributesOfItem(atPath: fileURL.path)
        storageSizeBytes = (attributes?[.size] as? NSNumber)?.int64Value ?? 0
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
