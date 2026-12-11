import SwiftUI

struct MenuBarView: View {
    @ObservedObject var engine: EngineClient
    let showHUD: () -> Void
    @Environment(\.openWindow) private var openWindow
    @EnvironmentObject private var language: AppLanguageStore

    var body: some View {
        Group {
            Text(statusText)
            if let hotKeyNotice = engine.globalHotKeyNotice(language: language.language) {
                Text(hotKeyNotice)
            }
            Divider()

            Button {
                if engine.microphoneActive {
                    engine.stopRecording()
                } else {
                    engine.startRecording()
                }
            } label: {
                Label(
                    engine.microphoneActive
                        ? language.text("停止录音", "Stop recording")
                        : language.text("开始说话", "Start speaking"),
                    systemImage: engine.microphoneActive ? "stop.fill" : "mic.fill"
                )
            }
            .disabled(!engine.engineReady)

            Button {
                engine.pauseMicrophone(seconds: 900)
            } label: {
                Label(
                    language.text("暂停麦克风 15 分钟", "Pause microphone for 15 minutes"),
                    systemImage: "pause.circle"
                )
            }

            Button {
                engine.resumeMicrophone()
            } label: {
                Label(
                    language.text("恢复麦克风", "Resume microphone"),
                    systemImage: "play.circle"
                )
            }

            Button {
                engine.toggleMute()
            } label: {
                Label(
                    engine.isMuted
                        ? language.text("恢复朗读", "Enable speech")
                        : language.text("静音朗读", "Mute speech"),
                    systemImage: engine.isMuted ? "speaker.slash.fill" : "speaker.wave.2"
                )
            }

            Button {
                engine.abort()
            } label: {
                Label(
                    language.text("停止当前操作", "Stop current action"),
                    systemImage: "xmark.circle"
                )
            }

            Divider()

            Button(action: showHUD) {
                Label(
                    language.text("显示 HUD", "Show HUD"),
                    systemImage: "rectangle.topthird.inset.filled"
                )
            }

            Button {
                openWindow(id: "history")
            } label: {
                Label(
                    language.text("打开历史", "Open history"),
                    systemImage: "clock.arrow.circlepath"
                )
            }

            Button {
                engine.toggleAutoHideDuringScreenShare()
            } label: {
                Label(
                    engine.autoHideDuringScreenShare
                        ? language.text(
                            "屏幕共享时自动隐藏 HUD",
                            "Auto-hide HUD during screen sharing"
                        )
                        : language.text(
                            "屏幕共享时保留 HUD",
                            "Keep HUD during screen sharing"
                        ),
                    systemImage: engine.autoHideDuringScreenShare
                        ? "checkmark.circle.fill"
                        : "circle"
                )
            }

            Button {
                engine.restart()
            } label: {
                Label(
                    language.text("重新启动语音引擎", "Restart voice engine"),
                    systemImage: "arrow.clockwise"
                )
            }

            SettingsLink {
                Label(
                    language.text("设置与权限", "Settings & Permissions"),
                    systemImage: "gearshape"
                )
            }

            Divider()

            Button {
                NSApplication.shared.terminate(nil)
            } label: {
                Label(language.text("退出 DaSheng", "Quit DaSheng"), systemImage: "power")
            }
        }
    }

    private var statusText: String {
        if let errorMessage = engine.visibleErrorMessage(language: language.language), !errorMessage.isEmpty {
            return "DaSheng: \(errorMessage)"
        }
        return "DaSheng: \(engine.status.title(language: language.language))"
    }
}
