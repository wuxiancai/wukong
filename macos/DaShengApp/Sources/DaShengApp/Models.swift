import Foundation
import SwiftUI

enum AgentStatus: String, Codable, Equatable {
    case idle
    case listening
    case thinking
    case speaking
    case error
    case paused
    case permissionNeeded = "permission_needed"

    func title(language: AppLanguage) -> String {
        if language == .english {
            switch self {
            case .idle:
                return "Idle"
            case .listening:
                return "Listening"
            case .thinking:
                return "Working"
            case .speaking:
                return "Speaking"
            case .error:
                return "Error"
            case .paused:
                return "Microphone paused"
            case .permissionNeeded:
                return "Permission needed"
            }
        }
        switch self {
        case .idle:
            return "空闲"
        case .listening:
            return "正在聆听"
        case .thinking:
            return "正在处理"
        case .speaking:
            return "正在朗读"
        case .error:
            return "出现错误"
        case .paused:
            return "麦克风已暂停"
        case .permissionNeeded:
            return "需要权限"
        }
    }

    var symbol: String {
        switch self {
        case .idle:
            return "waveform"
        case .listening:
            return "mic.fill"
        case .thinking:
            return "ellipsis.bubble.fill"
        case .speaking:
            return "speaker.wave.2.fill"
        case .error:
            return "exclamationmark.triangle.fill"
        case .paused:
            return "pause.circle.fill"
        case .permissionNeeded:
            return "lock.trianglebadge.exclamationmark.fill"
        }
    }

    var color: Color {
        switch self {
        case .idle:
            return .secondary
        case .listening:
            return .blue
        case .thinking:
            return .teal
        case .speaking:
            return .orange
        case .error:
            return .red
        case .paused:
            return .secondary
        case .permissionNeeded:
            return .yellow
        }
    }
}

struct EngineCommand: Codable, Equatable {
    let id: String
    let type: String
    var text: String?
    var value: Bool?
    var seconds: Int?
    var volume: Int?
    var rate: Double?
    var index: Int?
    var token: String?
    var endpoint: String?
    var apiKey: String?
    var profile: String?
    var catalog: String?
    var thinking: Bool?
    var thinkingControl: String?
    var consent: Bool?
    var noTraining: Bool?

    init(
        id: String = UUID().uuidString,
        type: String,
        text: String? = nil,
        value: Bool? = nil,
        seconds: Int? = nil,
        volume: Int? = nil,
        rate: Double? = nil,
        index: Int? = nil,
        token: String? = nil,
        endpoint: String? = nil,
        apiKey: String? = nil,
        profile: String? = nil,
        catalog: String? = nil,
        thinking: Bool? = nil,
        thinkingControl: String? = nil,
        consent: Bool? = nil,
        noTraining: Bool? = nil
    ) {
        self.id = id
        self.type = type
        self.text = text
        self.value = value
        self.seconds = seconds
        self.volume = volume
        self.rate = rate
        self.index = index
        self.token = token
        self.endpoint = endpoint
        self.apiKey = apiKey
        self.profile = profile
        self.catalog = catalog
        self.thinking = thinking
        self.thinkingControl = thinkingControl
        self.consent = consent
        self.noTraining = noTraining
    }
}

struct EngineEvent: Decodable, Equatable {
    let type: String
    let id: String?
    let value: String?
    let text: String?
    let active: Bool?
    let final: Bool?
    let continuesPlan: Bool?
    let code: String?
    let message: String?
    let duration: Double?
    let undoDeadlineUptimeNS: UInt64?
    let index: Int?
    let status: String?
    let description: String?
    let risk: String?
    let label: String?
    let waiting: Bool?
    let pendingKind: String?
    let pendingStepIndex: Int?
    let steps: [EngineStepPayload]?
    let reply: String?
    let transcript: String?
    let intent: IntentPayload?
    let volume: Int?
    let rate: Double?
    let muted: Bool?
    let level: Double?
    let bass: Double?
    let mid: Double?
    let high: Double?
    let token: String?
    let reason: String?
    let timeoutSeconds: Double?
    let historyEligible: Bool?
    let privacyTotal: Int?
    let privacyDays: Int?
    let privacyCategories: [String: Int]?
    let privacyBytes: Int?
    let privacyActionAuditBytes: Int?
    let privacyRiskAuditBytes: Int?
    let models: [String]?
    let endpoint: String?
    let thinking: Bool?
    let thinkingControl: String?

    enum CodingKeys: String, CodingKey {
        case type
        case id
        case models
        case endpoint
        case thinking
        case thinkingControl = "thinking_control"
        case value
        case text
        case active
        case final
        case continuesPlan = "continues_plan"
        case code
        case message
        case duration
        case undoDeadlineUptimeNS = "undo_deadline_uptime_ns"
        case index
        case status
        case description
        case risk
        case label
        case waiting
        case pendingKind = "pending_kind"
        case pendingStepIndex = "pending_step_index"
        case steps
        case reply
        case transcript
        case intent
        case volume
        case rate
        case muted
        case level
        case bass
        case mid
        case high
        case token
        case reason
        case timeoutSeconds = "timeout_seconds"
        case historyEligible = "history_eligible"
        case privacyTotal = "privacy_total"
        case privacyDays = "privacy_days"
        case privacyCategories = "privacy_categories"
        case privacyBytes = "privacy_bytes"
        case privacyActionAuditBytes = "privacy_action_audit_bytes"
        case privacyRiskAuditBytes = "privacy_risk_audit_bytes"
    }
}

struct EngineStepPayload: Decodable, Equatable {
    let index: Int
    let description: String
    let risk: String
}

struct IntentPayload: Decodable, Equatable {
    let intent: String
    let rid: String
    let risk: String
    let path: String
}

struct HUDAction: Identifiable, Equatable {
    let id: Int
    let description: String
    let risk: String
    var status: String
    var message: String?
}

struct ConfirmationState: Equatable {
    let index: Int
    let message: String
    let risk: String
    let token: String
    let expiresAt: Date

    var isAppAlias: Bool { index == 0 && risk == "R1" }

    func remainingSeconds(at date: Date) -> Int {
        max(0, Int(ceil(expiresAt.timeIntervalSince(date))))
    }
}

enum PrivacyClearOutcome: String {
    case cleared, failed, blocked, notSent, unconfirmed

    func title(language: AppLanguage) -> String {
        let english = language == .english
        switch self {
        case .cleared: return english ? "Cleared" : "已清空"
        case .failed: return english ? "Could not clear" : "未能清空"
        case .blocked: return english ? "Not cleared due to system safety state" : "受当前系统安全状态限制，未清空"
        case .notSent: return english ? "Not sent: the local engine is unavailable" : "本机引擎不可用，未发送"
        case .unconfirmed: return english ? "Sent, not yet confirmed" : "已发送，尚未确认"
        }
    }
}

struct PrivacyUsageStats: Equatable {
    var total: Int = 0
    var days: Int = 7
    var categories: [String: Int] = [:]
    var fileBytes: Int = 0
    var actionAuditBytes: Int = 0
    var riskAuditBytes: Int = 0

    static let empty = PrivacyUsageStats()

    func categorySummary(language: AppLanguage) -> String {
        let isEnglish = language == .english
        let ordered = [
            "conversation",
            "screen_context",
            "selected_text",
            "cross_app",
            "asr_audio",
            "asr_synthetic_sample",
            "semantic_text",
            "semantic_synthetic_sample",
        ]
        let values = ordered.compactMap { category -> String? in
            guard let count = categories[category], count > 0 else {
                return nil
            }
            let name: String
            switch category {
            case "conversation":
                name = isEnglish ? "Conversation" : "普通问答"
            case "screen_context":
                name = isEnglish ? "Screen context" : "屏幕上下文"
            case "selected_text":
                name = isEnglish ? "Selected text rewrite" : "选中文本改写"
            case "cross_app":
                name = isEnglish ? "Cross-app content" : "跨 App 内容"
            case "asr_audio":
                name = isEnglish ? "Voice recordings" : "主动录音"
            case "asr_synthetic_sample":
                name = isEnglish ? "Synthetic test clips" : "合成测试样句"
            case "semantic_text":
                name = isEnglish ? "Command interpretation" : "云端语义文字"
            case "semantic_synthetic_sample":
                name = isEnglish ? "Synthetic text samples" : "语义合成测试文字"
            default:
                name = category
            }
            return "\(name) \(count)"
        }
        return values.isEmpty
            ? (isEnglish ? "No cloud requests in the last 7 days" : "近 7 天无上云请求")
            : values.joined(separator: " · ")
    }
}

enum HistoryRetention: String, CaseIterable, Codable, Identifiable {
    case days
    case off

    var id: String { rawValue }

    init(storedValue: String?) {
        switch storedValue {
        case Self.days.rawValue, "seven_days":
            self = .days
        case Self.off.rawValue:
            self = .off
        default:
            self = .days
        }
    }

    func title(language: AppLanguage, days: Int) -> String {
        if language == .english {
            switch self {
            case .days:
                return days == 1 ? "Keep for 1 day" : "Keep for \(days) days"
            case .off:
                return "Do not save transcripts"
            }
        }
        switch self {
        case .days:
            return "保留 \(days) 天"
        case .off:
            return "不保存转写"
        }
    }
}

struct HistoryEntry: Identifiable, Codable, Equatable {
    let id: UUID
    let timestamp: Date
    let transcript: String
    let intent: String
    let result: String
    let duration: Double

    init(
        id: UUID = UUID(),
        timestamp: Date = Date(),
        transcript: String,
        intent: String,
        result: String,
        duration: Double
    ) {
        self.id = id
        self.timestamp = timestamp
        self.transcript = transcript
        self.intent = intent
        self.result = result
        self.duration = duration
    }
}

enum ASRMode: String {
    case offline
    case localRepair = "local_repair"
}

enum SemanticThinkingControl: String {
    case providerDefault = "provider_default"
    case reasoningEffort = "reasoning_effort"
    case enableThinking = "enable_thinking"

    var supportsDisabling: Bool { self != .providerDefault }
}
