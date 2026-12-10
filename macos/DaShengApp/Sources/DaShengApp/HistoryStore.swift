import AppKit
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
    @Published private(set) var hasWriteError = false

    typealias ScheduleExpiry = (Date, @escaping @MainActor () -> Void) -> AnyCancellable

    private let fileURL: URL
    private let userDefaults: UserDefaults
    private let now: () -> Date
    private let scheduleExpiry: ScheduleExpiry
    private var expiryTimer: AnyCancellable?
    private var wakeObserver: AnyCancellable?
    private let encoder: JSONEncoder
    private let decoder: JSONDecoder
    private static let retentionKey = "DaSheng.historyRetention"
    private static let retentionDaysKey = "DaSheng.historyRetentionDays"
    static let defaultRetentionDays = 7
    static let retentionDayRange = 1...365

    init(
        fileURL: URL? = nil,
        userDefaults: UserDefaults = .standard,
        now: @escaping () -> Date = Date.init,
        scheduleExpiry: ScheduleExpiry? = nil,
        readHistory: (URL) throws -> Data = { try Data(contentsOf: $0) }
    ) {
        let baseURL = fileURL ?? Self.defaultFileURL()
        self.fileURL = baseURL
        self.userDefaults = userDefaults
        self.now = now
        self.scheduleExpiry = scheduleExpiry ?? Self.scheduleOnMainRunLoop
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
        load(readHistory)
        refreshStorageSize()
    }

    func observeRetentionWake(on center: NotificationCenter = NSWorkspace.shared.notificationCenter) {
        let observer = center.addObserver(forName: NSWorkspace.didWakeNotification, object: nil, queue: .main) {
            [weak self] _ in MainActor.assumeIsolated { self?.enforceRetention() }
        }
        wakeObserver = AnyCancellable { center.removeObserver(observer) }
    }

    func add(_ entry: HistoryEntry) {
        enforceRetention(adding: entry)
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
            scheduleNextExpiry()
        } catch {
            hasDeletionError = true
        }
    }

    func clear() {
        if deleteHistoryFile() {
            hasWriteError = false
            entries.removeAll()
            expiryTimer = nil
        }
    }

    private func load(_ readHistory: (URL) throws -> Data) {
        // 启动时已关闭历史，直接按原规则清除旧文件，不先加载转写。
        guard retention != .off else {
            clear()
            return
        }
        do {
            let data = try readHistory(fileURL)
            entries = Array(try decoder.decode([HistoryEntry].self, from: data).prefix(100))
        } catch {
            entries = []
        }
        enforceRetention()
    }

    private func enforceRetention(adding entry: HistoryEntry? = nil) {
        expiryTimer = nil
        guard retention != .off else {
            hasWriteError = false
            entries = []
            deleteHistoryFile()
            return
        }
        let instant = now()
        var recent = entries.filter { deadline(for: $0) > instant }
        let expired = recent.count != entries.count
        if let entry, deadline(for: entry) > instant {
            recent = [entry] + recent.prefix(99)
        }
        if expired || entry != nil {
            do {
                try write(recent)
                entries = recent
                if entry != nil { hasWriteError = false }
                if expired { hasDeletionError = false }
            } catch {
                // 未写入的新增不进入列表，也不淘汰仍在磁盘上的旧记录。
                if entry != nil { hasWriteError = true }
                if expired {
                    // 到期写入失败时不立即重排同一个截止点，下一次唤醒或操作再试。
                    hasDeletionError = true
                    return
                }
            }
        }
        scheduleNextExpiry()
    }

    private func deadline(for entry: HistoryEntry) -> Date {
        entry.timestamp.addingTimeInterval(Double(retentionDays) * 86_400)
    }

    private func scheduleNextExpiry() {
        expiryTimer = nil
        guard retention != .off, let earliest = entries.map(deadline).min() else { return }
        expiryTimer = scheduleExpiry(earliest) { [weak self] in self?.enforceRetention() }
    }

    private static func scheduleOnMainRunLoop(
        _ date: Date,
        _ action: @escaping @MainActor () -> Void
    ) -> AnyCancellable {
        let timer = Timer(fire: date, interval: 0, repeats: false) { _ in
            MainActor.assumeIsolated { action() }
        }
        RunLoop.main.add(timer, forMode: .common)
        return AnyCancellable { timer.invalidate() }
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
