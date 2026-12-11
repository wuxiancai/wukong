import Foundation

struct JSONError: Error { let code: String; let message: String }
typealias pid_t = Int32

final class AXUIElement {
    var title: String
    var selected: Bool
    var enabled: Bool

    init(_ title: String = "", selected: Bool = false, enabled: Bool = true) {
        self.title = title
        self.selected = selected
        self.enabled = enabled
    }
}

let kAXMainWindowAttribute = "main"
let kAXFocusedWindowAttribute = "focus"
let kAXEnabledAttribute = "enabled"
let kAXPressAction = "press"
typealias CFString = String

struct NSWorkspace {
    static let shared = Self()
    var frontmostApplication: Application? { currentPID.map { Application(processIdentifier: $0, bundleIdentifier: currentBundle) } }
    struct Application { let processIdentifier: pid_t; let bundleIdentifier: String? }
}
struct FileHandle {
    static let standardInput = Self()
    func readDataToEndOfFile() -> Data { Data(input.utf8) }
}
enum AXError { case success }
let first = AXUIElement()
let second = AXUIElement()
let application = AXUIElement()
var currentPID: pid_t? = 7
var currentBundle: String? = "com.apple.Safari"
var currentWindow: AXUIElement? = first
var input = ""
var firstTabs: [AXUIElement] = []
var secondTabs: [AXUIElement] = []
var readCount = 0
var presses: [AXUIElement] = []
var beforeRecheck: () -> Void = {}

func AXUIElementGetTypeID() -> Int { 1 }
func CFGetTypeID(_ element: AXUIElement) -> Int { 1 }
func CFEqual(_ lhs: AXUIElement, _ rhs: AXUIElement) -> Bool { lhs === rhs }
func requireAccessibility(prompt: Bool) {}
func argumentValue(_ key: String, in args: [String]) -> String? {
    args.firstIndex(of: key).map { args[$0 + 1] }
}
func applicationElement(pid: pid_t) -> AXUIElement { application }
func attribute(_ element: AXUIElement, _ key: String) -> AXUIElement? { currentWindow }
func attributeBool(_ element: AXUIElement, _ key: String) -> Bool? { element.enabled }
func tabTitle(_ element: AXUIElement) -> String { element.title }
func tabSelected(_ element: AXUIElement) -> Bool { element.selected }
func AXUIElementPerformAction(_ element: AXUIElement, _ action: String) -> AXError {
    presses.append(element)
    return .success
}
func tabElements(inWindows windows: [AXUIElement]) throws -> [AXUIElement] {
    precondition(windows.count == 1 && windows[0] === first, "只准读明确绑定的原窗口")
    readCount += 1
    if readCount == 1 { return firstTabs }
    beforeRecheck()
    return secondTabs
}

// PRODUCTION

func test(
    _ selector: String,
    tabs: [AXUIElement],
    refreshed: [AXUIElement]? = nil,
    mutate: @escaping () -> Void = {},
    result: String? = nil,
    press: AXUIElement? = nil,
    alreadySelected: Bool = false
) throws {
    input = selector
    currentWindow = first
    currentPID = 7
    currentBundle = "com.apple.Safari"
    firstTabs = tabs
    secondTabs = refreshed ?? tabs
    readCount = 0
    presses = []
    beforeRecheck = mutate
    do {
        let reply = try commandNavigateTab(["--pid", "7"])
        precondition(result == nil && (reply["already_selected"] as? Bool) == alreadySelected)
    } catch let error as JSONError {
        precondition(error.code == result, "意外结果：\(error.code)，期望：\(String(describing: result))")
    }
    if let press {
        precondition(presses.count == 1 && presses[0] === press)
    } else {
        precondition(presses.isEmpty)
    }
}
let docs = AXUIElement("Docs")
let already = AXUIElement("Apple", selected: true)
let sameTitle1 = AXUIElement("重复")
let sameTitle2 = AXUIElement("重复")
let blank1 = AXUIElement("")
let blank2 = AXUIElement("")
let disabled = AXUIElement("Disabled", enabled: false)

try test(#"{"title":"ＤＯＣＳ"}"#, tabs: [docs, already], press: docs)
try test(#"{"index":1}"#, tabs: [docs, already], press: docs)
try test(#"{"title":"apple"}"#, tabs: [docs, already], alreadySelected: true)
try test(#"{"index":2}"#, tabs: [docs, already], alreadySelected: true)
try test(#"{"index":9}"#, tabs: [docs], result: "TAB_INDEX_OUT_OF_RANGE")
try test(#"{"title":"missing"}"#, tabs: [docs], result: "TAB_TITLE_NOT_FOUND")
try test(#"{"title":"重复"}"#, tabs: [sameTitle1, sameTitle2], result: "TAB_TITLE_AMBIGUOUS")
try test(#"{"title":"&&"}"#, tabs: [blank1], result: "TAB_TITLE_INVALID")
try test(#"{"index":1}"#, tabs: [disabled], result: "TAB_DISABLED")
try test(#"{"title":"Docs"}"#, tabs: [docs, already], mutate: { currentWindow = second }, result: "TAB_TARGET_CHANGED")
try test(#"{"title":"Docs"}"#, tabs: [docs, already], mutate: { currentPID = 8 }, result: "TAB_TARGET_CHANGED")
try test(#"{"title":"Docs"}"#, tabs: [docs, already], refreshed: [already, docs], result: "TAB_TARGET_CHANGED")
try test(#"{"index":1}"#, tabs: [sameTitle1, sameTitle2], press: sameTitle1)
try test(#"{"index":1}"#, tabs: [blank1, blank2], press: blank1)
try test(#"{"index":1}"#, tabs: [sameTitle1, sameTitle2], refreshed: [sameTitle2, sameTitle1], result: "TAB_TARGET_CHANGED")
try test(#"{"index":1}"#, tabs: [blank1, blank2], refreshed: [blank2, blank1], result: "TAB_TARGET_CHANGED")
try test(#"{"index":1}"#, tabs: [docs], refreshed: [AXUIElement("Docs")], result: "TAB_TARGET_CHANGED")
try test(#"{"title":"Docs"}"#, tabs: [docs, already], mutate: { currentBundle = "example.wrong" }, result: "TAB_TARGET_CHANGED")
