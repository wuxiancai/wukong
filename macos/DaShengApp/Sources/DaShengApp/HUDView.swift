import AppKit
import SwiftUI

struct HUDView: View {
    @ObservedObject var engine: EngineClient
    @ObservedObject var appearance: HUDTextAppearance
    @ObservedObject private var language = AppLanguageStore.shared
    @State private var orbHovered = false

    var body: some View {
        VStack(spacing: 7) {
            Button(action: performPrimaryAction) {
                HUDOrbView(
                    phase: orbPhase,
                    audioLevel: engine.audioLevel,
                    audioBass: engine.audioBass,
                    audioMid: engine.audioMid,
                    audioHigh: engine.audioHigh,
                    isHovered: orbHovered
                )
                .frame(width: 318, height: 258)
                .contentShape(Circle())
            }
            .buttonStyle(.plain)
            .help(primaryActionTitle)
            .accessibilityLabel(primaryActionTitle)
            .onHover { hovering in
                orbHovered = hovering
                if hovering {
                    NSCursor.pointingHand.push()
                } else {
                    NSCursor.pop()
                }
            }

            HStack(spacing: 7) {
                Text(orbPhase.title(language: language.language))
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundStyle(
                        orbPhase == .error ? .orange : appearance.primaryColor
                    )
                    .shadow(color: appearance.shadowColor, radius: 1.2)
                if engine.microphoneActive {
                    Label(
                        language.text("麦克风开启", "Microphone on"),
                        systemImage: "mic.fill"
                    )
                    .font(.caption2)
                    .foregroundStyle(.cyan)
                }
            }

            if engine.thinkingFeedbackVisible {
                Label(
                    language.text(
                        "仍在处理，请稍等",
                        "Still working. Please wait."
                    ),
                    systemImage: "clock"
                )
                .font(.caption)
                .foregroundStyle(appearance.secondaryColor)
                .shadow(color: appearance.shadowColor, radius: 1.2)
                .accessibilityLabel(
                    language.text(
                        "仍在处理，请稍等",
                        "Still working. Please wait."
                    )
                )
            }

            Text(
                engine.transcript.isEmpty
                    ? orbPhase.prompt(language: language.language)
                    : engine.transcript
            )
                .font(.system(size: 12, weight: .medium))
                .foregroundStyle(appearance.secondaryColor)
                .shadow(color: appearance.shadowColor, radius: 1.2)
                .lineLimit(3)
                .multilineTextAlignment(.center)
                .frame(maxWidth: 320)

            if !engine.reply.isEmpty {
                Text(engine.reply)
                    .font(.system(size: 11))
                    .foregroundStyle(appearance.secondaryColor)
                    .shadow(color: appearance.shadowColor, radius: 1.2)
                    .lineLimit(2)
                    .multilineTextAlignment(.center)
                    .frame(maxWidth: 320)
            }

            if !engine.actions.isEmpty {
                VStack(spacing: 3) {
                    ForEach(engine.actions) { action in
                        ActionRow(action: action, appearance: appearance)
                    }
                }
                .frame(maxWidth: 330)
            }

            if let confirmation = engine.confirmation {
                VStack(spacing: 6) {
                    Label(
                        confirmation.risk == "R3"
                            ? language.text(
                                "第 \(confirmation.index) 步 · R3 强确认",
                                "Step \(confirmation.index) · R3 confirmation"
                            )
                            : language.text(
                                "第 \(confirmation.index) 步需要确认",
                                "Step \(confirmation.index) needs confirmation"
                            ),
                        systemImage: "exclamationmark.shield.fill"
                    )
                    .font(.caption)
                    .foregroundStyle(.orange)
                    Text(confirmation.message)
                        .font(.caption)
                        .lineLimit(3)
                        .multilineTextAlignment(.center)
                        .foregroundStyle(appearance.primaryColor)
                        .shadow(color: appearance.shadowColor, radius: 1.2)
                    TimelineView(.periodic(from: .now, by: 0.25)) { timeline in
                        let remaining = confirmation.remainingSeconds(at: timeline.date)
                        Text(
                            language.text(
                                "剩余确认时间：\(remaining) 秒（超时自动取消）",
                                "\(remaining)s left · expires automatically"
                            )
                        )
                        .font(.caption2)
                        .foregroundStyle(appearance.secondaryColor)
                        .accessibilityLabel(
                            language.text(
                                "剩余确认时间：\(remaining) 秒，超时自动取消",
                                "\(remaining) seconds remain; confirmation expires automatically"
                            )
                        )
                    }
                    HStack(spacing: 12) {
                        Button {
                            engine.answerConfirmation(index: confirmation.index, token: confirmation.token, confirmed: false)
                        } label: {
                            Text(language.text("取消任务", "Cancel task"))
                                .frame(minWidth: 94, minHeight: 28)
                                .contentShape(Rectangle())
                        }
                        .buttonStyle(.bordered)
                        .accessibilityIdentifier("hud.confirmation.cancel")
                        Button {
                            engine.answerConfirmation(index: confirmation.index, token: confirmation.token, confirmed: true)
                        } label: {
                            Text(language.text("确认执行", "Confirm"))
                                .frame(minWidth: 94, minHeight: 28)
                                .contentShape(Rectangle())
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(.red)
                        .accessibilityIdentifier("hud.confirmation.execute")
                    }
                    .controlSize(.regular)
                }
                .frame(maxWidth: 330)
            }

            if let undoToken = engine.hudUndoToken {
                HStack {
                    Label(
                        language.text("已执行，可撤销", "Completed · Undo"),
                        systemImage: "arrow.uturn.backward"
                    )
                    .font(.caption)
                    .foregroundStyle(appearance.primaryColor)
                    .shadow(color: appearance.shadowColor, radius: 1.2)
                    Spacer()
                    Button(language.text("撤销", "Undo")) {
                        engine.undoLast(token: undoToken)
                    }
                    .buttonStyle(.link)
                }
                .font(.caption)
                .frame(maxWidth: 330)
            }

            if let hotKeyNotice = engine.globalHotKeyNotice(language: language.language) {
                Text(hotKeyNotice)
                    .font(.caption)
                    .foregroundStyle(appearance.secondaryColor)
                    .multilineTextAlignment(.center)
                    .frame(maxWidth: 330)
            }

            if let errorMessage = engine.visibleErrorMessage(language: language.language), !errorMessage.isEmpty {
                Text(errorMessage)
                    .font(.caption)
                    .foregroundStyle(.red)
                    .shadow(color: appearance.shadowColor, radius: 1.2)
                    .lineLimit(2)
                    .multilineTextAlignment(.center)
                    .frame(maxWidth: 330)
            }
        }
        .padding(.horizontal, 14)
        .padding(.top, 2)
        .padding(.bottom, 12)
        .frame(width: 360)
        .fixedSize(horizontal: false, vertical: true)
        .environment(\.dynamicTypeSize, dynamicTypeSize)
    }

    private var orbPhase: HUDOrbPhase {
        if engine.status == .error {
            return .error
        }
        if engine.isTranscribing {
            return .recognizing
        }
        switch engine.status {
        case .listening:
            return .listening
        case .thinking:
            return .thinking
        case .speaking:
            return .speaking
        case .error:
            return .error
        case .idle, .paused, .permissionNeeded:
            return .idle
        }
    }

    private func performPrimaryAction() {
        if engine.microphoneActive {
            engine.stopRecording()
        } else if engine.status == .thinking || engine.status == .speaking {
            engine.abort()
        } else {
            engine.startRecording()
        }
    }

    private var primaryActionTitle: String {
        if engine.microphoneActive {
            return language.text("停止录音", "Stop recording")
        }
        if engine.status == .thinking || engine.status == .speaking {
            return language.text("停止当前操作", "Stop current action")
        }
        return language.text("开始说话", "Start speaking")
    }

    private var dynamicTypeSize: DynamicTypeSize {
        switch language.textSize {
        case .small:
            return .small
        case .standard:
            return .medium
        case .large:
            return .large
        }
    }
}

private struct ActionRow: View {
    let action: HUDAction
    let appearance: HUDTextAppearance
    @ObservedObject private var language = AppLanguageStore.shared

    var body: some View {
        HStack(spacing: 7) {
            Image(systemName: symbol)
                .foregroundStyle(color)
                .accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 2) {
                Text(action.description)
                    .font(.system(size: 12, weight: .medium))
                    .foregroundStyle(appearance.primaryColor)
                    .shadow(color: appearance.shadowColor, radius: 1.2)
                    .lineLimit(2)
                if let message = action.message, !message.isEmpty {
                    Text(message)
                        .font(.caption2)
                        .foregroundStyle(appearance.secondaryColor)
                        .shadow(color: appearance.shadowColor, radius: 1.2)
                        .lineLimit(1)
                }
            }
            Spacer()
            Text(statusTitle)
                .font(.caption2)
                .foregroundStyle(color)
        }
        .accessibilityElement(children: .combine)
        .accessibilityLabel(action.accessibilitySummary(language: language.language))
    }

    private var symbol: String {
        switch action.status {
        case "running":
            return "hourglass"
        case "success":
            return "checkmark.circle.fill"
        case "failure":
            return "xmark.circle.fill"
        case "waiting_confirmation":
            return "exclamationmark.shield.fill"
        default:
            return "circle"
        }
    }

    private var color: SwiftUI.Color {
        switch action.status {
        case "success":
            return .green
        case "failure":
            return .red
        case "waiting_confirmation":
            return .orange
        case "running":
            return .teal
        default:
            return .secondary
        }
    }

    private var statusTitle: String {
        action.statusTitle(language: language.language)
    }
}

extension HUDAction {
    func accessibilitySummary(language: AppLanguage) -> String {
        let title = statusTitle(language: language)
        let separator = language == .english ? ", " : "，"
        guard let message, !message.isEmpty, message != title, message != description else {
            return description + separator + title
        }
        if message.hasPrefix(title + separator) {
            return description + separator + message
        }
        return [description, title, message].joined(separator: separator)
    }

    func statusTitle(language: AppLanguage) -> String {
        switch status {
        case "running": return language == .english ? "Running" : "进行中"
        case "success": return language == .english ? "Success" : "成功"
        case "failure": return language == .english ? "Failed" : "失败"
        case "waiting_confirmation": return language == .english ? "Needs confirmation" : "待确认"
        case "cancelled": return language == .english ? "Cancelled" : "已取消"

        default: return language == .english ? "Pending" : "待执行"
        }
    }
}
