import SwiftUI

struct SettingsView: View {
    @ObservedObject var engine: EngineClient
    @StateObject private var permissions = PermissionCenter()

    var body: some View {
        Form {
            Section("运行") {
                Toggle(
                    "静音朗读",
                    isOn: Binding(
                        get: { engine.isMuted },
                        set: { _ in engine.toggleMute() }
                    )
                )
                Toggle(
                    "屏幕共享时自动隐藏 HUD",
                    isOn: Binding(
                        get: { engine.autoHideDuringScreenShare },
                        set: { _ in engine.toggleAutoHideDuringScreenShare() }
                    )
                )
                LabeledContent("系统音量") {
                    HStack {
                        Slider(
                            value: Binding(
                                get: { engine.volume },
                                set: { engine.volume = $0 }
                            ),
                            in: 0...100,
                            step: 1,
                            onEditingChanged: { editing in
                                if !editing {
                                    engine.setVolume(engine.volume)
                                }
                            }
                        )
                        Text("\(Int(engine.volume))%")
                            .monospacedDigit()
                            .frame(width: 42, alignment: .trailing)
                    }
                }
                LabeledContent("语速") {
                    HStack {
                        Slider(
                            value: Binding(
                                get: { engine.speechRate },
                                set: { engine.speechRate = $0 }
                            ),
                            in: 0.8...1.6,
                            step: 0.1,
                            onEditingChanged: { editing in
                                if !editing {
                                    engine.setSpeechRate(engine.speechRate)
                                }
                            }
                        )
                        Text(String(format: "%.1fx", engine.speechRate))
                            .monospacedDigit()
                            .frame(width: 42, alignment: .trailing)
                    }
                }
                Text("语速偏好已保存；当前 say 核心接口在 T57 完成前仍使用默认语速。")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                HStack {
                    Text("语音引擎")
                    Spacer()
                    Text(engine.engineReady ? "已就绪" : "未就绪")
                        .foregroundStyle(engine.engineReady ? .green : .secondary)
                    Button("重新启动") {
                        engine.restart()
                    }
                }
            }

            Section("权限") {
                ForEach(PermissionKind.allCases) { kind in
                    PermissionRow(
                        kind: kind,
                        state: permissions.states[kind] ?? .unavailable,
                        request: { permissions.request(kind) },
                        openSettings: { permissions.openSettings(kind) }
                    )
                }
                HStack {
                    Spacer()
                    Button("重新检测") {
                        permissions.refresh()
                    }
                }
                if let message = permissions.lastMessage {
                    Text(message)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }
        }
        .formStyle(.grouped)
        .frame(minWidth: 560, minHeight: 520)
        .onAppear {
            permissions.refresh()
            engine.requestPermissionStatus()
        }
    }
}

private struct PermissionRow: View {
    let kind: PermissionKind
    let state: PermissionState
    let request: () -> Void
    let openSettings: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Image(systemName: state.symbol)
                    .foregroundStyle(state == .granted ? .green : .secondary)
                Text(kind.title)
                    .font(.headline)
                Spacer()
                Text(state.title)
                    .foregroundStyle(.secondary)
                if state != .granted {
                    Button("申请") {
                        request()
                    }
                }
                Button("系统设置") {
                    openSettings()
                }
            }
            Text(kind.purpose)
                .font(.caption)
                .foregroundStyle(.secondary)
        }
        .padding(.vertical, 3)
        .accessibilityElement(children: .combine)
        .accessibilityLabel("\(kind.title)，\(state.title)，\(kind.purpose)")
    }
}
