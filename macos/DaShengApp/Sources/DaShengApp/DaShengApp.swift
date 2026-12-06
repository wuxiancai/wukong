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
            Image(
                systemName: appDelegate.engine.microphoneActive
                    ? "mic.fill"
                    : "waveform"
            )
            .accessibilityLabel("DaSheng 语音智能体")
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
        engine.start()
        hudController?.show()
    }

    func applicationWillTerminate(_ notification: Notification) {
        hotKeyMonitor?.stop()
        engine.stop()
    }

    func showHUD() {
        hudController?.toggle()
    }
}
