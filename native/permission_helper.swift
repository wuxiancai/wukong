import AppKit
import ApplicationServices
import Carbon
import CoreAudio
import CoreGraphics
import CryptoKit
import Foundation
import ScreenCaptureKit
import Vision

let axFullScreenAttribute = "AXFullScreen"

enum HelperFailure: Error {
    case failure(code: String, message: String)
    case usage(String)
}

struct JSONError: Error {
    let code: String
    let message: String
}

func jsonObject(from failure: HelperFailure) -> [String: Any] {
    switch failure {
    case let .failure(code, message):
        return ["ok": false, "code": code, "message": message]
    case let .usage(message):
        return ["ok": false, "code": "USAGE", "message": message]
    }
}

func emit(_ object: [String: Any], exitCode: Int32 = 0) -> Never {
    let data = try! JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
    FileHandle.standardOutput.write(data)
    FileHandle.standardOutput.write(Data("\n".utf8))
    exit(exitCode)
}

func fail(_ code: String, _ message: String) -> Never {
    emit(["ok": false, "code": code, "message": message], exitCode: 1)
}

func usage(_ message: String) -> Never {
    emit(jsonObject(from: .usage(message)), exitCode: 2)
}

func argumentValue(_ name: String, in arguments: [String]) -> String? {
    guard let index = arguments.firstIndex(of: name), index + 1 < arguments.count else {
        return nil
    }
    return arguments[index + 1]
}

func requiredArgument(_ name: String, in arguments: [String]) -> String {
    guard let value = argumentValue(name, in: arguments) else {
        usage("缺少参数 \(name)")
    }
    return value
}

func accessibilityTrusted(prompt: Bool) -> Bool {
    if !prompt {
        return AXIsProcessTrusted()
    }
    let options = [
        kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true
    ] as CFDictionary
    return AXIsProcessTrustedWithOptions(options)
}

func requireAccessibility(prompt: Bool) {
    guard accessibilityTrusted(prompt: prompt) else {
        fail("ACCESSIBILITY_PERMISSION_MISSING", "需要辅助功能权限才能操作窗口或文本")
    }
}

func frontmostPID() -> pid_t {
    guard let application = NSWorkspace.shared.frontmostApplication else {
        fail("FRONTMOST_APP_NOT_FOUND", "找不到当前前台 App")
    }
    return application.processIdentifier
}

func targetPID(_ arguments: [String]) -> pid_t {
    if let raw = argumentValue("--pid", in: arguments), let pid = Int32(raw) {
        return pid
    }
    return frontmostPID()
}

func attribute(_ element: AXUIElement, _ name: String) -> CFTypeRef? {
    var value: CFTypeRef?
    let result = AXUIElementCopyAttributeValue(element, name as CFString, &value)
    return result == .success ? value : nil
}

func attributeString(_ element: AXUIElement, _ name: String) -> String? {
    guard let value = attribute(element, name), CFGetTypeID(value) == CFStringGetTypeID() else {
        return nil
    }
    return value as? String
}

func attributeBool(_ element: AXUIElement, _ name: String) -> Bool? {
    guard let value = attribute(element, name), CFGetTypeID(value) == CFBooleanGetTypeID() else {
        return nil
    }
    return (value as? NSNumber)?.boolValue
}

func attributeInt(_ element: AXUIElement, _ name: String) -> Int? {
    guard let value = attribute(element, name), CFGetTypeID(value) == CFNumberGetTypeID() else {
        return nil
    }
    return (value as? NSNumber)?.intValue
}

func attributeElements(_ element: AXUIElement, _ name: String) -> [AXUIElement] {
    guard let value = attribute(element, name) else {
        return []
    }
    return value as? [AXUIElement] ?? []
}

func pointValue(_ element: AXUIElement, _ name: String) -> CGPoint? {
    guard let value = attribute(element, name), CFGetTypeID(value) == AXValueGetTypeID() else {
        return nil
    }
    let axValue = unsafeBitCast(value, to: AXValue.self)
    var point = CGPoint.zero
    return AXValueGetValue(axValue, .cgPoint, &point) ? point : nil
}

func sizeValue(_ element: AXUIElement, _ name: String) -> CGSize? {
    guard let value = attribute(element, name), CFGetTypeID(value) == AXValueGetTypeID() else {
        return nil
    }
    let axValue = unsafeBitCast(value, to: AXValue.self)
    var size = CGSize.zero
    return AXValueGetValue(axValue, .cgSize, &size) ? size : nil
}

func rangeValue(_ element: AXUIElement, _ name: String) -> CFRange? {
    guard let value = attribute(element, name), CFGetTypeID(value) == AXValueGetTypeID() else {
        return nil
    }
    let axValue = unsafeBitCast(value, to: AXValue.self)
    var range = CFRange()
    return AXValueGetValue(axValue, .cfRange, &range) ? range : nil
}

func stringOffset(fromUTF16 offset: Int, in text: String) -> Int? {
    guard offset >= 0, offset <= (text as NSString).length else {
        return nil
    }
    let utf16Index = text.utf16.index(text.utf16.startIndex, offsetBy: offset)
    guard let scalarIndex = utf16Index.samePosition(in: text.unicodeScalars) else {
        return nil
    }
    return text.unicodeScalars.distance(
        from: text.unicodeScalars.startIndex,
        to: scalarIndex
    )
}

func utf16Offset(fromStringOffset offset: Int, in text: String) -> Int? {
    guard offset >= 0, offset <= text.unicodeScalars.count else {
        return nil
    }
    let index = text.unicodeScalars.index(
        text.unicodeScalars.startIndex,
        offsetBy: offset
    )
    return NSRange(index..<index, in: text).location
}

func stringSelection(
    text: String,
    range: CFRange
) -> (start: Int, length: Int)? {
    guard range.location >= 0, range.length >= 0 else {
        return nil
    }
    let endUTF16 = range.location + range.length
    guard
        let start = stringOffset(fromUTF16: range.location, in: text),
        let end = stringOffset(fromUTF16: endUTF16, in: text),
        start <= end
    else {
        return nil
    }
    return (start, end - start)
}

func utf16Range(text: String, start: Int, length: Int) -> NSRange? {
    guard
        length >= 0,
        start >= 0,
        start <= text.count,
        start + length <= text.count,
        let startOffset = utf16Offset(fromStringOffset: start, in: text),
        let endOffset = utf16Offset(fromStringOffset: start + length, in: text)
    else {
        return nil
    }
    return NSRange(location: startOffset, length: endOffset - startOffset)
}

func setRange(_ element: AXUIElement, _ name: String, _ range: NSRange) throws {
    var mutableRange = CFRange(location: range.location, length: range.length)
    guard let value = AXValueCreate(.cfRange, &mutableRange) else {
        throw JSONError(code: "AX_TEXT_WRITE_FAILED", message: "无法创建文本选区")
    }
    let result = AXUIElementSetAttributeValue(element, name as CFString, value)
    guard result == .success else {
        throw JSONError(code: "AX_TEXT_WRITE_FAILED", message: "无法恢复文本选区")
    }
}

func sha256Hex(_ text: String) -> String {
    SHA256.hash(data: Data(text.utf8))
        .map { String(format: "%02x", $0) }
        .joined()
}

func textContextToken(
    pid: pid_t,
    elementFingerprint: String,
    role: String,
    text: String,
    selectionStart: Int,
    selectionLength: Int
) -> String {
    sha256Hex(
        "\(pid)|\(elementFingerprint)|\(role)|\(sha256Hex(text))|"
            + "\(selectionStart)|\(selectionLength)"
    )
}

func elementFingerprint(pid: pid_t, element: AXUIElement) -> String? {
    var components: [String] = []
    var current = element
    var windowElement: AXUIElement?

    for _ in 0..<64 {
        let role = attributeString(current, kAXRoleAttribute as String) ?? ""
        let identifier = attributeString(
            current,
            kAXIdentifierAttribute as String
        ) ?? ""
        if role == "AXWindow" {
            windowElement = current
        }
        guard
            let parentValue = attribute(current, kAXParentAttribute as String),
            CFGetTypeID(parentValue) == AXUIElementGetTypeID()
        else {
            components.append("\(role)#\(identifier)#root")
            break
        }
        let parent = unsafeBitCast(parentValue, to: AXUIElement.self)
        let children = attributeElements(parent, kAXChildrenAttribute as String)
        guard let index = children.firstIndex(where: { CFEqual($0, current) }) else {
            return nil
        }
        components.append("\(role)#\(identifier)#\(index)")
        current = parent
    }
    guard
        !components.isEmpty,
        CFEqual(current, applicationElement(pid: pid))
    else {
        return nil
    }
    guard let windowElement else {
        return nil
    }
    let windowIndex = windows(pid: pid).firstIndex {
        CFEqual($0, windowElement)
    } ?? -1
    let point = pointValue(windowElement, kAXPositionAttribute as String) ?? .zero
    let size = sizeValue(windowElement, kAXSizeAttribute as String) ?? .zero
    let windowNumber = attributeInt(windowElement, "AXWindowNumber") ?? -1
    let title = attributeString(windowElement, kAXTitleAttribute as String) ?? ""
    return [
        "window=\(windowIndex):\(windowNumber):\(title):"
            + "\(Int(point.x)):\(Int(point.y)):\(Int(size.width)):\(Int(size.height))",
        "path=\(components.reversed().joined(separator: "/"))"
    ].joined(separator: "|")
}

func setPoint(_ element: AXUIElement, _ name: String, _ point: CGPoint) throws {
    var mutablePoint = point
    guard let value = AXValueCreate(.cgPoint, &mutablePoint) else {
        throw JSONError(code: "AX_VALUE_FAILED", message: "无法创建窗口坐标值")
    }
    let result = AXUIElementSetAttributeValue(element, name as CFString, value)
    guard result == .success else {
        throw JSONError(code: "AX_WRITE_FAILED", message: "无法写入窗口坐标")
    }
}

func setSize(_ element: AXUIElement, _ name: String, _ size: CGSize) throws {
    var mutableSize = size
    guard let value = AXValueCreate(.cgSize, &mutableSize) else {
        throw JSONError(code: "AX_VALUE_FAILED", message: "无法创建窗口尺寸值")
    }
    let result = AXUIElementSetAttributeValue(element, name as CFString, value)
    guard result == .success else {
        throw JSONError(code: "AX_WRITE_FAILED", message: "无法写入窗口尺寸")
    }
}

func applicationElement(pid: pid_t) -> AXUIElement {
    AXUIElementCreateApplication(pid)
}

func windows(pid: pid_t) -> [AXUIElement] {
    attributeElements(applicationElement(pid: pid), kAXWindowsAttribute as String)
}

func isLayoutWindow(_ window: AXUIElement) -> Bool {
    let role = attributeString(window, kAXRoleAttribute as String) ?? ""
    guard role == "AXWindow" else {
        return false
    }
    if attributeBool(window, kAXMinimizedAttribute as String) == true {
        return false
    }
    guard
        attributeSettable(window, kAXPositionAttribute as String),
        attributeSettable(window, kAXSizeAttribute as String)
    else {
        return false
    }
    let size = sizeValue(window, kAXSizeAttribute as String) ?? .zero
    return size.width >= 100 && size.height >= 100
}

func layoutWindow(pid: pid_t) throws -> AXUIElement {
    let appWindows = windows(pid: pid)
    let application = applicationElement(pid: pid)
    guard
        let mainValue = attribute(application, kAXMainWindowAttribute as String),
        CFGetTypeID(mainValue) == AXUIElementGetTypeID()
    else {
        guard let window = appWindows.first(where: { isLayoutWindow($0) }) else {
            throw JSONError(code: "WINDOW_NOT_FOUND", message: "当前 App 没有可操作窗口")
        }
        return window
    }
    let mainWindow = unsafeBitCast(mainValue, to: AXUIElement.self)
    guard
        isLayoutWindow(mainWindow),
        appWindows.contains(where: { CFEqual($0, mainWindow) })
    else {
        guard let window = appWindows.first(where: { isLayoutWindow($0) }) else {
            throw JSONError(code: "WINDOW_NOT_FOUND", message: "当前 App 没有可操作窗口")
        }
        return window
    }
    return mainWindow
}

func minimizableWindow(pid: pid_t) throws -> AXUIElement {
    let key = kAXMinimizedAttribute as String
    let candidates = windows(pid: pid).filter { window in
        guard attributeString(window, kAXRoleAttribute as String) == "AXWindow",
              attributeBool(window, key) == false, attributeSettable(window, key),
              let size = sizeValue(window, kAXSizeAttribute as String)
        else { return false }
        return size.width >= 100 && size.height >= 100
    }
    if let main = attribute(applicationElement(pid: pid), kAXMainWindowAttribute as String),
       let matched = candidates.first(where: { CFEqual($0, main) }) {
        return matched
    }
    guard candidates.count == 1 else {
        throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "无法唯一确认可最小化的窗口，未操作")
    }
    return candidates[0]
}

func restorableWindow(pid: pid_t) throws -> AXUIElement {
    let minimizedKey = kAXMinimizedAttribute as String
    let candidates = windows(pid: pid).filter { window in
        attributeString(window, kAXRoleAttribute as String) == "AXWindow"
            && (attributeBool(window, minimizedKey) == true
                || attributeBool(window, axFullScreenAttribute) == true)
    }
    if let main = attribute(applicationElement(pid: pid), kAXMainWindowAttribute as String),
       let matched = candidates.first(where: { CFEqual($0, main) }) {
        return matched
    }
    if candidates.isEmpty {
        throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "没有可恢复的最小化或全屏窗口")
    }
    guard candidates.count == 1 else {
        throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "有多个可恢复窗口，无法确认目标，未操作")
    }
    return candidates[0]
}

func windowDescription(_ window: AXUIElement, index: Int) -> [String: Any] {
    let point = pointValue(window, kAXPositionAttribute as String) ?? .zero
    let size = sizeValue(window, kAXSizeAttribute as String) ?? .zero
    return [
        "index": index,
        "title": attributeString(window, kAXTitleAttribute as String) ?? "",
        "role": attributeString(window, kAXRoleAttribute as String) ?? "",
        "x": Int(point.x.rounded()),
        "y": Int(point.y.rounded()),
        "width": Int(size.width.rounded()),
        "height": Int(size.height.rounded()),
        "minimized": attributeBool(window, kAXMinimizedAttribute as String) ?? false,
        "fullscreen": attributeBool(window, axFullScreenAttribute) ?? false
    ]
}

func focusedElement(pid: pid_t) throws -> AXUIElement {
    guard
        let value = attribute(applicationElement(pid: pid), kAXFocusedUIElementAttribute as String),
        CFGetTypeID(value) == AXUIElementGetTypeID()
    else {
        throw JSONError(code: "FOCUSED_ELEMENT_NOT_FOUND", message: "当前 App 没有可读的焦点控件")
    }
    return unsafeBitCast(value, to: AXUIElement.self)
}

func secureField(_ element: AXUIElement) -> Bool {
    let role = attributeString(element, kAXRoleAttribute as String) ?? ""
    let subrole = attributeString(element, kAXSubroleAttribute as String) ?? ""
    return role == "AXSecureTextField" || subrole == "AXSecureTextField"
}

func requireSafeEventInput() throws {
    guard !IsSecureEventInputEnabled() else {
        throw JSONError(code: "SECURE_FIELD", message: "系统处于安全输入状态，不读取或写入文本")
    }
}

func commandStatus() -> [String: Any] {
    [
        "ok": true,
        "accessibility": accessibilityTrusted(prompt: false),
        "screen_capture": CGPreflightScreenCaptureAccess(),
        "vision_ocr": true
    ]
}

func runtimeScreenLockDecision(
    _ session: NSDictionary?, currentUID: uid_t
) -> (locked: Bool?, basis: String) {
    func exactBool(_ value: Any?) -> Bool? {
        guard let number = value as? NSNumber,
              CFGetTypeID(number) == CFBooleanGetTypeID() else { return nil }
        return number.boolValue
    }

    guard let session else { return (nil, "unknown") }
    let rawLockHint = session["CGSSessionScreenIsLocked"]
    let lockHint = exactBool(rawLockHint)
    if lockHint == true { return (true, "lock_hint") }

    // 只为当前用户的本机登录会话兼容自用版。此路径不证明屏幕已解锁。
    guard rawLockHint == nil || lockHint == false,
          exactBool(session[kCGSessionOnConsoleKey as String]) == true,
          exactBool(session[kCGSessionLoginDoneKey as String]) == true,
          let owner = session[kCGSessionUserIDKey as String] as? NSNumber,
          CFGetTypeID(owner) != CFBooleanGetTypeID(),
          CFNumberIsFloatType(unsafeBitCast(owner, to: CFNumber.self)) == false,
          owner.int64Value == Int64(currentUID) else {
        return (nil, "unknown")
    }
    return (false, "console_compatibility")
}

func commandRuntimeSafety() -> [String: Any] {
    let decision = runtimeScreenLockDecision(
        CGSessionCopyCurrentDictionary() as NSDictionary?, currentUID: getuid()
    )
    return [
        "ok": true,
        "screen_locked": decision.locked.map { $0 as Any } ?? NSNull(),
        "screen_lock_basis": decision.basis,
        "secure_input": IsSecureEventInputEnabled()
    ]
}

func commandPublicRuntimeStatus() -> [String: Any] {
    let session = CGSessionCopyCurrentDictionary() as NSDictionary?
    let onConsole = session?[kCGSessionOnConsoleKey as String] ?? NSNull()
    return [
        "ok": true,
        "screen_lock_status": "unknown",
        "screen_lock_reason": "没有已确认的公开会话锁屏属性",
        "session_on_console": onConsole,
        "secure_input": IsSecureEventInputEnabled()
    ]
}

func classifyMicrophoneBusy(deviceBusy: Bool, inputStates: [Bool?]?) -> Bool {
    guard deviceBusy else { return false }
    // 不按进程名或猜测设备对应关系放行。所有已连接客户端均明确无输入才消除总忙误报。
    guard let inputStates, !inputStates.isEmpty else { return true }
    return !inputStates.allSatisfy { $0 == false }
}

@available(macOS 14.2, *)
func currentAudioInputStates() -> [Bool?]? {
    func processes() -> [AudioObjectID]? {
        var address = AudioObjectPropertyAddress(
            mSelector: kAudioHardwarePropertyProcessObjectList,
            mScope: kAudioObjectPropertyScopeGlobal,
            mElement: kAudioObjectPropertyElementMain
        )
        let system = AudioObjectID(kAudioObjectSystemObject)
        let width = MemoryLayout<AudioObjectID>.stride
        var size: UInt32 = 0
        guard AudioObjectGetPropertyDataSize(system, &address, 0, nil, &size) == noErr,
              size > 0, Int(size) % width == 0 else { return nil }
        var ids = [AudioObjectID](repeating: kAudioObjectUnknown, count: Int(size) / width)
        let expected = size
        let status = ids.withUnsafeMutableBytes { bytes in
            AudioObjectGetPropertyData(system, &address, 0, nil, &size, bytes.baseAddress!)
        }
        guard status == noErr, size == expected,
              !ids.contains(kAudioObjectUnknown) else { return nil }
        return ids.sorted()
    }

    guard let first = processes() else { return nil }
    var address = AudioObjectPropertyAddress(
        mSelector: kAudioProcessPropertyIsRunningInput,
        mScope: kAudioObjectPropertyScopeGlobal,
        mElement: kAudioObjectPropertyElementMain
    )
    let states: [Bool?] = first.map { process in
        var active: UInt32 = 0
        let expected = UInt32(MemoryLayout<UInt32>.size)
        var size = expected
        guard AudioObjectGetPropertyData(process, &address, 0, nil, &size, &active) == noErr,
              size == expected, active <= 1 else { return nil }
        return active == 1
    }
    // 查询中进程换批不能证明没有录音，维持原总忙判断。
    guard processes() == first else { return nil }
    return states
}

func commandMicrophoneOccupancy() throws -> [String: Any] {
    var deviceAddress = AudioObjectPropertyAddress(
        mSelector: kAudioHardwarePropertyDefaultInputDevice,
        mScope: kAudioObjectPropertyScopeGlobal,
        mElement: kAudioObjectPropertyElementMain
    )
    var deviceID = AudioDeviceID(0)
    var deviceSize = UInt32(MemoryLayout<AudioDeviceID>.size)
    let deviceStatus = AudioObjectGetPropertyData(
        AudioObjectID(kAudioObjectSystemObject),
        &deviceAddress,
        0,
        nil,
        &deviceSize,
        &deviceID
    )
    guard deviceStatus == noErr, deviceID != kAudioObjectUnknown else {
        throw JSONError(
            code: "MICROPHONE_DEVICE_NOT_FOUND",
            message: "找不到默认麦克风设备"
        )
    }

    var busyAddress = AudioObjectPropertyAddress(
        mSelector: kAudioDevicePropertyDeviceIsRunningSomewhere,
        mScope: kAudioObjectPropertyScopeGlobal,
        mElement: kAudioObjectPropertyElementMain
    )
    var busy: UInt32 = 0
    var busySize = UInt32(MemoryLayout<UInt32>.size)
    let busyStatus = AudioObjectGetPropertyData(
        deviceID,
        &busyAddress,
        0,
        nil,
        &busySize,
        &busy
    )
    guard busyStatus == noErr else {
        throw JSONError(
            code: "MICROPHONE_OCCUPANCY_FAILED",
            message: "无法读取默认麦克风占用状态"
        )
    }
    var inputs: [Bool?]?
    if busy != 0, #available(macOS 14.2, *) {
        inputs = currentAudioInputStates()
    }
    let inputBusy = classifyMicrophoneBusy(deviceBusy: busy != 0, inputStates: inputs)
    return [
        "ok": true,
        "busy": inputBusy,
        "device_name": "默认输入设备"
    ]
}

func postMediaKey(_ key: Int32) {
    func post(state: Int) {
        let data1 = Int(key << 16) | (state << 8)
        let event = NSEvent.otherEvent(
            with: .systemDefined,
            location: .zero,
            modifierFlags: NSEvent.ModifierFlags(rawValue: 0xa00),
            timestamp: 0,
            windowNumber: 0,
            context: nil,
            subtype: 8,
            data1: data1,
            data2: -1
        )
        event?.cgEvent?.post(tap: .cghidEventTap)
    }
    post(state: 0xa)
    post(state: 0xb)
}

func commandMediaControl(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let action = requiredArgument("--action", in: arguments)
    let key: Int32
    switch action {
    case "play", "pause":
        key = 16
    case "next":
        key = 17
    case "prev":
        key = 18
    default:
        throw JSONError(code: "INVALID_MEDIA_ACTION", message: "不支持的媒体控制动作")
    }
    postMediaKey(key)
    return ["ok": true, "action": action]
}

func requireScreenCapture(prompt: Bool) throws {
    if CGPreflightScreenCaptureAccess() {
        return
    }
    if prompt, CGRequestScreenCaptureAccess() {
        return
    }
    throw JSONError(
        code: "SCREEN_CAPTURE_PERMISSION_MISSING",
        message: "需要屏幕录制权限才能读取窗口内容"
    )
}

func captureWindow(pid: pid_t) async throws -> (SCWindow, SCRunningApplication?) {
    let content: SCShareableContent
    do {
        content = try await SCShareableContent.excludingDesktopWindows(
            false,
            onScreenWindowsOnly: true
        )
    } catch {
        throw JSONError(code: "SCREEN_CAPTURE_ENUMERATION_FAILED", message: "无法枚举可捕获窗口")
    }
    let candidates = content.windows.filter {
        $0.owningApplication?.processID == pid
            && $0.isOnScreen
            && $0.frame.width >= 2
            && $0.frame.height >= 2
    }
    guard let window = candidates.first(where: { $0.isActive && $0.windowLayer == 0 })
        ?? candidates.first(where: { $0.windowLayer == 0 })
        ?? candidates.first
    else {
        throw JSONError(code: "SCREEN_CAPTURE_WINDOW_NOT_FOUND", message: "当前 App 没有可读取窗口")
    }
    return (window, window.owningApplication)
}

func captureWindowDescription(
    _ window: SCWindow,
    application: SCRunningApplication?
) -> [String: Any] {
    [
        "pid": Int(window.owningApplication?.processID ?? 0),
        "app": application?.applicationName ?? "",
        "title": window.title ?? "",
        "window_id": Int(window.windowID),
        "x": Int(window.frame.minX.rounded()),
        "y": Int(window.frame.minY.rounded()),
        "width": Int(window.frame.width.rounded()),
        "height": Int(window.frame.height.rounded()),
        "active": window.isActive
    ]
}

func screenScale(containing frame: CGRect) -> CGFloat {
    let primary = primaryScreen()
    let screenTop = primary?.frame.maxY ?? frame.maxY
    let cocoaPoint = CGPoint(
        x: frame.midX,
        y: screenTop - frame.midY
    )
    let screen = NSScreen.screens.first(where: { $0.frame.contains(cocoaPoint) })
        ?? primary
    return max(screen?.backingScaleFactor ?? 1, 1)
}

func commandCaptureInfo(_ arguments: [String]) async throws -> [String: Any] {
    try requireScreenCapture(prompt: arguments.contains("--prompt"))
    let pid = targetPID(arguments)
    let (window, application) = try await captureWindow(pid: pid)
    return [
        "ok": true,
        "window": captureWindowDescription(window, application: application)
    ]
}

func commandCaptureWindow(_ arguments: [String], requiresExpectedWindow: Bool = false) async throws -> [String: Any] {
    await MainActor.run {
        _ = NSApplication.shared
    }
    try requireScreenCapture(prompt: arguments.contains("--prompt"))
    let pid = targetPID(arguments)
    let expectedWindowID: CGWindowID?
    if requiresExpectedWindow || arguments.contains("--expected-window-id") {
        guard let rawPID = argumentValue("--pid", in: arguments), let expectedPID = Int32(rawPID),
              expectedPID > 0, expectedPID == pid,
              let rawID = argumentValue("--expected-window-id", in: arguments),
              let windowID = CGWindowID(rawID), windowID > 0,
              NSWorkspace.shared.frontmostApplication?.processIdentifier == pid
        else {
            throw JSONError(code: "SCREEN_CAPTURE_WINDOW_CHANGED", message: "窗口已变化或无法核对")
        }
        expectedWindowID = windowID
    } else {
        expectedWindowID = nil
    }
    let outputPath = requiredArgument("--output", in: arguments)
    let outputURL = URL(fileURLWithPath: outputPath)
    guard outputURL.pathExtension.lowercased() == "png" else {
        throw JSONError(code: "SCREEN_CAPTURE_INVALID_OUTPUT", message: "截图输出必须是 PNG")
    }

    let started = Date()
    let (window, application) = try await captureWindow(pid: pid)
    let filter = SCContentFilter(desktopIndependentWindow: window)
    let configuration = SCStreamConfiguration()
    let scale = screenScale(containing: window.frame)
    configuration.width = max(1, Int((window.frame.width * scale).rounded()))
    configuration.height = max(1, Int((window.frame.height * scale).rounded()))
    configuration.showsCursor = false

    // 枚举期间也可能切换窗口；必须用刚才提示的窗口，而不是另选一个。
    if let expectedWindowID,
       window.windowID != expectedWindowID || NSWorkspace.shared.frontmostApplication?.processIdentifier != pid {
        throw JSONError(code: "SCREEN_CAPTURE_WINDOW_CHANGED", message: "窗口已变化或无法核对")
    }

    let image: CGImage
    do {
        image = try await SCScreenshotManager.captureImage(
            contentFilter: filter,
            configuration: configuration
        )
    } catch {
        if !CGPreflightScreenCaptureAccess() {
            throw JSONError(
                code: "SCREEN_CAPTURE_PERMISSION_MISSING",
                message: "屏幕录制权限在读取过程中被撤销"
            )
        }
        throw JSONError(code: "SCREEN_CAPTURE_FAILED", message: "窗口截图失败")
    }

    guard let data = NSBitmapImageRep(cgImage: image).representation(
        using: .png,
        properties: [:]
    ) else {
        throw JSONError(code: "SCREEN_CAPTURE_ENCODE_FAILED", message: "无法编码截图")
    }
    do {
        try data.write(to: outputURL, options: .atomic)
        try FileManager.default.setAttributes(
            [.posixPermissions: 0o600],
            ofItemAtPath: outputURL.path
        )
    } catch {
        throw JSONError(code: "SCREEN_CAPTURE_WRITE_FAILED", message: "无法写入临时截图")
    }

    return [
        "ok": true,
        "window": captureWindowDescription(window, application: application),
        "width": image.width,
        "height": image.height,
        "bytes": data.count,
        "capture_ms": round(Date().timeIntervalSince(started) * 1000 * 100) / 100
    ]
}

func commandCopyImageToClipboard(_ arguments: [String]) throws -> [String: Any] {
    let inputPath = requiredArgument("--input", in: arguments)
    guard let image = NSImage(contentsOfFile: inputPath) else {
        throw JSONError(code: "IMAGE_READ_FAILED", message: "无法读取截图")
    }
    let pasteboard = argumentValue("--pasteboard", in: arguments).map {
        NSPasteboard(name: NSPasteboard.Name($0))
    } ?? NSPasteboard.general
    pasteboard.clearContents()
    guard pasteboard.writeObjects([image]) else {
        throw JSONError(code: "CLIPBOARD_WRITE_FAILED", message: "无法把截图写入剪贴板")
    }
    return [
        "ok": true,
        "pasteboard": pasteboard.name.rawValue,
        "items": pasteboard.pasteboardItems?.count ?? 0
    ]
}

func commandReleasePasteboard(_ arguments: [String]) throws -> [String: Any] {
    let name = requiredArgument("--name", in: arguments)
    let pasteboard = NSPasteboard(name: NSPasteboard.Name(name))
    pasteboard.releaseGlobally()
    return ["ok": true, "released": name]
}

func commandOCRImage(_ arguments: [String]) throws -> [String: Any] {
    let inputPath = requiredArgument("--input", in: arguments)
    let inputURL = URL(fileURLWithPath: inputPath)
    guard FileManager.default.fileExists(atPath: inputURL.path) else {
        throw JSONError(code: "VISION_IMAGE_NOT_FOUND", message: "OCR 图片不存在")
    }

    let request = VNRecognizeTextRequest()
    request.recognitionLevel = arguments.contains("--fast") ? .fast : .accurate
    request.usesLanguageCorrection = true
    request.recognitionLanguages = ["zh-Hans", "en-US"]

    let started = Date()
    do {
        try VNImageRequestHandler(url: inputURL).perform([request])
    } catch {
        throw JSONError(code: "VISION_RECOGNITION_FAILED", message: "Vision OCR 执行失败")
    }

    let observations = (request.results ?? []).sorted {
        if abs($0.boundingBox.midY - $1.boundingBox.midY) > 0.01 {
            return $0.boundingBox.midY > $1.boundingBox.midY
        }
        return $0.boundingBox.minX < $1.boundingBox.minX
    }
    var lines: [String] = []
    var blocks: [[String: Any]] = []
    for observation in observations {
        guard let candidate = observation.topCandidates(1).first else {
            continue
        }
        lines.append(candidate.string)
        blocks.append([
            "text": candidate.string,
            "confidence": round(Double(candidate.confidence) * 1000) / 1000,
            "x": round(Double(observation.boundingBox.minX) * 1000) / 1000,
            "y": round(Double(observation.boundingBox.minY) * 1000) / 1000,
            "width": round(Double(observation.boundingBox.width) * 1000) / 1000,
            "height": round(Double(observation.boundingBox.height) * 1000) / 1000
        ])
    }
    return [
        "ok": true,
        "text": lines.joined(separator: "\n"),
        "line_count": lines.count,
        "blocks": blocks,
        "ocr_ms": round(Date().timeIntervalSince(started) * 1000 * 100) / 100
    ]
}

func commandCaptureOCR(_ arguments: [String], requiresExpectedWindow: Bool = false) async throws -> [String: Any] {
    let captured = try await commandCaptureWindow(arguments, requiresExpectedWindow: requiresExpectedWindow)
    let outputPath = requiredArgument("--output", in: arguments)
    var ocrArguments = ["--input", outputPath]
    if arguments.contains("--fast") {
        ocrArguments.append("--fast")
    }
    let recognized = try commandOCRImage(ocrArguments)
    var result = recognized
    result["window"] = captured["window"]
    result["width"] = captured["width"]
    result["height"] = captured["height"]
    result["png_bytes"] = captured["bytes"]
    result["capture_ms"] = captured["capture_ms"]
    return result
}

struct AutomationTarget {
    let application: NSRunningApplication
    let bundleIdentifier: String
    let address: NSAppleEventDescriptor
}

func runningAutomationTarget(appPath: String) throws -> AutomationTarget {
    let url = URL(fileURLWithPath: appPath, isDirectory: true)
    guard url.pathExtension.lowercased() == "app", url.isFileURL else {
        throw JSONError(code: "AUTOMATION_INVALID_APP", message: "目标不是有效的 App 路径")
    }
    guard let bundle = Bundle(url: url), let bundleIdentifier = bundle.bundleIdentifier else {
        throw JSONError(code: "AUTOMATION_INVALID_APP", message: "无法读取目标 App 标识")
    }
    guard let application = NSRunningApplication
        .runningApplications(withBundleIdentifier: bundleIdentifier)
        .first(where: { !$0.isTerminated })
    else {
        throw JSONError(
            code: "AUTOMATION_TARGET_NOT_RUNNING",
            message: "目标 App 当前未运行"
        )
    }
    return AutomationTarget(
        application: application,
        bundleIdentifier: bundleIdentifier,
        address: NSAppleEventDescriptor(processIdentifier: application.processIdentifier)
    )
}

func automationPermissionStatus(
    target: NSAppleEventDescriptor,
    prompt: Bool
) throws -> OSStatus {
    guard let address = target.aeDesc else {
        throw JSONError(code: "AUTOMATION_INVALID_TARGET", message: "无法创建目标 App 地址")
    }
    return AEDeterminePermissionToAutomateTarget(
        address,
        AEEventClass(kAEMiscStandards),
        AEEventID(kAEActivate),
        prompt
    )
}

func automationState(_ status: OSStatus) -> String {
    switch status {
    case noErr:
        return "allowed"
    case OSStatus(errAEEventWouldRequireUserConsent):
        return "requires_consent"
    case OSStatus(errAEEventNotPermitted):
        return "denied"
    case OSStatus(procNotFound):
        return "not_running"
    default:
        return "error"
    }
}

func requireAutomationPermission(
    target: NSAppleEventDescriptor,
    prompt: Bool
) throws {
    let status = try automationPermissionStatus(target: target, prompt: prompt)
    switch status {
    case noErr:
        return
    case OSStatus(errAEEventWouldRequireUserConsent):
        throw JSONError(
            code: "AUTOMATION_PERMISSION_MISSING",
            message: "需要 Automation 权限才能控制目标 App"
        )
    case OSStatus(errAEEventNotPermitted):
        throw JSONError(
            code: "AUTOMATION_PERMISSION_DENIED",
            message: "Automation 权限已被拒绝"
        )
    case OSStatus(procNotFound):
        throw JSONError(code: "AUTOMATION_TARGET_NOT_RUNNING", message: "目标 App 当前未运行")
    default:
        throw JSONError(
            code: "AUTOMATION_CHECK_FAILED",
            message: "检查 Automation 权限失败（\(status)）"
        )
    }
}

func commandAutomationStatus(_ arguments: [String]) throws -> [String: Any] {
    let appPath = requiredArgument("--app-path", in: arguments)
    do {
        let target = try runningAutomationTarget(appPath: appPath)
        let status = try automationPermissionStatus(target: target.address, prompt: false)
        return [
            "ok": true,
            "running": true,
            "bundle_id": target.bundleIdentifier,
            "permission": automationState(status),
            "status": Int(status)
        ]
    } catch let error as JSONError where error.code == "AUTOMATION_TARGET_NOT_RUNNING" {
        return [
            "ok": true,
            "running": false,
            "permission": "not_running",
            "status": Int(procNotFound)
        ]
    }
}

func waitForFrontmost(_ processIdentifier: pid_t, timeout: TimeInterval = 1) -> Bool {
    let deadline = Date().addingTimeInterval(timeout)
    while Date() < deadline {
        if NSWorkspace.shared.frontmostApplication?.processIdentifier == processIdentifier {
            return true
        }
        Thread.sleep(forTimeInterval: 0.03)
    }
    return NSWorkspace.shared.frontmostApplication?.processIdentifier == processIdentifier
}

func commandAutomationActivate(_ arguments: [String]) throws -> [String: Any] {
    let appPath = requiredArgument("--app-path", in: arguments)
    let prompt = arguments.contains("--prompt")
    let target = try runningAutomationTarget(appPath: appPath)
    try requireAutomationPermission(target: target.address, prompt: prompt)

    let event = NSAppleEventDescriptor(
        eventClass: AEEventClass(kAEMiscStandards),
        eventID: AEEventID(kAEActivate),
        targetDescriptor: target.address,
        returnID: AEReturnID(kAutoGenerateReturnID),
        transactionID: AETransactionID(kAnyTransactionID)
    )
    do {
        _ = try event.sendEvent(options: [.waitForReply, .canInteract], timeout: 10)
    } catch {
        throw JSONError(code: "AUTOMATION_SEND_FAILED", message: "目标 App 没有接受激活事件")
    }

    let active = waitForFrontmost(target.application.processIdentifier)
    return [
        "ok": true,
        "bundle_id": target.bundleIdentifier,
        "pid": Int(target.application.processIdentifier),
        "app": target.application.localizedName ?? "",
        "active": active
    ]
}

func commandAutomationActivateDefaultBrowser(_ arguments: [String]) throws -> [String: Any] {
    guard let httpsURL = URL(string: "https://example.com") else {
        throw JSONError(code: "DEFAULT_BROWSER_LOOKUP_FAILED", message: "无法确定默认浏览器")
    }
    guard let appURL = NSWorkspace.shared.urlForApplication(toOpen: httpsURL) else {
        throw JSONError(code: "DEFAULT_BROWSER_NOT_FOUND", message: "没有找到系统默认浏览器")
    }
    let bundleID = Bundle(url: appURL)?.bundleIdentifier ?? ""
    guard ["com.apple.Safari", "com.google.Chrome"].contains(bundleID) else {
        throw JSONError(code: "DEFAULT_BROWSER_UNSUPPORTED", message: "系统默认浏览器暂不支持标签页操作")
    }

    var activationArguments = ["--app-path", appURL.path]
    if arguments.contains("--prompt") {
        activationArguments.append("--prompt")
    }
    return try commandAutomationActivate(activationArguments)
}

func commandExactAppState(_ arguments: [String]) throws -> [String: Any] {
    let path = requiredArgument("--app-path", in: arguments)
    let identifier = requiredArgument("--bundle-id", in: arguments)
    let url = URL(fileURLWithPath: path, isDirectory: true).standardizedFileURL
    guard url.pathExtension.lowercased() == "app", Bundle(url: url)?.bundleIdentifier == identifier else {
        throw JSONError(code: "APP_IDENTITY_CHANGED", message: "应用身份已改变")
    }

    func state() -> String {
        let apps = NSRunningApplication.runningApplications(withBundleIdentifier: identifier).filter {
            !$0.isTerminated && $0.bundleURL?.standardizedFileURL.path == url.path
        }
        if apps.contains(where: { $0.isActive }) { return "frontmost" }
        return apps.isEmpty ? "absent" : "running"
    }

    var observed = state()
    if arguments.contains("--wait") {
        let deadline = Date().addingTimeInterval(1)
        while observed != "frontmost" && Date() < deadline {
            Thread.sleep(forTimeInterval: 0.025)
            observed = state()
        }
    }
    return ["ok": true, "state": observed]
}

func commandAutomationFrontmost() -> [String: Any] {
    let application = NSWorkspace.shared.frontmostApplication
    return [
        "ok": true,
        "bundle_id": application?.bundleIdentifier ?? "",
        "pid": Int(application?.processIdentifier ?? 0),
        "app": application?.localizedName ?? ""
    ]
}

func commandWindows(_ arguments: [String]) -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    let descriptions = windows(pid: pid).enumerated().map { windowDescription($1, index: $0) }
    let application = NSRunningApplication(processIdentifier: pid)
    return [
        "ok": true,
        "pid": Int(pid),
        "app": application?.localizedName ?? "",
        "windows": descriptions
    ]
}

func inputSourceString(_ source: TISInputSource, _ key: CFString) -> String? {
    guard let value = TISGetInputSourceProperty(source, key) else { return nil }
    return Unmanaged<CFString>.fromOpaque(value).takeUnretainedValue() as String
}

func currentInputSourceID() -> String? {
    guard let value = TISCopyCurrentKeyboardInputSource() else { return nil }
    return inputSourceString(value.takeRetainedValue(), kTISPropertyInputSourceID)
}

func matchesInputSource(_ source: TISInputSource, target: String) -> Bool {
    if target == "拼音" || target == "五笔" {
        let name = inputSourceString(source, kTISPropertyLocalizedName) ?? ""
        let expected: Set<String> = target == "拼音"
            ? ["拼音", "拼音 - 简体", "拼音－简体", "Pinyin - Simplified", "Pinyin"]
            : ["五笔", "五笔 - 简体", "五笔－简体", "Wubi - Simplified", "Wubi"]
        return expected.contains(name)
    }
    // 按第一语言判断；一些布局还列出数十种可输入的附加语言。
    guard let raw = TISGetInputSourceProperty(source, kTISPropertyInputSourceLanguages),
          let languages = Unmanaged<CFArray>.fromOpaque(raw).takeUnretainedValue() as? [String],
          let major = languages.first?.lowercased().split(whereSeparator: { $0 == "-" || $0 == "_" }).first
    else { return false }
    return major == (target == "中文" ? "zh" : "en")
}

func commandSelectInputSource(_ arguments: [String]) throws -> [String: Any] {
    guard arguments.count == 2, ["中文", "英文", "拼音", "五笔"].contains(arguments[1]) else {
        throw JSONError(code: "INPUT_SOURCE_INVALID", message: "请指定中文、英文、拼音或五笔输入法")
    }
    guard accessibilityTrusted(prompt: false) else {
        throw JSONError(code: "ACCESSIBILITY_PERMISSION_MISSING", message: "需要已有的辅助功能权限核对文本焦点，未切换输入法")
    }
    try requireSafeEventInput()
    let pid = frontmostPID()
    let focused = try focusedElement(pid: pid)
    let role = attributeString(focused, kAXRoleAttribute as String) ?? ""
    guard !secureField(focused), ["AXTextField", "AXTextArea", "AXComboBox"].contains(role) else {
        throw JSONError(code: "INPUT_SOURCE_UNSAFE_FOCUS", message: "请先将光标放到普通文本框，未切换输入法")
    }
    let filter = [
        kTISPropertyInputSourceCategory as String: kTISCategoryKeyboardInputSource!,
        kTISPropertyInputSourceIsEnabled as String: kCFBooleanTrue!,
        kTISPropertyInputSourceIsSelectCapable as String: kCFBooleanTrue!,
    ] as CFDictionary
    guard let entries = TISCreateInputSourceList(filter, false)?.takeRetainedValue() as? [TISInputSource],
          let original = currentInputSourceID() else {
        throw JSONError(code: "INPUT_SOURCE_UNAVAILABLE", message: "读取当前输入法失败，未切换")
    }
    let matches = entries.filter { matchesInputSource($0, target: arguments[1]) }
    guard !matches.isEmpty else {
        throw JSONError(code: "INPUT_SOURCE_NOT_FOUND", message: "没有已启用的目标输入法，未切换")
    }
    guard matches.count == 1, let target = matches.first,
          let targetID = inputSourceString(target, kTISPropertyInputSourceID) else {
        throw JSONError(code: "INPUT_SOURCE_AMBIGUOUS", message: "输入法不唯一，未切换")
    }
    try requireSafeEventInput()
    guard frontmostPID() == pid, (try? focusedElement(pid: pid)).map({ CFEqual($0, focused) }) == true,
          !secureField(focused), currentInputSourceID() == original else {
        throw JSONError(code: "INPUT_SOURCE_CONTEXT_CHANGED", message: "焦点或当前输入法已变化，未切换")
    }
    if targetID == original { return ["ok": true, "changed": false] }
    guard TISSelectInputSource(target) == noErr else {
        throw JSONError(code: "INPUT_SOURCE_SELECT_FAILED", message: "系统拒绝切换输入法")
    }
    // 系统状态可能异步更新，只复核一次短窗口，不重试写入。
    let deadline = Date().addingTimeInterval(0.3)
    repeat {
        guard frontmostPID() == pid, !IsSecureEventInputEnabled(),
              (try? focusedElement(pid: pid)).map({ CFEqual($0, focused) }) == true else { break }
        if currentInputSourceID() == targetID { return ["ok": true, "changed": true] }
        RunLoop.current.run(until: Date().addingTimeInterval(0.025))
    } while Date() < deadline
    throw JSONError(code: "INPUT_SOURCE_UNVERIFIED", message: "已请求切换，但系统未确认结果，请检查输入法菜单")
}

func commandFocused(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    let element = try focusedElement(pid: pid)
    return [
        "ok": true,
        "pid": Int(pid),
        "role": attributeString(element, kAXRoleAttribute as String) ?? "",
        "subrole": attributeString(element, kAXSubroleAttribute as String) ?? "",
        "title": attributeString(element, kAXTitleAttribute as String) ?? ""
    ]
}

func attributeSettable(_ element: AXUIElement, _ name: String) -> Bool {
    var settable = DarwinBoolean(false)
    let result = AXUIElementIsAttributeSettable(
        element,
        name as CFString,
        &settable
    )
    return result == .success && settable.boolValue
}

func commandAXCapabilities(_ arguments: [String]) -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    let application = applicationElement(pid: pid)
    let appWindows = windows(pid: pid)
    let window = appWindows.first(where: { isLayoutWindow($0) })
        ?? appWindows.first(where: {
            attributeString($0, kAXRoleAttribute as String) == "AXWindow"
        })
    let focused = try? focusedElement(pid: pid)

    let frameWritable = window.map {
        attributeSettable($0, kAXPositionAttribute as String)
            && attributeSettable($0, kAXSizeAttribute as String)
    } ?? false
    let selectedReadable = focused.map {
        attribute($0, kAXSelectedTextAttribute as String) != nil
    } ?? false
    let selectedWritable = focused.map {
        !secureField($0)
            && attributeSettable($0, kAXSelectedTextAttribute as String)
    } ?? false
    let focusedRole = focused.flatMap {
        attributeString($0, kAXRoleAttribute as String)
    } ?? ""
    let focusedSubrole = focused.flatMap {
        attributeString($0, kAXSubroleAttribute as String)
    } ?? ""

    return [
        "ok": true,
        "pid": Int(pid),
        "c1_windows_readable": true,
        "window_count": appWindows.count,
        "c2_frame_writable": frameWritable,
        "c3_selected_text_readable": selectedReadable,
        "c4_selected_text_writable": selectedWritable,
        "c5_menu_readable": attribute(
            application,
            kAXMenuBarAttribute as String
        ) != nil,
        "c6_focused_readable": focused != nil,
        "focused_role": focusedRole,
        "focused_subrole": focusedSubrole
    ]
}

func commandReadSelected(_ arguments: [String]) throws -> [String: Any] {
    let bound = arguments.contains("--bound")
    requireAccessibility(prompt: !bound)
    try requireSafeEventInput()
    let pid = targetPID(arguments)
    let element = try focusedElement(pid: pid)
    guard !secureField(element) else {
        throw JSONError(code: "SECURE_FIELD", message: "安全输入框中的内容不读取")
    }
    let role = attributeString(element, kAXRoleAttribute as String) ?? ""
    if bound {
        guard NSWorkspace.shared.frontmostApplication?.processIdentifier == pid,
              let range = rangeValue(element, kAXSelectedTextRangeAttribute as String),
              range.location >= 0, range.location != NSNotFound, range.length > 0,
              let selection = attributeString(element, kAXSelectedTextAttribute as String),
              selection.utf16.count == range.length,
              let fingerprint = elementFingerprint(pid: pid, element: element)
        else {
            throw JSONError(code: "AX_TEXT_CONTEXT_UNAVAILABLE", message: "无法核对当前选区")
        }
        try requireSafeEventInput()
        guard NSWorkspace.shared.frontmostApplication?.processIdentifier == pid,
              (try? focusedElement(pid: pid)).map({ CFEqual($0, element) }) == true,
              let currentRange = rangeValue(element, kAXSelectedTextRangeAttribute as String),
              currentRange.location == range.location, currentRange.length == range.length,
              attributeString(element, kAXSelectedTextAttribute as String) == selection
        else {
            throw JSONError(code: "AX_TEXT_CONTEXT_CHANGED", message: "选区或焦点已变化")
        }
        return [
            "ok": true, "text": selection,
            "selection_token": textContextToken(
                pid: pid, elementFingerprint: fingerprint, role: role, text: selection,
                selectionStart: range.location, selectionLength: range.length
            )
        ]
    }
    let text = attributeString(element, kAXSelectedTextAttribute as String) ?? ""
    return [
        "ok": true,
        "pid": Int(pid),
        "role": role,
        "text": text
    ]
}

func commandReadValue(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    try requireSafeEventInput()
    let pid = targetPID(arguments)
    let element = try focusedElement(pid: pid)
    guard !secureField(element) else {
        throw JSONError(code: "SECURE_FIELD", message: "安全输入框中的内容不读取")
    }
    return [
        "ok": true,
        "pid": Int(pid),
        "role": attributeString(element, kAXRoleAttribute as String) ?? "",
        "text": attributeString(element, kAXValueAttribute as String) ?? ""
    ]
}

func commandWriteSelected(_ arguments: [String], insertionOnly: Bool = false) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    try requireSafeEventInput()
    let pid = targetPID(arguments)
    let text: String
    if arguments.contains("--stdin") {
        let data = FileHandle.standardInput.readDataToEndOfFile()
        guard let decoded = String(data: data, encoding: .utf8) else {
            throw JSONError(code: "AX_TEXT_DECODE_FAILED", message: "写入文本不是有效的 UTF-8")
        }
        text = decoded
    } else {
        text = requiredArgument("--text", in: arguments)
    }
    let element = try focusedElement(pid: pid)
    guard !secureField(element) else {
        throw JSONError(code: "SECURE_FIELD", message: "不在安全输入框中写入文本")
    }

    var expectedText: String?
    if insertionOnly {
        guard let selectedRange = rangeValue(element, kAXSelectedTextRangeAttribute as String),
              selectedRange.length == 0,
              let before = attributeString(element, kAXValueAttribute as String),
              stringSelection(text: before, range: selectedRange) != nil
        else {
            throw JSONError(
                code: "AX_TEXT_INSERTION_REQUIRED",
                message: "目标必须有可验证的光标且未选中文本"
            )
        }
        expectedText = (before as NSString).replacingCharacters(
            in: NSRange(location: selectedRange.location, length: 0),
            with: text
        )
        // 激活时的前台状态可能过期；以实际写入前的 App、控件和光标为准。
        try requireSafeEventInput()
        guard NSWorkspace.shared.frontmostApplication?.processIdentifier == pid,
              (try? focusedElement(pid: pid)).map({ CFEqual($0, element) }) == true,
              let currentRange = rangeValue(element, kAXSelectedTextRangeAttribute as String),
              currentRange.location == selectedRange.location, currentRange.length == 0
        else {
            throw JSONError(code: "AX_TEXT_FOCUS_CHANGED", message: "目标 App 或光标已变化，未写入")
        }
    }

    let result = AXUIElementSetAttributeValue(
        element,
        kAXSelectedTextAttribute as CFString,
        text as CFString
    )
    guard result == .success else {
        throw JSONError(code: "AX_TEXT_WRITE_FAILED", message: "当前控件不允许写入选中文本")
    }
    var response: [String: Any] = ["ok": true, "pid": Int(pid), "characters": text.count]
    if let expectedText {
        // 比较同一控件插入后的完整文本，而非检查原来也可能存在的子串。
        response["verified"] = attributeString(element, kAXValueAttribute as String) == expectedText
    }
    return response
}

func focusedTextContext(
    pid: pid_t
) throws -> (
    element: AXUIElement,
    role: String,
    text: String,
    selectionStart: Int,
    selectionLength: Int,
    token: String
) {
    let element = try focusedElement(pid: pid)
    guard !secureField(element) else {
        throw JSONError(code: "SECURE_FIELD", message: "安全输入框中的内容不读取或写入")
    }
    guard
        let text = attributeString(element, kAXValueAttribute as String),
        let rawRange = rangeValue(element, kAXSelectedTextRangeAttribute as String),
        let selection = stringSelection(text: text, range: rawRange)
    else {
        throw JSONError(
            code: "AX_TEXT_CONTEXT_UNAVAILABLE",
            message: "当前控件不支持安全文本上下文"
        )
    }
    let role = attributeString(element, kAXRoleAttribute as String) ?? ""
    guard let fingerprint = elementFingerprint(pid: pid, element: element) else {
        throw JSONError(
            code: "AX_TEXT_CONTEXT_UNAVAILABLE",
            message: "无法稳定识别当前文本控件"
        )
    }
    return (
        element,
        role,
        text,
        selection.start,
        selection.length,
        textContextToken(
            pid: pid,
            elementFingerprint: fingerprint,
            role: role,
            text: text,
            selectionStart: selection.start,
            selectionLength: selection.length
        )
    )
}

func commandTextContext(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    try requireSafeEventInput()
    let pid = targetPID(arguments)
    let context = try focusedTextContext(pid: pid)
    return [
        "ok": true,
        "pid": Int(pid),
        "role": context.role,
        "text": context.text,
        "selection_start": context.selectionStart,
        "selection_length": context.selectionLength,
        "context_token": context.token
    ]
}

func commandReplaceTextValue(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    try requireSafeEventInput()
    let pid = targetPID(arguments)
    let expectedToken = requiredArgument("--context-token", in: arguments)
    let selectionStart = Int(requiredArgument("--selection-start", in: arguments)) ?? -1
    let selectionLength = Int(requiredArgument("--selection-length", in: arguments)) ?? -1
    let data = FileHandle.standardInput.readDataToEndOfFile()
    guard let replacement = String(data: data, encoding: .utf8) else {
        throw JSONError(code: "AX_TEXT_DECODE_FAILED", message: "写入文本不是有效的 UTF-8")
    }
    let current = try focusedTextContext(pid: pid)
    guard current.token == expectedToken else {
        throw JSONError(
            code: "AX_TEXT_CONTEXT_CHANGED",
            message: "光标或文本已变化，请重试"
        )
    }
    guard let selection = utf16Range(
        text: replacement,
        start: selectionStart,
        length: selectionLength
    ) else {
        throw JSONError(code: "AX_TEXT_WRITE_FAILED", message: "目标文本选区无效")
    }

    let writeResult = AXUIElementSetAttributeValue(
        current.element,
        kAXValueAttribute as CFString,
        replacement as CFString
    )
    guard writeResult == .success else {
        throw JSONError(code: "AX_TEXT_WRITE_FAILED", message: "当前控件不允许写回文本")
    }
    let cursorRestored: Bool
    do {
        try setRange(
            current.element,
            kAXSelectedTextRangeAttribute as String,
            selection
        )
        cursorRestored = true
    } catch {
        cursorRestored = false
    }
    return [
        "ok": true,
        "pid": Int(pid),
        "characters": replacement.count,
        "cursor_restored": cursorRestored
    ]
}

func findMenuItemByShortcut(
    _ element: AXUIElement,
    commandCharacter: String,
    modifiers: Int,
    depth: Int = 0
) -> AXUIElement? {
    guard depth <= 10 else {
        return nil
    }
    for child in attributeElements(element, kAXChildrenAttribute as String) {
        let character = (
            attributeString(child, kAXMenuItemCmdCharAttribute as String) ?? ""
        ).lowercased()
        if character == commandCharacter,
           attributeInt(child, kAXMenuItemCmdModifiersAttribute as String) == modifiers {
            return child
        }
        if let found = findMenuItemByShortcut(
            child,
            commandCharacter: commandCharacter,
            modifiers: modifiers,
            depth: depth + 1
        ) {
            return found
        }
    }
    return nil
}

func commandTextHistory(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    try requireSafeEventInput()
    let pid = targetPID(arguments)
    _ = try focusedTextContext(pid: pid)
    let action = requiredArgument("--action", in: arguments)
    guard action == "undo" || action == "redo" else {
        usage("文本历史动作必须是 undo 或 redo")
    }
    guard
        let menuBarValue = attribute(applicationElement(pid: pid), kAXMenuBarAttribute as String),
        CFGetTypeID(menuBarValue) == AXUIElementGetTypeID()
    else {
        throw JSONError(code: "MENU_BAR_NOT_FOUND", message: "当前 App 没有可访问菜单栏")
    }
    let menuBar = unsafeBitCast(menuBarValue, to: AXUIElement.self)
    let modifiers = action == "redo" ? 1 : 0
    guard let item = findMenuItemByShortcut(
        menuBar,
        commandCharacter: "z",
        modifiers: modifiers
    ) else {
        throw JSONError(code: "MENU_ITEM_NOT_FOUND", message: "找不到撤销或重做菜单项")
    }
    if attributeBool(item, kAXEnabledAttribute as String) == false {
        throw JSONError(code: "MENU_ITEM_DISABLED", message: "撤销或重做当前不可用")
    }
    let result = AXUIElementPerformAction(item, kAXPressAction as CFString)
    guard result == .success else {
        throw JSONError(code: "MENU_PRESS_FAILED", message: "撤销或重做菜单调用失败")
    }
    return ["ok": true, "pid": Int(pid), "action": action]
}

func primaryScreen() -> NSScreen? {
    let screens = NSScreen.screens
    return screens.first(where: { $0.frame.origin == .zero })
        ?? NSScreen.main
        ?? screens.first
}

func accessibilityFrame(from cocoaFrame: NSRect) -> CGRect {
    let screenTop = primaryScreen()?.frame.maxY ?? cocoaFrame.maxY
    return CGRect(
        x: cocoaFrame.minX,
        y: screenTop - cocoaFrame.maxY,
        width: cocoaFrame.width,
        height: cocoaFrame.height
    )
}

func visibleFrame(containing point: CGPoint) -> CGRect {
    let screens = NSScreen.screens
    let fallback = primaryScreen()
    guard let screen = screens.first(where: {
        accessibilityFrame(from: $0.frame).contains(point)
    }) ?? fallback else {
        return .zero
    }
    return accessibilityFrame(from: screen.visibleFrame)
}

func targetRect(position: String, in frame: CGRect) -> CGRect {
    let halfWidth = floor(frame.width / 2)
    let halfHeight = floor(frame.height / 2)
    let thirdWidth = floor(frame.width / 3)
    switch position {
    case "left":
        return CGRect(x: frame.minX, y: frame.minY, width: halfWidth, height: frame.height)
    case "right":
        return CGRect(
            x: frame.minX + halfWidth,
            y: frame.minY,
            width: frame.width - halfWidth,
            height: frame.height
        )
    // AX 是左上角原点，y 增大表示向下。
    case "top":
        return CGRect(x: frame.minX, y: frame.minY, width: frame.width, height: halfHeight)
    case "bottom":
        return CGRect(
            x: frame.minX,
            y: frame.minY + halfHeight,
            width: frame.width,
            height: frame.height - halfHeight
        )
    case "left_third":
        return CGRect(
            x: frame.minX,
            y: frame.minY,
            width: thirdWidth,
            height: frame.height
        )
    case "middle_third":
        return CGRect(
            x: frame.minX + thirdWidth,
            y: frame.minY,
            width: thirdWidth,
            height: frame.height
        )
    case "right_third":
        return CGRect(
            x: frame.minX + thirdWidth * 2,
            y: frame.minY,
            width: frame.width - thirdWidth * 2,
            height: frame.height
        )
    case "tl":
        return CGRect(x: frame.minX, y: frame.minY, width: halfWidth, height: halfHeight)
    case "tr":
        return CGRect(
            x: frame.minX + halfWidth, y: frame.minY,
            width: frame.width - halfWidth, height: halfHeight
        )
    case "bl":
        return CGRect(
            x: frame.minX, y: frame.minY + halfHeight,
            width: halfWidth, height: frame.height - halfHeight
        )
    case "br":
        return CGRect(
            x: frame.minX + halfWidth, y: frame.minY + halfHeight,
            width: frame.width - halfWidth, height: frame.height - halfHeight
        )
    case "center":
        let width = min(frame.width * 0.7, 960)
        let height = min(frame.height * 0.7, 720)
        return CGRect(
            x: frame.midX - width / 2,
            y: frame.midY - height / 2,
            width: width,
            height: height
        )
    default:
        return frame
    }
}

func readWindowFrame(_ window: AXUIElement) -> CGRect? {
    guard let origin = pointValue(window, kAXPositionAttribute as String),
          let size = sizeValue(window, kAXSizeAttribute as String)
    else { return nil }
    return CGRect(origin: origin, size: size)
}

func restorePreviousWindowFrame(_ window: AXUIElement, original: CGRect) -> String {
    try? setSize(window, kAXSizeAttribute as String, original.size)
    try? setPoint(window, kAXPositionAttribute as String, original.origin)
    let tolerance: CGFloat = 2
    guard let frame = readWindowFrame(window), abs(frame.minX - original.minX) <= tolerance,
          abs(frame.minY - original.minY) <= tolerance,
          abs(frame.width - original.width) <= tolerance,
          abs(frame.height - original.height) <= tolerance
    else { return "，未能确认恢复原位" }
    return "，已恢复原位"
}

func arrangeVerifiedWindow(_ window: AXUIElement, from original: CGRect, to target: CGRect) throws {
    let positionKey = kAXPositionAttribute as String
    let sizeKey = kAXSizeAttribute as String
    try arrangeVerifiedGridFrame(
        to: target, readFrame: { readWindowFrame(window) },
        resize: { try setSize(window, sizeKey, $0) },
        move: { try setPoint(window, positionKey, $0) },
        restore: { restorePreviousWindowFrame(window, original: original) }
    )
}

func arrangeVerifiedGridFrame(
    to target: CGRect, readFrame: () -> CGRect?, resize: (CGSize) throws -> Void,
    move: (CGPoint) throws -> Void, restore: () -> String
) throws {
    let tolerance: CGFloat = 2
    // AX 写入成功不代表 App 采用了尺寸；先缩放再移位，超出单格就恢复，不挤占其他格。
    do {
        try resize(target.size)
    } catch {
        throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "无法调整窗口尺寸" + restore())
    }
    guard let sized = readFrame() else {
        throw JSONError(code: "AX_WINDOW_FRAME_UNVERIFIED", message: "无法复核调整后的窗口尺寸" + restore())
    }
    guard sized.width <= target.width + tolerance, sized.height <= target.height + tolerance else {
        throw JSONError(code: "AX_WINDOW_TOO_LARGE", message: "窗口最小尺寸超过单格，无法放入" + restore())
    }
    do {
        try move(target.origin)
    } catch {
        throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "无法移动窗口" + restore())
    }
    // 允许格内有空隙，但仍检查四条边，不能把跨格或明显偏位的窗口算成功。
    func fits(_ frame: CGRect, topInset: CGFloat = 0) -> Bool {
        abs(frame.minX - target.minX) <= tolerance
            && frame.minY >= target.minY - tolerance
            && frame.minY <= target.minY + topInset + tolerance
            && frame.width > 0 && frame.height > 0
            && frame.maxX <= target.maxX + tolerance && frame.maxY <= target.maxY + tolerance
    }
    if let placed = readFrame() {
        if fits(placed) { return }
        let inset = placed.minY - target.minY
        let allowedInset = min(44, target.height / 8)
        // 某些窗口会在顶部留出标题栏高度。只按实际读回的垂直留白缩一次，
        // 然后仍以目标格边界复核，不放宽对越界、水平错位或大幅偏移的判断。
        if inset > tolerance && inset <= allowedInset,
           abs(placed.minX - target.minX) <= tolerance, placed.maxX <= target.maxX + tolerance {
            if fits(placed, topInset: allowedInset) { return }
            let usableHeight = floor(target.height - inset)
            if usableHeight >= 100 {
                do {
                    try resize(CGSize(width: placed.width, height: usableHeight))
                    try move(target.origin)
                    if let adjusted = readFrame(), fits(adjusted, topInset: allowedInset) { return }
                } catch {
                    // 进入统一恢复分支；恢复也必须以读回为准。
                }
            }
        }
    }
    throw JSONError(code: "AX_WINDOW_FRAME_UNVERIFIED", message: "窗口实际位置不在指定格内" + restore())
}

func confirmedVisibleWindowID(_ window: AXUIElement, pid: pid_t) -> CGWindowID? {
    func bounds(_ element: AXUIElement) -> CGRect? {
        guard
            attributeString(element, kAXRoleAttribute as String) == "AXWindow",
            attributeBool(element, kAXMinimizedAttribute as String) != true,
            let point = pointValue(element, kAXPositionAttribute as String),
            let size = sizeValue(element, kAXSizeAttribute as String),
            size.width > 0, size.height > 0
        else { return nil }
        return CGRect(origin: point, size: size)
    }
    guard let frame = bounds(window) else { return nil }
    // AX 已确定当前窗口；仅在 AX 和 Window Server 两侧都能精确、唯一对应时取编号。
    // 不用位置选择目标，也不查询名称、URL、窗口像素或启用屏幕录制权限。
    let sameFrameAX = windows(pid: pid).filter { bounds($0) == frame }
    guard sameFrameAX.count == 1, CFEqual(sameFrameAX[0], window) else { return nil }
    let onscreen = CGWindowListCopyWindowInfo(
        [.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID
    ) as? [[String: Any]] ?? []
    let matches = onscreen.filter { row in
        guard
            (row[kCGWindowOwnerPID as String] as? NSNumber)?.int32Value == pid,
            (row[kCGWindowLayer as String] as? NSNumber)?.intValue == 0,
            let value = row[kCGWindowBounds as String] as? NSDictionary,
            let rect = CGRect(dictionaryRepresentation: value as CFDictionary)
        else { return false }
        return rect == frame
    }
    guard
        matches.count == 1,
        let number = (matches[0][kCGWindowNumber as String] as? NSNumber)?.uint32Value,
        number != kCGNullWindowID
    else { return nil }
    return number
}

func windowUndoSnapshot(
    _ window: AXUIElement, pid: pid_t, arguments: [String]
) -> [String: Any]? {
    guard arguments.contains("--undo-snapshot"),
          let id = confirmedVisibleWindowID(window, pid: pid) else { return nil }
    var snapshot = windowDescription(window, index: 0)
    snapshot["pid"] = Int(pid)
    snapshot["window_id"] = Int(id)
    return snapshot
}

func commandArrangeWindow(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    let position = argumentValue("--position", in: arguments) ?? "center"
    let window = try layoutWindow(pid: pid)
    let snapshot = windowUndoSnapshot(window, pid: pid, arguments: arguments)
    let currentPoint = pointValue(window, kAXPositionAttribute as String) ?? .zero
    let currentSize = sizeValue(window, kAXSizeAttribute as String) ?? .zero
    let area = visibleFrame(
        containing: CGPoint(
            x: currentPoint.x + currentSize.width / 2,
            y: currentPoint.y + currentSize.height / 2
        )
    )
    let rect = targetRect(position: position, in: area)
    guard currentSize.width > 0, currentSize.height > 0, !rect.isEmpty,
          pointValue(window, kAXPositionAttribute as String) != nil else {
        throw JSONError(code: "AX_WINDOW_FRAME_UNVERIFIED", message: "未能读取当前窗口尺寸，未调整")
    }
    try arrangeVerifiedWindow(window, from: CGRect(origin: currentPoint, size: currentSize), to: rect)
    var result: [String: Any] = [
        "ok": true,
        "pid": Int(pid),
        "target": [
            "x": Int(rect.minX.rounded()),
            "y": Int(rect.minY.rounded()),
            "width": Int(rect.width.rounded()),
            "height": Int(rect.height.rounded())
        ],
        "window": windowDescription(window, index: 0)
    ]
    result["undo_window"] = snapshot
    return result
}

func commandSetWindowFrame(_ arguments: [String], requiresIdentity: Bool = false) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    let x = Double(requiredArgument("--x", in: arguments)) ?? 0
    let y = Double(requiredArgument("--y", in: arguments)) ?? 0
    let width = Double(requiredArgument("--width", in: arguments)) ?? 0
    let height = Double(requiredArgument("--height", in: arguments)) ?? 0
    guard width >= 100, height >= 100 else {
        throw JSONError(code: "AX_INVALID_FRAME", message: "窗口尺寸无效")
    }
    let window = try layoutWindow(pid: pid)
    if requiresIdentity {
        try requireSafeEventInput()
        guard let rawID = argumentValue("--window-id", in: arguments),
              let expectedID = CGWindowID(rawID), expectedID > 0,
              confirmedVisibleWindowID(window, pid: pid) == expectedID
        else {
            throw JSONError(code: "AX_WINDOW_ID_CHANGED", message: "无法确认原窗口，未恢复窗口位置")
        }
        guard let before = readWindowFrame(window), !before.isEmpty else {
            throw JSONError(code: "AX_WINDOW_FRAME_UNVERIFIED", message: "无法读取撤销前的窗口位置，未恢复")
        }
        let target = CGRect(x: x, y: y, width: width, height: height)
        let positionKey = kAXPositionAttribute as String
        let sizeKey = kAXSizeAttribute as String
        do {
            try setSize(window, sizeKey, target.size)
            try setPoint(window, positionKey, target.origin)
        } catch {
            throw JSONError(
                code: "AX_WINDOW_WRITE_FAILED",
                message: "系统拒绝还原窗口位置或大小" + restorePreviousWindowFrame(window, original: before)
            )
        }
        // 与 Python 侧读回使用相同的整数坐标，不把被 App 限制的尺寸算作已撤销。
        guard let actual = readWindowFrame(window),
              actual.minX.rounded() == target.minX.rounded(), actual.minY.rounded() == target.minY.rounded(),
              actual.width.rounded() == target.width.rounded(), actual.height.rounded() == target.height.rounded()
        else {
            throw JSONError(
                code: "AX_WINDOW_FRAME_UNVERIFIED",
                message: "未能还原目标大小或位置" + restorePreviousWindowFrame(window, original: before)
            )
        }
        return ["ok": true, "pid": Int(pid), "window": windowDescription(window, index: 0)]
    }
    try setPoint(
        window,
        kAXPositionAttribute as String,
        CGPoint(x: x, y: y)
    )
    try setSize(
        window,
        kAXSizeAttribute as String,
        CGSize(width: width, height: height)
    )
    return ["ok": true, "pid": Int(pid), "window": windowDescription(window, index: 0)]
}

func commandResizeWindow(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    let action = requiredArgument("--action", in: arguments)
    let window: AXUIElement
    if action == "maximize" || action == "fullscreen" {
        window = try layoutWindow(pid: pid)
    } else if action == "minimize" {
        window = try minimizableWindow(pid: pid)
    } else if action == "restore" {
        window = try restorableWindow(pid: pid)
    } else {
        throw JSONError(code: "UNSUPPORTED_WINDOW_ACTION", message: "暂不支持该窗口大小操作")
    }

    if action == "minimize" {
        let result = AXUIElementSetAttributeValue(
            window,
            kAXMinimizedAttribute as CFString,
            kCFBooleanTrue
        )
        guard result == .success else {
            throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "无法修改窗口最小化状态")
        }
        let deadline = Date().addingTimeInterval(0.35)
        repeat {
            let actual = windowDescription(window, index: 0)
            if actual["minimized"] as? Bool == true {
                return ["ok": true, "pid": Int(pid), "window": actual]
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.025))
        } while Date() < deadline
        throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "未能确认窗口已最小化，请检查原窗口")
    }

    if action == "restore" {
        let minimizedKey = kAXMinimizedAttribute as String
        let wasFullscreen = attributeBool(window, axFullScreenAttribute) == true
        let wasMinimized = attributeBool(window, minimizedKey) == true
        guard wasFullscreen || wasMinimized else {
            throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "窗口状态已变化，没有可恢复的状态")
        }
        for key in [wasFullscreen ? axFullScreenAttribute : nil, wasMinimized ? minimizedKey : nil].compactMap({ $0 }) {
            let result = AXUIElementSetAttributeValue(window, key as CFString, kCFBooleanFalse)
            guard result == .success else {
                throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "未能恢复窗口，请检查原窗口")
            }
        }
        let deadline = Date().addingTimeInterval(1.2)
        repeat {
            if (!wasFullscreen || attributeBool(window, axFullScreenAttribute) == false)
                && (!wasMinimized || attributeBool(window, minimizedKey) == false) {
                return ["ok": true, "pid": Int(pid), "window": windowDescription(window, index: 0)]
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.025))
        } while Date() < deadline
        throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "未能确认原窗口已恢复，请检查原窗口")
    }

    if action == "fullscreen" {
        let result = AXUIElementSetAttributeValue(
            window,
            axFullScreenAttribute as CFString,
            kCFBooleanTrue
        )
        guard result == .success else {
            throw JSONError(code: "AX_FULLSCREEN_UNSUPPORTED", message: "当前窗口不支持全屏")
        }
        let deadline = Date().addingTimeInterval(1.2)
        repeat {
            let actual = windowDescription(window, index: 0)
            if actual["fullscreen"] as? Bool == true {
                return ["ok": true, "pid": Int(pid), "window": actual]
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.025))
        } while Date() < deadline
        throw JSONError(code: "AX_WINDOW_WRITE_FAILED", message: "未能确认原窗口已进入全屏，请检查窗口")
    }

    guard action == "maximize" else {
        throw JSONError(code: "UNSUPPORTED_WINDOW_ACTION", message: "暂不支持该窗口大小操作")
    }
    let snapshot = windowUndoSnapshot(window, pid: pid, arguments: arguments)
    guard let original = readWindowFrame(window), !original.isEmpty else {
        throw JSONError(code: "AX_WINDOW_FRAME_UNVERIFIED", message: "无法读取窗口尺寸，未最大化")
    }
    let area = visibleFrame(containing: CGPoint(x: original.midX, y: original.midY))
    guard !area.isEmpty else {
        throw JSONError(code: "AX_WINDOW_FRAME_UNVERIFIED", message: "无法读取屏幕可用范围，未最大化")
    }
    try arrangeVerifiedWindow(window, from: original, to: area)
    var result: [String: Any] = ["ok": true, "pid": Int(pid), "window": windowDescription(window, index: 0)]
    result["undo_window"] = snapshot
    return result
}

func normalizedMenuTitle(_ value: String) -> String {
    value.lowercased().replacingOccurrences(of: " ", with: "")
}

func findMenuItem(
    _ element: AXUIElement,
    components: [String],
    componentIndex: Int,
    depth: Int
) throws -> AXUIElement? {
    var matches: [AXUIElement] = []
    func collect(_ parent: AXUIElement, index: Int, level: Int) {
        guard index < components.count, level <= 10, matches.count < 2 else { return }
        let expected = normalizedMenuTitle(components[index])
        for child in attributeElements(parent, kAXChildrenAttribute as String) {
            let title = attributeString(child, kAXTitleAttribute as String) ?? ""
            if normalizedMenuTitle(title) != expected {
                if title.isEmpty { collect(child, index: index, level: level + 1) }
            } else if index + 1 == components.count {
                // 同一个对象可能经包装节点重复出现；只把不同对象当作多个目标。
                if !matches.contains(where: { CFEqual($0, child) }) { matches.append(child) }
            } else {
                collect(child, index: index + 1, level: level + 1)
            }
            if matches.count > 1 { return }
        }
    }

    collect(element, index: componentIndex, level: depth)
    guard matches.count <= 1 else {
        throw JSONError(code: "MENU_ITEM_AMBIGUOUS", message: "指定菜单路径有多个目标，未执行")
    }
    return matches.first
}

func unsafeMenuPath(_ path: String) -> Bool {
    let normalized = path.lowercased()
    let blocked = [
        "delete", "remove", "erase", "trash", "clear", "reset",
        "删除", "移除", "清除", "清空", "废纸篓",
        "send", "发送", "pay", "付款",
        "shutdown", "关机", "restart", "重启", "quit", "退出"
    ]
    if blocked.contains(where: normalized.contains) {
        return true
    }
    return normalized.contains("format")
        && ["disk", "drive", "volume", "磁盘", "硬盘", "宗卷"].contains(
            where: normalized.contains
        )
}

func menuTitles(_ element: AXUIElement, prefix: String = "", depth: Int = 0) -> [String] {
    guard depth <= 3 else {
        return []
    }
    var titles: [String] = []
    for child in attributeElements(element, kAXChildrenAttribute as String) {
        let title = attributeString(child, kAXTitleAttribute as String) ?? ""
        let path = title.isEmpty ? prefix : "\(prefix)/\(title)"
        if !title.isEmpty {
            titles.append(path)
        }
        titles.append(contentsOf: menuTitles(child, prefix: path, depth: depth + 1))
    }
    return titles
}

func commandMenuTitles(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    guard
        let menuBarValue = attribute(applicationElement(pid: pid), kAXMenuBarAttribute as String),
        CFGetTypeID(menuBarValue) == AXUIElementGetTypeID()
    else {
        throw JSONError(code: "MENU_BAR_NOT_FOUND", message: "当前 App 没有可访问菜单栏")
    }
    let menuBar = unsafeBitCast(menuBarValue, to: AXUIElement.self)
    return ["ok": true, "pid": Int(pid), "titles": menuTitles(menuBar)]
}

func firstElement(
    _ element: AXUIElement,
    role expectedRole: String,
    depth: Int = 0
) -> AXUIElement? {
    guard depth <= 20 else {
        return nil
    }
    if attributeString(element, kAXRoleAttribute as String) == expectedRole {
        return element
    }
    for child in attributeElements(element, kAXChildrenAttribute as String) {
        if let found = firstElement(child, role: expectedRole, depth: depth + 1) {
            return found
        }
    }
    return nil
}

func tabTitle(_ element: AXUIElement) -> String {
    attributeString(element, kAXTitleAttribute as String)
        ?? attributeString(element, kAXDescriptionAttribute as String)
        ?? attributeString(element, kAXValueAttribute as String)
        ?? ""
}

func tabSelected(_ element: AXUIElement) -> Bool {
    // AppKit 的 AXRadioButton 标签项用 AXValue=0/1 表示选中，
    // 部分实现则直接提供 AXSelected 布尔值，两者都要兼容。
    if let selected = attributeBool(element, kAXSelectedAttribute as String) {
        return selected
    }
    if let value = attribute(element, kAXValueAttribute as String) {
        if CFGetTypeID(value) == CFBooleanGetTypeID() {
            return (value as? NSNumber)?.boolValue ?? false
        }
        if CFGetTypeID(value) == CFNumberGetTypeID() {
            return (value as? NSNumber)?.intValue != 0
        }
    }
    return false
}

func collectTabGroups(
    _ element: AXUIElement,
    depth: Int = 0,
    into groups: inout [AXUIElement]
) {
    guard depth <= 20 else {
        return
    }
    let role = attributeString(element, kAXRoleAttribute as String) ?? ""
    // 网页里的控件可能也声明 AXTabs，但不属于浏览器的标签栏。
    guard role != "AXWebArea" else {
        return
    }
    // Safari 与部分 AppKit 壳使用 AXOpaqueProviderGroup 承载标签栏。
    if role == "AXTabGroup" || role == "AXOpaqueProviderGroup" {
        groups.append(element)
    }
    for child in attributeElements(element, kAXChildrenAttribute as String) {
        collectTabGroups(child, depth: depth + 1, into: &groups)
    }
}

func collectTabButtons(
    _ element: AXUIElement,
    depth: Int = 0,
    into tabs: inout [AXUIElement]
) {
    guard depth <= 3 else {
        return
    }
    for child in attributeElements(element, kAXChildrenAttribute as String) {
        guard attributeString(child, kAXRoleAttribute as String) != "AXWebArea" else {
            continue
        }
        if attributeString(child, kAXSubroleAttribute as String) == "AXTabButton" {
            tabs.append(child)
        } else {
            collectTabButtons(child, depth: depth + 1, into: &tabs)
        }
    }
}

func tabElements(in group: AXUIElement) -> [AXUIElement] {
    let declared = attributeElements(group, "AXTabs")
    if !declared.isEmpty {
        return declared
    }
    var tabs: [AXUIElement] = []
    collectTabButtons(group, into: &tabs)
    return tabs
}

func sameTabElements(_ lhs: [AXUIElement], _ rhs: [AXUIElement]) -> Bool {
    lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { CFEqual($0, $1) }
}

func tabElements(pid: pid_t) throws -> [AXUIElement] {
    // 只读主窗口，避免多窗口时把后台标签页集合混在一起。
    let application = applicationElement(pid: pid)
    var targetWindows: [AXUIElement] = []
    if
        let mainValue = attribute(application, kAXMainWindowAttribute as String),
        CFGetTypeID(mainValue) == AXUIElementGetTypeID()
    {
        let mainWindow = unsafeBitCast(mainValue, to: AXUIElement.self)
        if windows(pid: pid).contains(where: { CFEqual($0, mainWindow) }) {
            targetWindows = [mainWindow]
        }
    }
    if targetWindows.isEmpty {
        targetWindows = windows(pid: pid)
    }

    return try tabElements(inWindows: targetWindows)
}

func tabElements(inWindows targetWindows: [AXUIElement]) throws -> [AXUIElement] {
    var collections: [[AXUIElement]] = []
    for window in targetWindows {
        var groups: [AXUIElement] = []
        collectTabGroups(window, into: &groups)
        for group in groups {
            let tabs = tabElements(in: group)
            guard !tabs.isEmpty else {
                continue
            }
            if !collections.contains(where: { sameTabElements($0, tabs) }) {
                collections.append(tabs)
            }
        }
        if collections.count > 1 {
            break
        }
    }

    guard let tabs = collections.first else {
        throw JSONError(code: "TAB_GROUP_NOT_FOUND", message: "当前 App 没有可识别的标签页组")
    }
    guard collections.count == 1 else {
        throw JSONError(
            code: "TAB_GROUP_AMBIGUOUS",
            message: "当前 App 有多个标签页集合，无法安全确定目标"
        )
    }
    return tabs
}

func commandTabs(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    let elements = try tabElements(pid: pid)
    let tabs = elements.enumerated().map { offset, element in
        [
            "index": offset + 1,
            "title": tabTitle(element),
            "selected": tabSelected(element)
        ] as [String: Any]
    }
    return ["ok": true, "pid": Int(pid), "tabs": tabs]
}

func commandSelectTab(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let pid = targetPID(arguments)
    guard
        let index = Int(requiredArgument("--index", in: arguments)),
        index >= 1
    else {
        throw JSONError(code: "TAB_INDEX_INVALID", message: "标签页序号无效")
    }
    let elements = try tabElements(pid: pid)
    guard index <= elements.count else {
        throw JSONError(code: "TAB_INDEX_OUT_OF_RANGE", message: "标签页序号超出范围")
    }
    let tab = elements[index - 1]
    if tabSelected(tab) {
        return ["ok": true, "pid": Int(pid), "index": index, "already_selected": true]
    }
    if attributeBool(tab, kAXEnabledAttribute as String) == false {
        throw JSONError(code: "TAB_DISABLED", message: "目标标签页当前不可用")
    }
    let result = AXUIElementPerformAction(tab, kAXPressAction as CFString)
    guard result == .success else {
        throw JSONError(code: "TAB_PRESS_FAILED", message: "标签页切换失败")
    }
    return ["ok": true, "pid": Int(pid), "index": index, "already_selected": false]
}

private struct TabNavigationSelector: Decodable {
    let index: Int?
    let title: String?
}

private func normalizedTabTitle(_ title: String) -> String {
    title.precomposedStringWithCompatibilityMapping
        .folding(options: .caseInsensitive, locale: Locale(identifier: "en_US_POSIX"))
        .replacingOccurrences(of: "[\\s…&]+", with: "", options: .regularExpression)
}

private func tabNavigationIndex(_ selector: TabNavigationSelector, titles: [String]) throws -> Int {
    if let index = selector.index, selector.title == nil, index > 0 {
        guard index <= titles.count else {
            throw JSONError(code: "TAB_INDEX_OUT_OF_RANGE", message: "标签页序号超出范围")
        }
        return index - 1
    }
    guard selector.index == nil, let title = selector.title, !normalizedTabTitle(title).isEmpty else {
        throw JSONError(code: "TAB_TITLE_INVALID", message: "标签页标题或序号无效")
    }
    let wanted = normalizedTabTitle(title)
    let matches = titles.indices.filter { normalizedTabTitle(titles[$0]) == wanted }
    guard let offset = matches.first else {
        throw JSONError(code: "TAB_TITLE_NOT_FOUND", message: "没有找到匹配的标签页")
    }
    guard matches.count == 1 else {
        throw JSONError(code: "TAB_TITLE_AMBIGUOUS", message: "找到多个同名标签页，未执行")
    }
    return offset
}

private func navigationWindow(pid: pid_t) -> AXUIElement? {
    guard let front = NSWorkspace.shared.frontmostApplication,
          front.processIdentifier == pid, let bundle = front.bundleIdentifier,
          ["com.apple.Safari", "com.google.Chrome"].contains(bundle) else { return nil }
    let app = applicationElement(pid: pid)
    guard
        let main = attribute(app, kAXMainWindowAttribute as String),
        let focus = attribute(app, kAXFocusedWindowAttribute as String),
        CFGetTypeID(main) == AXUIElementGetTypeID(), CFGetTypeID(focus) == AXUIElementGetTypeID(),
        CFEqual(main, focus), NSWorkspace.shared.frontmostApplication?.processIdentifier == pid
    else { return nil }
    return unsafeBitCast(focus, to: AXUIElement.self)
}

func commandNavigateTab(_ arguments: [String]) throws -> [String: Any] {
    requireAccessibility(prompt: true)
    let changed = JSONError(code: "TAB_TARGET_CHANGED", message: "原窗口或标签已变化，未选择，请重新发起")
    guard
        let rawPID = argumentValue("--pid", in: arguments), let pid = Int32(rawPID), pid > 0,
        let window = navigationWindow(pid: pid)
    else { throw changed }
    let data = FileHandle.standardInput.readDataToEndOfFile()
    guard let selector = try? JSONDecoder().decode(TabNavigationSelector.self, from: data) else {
        throw JSONError(code: "TAB_TITLE_INVALID", message: "标签页标题或序号无效")
    }
    let tabs = try tabElements(inWindows: [window])
    let offset = try tabNavigationIndex(selector, titles: tabs.map(tabTitle))
    let target = tabs[offset]
    // 两次查询都绑定原前台窗口，比较实际 AX 对象，不把标题、顺序或同大小窗口当作身份。
    guard let refreshed = try? tabElements(inWindows: [window]) else { throw changed }
    let titles = refreshed.map(tabTitle)
    guard
        let recheckedOffset = try? tabNavigationIndex(selector, titles: titles),
        offset == recheckedOffset,
        CFEqual(refreshed[recheckedOffset], target)
    else { throw changed }
    let selected = tabSelected(target)
    if !selected && attributeBool(target, kAXEnabledAttribute as String) == false {
        throw JSONError(code: "TAB_DISABLED", message: "目标标签页当前不可用")
    }
    guard let stillFocused = navigationWindow(pid: pid), CFEqual(stillFocused, window) else { throw changed }
    let title = titles[offset]
    if !selected && AXUIElementPerformAction(target, kAXPressAction as CFString) != .success {
        throw JSONError(code: "TAB_PRESS_FAILED", message: "标签页切换失败")
    }
    return ["ok": true, "pid": Int(pid), "index": offset + 1, "title": title, "already_selected": selected]
}


struct TabCloseTarget: Equatable {
    let pid: pid_t
    let windowID: CGWindowID
    let app: String
}

func tabCloseTarget() throws -> TabCloseTarget {
    requireAccessibility(prompt: false)
    let allowed = [
        "com.apple.Safari": "Safari",
        "com.google.Chrome": "Google Chrome",
        "com.apple.Terminal": "Terminal"
    ]
    let unavailable = JSONError(
        code: "AX_TAB_TARGET_UNAVAILABLE",
        message: "无法确认原窗口，未关闭标签页。请切回要操作的 Safari、Chrome 或终端窗口后重新发起。"
    )
    guard
        let app = NSWorkspace.shared.frontmostApplication,
        let bundle = app.bundleIdentifier,
        let label = allowed[bundle]
    else { throw unavailable }

    let pid = app.processIdentifier
    let axApp = applicationElement(pid: pid)
    guard
        let focused = attribute(axApp, kAXFocusedWindowAttribute as String),
        let main = attribute(axApp, kAXMainWindowAttribute as String),
        CFGetTypeID(focused) == AXUIElementGetTypeID(), CFEqual(focused, main)
    else { throw unavailable }
    let window = unsafeBitCast(focused, to: AXUIElement.self)
    guard let number = confirmedVisibleWindowID(window, pid: pid),
          NSWorkspace.shared.frontmostApplication?.processIdentifier == pid else { throw unavailable }
    return TabCloseTarget(pid: pid, windowID: number, app: label)
}

func commandTabCloseTarget() throws -> [String: Any] {
    let target = try tabCloseTarget()
    return ["ok": true, "pid": Int(target.pid), "window_id": Int(target.windowID), "app": target.app]
}

func commandInvokeMenu(_ arguments: [String]) throws -> [String: Any] {
    let pid = targetPID(arguments)
    let path = requiredArgument("--path", in: arguments)
    guard !unsafeMenuPath(path) else {
        throw JSONError(code: "UNSAFE_MENU", message: "该菜单操作可能造成不可逆影响，已拒绝")
    }
    let components = path.split(separator: "/").map(String.init).filter { !$0.isEmpty }
    guard let leaf = components.last else {
        throw JSONError(code: "INVALID_MENU_PATH", message: "菜单路径不能为空")
    }
    func isCloseOtherTabs(_ title: String) -> Bool {
        let normalized = title.precomposedStringWithCompatibilityMapping.lowercased()
            .filter { !$0.isWhitespace && $0 != "&" && $0 != "…" && $0 != "." }
        return ["closeothertabs", "关闭其他标签页", "关闭其它标签页"].contains(normalized)
    }
    let closeOthers = isCloseOtherTabs(leaf)
    let rawWindowID = argumentValue("--tab-window-id", in: arguments)
    let expectedWindowID = rawWindowID.flatMap(UInt32.init)
    let targetChanged = JSONError(
        code: "AX_TAB_TARGET_CHANGED",
        message: "目标窗口未确认或已变化，未关闭标签页。请从原窗口重新发起。"
    )
    if closeOthers {
        guard let expectedWindowID, expectedWindowID != kCGNullWindowID,
              let requestedPID = argumentValue("--pid", in: arguments).flatMap(Int32.init),
              requestedPID > 0, pid == requestedPID
        else { throw targetChanged }
        let current = try tabCloseTarget()
        guard current.pid == pid, current.windowID == expectedWindowID else { throw targetChanged }
    } else {
        guard rawWindowID == nil else { throw targetChanged }
        requireAccessibility(prompt: true)
    }

    guard
        let menuBarValue = attribute(applicationElement(pid: pid), kAXMenuBarAttribute as String),
        CFGetTypeID(menuBarValue) == AXUIElementGetTypeID()
    else {
        throw JSONError(code: "MENU_BAR_NOT_FOUND", message: "当前 App 没有可访问菜单栏")
    }
    let menuBar = unsafeBitCast(menuBarValue, to: AXUIElement.self)
    if closeOthers {
        let candidates = menuTitles(menuBar).filter { itemPath in
            itemPath.split(separator: "/").last.map { isCloseOtherTabs(String($0)) } ?? false
        }
        guard candidates == [path] else {
            throw JSONError(code: "AX_TAB_MENU_CHANGED", message: "关闭标签页菜单已变化或不唯一，未执行。")
        }
    }
    guard
        let item = try findMenuItem(
            menuBar,
            components: components,
            componentIndex: 0,
            depth: 0
        )
    else {
        throw JSONError(code: "MENU_ITEM_NOT_FOUND", message: "找不到指定菜单项")
    }
    if attributeBool(item, kAXEnabledAttribute as String) == false {
        throw JSONError(code: "MENU_ITEM_DISABLED", message: "指定菜单项目前不可用")
    }
    if closeOthers {
        // 菜单遍历期间也可能切换窗口；真实按下菜单前再复核一次。
        let current = try tabCloseTarget()
        guard current.pid == pid, current.windowID == expectedWindowID else { throw targetChanged }
    }
    let result = AXUIElementPerformAction(item, kAXPressAction as CFString)
    guard result == .success else {
        throw JSONError(code: "MENU_PRESS_FAILED", message: "菜单项调用失败")
    }
    return ["ok": true, "pid": Int(pid), "path": path]
}

func commandTrashPath(_ arguments: [String]) throws -> [String: Any] {
    let path = requiredArgument("--path", in: arguments)
    guard !path.isEmpty else {
        throw JSONError(code: "INVALID_TRASH_PATH", message: "废纸篓目标不能为空")
    }
    let url = URL(fileURLWithPath: path).standardizedFileURL
    guard FileManager.default.fileExists(atPath: url.path) else {
        throw JSONError(code: "TRASH_TARGET_NOT_FOUND", message: "废纸篓目标不存在")
    }
    var resultingURL: NSURL?
    do {
        try FileManager.default.trashItem(
            at: url,
            resultingItemURL: &resultingURL
        )
    } catch {
        throw JSONError(code: "TRASH_MOVE_FAILED", message: "移动到废纸篓失败")
    }
    return ["ok": true]
}

#if !GRID_FRAME_PROBE
@main
#endif
struct PermissionHelper {
    static func main() async {
        let arguments = Array(CommandLine.arguments.dropFirst())
        guard let command = arguments.first else {
            usage("缺少命令")
        }

        do {
            let response: [String: Any]
            switch command {
            case "status":
                response = commandStatus()
            case "runtime-safety":
                response = commandRuntimeSafety()
            case "public-runtime-status":
                response = commandPublicRuntimeStatus()
            case "microphone-occupancy":
                response = try commandMicrophoneOccupancy()
            case "media-control":
                response = try commandMediaControl(arguments)
            case "input-source-select":
                response = try commandSelectInputSource(arguments)
            case "screen-capture-info":
                response = try await commandCaptureInfo(arguments)
            case "screen-capture-window":
                response = try await commandCaptureWindow(arguments)
            case "screen-capture-expected-window":
                response = try await commandCaptureWindow(arguments, requiresExpectedWindow: true)
            case "screen-copy-image":
                response = try commandCopyImageToClipboard(arguments)
            case "screen-release-pasteboard":
                response = try commandReleasePasteboard(arguments)
            case "ocr-image":
                response = try commandOCRImage(arguments)
            case "screen-capture-ocr":
                response = try await commandCaptureOCR(arguments)
            case "screen-capture-expected-ocr":
                response = try await commandCaptureOCR(arguments, requiresExpectedWindow: true)
            case "automation-status":
                response = try commandAutomationStatus(arguments)
            case "automation-activate":
                response = try commandAutomationActivate(arguments)
            case "automation-activate-default-browser":
                response = try commandAutomationActivateDefaultBrowser(arguments)
            case "exact-app-state":
                response = try commandExactAppState(arguments)
            case "automation-frontmost":
                response = commandAutomationFrontmost()
            case "ax-windows":
                response = commandWindows(arguments)
            case "ax-focused":
                response = try commandFocused(arguments)
            case "ax-capabilities":
                response = commandAXCapabilities(arguments)
            case "ax-read-selected":
                response = try commandReadSelected(arguments)
            case "ax-read-value":
                response = try commandReadValue(arguments)
            case "ax-text-context":
                response = try commandTextContext(arguments)
            case "ax-write-selected":
                response = try commandWriteSelected(arguments)
            case "ax-insert-text":
                response = try commandWriteSelected(arguments, insertionOnly: true)
            case "ax-replace-value":
                response = try commandReplaceTextValue(arguments)
            case "ax-text-history":
                response = try commandTextHistory(arguments)
            case "ax-arrange-window":
                response = try commandArrangeWindow(arguments)
            case "ax-set-frame":
                response = try commandSetWindowFrame(arguments)
            case "ax-restore-window":
                response = try commandSetWindowFrame(arguments, requiresIdentity: true)
            case "ax-resize-window":
                response = try commandResizeWindow(arguments)
            case "ax-menu-titles":
                response = try commandMenuTitles(arguments)
            case "ax-tabs":
                response = try commandTabs(arguments)
            case "ax-select-tab":
                response = try commandSelectTab(arguments)
            case "ax-navigate-tab":
                response = try commandNavigateTab(arguments)
            case "ax-tab-close-target":
                response = try commandTabCloseTarget()
            case "ax-invoke-menu":
                response = try commandInvokeMenu(arguments)
            case "trash-path":
                response = try commandTrashPath(arguments)
            default:
                usage("未知命令 \(command)")
            }
            emit(response)
        } catch let error as JSONError {
            fail(error.code, error.message)
        } catch let error as HelperFailure {
            emit(jsonObject(from: error), exitCode: 2)
        } catch {
            fail("UNEXPECTED_ERROR", "系统适配器执行失败")
        }
    }
}
