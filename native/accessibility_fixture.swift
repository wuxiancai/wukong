import AppKit
import Foundation

final class FixtureTabButtonView: NSView {
    let titleText: String
    private var selectedState: Bool
    weak var container: FixtureTabListView?

    init(title: String, selected: Bool, frame: NSRect) {
        self.titleText = title
        self.selectedState = selected
        super.init(frame: frame)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override func isAccessibilityElement() -> Bool { true }
    override func accessibilityRole() -> NSAccessibility.Role? { .radioButton }
    override func accessibilitySubrole() -> NSAccessibility.Subrole? {
        NSAccessibility.Subrole(rawValue: "AXTabButton")
    }
    override func accessibilityLabel() -> String? { titleText }
    override func accessibilityTitle() -> String? { titleText }
    override func accessibilityValue() -> Any? { selectedState ? 1 : 0 }
    override func accessibilityPerformPress() -> Bool {
        container?.select(self)
        return true
    }

    func setSelected(_ value: Bool) {
        selectedState = value
    }
}

final class FixtureTabListView: NSView {
    var buttons: [FixtureTabButtonView] = []

    override func isAccessibilityElement() -> Bool { true }
    override func accessibilityRole() -> NSAccessibility.Role? {
        NSAccessibility.Role(rawValue: "AXOpaqueProviderList")
    }
    override func accessibilityChildren() -> [Any]? { buttons }

    func select(_ button: FixtureTabButtonView) {
        for candidate in buttons {
            candidate.setSelected(candidate === button)
        }
    }
}

final class FixtureTabBarView: NSView {
    let list = FixtureTabListView()

    override func isAccessibilityElement() -> Bool { true }
    override func accessibilityRole() -> NSAccessibility.Role? {
        NSAccessibility.Role(rawValue: "AXOpaqueProviderGroup")
    }
    override func accessibilityChildren() -> [Any]? { [list] }
    override func accessibilityLabel() -> String? { "标签页栏，3个标签页" }
}

final class FixtureWebAreaView: NSView {
    let webTabs = FixtureTabBarView()
    override func isAccessibilityElement() -> Bool { true }
    override func accessibilityRole() -> NSAccessibility.Role? {
        NSAccessibility.Role(rawValue: "AXWebArea")
    }
    override func accessibilityChildren() -> [Any]? { [webTabs] }
}

final class FixtureDecoyGroupChildView: NSView {
    override func isAccessibilityElement() -> Bool { true }
    override func accessibilityRole() -> NSAccessibility.Role? { .group }
    override func accessibilityChildren() -> [Any]? { [] }
}

// 网页里常见的 AXTabGroup：只有普通 AXGroup 子项，没有真正的标签按钮。
final class FixtureDecoyTabGroupView: NSView {
    private let child = FixtureDecoyGroupChildView()

    override func isAccessibilityElement() -> Bool { true }
    override func accessibilityRole() -> NSAccessibility.Role? { .tabGroup }
    override func accessibilityChildren() -> [Any]? { [child] }
}

// 模拟窗口接受移动，但把窗口上边缘留在可用区顶部下方。
final class FixtureTopInsetWindow: NSWindow {
    override func setAccessibilityFrame(_ frame: NSRect) {
        var adjusted = frame
        let inset: CGFloat = CommandLine.arguments.contains("--large-grid-inset") ? 72 : 22
        if let screen, adjusted.maxY > screen.visibleFrame.maxY - inset {
            adjusted.origin.y = screen.visibleFrame.maxY - inset - adjusted.height
        }
        super.setAccessibilityFrame(adjusted)
    }
}

final class FixtureAppDelegate: NSObject, NSApplicationDelegate {
    private let pidFile: String
    private let eventFile: String
    private let holdSeconds: Double
    private let textEditMode: Bool
    private let auxiliaryWindowMode: Bool
    private let tabMode: Bool
    private var window: NSWindow?
    private var auxiliaryWindow: NSWindow?
    private var firstTextView: NSTextView?
    private var secondTextView: NSTextView?
    private var secureTextField: NSSecureTextField?
    private var button: NSButton?
    private var tabBar: FixtureTabBarView?

    init(
        pidFile: String,
        eventFile: String,
        holdSeconds: Double,
        textEditMode: Bool,
        auxiliaryWindowMode: Bool,
        tabMode: Bool
    ) {
        self.pidFile = pidFile
        self.eventFile = eventFile
        self.holdSeconds = holdSeconds
        self.textEditMode = textEditMode
        self.auxiliaryWindowMode = auxiliaryWindowMode
        self.tabMode = tabMode
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let windowClass: NSWindow.Type = CommandLine.arguments.contains("--top-inset-grid-window")
            ? FixtureTopInsetWindow.self : NSWindow.self
        var style: NSWindow.StyleMask = [.titled, .closable, .resizable]
        if CommandLine.arguments.contains("--minimizable-window") { style.insert(.miniaturizable) }
        let window = windowClass.init(
            contentRect: NSRect(x: 180, y: 180, width: 520, height: 240),
            styleMask: style,
            backing: .buffered,
            defer: false
        )
        window.title = "DaSheng AX Fixture"
        if CommandLine.arguments.contains("--oversized-grid-window"), let screen = NSScreen.main {
            let width = screen.visibleFrame.width * 0.60
            window.minSize = NSSize(width: width, height: 140)
            window.setContentSize(NSSize(width: width, height: 240))
        }

        if textEditMode {
            installTextEditFixture(in: window)
        } else if tabMode {
            installTabFixture(in: window)
        } else {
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
        }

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
        if textEditMode {
            let focusFirst = NSMenuItem(
                title: "Focus First",
                action: #selector(focusFirst(_:)),
                keyEquivalent: ""
            )
            focusFirst.target = self
            fixtureMenu.addItem(focusFirst)
            let focusSecond = NSMenuItem(
                title: "Focus Second",
                action: #selector(focusSecond(_:)),
                keyEquivalent: ""
            )
            focusSecond.target = self
            fixtureMenu.addItem(focusSecond)
            let focusSecure = NSMenuItem(
                title: "Focus Secure",
                action: #selector(focusSecure(_:)),
                keyEquivalent: ""
            )
            focusSecure.target = self
            fixtureMenu.addItem(focusSecure)
            let focusButton = NSMenuItem(
                title: "Focus Button",
                action: #selector(focusButton(_:)),
                keyEquivalent: ""
            )
            focusButton.target = self
            fixtureMenu.addItem(focusButton)
        }
        fixtureRoot.submenu = fixtureMenu
        mainMenu.addItem(fixtureRoot)
        NSApplication.shared.mainMenu = mainMenu

        self.window = window
        window.makeKeyAndOrderFront(nil)
        if auxiliaryWindowMode {
            // 复现 Finder/TextEdit 现场的 66×20 辅助窗口：显示后排在 AX 窗口列表第一位。
            let auxiliaryWindow = NSWindow(
                contentRect: NSRect(x: 366, y: 192, width: 66, height: 20),
                styleMask: [.titled, .closable],
                backing: .buffered,
                defer: false
            )
            auxiliaryWindow.title = "DaSheng AX Auxiliary"
            auxiliaryWindow.isExcludedFromWindowsMenu = true
            self.auxiliaryWindow = auxiliaryWindow
            auxiliaryWindow.makeKeyAndOrderFront(nil)
        }
        NSApplication.shared.activate(ignoringOtherApps: true)
        window.makeFirstResponder(firstTextView)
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

    private func installTextEditFixture(in window: NSWindow) {
        let content = NSView(frame: window.contentView?.bounds ?? .zero)
        let fixtureText = "e\u{301}x👨‍👩‍👧‍👦"

        func textView(y: CGFloat) -> NSTextView {
            let view = NSTextView(frame: NSRect(x: 20, y: y, width: 480, height: 70))
            view.string = fixtureText
            view.isEditable = true
            view.isSelectable = true
            view.isRichText = false
            view.font = .systemFont(ofSize: 18)
            view.setSelectedRange(
                NSRange(location: (fixtureText as NSString).length, length: 0)
            )
            return view
        }

        let first = textView(y: 150)
        let second = textView(y: 70)
        let secure = NSSecureTextField(frame: NSRect(x: 20, y: 45, width: 240, height: 24))
        secure.placeholderString = "Secure fixture"
        let button = NSButton(
            title: "Non-text focus",
            target: nil,
            action: nil
        )
        button.frame = NSRect(x: 280, y: 40, width: 180, height: 32)
        content.addSubview(first)
        content.addSubview(second)
        content.addSubview(secure)
        content.addSubview(button)
        window.contentView = content
        firstTextView = first
        secondTextView = second
        secureTextField = secure
        self.button = button
    }

    private func installTabFixture(in window: NSWindow) {
        let content = NSView(frame: window.contentView?.bounds ?? .zero)
        let decoy = FixtureDecoyTabGroupView(
            frame: NSRect(x: 20, y: 170, width: 460, height: 30)
        )
        content.addSubview(decoy)

        // 网页内的标签控件也可以有可选中的标签；不能当成浏览器标签栏。
        let webArea = FixtureWebAreaView(frame: NSRect(x: 20, y: 20, width: 460, height: 70))
        let webTabs = webArea.webTabs
        webTabs.frame = webArea.bounds
        webArea.addSubview(webTabs)
        webTabs.list.frame = webTabs.bounds
        webTabs.addSubview(webTabs.list)
        let webTab = FixtureTabButtonView(title: "网页内标签", selected: true, frame: webTabs.bounds)
        webTab.container = webTabs.list
        webTabs.list.addSubview(webTab)
        webTabs.list.buttons = [webTab]
        content.addSubview(webArea)

        let bar = FixtureTabBarView(frame: NSRect(x: 20, y: 110, width: 460, height: 40))
        let list = bar.list
        list.frame = bar.bounds
        bar.addSubview(list)
        let titles = ["起始页", "百度一下，你就知道", "Example Domain"]
        for (index, title) in titles.enumerated() {
            let tab = FixtureTabButtonView(
                title: title,
                selected: index == 0,
                frame: NSRect(x: CGFloat(index) * 150, y: 0, width: 150, height: 40)
            )
            tab.container = list
            list.addSubview(tab)
            list.buttons.append(tab)
        }
        content.addSubview(bar)
        tabBar = bar
        window.contentView = content
    }

    @objc private func focusFirst(_ sender: Any?) {
        if let firstTextView {
            window?.makeFirstResponder(firstTextView)
        }
    }

    @objc private func focusSecond(_ sender: Any?) {
        if let secondTextView {
            window?.makeFirstResponder(secondTextView)
        }
    }

    @objc private func focusSecure(_ sender: Any?) {
        if let secureTextField {
            window?.makeFirstResponder(secureTextField)
        }
    }

    @objc private func focusButton(_ sender: Any?) {
        if let button {
            window?.makeFirstResponder(button)
        }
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
let textEditMode = arguments.contains("--text-edit-mode")
let auxiliaryWindowMode = arguments.contains("--auxiliary-window")
let tabMode = arguments.contains("--tab-mode")
let application = NSApplication.shared
let delegate = FixtureAppDelegate(
    pidFile: pidFile,
    eventFile: eventFile,
    holdSeconds: holdSeconds,
    textEditMode: textEditMode,
    auxiliaryWindowMode: auxiliaryWindowMode,
    tabMode: tabMode
)
application.delegate = delegate
application.setActivationPolicy(.regular)
application.run()
