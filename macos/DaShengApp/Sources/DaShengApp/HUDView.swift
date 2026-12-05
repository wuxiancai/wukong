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
                    } else {
                        engine.startRecording()
                    }
                } label: {
                    Image(
                        systemName: engine.microphoneActive
                            ? "stop.circle.fill"
                            : "mic.circle.fill"
                    )
                }
                .buttonStyle(.plain)
                .help(engine.microphoneActive ? "停止录音" : "开始说话")
                .accessibilityLabel(engine.microphoneActive ? "停止录音" : "开始说话")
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
}
