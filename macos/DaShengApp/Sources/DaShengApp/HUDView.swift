import SwiftUI

struct HUDView: View {
    @ObservedObject var engine: EngineClient

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 8) {
                Image(systemName: engine.status.symbol)
                    .foregroundStyle(engine.status.color)
                    .accessibilityHidden(true)
                Text(engine.status.title)
                    .font(.headline)
                if engine.microphoneActive {
                    Label("麦克风开启", systemImage: "mic.fill")
                        .font(.caption)
                        .foregroundStyle(.blue)
                }
                Spacer()
                Button {
                    if engine.microphoneActive {
                        engine.stopRecording()
                    } else if engine.status == .thinking
                        || engine.status == .speaking {
                        engine.abort()
                    } else {
                        engine.startRecording()
                    }
                } label: {
                    Image(
                        systemName: engine.microphoneActive
                            ? "stop.circle.fill"
                            : engine.status == .thinking || engine.status == .speaking
                                ? "xmark.circle.fill"
                                : "mic.circle.fill"
                    )
                }
                .buttonStyle(.plain)
                .help(primaryActionTitle)
                .accessibilityLabel(primaryActionTitle)
            }

            Text(engine.transcript.isEmpty ? "按麦克风按钮开始说话" : engine.transcript)
                .font(.system(size: 15, weight: .medium))
                .lineLimit(3)
                .frame(maxWidth: .infinity, alignment: .leading)

            if !engine.reply.isEmpty {
                Text(engine.reply)
                    .font(.system(size: 13))
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }

            if !engine.actions.isEmpty {
                VStack(spacing: 6) {
                    ForEach(engine.actions) { action in
                        ActionRow(action: action)
                    }
                }
            }

            if let confirmation = engine.confirmation {
                VStack(alignment: .leading, spacing: 8) {
                    Label(
                        "第 \(confirmation.index) 步需要确认",
                        systemImage: "exclamationmark.shield.fill"
                    )
                    .font(.headline)
                    .foregroundStyle(.orange)
                    Text(confirmation.message)
                        .font(.caption)
                        .lineLimit(3)
                    HStack {
                        Spacer()
                        Button("取消任务", role: .cancel) {
                            engine.cancelExecution()
                        }
                        Button("确认执行", role: .destructive) {
                            engine.confirmExecution()
                        }
                        .keyboardShortcut(.defaultAction)
                    }
                }
                .padding(10)
                .background(.orange.opacity(0.12))
                .clipShape(RoundedRectangle(cornerRadius: 8))
            }

            if engine.undoAvailable {
                HStack {
                    Label("已执行，可撤销", systemImage: "arrow.uturn.backward")
                        .font(.caption)
                    Spacer()
                    Button("撤销") {
                        engine.undoLast()
                    }
                    .buttonStyle(.link)
                }
                .padding(.horizontal, 2)
            }

            if let errorMessage = engine.errorMessage, !errorMessage.isEmpty {
                Text(errorMessage)
                    .font(.caption)
                    .foregroundStyle(.red)
                    .lineLimit(2)
            }
        }
        .padding(14)
        .frame(width: 360)
        .fixedSize(horizontal: false, vertical: true)
        .background(.ultraThinMaterial)
        .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay {
            RoundedRectangle(cornerRadius: 12, style: .continuous)
                .stroke(.white.opacity(0.16), lineWidth: 1)
        }
        .padding(1)
    }

    private var primaryActionTitle: String {
        if engine.microphoneActive {
            return "停止录音"
        }
        if engine.status == .thinking || engine.status == .speaking {
            return "停止当前操作"
        }
        return "开始说话"
    }
}

private struct ActionRow: View {
    let action: HUDAction

    var body: some View {
        HStack(spacing: 8) {
            Image(systemName: symbol)
                .foregroundStyle(color)
                .accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 2) {
                Text(action.description)
                    .font(.system(size: 12, weight: .medium))
                    .lineLimit(2)
                if let message = action.message, !message.isEmpty {
                    Text(message)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                }
            }
            Spacer()
            Text(statusTitle)
                .font(.caption2)
                .foregroundStyle(color)
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 6)
        .background(.primary.opacity(0.05))
        .clipShape(RoundedRectangle(cornerRadius: 7))
        .accessibilityElement(children: .combine)
        .accessibilityLabel("\(action.description)，\(statusTitle)")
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
        switch action.status {
        case "running":
            return "进行中"
        case "success":
            return "成功"
        case "failure":
            return "失败"
        case "waiting_confirmation":
            return "待确认"
        default:
            return "待执行"
        }
    }
}
