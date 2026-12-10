import SwiftUI
import WebKit

enum HUDOrbPhase: Equatable {
    case idle
    case listening
    case recognizing
    case thinking
    case speaking
    case error
    case paused
    case permissionNeeded

    static func resolve(status: AgentStatus, isTranscribing: Bool) -> Self {
        switch status {
        case .idle:
            return .idle
        case .listening:
            return .listening
        case .thinking:
            // 转写是思考中的显示细分，不能覆盖较新的暂停、空闲等状态。
            return isTranscribing ? .recognizing : .thinking
        case .speaking:
            return .speaking
        case .error:
            return .error
        case .paused:
            return .paused
        case .permissionNeeded:
            return .permissionNeeded
        }
    }

    var settingsKey: String {
        switch self {
        case .idle, .paused, .permissionNeeded:
            return "idle"
        case .listening:
            return "listening"
        case .recognizing, .thinking:
            return "thinking"
        case .speaking:
            return "speaking"
        case .error:
            return "idle"
        }
    }

    var webState: String {
        switch self {
        case .idle, .error, .paused, .permissionNeeded:
            return "idle"
        case .listening:
            return "listening"
        case .recognizing, .thinking:
            return "thinking"
        case .speaking:
            return "speaking"
        }
    }

    func title(language: AppLanguage) -> String {
        if language == .english {
            switch self {
            case .idle:
                return "Idle"
            case .listening:
                return "Listening"
            case .recognizing:
                return "Recognizing"
            case .thinking:
                return "Thinking"
            case .speaking:
                return "Speaking"
            case .error:
                return "Error"
            case .paused:
                return "Microphone paused"
            case .permissionNeeded:
                return "Permission needed"
            }
        }
        switch self {
        case .idle:
            return "空闲"
        case .listening:
            return "正在聆听"
        case .recognizing:
            return "正在识别"
        case .thinking:
            return "思考中"
        case .speaking:
            return "正在回答"
        case .error:
            return "发生错误"
        case .paused:
            return "麦克风已暂停"
        case .permissionNeeded:
            return "需要权限"
        }
    }

    func prompt(language: AppLanguage) -> String {
        if language == .english {
            switch self {
            case .idle:
                return "Click the orb to start speaking"
            case .listening:
                return "Listening to your voice"
            case .recognizing:
                return "Recognizing speech"
            case .thinking:
                return "Working on your request"
            case .speaking:
                return "Responding now"
            case .error:
                return "Check the message below"
            case .paused:
                return "Check the microphone pause notice"
            case .permissionNeeded:
                return "Check permission settings"
            }
        }
        switch self {
        case .idle:
            return "点击球体开始说话"
        case .listening:
            return "正在听取你的声音"
        case .recognizing:
            return "正在识别语音"
        case .thinking:
            return "正在处理你的请求"
        case .speaking:
            return "正在为你回答"
        case .error:
            return "请查看下方提示"
        case .paused:
            return "请查看麦克风暂停提示"
        case .permissionNeeded:
            return "请检查权限设置"
        }
    }
}

enum HUDOrbPresentation {
    static let webGLScaleMultiplier = 1.0
}

struct HUDOrbView: View {
    let phase: HUDOrbPhase
    let audioLevel: Double
    let audioBass: Double
    let audioMid: Double
    let audioHigh: Double
    let isHovered: Bool
    let settings: HUDOrbSettings

    init(
        phase: HUDOrbPhase,
        audioLevel: Double,
        audioBass: Double,
        audioMid: Double,
        audioHigh: Double,
        isHovered: Bool,
        settings: HUDOrbSettings = .bundled
    ) {
        self.phase = phase
        self.audioLevel = audioLevel
        self.audioBass = audioBass
        self.audioMid = audioMid
        self.audioHigh = audioHigh
        self.isHovered = isHovered
        self.settings = settings
    }

    var body: some View {
        HUDOrbWebView(
            phase: phase,
            audioLevel: audioLevel,
            audioBass: audioBass,
            audioMid: audioMid,
            audioHigh: audioHigh,
            isHovered: isHovered,
            settings: settings
        )
    }
}

private struct HUDOrbWebView: NSViewRepresentable {
    let phase: HUDOrbPhase
    let audioLevel: Double
    let audioBass: Double
    let audioMid: Double
    let audioHigh: Double
    let isHovered: Bool
    let settings: HUDOrbSettings

    func makeCoordinator() -> Coordinator {
        Coordinator(
            phase: phase,
            audioLevel: audioLevel,
            audioBass: audioBass,
            audioMid: audioMid,
            audioHigh: audioHigh,
            isHovered: isHovered,
            settings: settings
        )
    }

    func makeNSView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .nonPersistent()
        configuration.defaultWebpagePreferences.allowsContentJavaScript = true
        let webView = WKWebView(frame: .zero, configuration: configuration)
        webView.navigationDelegate = context.coordinator
        webView.setValue(false, forKey: "drawsBackground")
        webView.enclosingScrollView?.drawsBackground = false
        webView.enclosingScrollView?.hasVerticalScroller = false
        webView.enclosingScrollView?.hasHorizontalScroller = false
        webView.allowsBackForwardNavigationGestures = false

        guard let url = Self.resourceURL() else {
            assertionFailure("找不到 HUDOrbWebView.html")
            return webView
        }
        context.coordinator.webView = webView
        webView.loadFileURL(
            url,
            allowingReadAccessTo: url.deletingLastPathComponent()
        )
        return webView
    }

    func updateNSView(_ webView: WKWebView, context: Context) {
        context.coordinator.update(
            phase: phase,
            audioLevel: audioLevel,
            audioBass: audioBass,
            audioMid: audioMid,
            audioHigh: audioHigh,
            isHovered: isHovered,
            settings: settings,
            webView: webView
        )
    }

    private static func resourceURL() -> URL? {
        let sourceResource = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .appendingPathComponent("../../Resources/HUDOrbWebView.html")
            .standardizedFileURL
        let candidates = [
            Bundle.main.url(
                forResource: "HUDOrbWebView",
                withExtension: "html"
            ),
            sourceResource,
        ].compactMap { $0 }
        return candidates.first {
            FileManager.default.fileExists(atPath: $0.path)
        }
    }

    @MainActor
    final class Coordinator: NSObject, WKNavigationDelegate {
        weak var webView: WKWebView?

        private var phase: HUDOrbPhase
        private var audioLevel: Double
        private var audioBass: Double
        private var audioMid: Double
        private var audioHigh: Double
        private var isHovered: Bool
        private var settings: HUDOrbSettings
        private var didFinishLoading = false
        private var configApplied = false
        private var pendingApplyTask: Task<Void, Never>?

        init(
            phase: HUDOrbPhase,
            audioLevel: Double,
            audioBass: Double,
            audioMid: Double,
            audioHigh: Double,
            isHovered: Bool,
            settings: HUDOrbSettings
        ) {
            self.phase = phase
            self.audioLevel = audioLevel
            self.audioBass = audioBass
            self.audioMid = audioMid
            self.audioHigh = audioHigh
            self.isHovered = isHovered
            self.settings = settings
        }

        func webView(
            _ webView: WKWebView,
            didFinish navigation: WKNavigation?
        ) {
            didFinishLoading = true
            applyScene()
        }

        func update(
            phase: HUDOrbPhase,
            audioLevel: Double,
            audioBass: Double,
            audioMid: Double,
            audioHigh: Double,
            isHovered: Bool,
            settings: HUDOrbSettings,
            webView: WKWebView
        ) {
            self.phase = phase
            self.audioLevel = audioLevel
            self.audioBass = audioBass
            self.audioMid = audioMid
            self.audioHigh = audioHigh
            self.isHovered = isHovered
            self.settings = settings
            self.webView = webView
            applyScene()
        }

        private func applyScene() {
            guard didFinishLoading, let webView else {
                return
            }
            guard let script = makeScript() else {
                return
            }
            webView.evaluateJavaScript(script) { [weak self] result, _ in
                guard let self else {
                    return
                }
                if result as? Bool == true {
                    self.configApplied = true
                    return
                }
                self.pendingApplyTask?.cancel()
                self.pendingApplyTask = Task { [weak self] in
                    try? await Task.sleep(for: .milliseconds(80))
                    guard !Task.isCancelled else {
                        return
                    }
                    self?.applyScene()
                }
            }
        }

        private func makeScript() -> String? {
            let encoder = JSONEncoder()
            guard
                let orbData = try? encoder.encode(settings.orb),
                let gpuData = try? encoder.encode(settings.gpuParty),
                let cameraData = try? encoder.encode(settings.camera),
                let orbJSON = String(data: orbData, encoding: .utf8),
                let gpuJSON = String(data: gpuData, encoding: .utf8),
                let cameraJSON = String(data: cameraData, encoding: .utf8)
            else {
                return nil
            }
            let audio = min(1, max(0, audioLevel))
            let bass = min(1, max(0, audioBass))
            let mid = min(1, max(0, audioMid))
            let high = min(1, max(0, audioHigh))
            let configStem = configApplied
                ? ""
                : """
                  orb.transparent = true;
                  orb.backgroundAlpha = 0;
                  orb.quality = "medium";
                  orb.pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
                  orb.scale *= \(HUDOrbPresentation.webGLScaleMultiplier);
                  orb.enableOrbitControls = false;
                  orb.gpuPartyStatePresets = gpu;
                  renderer.setConfig(orb);
                  window.__hudConfigApplied = true;
                  """
            return """
            (() => {
              const renderer = window.__zaiaOrb;
              if (!renderer) { return false; }
              const orb = \(orbJSON);
              const gpu = \(gpuJSON);
              const cameras = \(cameraJSON);
              \(configStem)
              renderer.setState("\(phase.webState)");
              renderer.setAudioLevel(\(audio));
              renderer.setAudioSpectrum?.(\(bass), \(mid), \(high));
              renderer.setCameraPosition(
                cameras["\(phase.settingsKey)"] || cameras.idle
              );
              const canvas = document.querySelector(".orb-stage canvas");
              if (canvas) {
                canvas.style.filter = "\(phase == .error
                    ? "sepia(.35) saturate(.7) brightness(.78)"
                    : isHovered ? "brightness(1.08)" : "")";
                canvas.style.opacity = "1";
              }
              return true;
            })();
            """
        }
    }
}
