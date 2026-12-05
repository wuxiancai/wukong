import AppKit
import ApplicationServices
import AVFoundation
import Combine
import CoreGraphics
import Speech

enum PermissionKind: String, CaseIterable, Identifiable {
    case microphone
    case accessibility
    case screenRecording
    case speechRecognition
    case automation

    var id: String { rawValue }

    var title: String {
        switch self {
        case .microphone:
            return "麦克风"
        case .accessibility:
            return "辅助功能"
        case .screenRecording:
            return "屏幕录制"
        case .speechRecognition:
            return "语音识别"
        case .automation:
            return "自动化"
        }
    }

    var purpose: String {
        switch self {
        case .microphone:
            return "首次录音时申请，用于本地语音转写。"
        case .accessibility:
            return "首次窗口、菜单或文字操作时申请。"
        case .screenRecording:
            return "首次读取当前窗口时申请。"
        case .speechRecognition:
            return "仅在使用本地语音识别打断时申请。"
        case .automation:
            return "首次控制具体 App 时由 macOS 询问。"
        }
    }

    var settingsURL: URL? {
        let suffix: String
        switch self {
        case .microphone:
            suffix = "Privacy_Microphone"
        case .accessibility:
            suffix = "Privacy_Accessibility"
        case .screenRecording:
            suffix = "Privacy_ScreenCapture"
        case .speechRecognition:
            suffix = "Privacy_SpeechRecognition"
        case .automation:
            suffix = "Privacy_Automation"
        }
        return URL(
            string: "x-apple.systempreferences:com.apple.preference.security?\(suffix)"
        )
    }
}

enum PermissionState: String {
    case granted
    case denied
    case notDetermined
    case restricted
    case unavailable

    var title: String {
        switch self {
        case .granted:
            return "已授权"
        case .denied:
            return "已拒绝"
        case .notDetermined:
            return "按需申请"
        case .restricted:
            return "受系统限制"
        case .unavailable:
            return "当前不可用"
        }
    }

    var symbol: String {
        switch self {
        case .granted:
            return "checkmark.circle.fill"
        case .denied:
            return "xmark.circle.fill"
        case .notDetermined:
            return "questionmark.circle"
        case .restricted:
            return "lock.circle"
        case .unavailable:
            return "minus.circle"
        }
    }
}

@MainActor
final class PermissionCenter: ObservableObject {
    @Published var states: [PermissionKind: PermissionState] = [:]
    @Published var lastMessage: String?

    init() {
        refresh()
    }

    func refresh() {
        states[.microphone] = microphoneState(
            AVCaptureDevice.authorizationStatus(for: .audio)
        )
        states[.accessibility] = AXIsProcessTrusted()
            ? .granted
            : .notDetermined
        states[.screenRecording] = CGPreflightScreenCaptureAccess()
            ? .granted
            : .notDetermined
        states[.speechRecognition] = speechState(
            SFSpeechRecognizer.authorizationStatus()
        )
        states[.automation] = .notDetermined
    }

    func request(_ kind: PermissionKind) {
        switch kind {
        case .microphone:
            AVCaptureDevice.requestAccess(for: .audio) { [weak self] _ in
                Task { @MainActor in
                    self?.refresh()
                }
            }
        case .accessibility:
            let options = [
                kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true
            ] as CFDictionary
            _ = AXIsProcessTrustedWithOptions(options)
            refresh()
        case .screenRecording:
            _ = CGRequestScreenCaptureAccess()
            refresh()
            lastMessage = "如刚完成授权，请重新启动 DaSheng 后再检测。"
        case .speechRecognition:
            SFSpeechRecognizer.requestAuthorization { [weak self] _ in
                Task { @MainActor in
                    self?.refresh()
                }
            }
        case .automation:
            openSettings(kind)
        }
    }

    func openSettings(_ kind: PermissionKind) {
        guard let url = kind.settingsURL else {
            return
        }
        NSWorkspace.shared.open(url)
    }

    private func microphoneState(
        _ status: AVAuthorizationStatus
    ) -> PermissionState {
        switch status {
        case .authorized:
            return .granted
        case .denied:
            return .denied
        case .restricted:
            return .restricted
        case .notDetermined:
            return .notDetermined
        @unknown default:
            return .unavailable
        }
    }

    private func speechState(
        _ status: SFSpeechRecognizerAuthorizationStatus
    ) -> PermissionState {
        switch status {
        case .authorized:
            return .granted
        case .denied:
            return .denied
        case .restricted:
            return .restricted
        case .notDetermined:
            return .notDetermined
        @unknown default:
            return .unavailable
        }
    }
}
