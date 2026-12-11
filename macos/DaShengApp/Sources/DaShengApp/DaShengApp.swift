import AppKit
import SwiftUI

@main
struct DaShengApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @StateObject private var preferences = AppLanguageStore.shared

    var body: some Scene {
        MenuBarExtra {
            MenuBarView(
                engine: appDelegate.engine,
                showHUD: appDelegate.showHUD
            )
            .environmentObject(AppLanguageStore.shared)
            .environment(\.dynamicTypeSize, dynamicTypeSize)
        } label: {
            RecordingMenuBarLabel(
                engine: appDelegate.engine,
                idleLabel: preferences.text("DaSheng 语音智能体", "DaSheng voice assistant"),
                recordingLabel: preferences.text("DaSheng 正在录音", "DaSheng is recording")
            )
        }
        .menuBarExtraStyle(.menu)

        Settings {
            SettingsView(engine: appDelegate.engine)
                .environmentObject(AppLanguageStore.shared)
                .environment(\.dynamicTypeSize, dynamicTypeSize)
        }

        Window(
            Text(preferences.text("会话历史", "Session History")),
            id: "history"
        ) {
            HistoryView(
                store: appDelegate.engine.historyStore,
                rerun: appDelegate.engine.rerun
            )
            .environmentObject(AppLanguageStore.shared)
            .environment(\.dynamicTypeSize, dynamicTypeSize)
        }
        .defaultSize(width: 720, height: 520)
    }

    private var dynamicTypeSize: DynamicTypeSize {
        switch preferences.textSize {
        case .small:
            return .small
        case .standard:
            return .medium
        case .large:
            return .large
        }
    }
}

// 菜单栏图标独立订阅引擎；AppDelegate 的引用本身不会发布录音变化。
struct RecordingMenuBarLabel: View {
    @ObservedObject var engine: EngineClient
    let idleLabel: String
    let recordingLabel: String

    var iconName: String { engine.microphoneActive ? "mic.fill" : "waveform" }
    var statusLabel: String { engine.microphoneActive ? recordingLabel : idleLabel }

    var body: some View {
        Image(systemName: iconName)
            .accessibilityLabel(statusLabel)
    }
}

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    let engine = EngineClient()
    private var hudController: HUDController?
    private var hotKeyMonitor: GlobalHotKeyMonitor?

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApplication.shared.setActivationPolicy(.accessory)
        hudController = HUDController(engine: engine)
        hotKeyMonitor = GlobalHotKeyMonitor(engine: engine)
        hotKeyMonitor?.start()
        engine.historyStore.observeRetentionWake()
        engine.start()
        hudController?.show()
    }

    func applicationWillTerminate(_ notification: Notification) {
        hotKeyMonitor?.stop()
        engine.stop()
    }

    func showHUD() {
        hudController?.show()
    }
}
