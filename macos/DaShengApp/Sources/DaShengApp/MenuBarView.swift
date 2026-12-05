import SwiftUI

struct MenuBarView: View {
    @ObservedObject var engine: EngineClient
    let showHUD: () -> Void
    @Environment(\.openWindow) private var openWindow

    var body: some View {
        Group {
            Text(statusText)
            Divider()

            Button {
                if engine.microphoneActive {
                    engine.stopRecording()
                } else {
                    engine.startRecording()
                }
            } label: {
                Label(
                    engine.microphoneActive ? "停止录音" : "开始说话",
                    systemImage: engine.microphoneActive ? "stop.fill" : "mic.fill"
                )
            }
            .disabled(!engine.engineReady)

            Button {
                engine.pauseMicrophone(seconds: 900)
            } label: {
                Label("暂停麦克风 15 分钟", systemImage: "pause.circle")
            }

            Button {
                engine.resumeMicrophone()
            } label: {
                Label("恢复麦克风", systemImage: "play.circle")
            }

            Button {
                engine.toggleMute()
            } label: {
                Label(
                    engine.isMuted ? "恢复朗读" : "静音朗读",
                    systemImage: engine.isMuted ? "speaker.slash.fill" : "speaker.wave.2"
                )
            }

            Button {
                engine.abort()
            } label: {
                Label("停止当前操作", systemImage: "xmark.circle")
            }

            Divider()

            Button(action: showHUD) {
                Label("显示 HUD", systemImage: "rectangle.topthird.inset.filled")
            }

            Button {
                openWindow(id: "history")
            } label: {
                Label("打开历史", systemImage: "clock.arrow.circlepath")
            }

            Button {
                engine.toggleAutoHideDuringScreenShare()
            } label: {
                Label(
                    engine.autoHideDuringScreenShare
                        ? "屏幕共享时自动隐藏 HUD"
                        : "屏幕共享时保留 HUD",
                    systemImage: engine.autoHideDuringScreenShare
                        ? "checkmark.circle.fill"
                        : "circle"
                )
            }

            Button {
                engine.restart()
            } label: {
                Label("重新启动语音引擎", systemImage: "arrow.clockwise")
            }

            SettingsLink {
                Label("设置与权限", systemImage: "gearshape")
            }

            Divider()

            Button {
                NSApplication.shared.terminate(nil)
            } label: {
                Label("退出 DaSheng", systemImage: "power")
            }
        }
    }

    private var statusText: String {
        if let errorMessage = engine.errorMessage, !errorMessage.isEmpty {
            return "DaSheng：\(errorMessage)"
        }
        return "DaSheng：\(engine.status.title)"
    }
}
