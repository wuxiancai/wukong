import AppKit
import CoreGraphics
import Foundation

// 仅诊断；私有提示与公开显示器状态都不能当作未锁屏的放行证明。
func snapshot() -> [String: String] {
    let session = CGSessionCopyCurrentDictionary() as NSDictionary?
    let lock = session?["CGSSessionScreenIsLocked"] as? Bool
    let onConsole = session?[kCGSessionOnConsoleKey as String] as? Bool
    let display = CGMainDisplayID()
    return [
        "session_on_console": onConsole.map { $0 ? "yes" : "no" } ?? "unknown",
        "main_display": display == 0 ? "unknown" : (CGDisplayIsAsleep(display) != 0 ? "asleep" : "awake"),
        "private_lock_hint": lock.map { $0 ? "locked" : "unlocked" } ?? "unknown",
        "screen_lock_status": "unknown",
    ]
}

let timestamp = ISO8601DateFormatter()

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
guard args.isEmpty || args == ["--watch"] else {
    FileHandle.standardError.write(Data("Usage: swift t92_session_probe.swift [--watch]\n".utf8))
    exit(2)
}

emit("snapshot", snapshot())
if !args.isEmpty {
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
    let deadline = Date().addingTimeInterval(60)
    var previous = snapshot()
    while Date() < deadline {
        RunLoop.current.run(until: min(deadline, Date().addingTimeInterval(4)))
        let current = snapshot()
        if current != previous { emit("changed", current) }
        previous = current
    }
    observers.forEach { center.removeObserver($0) }
    emit("finished", snapshot())
}
