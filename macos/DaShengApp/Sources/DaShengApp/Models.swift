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

    var title: String {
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

    init(
        id: String = UUID().uuidString,
        type: String,
        text: String? = nil,
        value: Bool? = nil,
        seconds: Int? = nil
    ) {
        self.id = id
        self.type = type
        self.text = text
        self.value = value
        self.seconds = seconds
    }
}

struct EngineEvent: Decodable, Equatable {
    let type: String
    let id: String?
    let value: String?
    let text: String?
    let active: Bool?
    let final: Bool?
    let code: String?
    let message: String?
    let duration: Double?
    let index: Int?
    let status: String?
}

struct HUDAction: Identifiable, Equatable {
    let id: Int
    let description: String
    let risk: String
    var status: String
}
