import AppKit
import SwiftUI

@main
struct DaShengApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate

    var body: some Scene {
        MenuBarExtra {
            MenuBarView(
                engine: appDelegate.engine,
                showHUD: appDelegate.showHUD
            )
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
