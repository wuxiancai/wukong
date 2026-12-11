import AppKit
import Foundation

struct PromptOptions {
    let taskID: String
    let nodeID: String
    let title: String
    let bodyPath: URL
    let evidenceDirectory: URL
}

let requiredSections = [
    "【条目】",
    "【为什么要你本人做】",
    "【风险与影响】",
    "【前置检查】",
    "【操作步骤】",
    "【预期结果】",
    "【失败判定】",
    "【回滚方法】",
    "【证据采集】",
]

func fail(_ message: String) -> Never {
    fputs("owner_prompt: \(message)\n", stderr)
    exit(2)
}

func parseOptions() -> PromptOptions {
    var values: [String: String] = [:]
    var args = Array(CommandLine.arguments.dropFirst())
    while !args.isEmpty {
        let key = args.removeFirst()
        guard key.hasPrefix("--"), !args.isEmpty else {
            fail("参数格式错误：\(key)")
        }
        values[String(key.dropFirst(2))] = args.removeFirst()
    }
    for key in ["task-id", "node-id", "title", "body-file", "evidence-dir"] {
        guard let value = values[key], !value.isEmpty else {
            fail("缺少 --\(key)")
        }
    }
    guard let taskID = values["task-id"],
          let nodeID = values["node-id"],
          let title = values["title"],
          let bodyPath = values["body-file"],
          let evidenceDirectory = values["evidence-dir"] else {
        fail("缺少必需参数")
    }
    guard taskID.range(of: #"^[A-Za-z0-9_-]+$"#, options: .regularExpression) != nil,
          nodeID.range(of: #"^[A-Za-z0-9_-]+$"#, options: .regularExpression) != nil else {
        fail("task-id 和 node-id 只能包含字母、数字、下划线和连字符")
    }
    return PromptOptions(
        taskID: taskID,
        nodeID: nodeID,
        title: title,
        bodyPath: URL(fileURLWithPath: bodyPath),
        evidenceDirectory: URL(fileURLWithPath: evidenceDirectory)
    )
}

func shanghaiTime(_ date: Date, fileSafe: Bool = false) -> String {
    let formatter = DateFormatter()
    formatter.locale = Locale(identifier: "en_US_POSIX")
    formatter.timeZone = TimeZone(identifier: "Asia/Shanghai")
    formatter.dateFormat = fileSafe ? "yyyyMMdd-HHmmss" : "yyyy-MM-dd'T'HH:mm:ssXXXXX"
    return formatter.string(from: date)
}

func redactSensitiveText(_ text: String) -> String {
    let replacements: [(String, String)] = [
        ("(?im)((?:password|passwd|pwd|密码|口令)\\s*[:=：]\\s*)[^\\s,，;；]{1,128}", "$1[已脱敏]"),
        ("(?<![0-9])[1-8][0-9]{5}(?:19|20)[0-9]{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12][0-9]|3[01])[0-9]{3}[0-9Xx](?![0-9])", "[身份证号已脱敏]"),
        ("(?<![0-9])(?:[0-9][ -]?){13,19}(?![0-9])", "[银行卡号已脱敏]"),
        ("(?i)(?<![a-z0-9_])(?:sk-[a-z0-9_-]{12,}|gh[pousr]_[a-z0-9_]{12,}|AKIA[0-9A-Z]{16})(?![a-z0-9_])", "[密钥已脱敏]"),
        ("(?s)-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", "[私钥已脱敏]"),
    ]
    var redacted = text
    for (pattern, replacement) in replacements {
        guard let expression = try? NSRegularExpression(pattern: pattern) else {
            continue
        }
        let range = NSRange(redacted.startIndex..<redacted.endIndex, in: redacted)
        redacted = expression.stringByReplacingMatches(
            in: redacted,
            range: range,
            withTemplate: replacement
        )
    }
    return redacted
}

func makeCommentView() -> (NSView, NSTextView) {
    let container = NSView(frame: NSRect(x: 0, y: 0, width: 430, height: 116))
    let label = NSTextField(labelWithString: "其他意见（可选；不要填写密码、密钥或隐私正文）")
    label.frame = NSRect(x: 0, y: 91, width: 430, height: 18)
    container.addSubview(label)

    let scroll = NSScrollView(frame: NSRect(x: 0, y: 0, width: 430, height: 84))
    scroll.hasVerticalScroller = true
    scroll.borderType = .bezelBorder
    let textView = NSTextView(frame: NSRect(x: 0, y: 0, width: 414, height: 84))
    textView.isRichText = false
    textView.isAutomaticQuoteSubstitutionEnabled = false
    textView.font = .systemFont(ofSize: NSFont.systemFontSize)
    scroll.documentView = textView
    container.addSubview(scroll)
    return (container, textView)
}

let options = parseOptions()
let body: String
do {
    body = try String(contentsOf: options.bodyPath, encoding: .utf8)
} catch {
    fail("无法读取弹窗正文：\(error.localizedDescription)")
}
let missing = requiredSections.filter { !body.contains($0) }
guard missing.isEmpty else {
    fail("弹窗正文缺少必填字段：\(missing.joined(separator: "、"))")
}

let beganAt = Date()
let (commentView, commentTextView) = makeCommentView()
let alert = NSAlert()
alert.alertStyle = .warning
alert.messageText = options.title
alert.informativeText = body
alert.accessoryView = commentView
alert.addButton(withTitle: "我已确认/继续")
alert.addButton(withTitle: "我需要帮助")
alert.addButton(withTitle: "跳过并记录")
alert.addButton(withTitle: "中止")
// 回车键默认选中中止；确认必须由产品负责人明确点击。
alert.buttons.forEach { $0.keyEquivalent = "" }
alert.buttons.last?.keyEquivalent = "\r"

NSApplication.shared.setActivationPolicy(.accessory)
NSApplication.shared.activate(ignoringOtherApps: true)
NSSound.beep()
let response = alert.runModal()
let selectedIndex = switch response {
case .alertFirstButtonReturn: 0
case .alertSecondButtonReturn: 1
case .alertThirdButtonReturn: 2
default: 3
}
let labels = ["我已确认/继续", "我需要帮助", "跳过并记录", "中止"]
let outcomes = ["continue", "help", "skip", "abort"]
let endedAt = Date()
let safeOpinion = redactSensitiveText(commentTextView.string)
let record: [String: Any] = [
    "task_id": options.taskID,
    "node_id": options.nodeID,
    "title": options.title,
    "body": body,
    "started_at_asia_shanghai": shanghaiTime(beganAt),
    "responded_at_asia_shanghai": shanghaiTime(endedAt),
    "operator": NSUserName(),
    "button": labels[selectedIndex],
    "outcome": outcomes[selectedIndex],
    "other_opinions": safeOpinion,
    "buttons": labels,
    "timeout": NSNull(),
]

do {
    try FileManager.default.createDirectory(
        at: options.evidenceDirectory,
        withIntermediateDirectories: true,
        attributes: [.posixPermissions: 0o700]
    )
    let output = options.evidenceDirectory.appendingPathComponent(
        "prompt-\(shanghaiTime(endedAt, fileSafe: true))-\(options.nodeID).json"
    )
    let plainLog = options.evidenceDirectory.appendingPathComponent(
        "prompt-\(shanghaiTime(endedAt, fileSafe: true))-\(options.nodeID).txt"
    )
    let data = try JSONSerialization.data(withJSONObject: record, options: [.prettyPrinted, .sortedKeys])
    try data.write(to: output, options: .atomic)
    try FileManager.default.setAttributes(
        [.posixPermissions: 0o600],
        ofItemAtPath: output.path
    )
    let transcript = "标题：\(options.title)\n条目：\(options.taskID) / \(options.nodeID)\n\n\(body)\n\n"
        + "操作人：\(NSUserName())\n时间：\(shanghaiTime(endedAt))\n"
        + "选择：\(labels[selectedIndex])\n其他意见：\(safeOpinion)\n"
    try transcript.write(to: plainLog, atomically: true, encoding: .utf8)
    try FileManager.default.setAttributes(
        [.posixPermissions: 0o600],
        ofItemAtPath: plainLog.path
    )
    var result = record
    result["record_path"] = output.path
    result["plain_log_path"] = plainLog.path
    let stdout = try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys])
    print(String(decoding: stdout, as: UTF8.self))
} catch {
    fail("写入弹窗结果失败：\(error.localizedDescription)")
}
