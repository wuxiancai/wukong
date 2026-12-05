import AppKit
import Foundation

final class FixtureAppDelegate: NSObject, NSApplicationDelegate {
    private let pidFile: String
    private let eventFile: String
    private let holdSeconds: Double
    private var window: NSWindow?

    init(pidFile: String, eventFile: String, holdSeconds: Double) {
        self.pidFile = pidFile
        self.eventFile = eventFile
        self.holdSeconds = holdSeconds
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let window = NSWindow(
            contentRect: NSRect(x: 180, y: 180, width: 520, height: 240),
            styleMask: [.titled, .closable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "DaSheng AX Fixture"

        let textView = NSTextView(frame: window.contentView?.bounds ?? .zero)
        let fixtureText = """
        DaSheng OCR 2026
        屏幕文字识别测试
        Accessibility fixture selected text
        """
        textView.string = fixtureText
        textView.isEditable = true
        textView.isSelectable = true
        textView.font = .systemFont(ofSize: 18)
        textView.setSelectedRange((fixtureText as NSString).range(of: "fixture"))
        textView.autoresizingMask = [.width, .height]
        window.contentView = textView

        let mainMenu = NSMenu()
        let fixtureRoot = NSMenuItem(title: "DaSheng", action: nil, keyEquivalent: "")
        let fixtureMenu = NSMenu(title: "DaSheng")
        let testAction = NSMenuItem(
            title: "Test Action",
            action: #selector(triggerTestAction(_:)),
            keyEquivalent: ""
        )
        testAction.target = self
        fixtureMenu.addItem(testAction)
        fixtureRoot.submenu = fixtureMenu
        mainMenu.addItem(fixtureRoot)
        NSApplication.shared.mainMenu = mainMenu

        self.window = window
        window.makeKeyAndOrderFront(nil)
        NSApplication.shared.activate(ignoringOtherApps: true)
        try? "\(ProcessInfo.processInfo.processIdentifier)\n".write(
            toFile: pidFile,
            atomically: true,
            encoding: .utf8
        )

        DispatchQueue.main.asyncAfter(deadline: .now() + holdSeconds) {
            NSApplication.shared.terminate(nil)
        }
    }

    @objc private func triggerTestAction(_ sender: Any?) {
        let payload = "pressed \(Date().timeIntervalSince1970)\n"
        try? payload.write(toFile: eventFile, atomically: true, encoding: .utf8)
    }
}

func argumentValue(_ name: String, in arguments: [String]) -> String? {
    guard let index = arguments.firstIndex(of: name), index + 1 < arguments.count else {
        return nil
    }
    return arguments[index + 1]
}

let arguments = Array(CommandLine.arguments.dropFirst())
guard
    let pidFile = argumentValue("--pid-file", in: arguments),
    let eventFile = argumentValue("--event-file", in: arguments)
else {
    FileHandle.standardError.write(
        Data("usage: dasheng-ax-fixture --pid-file PATH --event-file PATH\n".utf8)
    )
    exit(2)
}

let holdSeconds = Double(argumentValue("--hold-seconds", in: arguments) ?? "60") ?? 60
let application = NSApplication.shared
let delegate = FixtureAppDelegate(
    pidFile: pidFile,
    eventFile: eventFile,
    holdSeconds: holdSeconds
)
application.delegate = delegate
application.setActivationPolicy(.regular)
application.run()
