import AppKit
import CoreGraphics
import Foundation
import IOKit

func consoleLockedHint() -> String {
    let root = IORegistryGetRootEntry(kIOMainPortDefault)
    guard root != 0 else { return "unknown" }
    defer { IOObjectRelease(root) }
    guard let value = IORegistryEntryCreateCFProperty(
        root, "IOConsoleLocked" as CFString, kCFAllocatorDefault, 0
    )?.takeRetainedValue(), CFGetTypeID(value) == CFBooleanGetTypeID(),
        let locked = value as? Bool else { return "unknown" }
    return locked ? "yes" : "no"
}

func observation(_ value: Bool?) -> String {
    value.map { $0 ? "yes" : "no" } ?? "unknown"
}

// 仅诊断；私有提示与公开显示器状态都不能当作未锁屏的放行证明。
func snapshot() -> [String: String] {
    let session = CGSessionCopyCurrentDictionary() as NSDictionary?
    let lock = session?["CGSSessionScreenIsLocked"] as? Bool
    let display = CGMainDisplayID()
    return [
        "session_on_console": observation(session?[kCGSessionOnConsoleKey as String] as? Bool),
        "session_login_done": observation(session?[kCGSessionLoginDoneKey as String] as? Bool),
        "io_console_locked_hint": consoleLockedHint(),
        "main_display": display == 0 ? "unknown" : (CGDisplayIsAsleep(display) != 0 ? "asleep" : "awake"),
        "private_lock_hint": lock.map { $0 ? "locked" : "unlocked" } ?? "unknown",
        "screen_lock_status": "unknown",
    ]
}

let timestamp = ISO8601DateFormatter()
timestamp.formatOptions = [.withInternetDateTime, .withFractionalSeconds]

func emit(_ event: String, _ state: [String: String]) {
    var row = state
    row["event"] = event
    row["timestamp"] = timestamp.string(from: Date())
    if let bytes = try? JSONSerialization.data(withJSONObject: row, options: [.sortedKeys]) {
        FileHandle.standardOutput.write(bytes)
        FileHandle.standardOutput.write(Data([0x0a]))
    }
}

let args = Array(CommandLine.arguments.dropFirst())
let duration: TimeInterval?
switch args {
case []: duration = nil
case ["--watch"]: duration = 60
default:
    guard args.count == 2, args[0] == "--watch",
          let seconds = Int(args[1]), (1...1800).contains(seconds) else {
        FileHandle.standardError.write(Data("Usage: swift t92_session_probe.swift [--watch [seconds: 1-1800]]\n".utf8))
        exit(2)
    }
    duration = TimeInterval(seconds)
}
if let duration {
    let center = NSWorkspace.shared.notificationCenter
    let names: [(NSNotification.Name, String)] = [
        (NSWorkspace.willSleepNotification, "system_will_sleep"),
        (NSWorkspace.didWakeNotification, "system_did_wake"),
        (NSWorkspace.screensDidSleepNotification, "displays_did_sleep"),
        (NSWorkspace.screensDidWakeNotification, "displays_did_wake"),
        (NSWorkspace.sessionDidResignActiveNotification, "session_did_resign_active"),
        (NSWorkspace.sessionDidBecomeActiveNotification, "session_did_become_active"),
    ]
    let observers = names.map { name, event in
        center.addObserver(forName: name, object: nil, queue: .main) { _ in
            emit(event, snapshot())
        }
    }
    // 系统广播只作时间对照；来源真实性和送达均不作为生产保证。
    let distributed = DistributedNotificationCenter.default()
    let hints = [("com.apple.screenIsLocked", "distributed_lock_hint"),
                 ("com.apple.screenIsUnlocked", "distributed_unlock_hint")].map { name, event in
        distributed.addObserver(forName: .init(name), object: nil, queue: .main) { _ in
            emit(event, snapshot())
        }
    }
    let deadline = Date().addingTimeInterval(duration)
    var previous = snapshot()
    emit("snapshot", previous)
    while Date() < deadline {
        RunLoop.current.run(until: min(deadline, Date().addingTimeInterval(0.25)))
        let current = snapshot()
        if current != previous { emit("changed", current) }
        previous = current
    }
    observers.forEach { center.removeObserver($0) }
    hints.forEach { distributed.removeObserver($0) }
    emit("finished", snapshot())
} else {
    emit("snapshot", snapshot())
}
