import AppKit
import Combine
import Darwin
import Foundation

@MainActor
final class EngineClient: ObservableObject {
    @Published var status: AgentStatus = .idle {
        didSet { refreshThinkingFeedback() }
    }
    @Published var engineReady = false
    @Published var transcript = ""
    @Published var reply = ""
    @Published private var notice: EngineNotice?
    var errorMessage: String? {
        get { notice?.primary }
        set { notice = newValue.map { EngineNotice(primary: $0) } }
    }

    func visibleErrorMessage(language: AppLanguage) -> String? {
        guard let notice else { return nil }
        return language == .english ? notice.english ?? notice.primary : notice.primary
    }
    @Published private(set) var globalHotKeyUnavailable = false

    func updateGlobalHotKeyRegistration(succeeded: Bool) {
        globalHotKeyUnavailable = !succeeded
    }

    func globalHotKeyNotice(language: AppLanguage) -> String? {
        guard globalHotKeyUnavailable else { return nil }
        return language == .english
            ? "Option+Space isn’t available. Choose Start speaking from the DaSheng menu, or click the HUD orb."
            : "无法启用 Option+Space。请从菜单栏大圣菜单选择「开始说话」，或点击 HUD 球。"
    }

    @Published var microphoneActive = false
    @Published var isMuted = false
    @Published var autoHideDuringScreenShare = true
    @Published var actions: [HUDAction] = []
    @Published var confirmation: ConfirmationState? {
        didSet {
            if let confirmation, oldValue != confirmation {
                scheduleConfirmationTimeout(for: confirmation)
            }
            refreshThinkingFeedback()
        }
    }
    @Published private(set) var hudUndoToken: String?
    var undoAvailable: Bool { hudUndoToken != nil }
    @Published var volume: Double = 50
    @Published var speechRate: Double = 1.0
    @Published var audioLevel: Double = 0
    @Published var audioBass: Double = 0
    @Published var audioMid: Double = 0
    @Published var audioHigh: Double = 0
    @Published var isTranscribing = false {
        didSet { refreshThinkingFeedback() }
    }
    @Published var thinkingFeedbackVisible = false
    @Published var historyRetention: HistoryRetention
    @Published var historyRetentionDays: Int
    @Published var privacyUsage = PrivacyUsageStats.empty
    @Published private(set) var privacyHistoryClearResult: PrivacyClearOutcome?
    @Published private(set) var privacyUsageClearResult: PrivacyClearOutcome?
    private var privacyClearRequestID: String?
    @Published var cloudConsentEnabled: Bool
    @Published private(set) var asrMode = ASRMode.offline
    @Published private(set) var asrModel = ""
    @Published private(set) var asrStatus: String?
    @Published private(set) var asrTesting = false
    @Published private(set) var asrModels: [String] = []
    @Published private(set) var asrDiscovering = false
    @Published private(set) var asrSavedEndpoint = ""
    private var asrCatalogID: String?
    private var asrDraftConnection: ASRConnection?
    private var asrProfile = ""
    private var asrRestoredProfile = ""
    private var asrPendingProfile: String?
    @Published private(set) var semanticEnabled = false
    @Published private(set) var semanticModel = ""
    @Published private(set) var semanticEndpoint = ""
    @Published private(set) var semanticThinking = false
    @Published private(set) var semanticThinkingControl = SemanticThinkingControl.providerDefault
    @Published private(set) var semanticStatus: String?
    @Published private(set) var semanticModels: [String] = []
    @Published private(set) var semanticDiscovering = false
    @Published private(set) var semanticTesting = false
    @Published private(set) var semanticRevoking = false
    var semanticCatalogChoice: CloudModelCatalogChoice? {
        guard engineReady, let semanticCatalogID, !semanticModels.isEmpty else { return nil }
        return CloudModelCatalogChoice(id: semanticCatalogID, models: semanticModels)
    }
    private enum SemanticConsentKind { case withdraw, switchConnection }
    private var semanticConsentRequest: (kind: SemanticConsentKind, id: String)?
    private var semanticConsentTimeout: Task<Void, Never>?
    private var semanticProfile = ""
    private var semanticPendingProfile: String?
    private var semanticRestoredProfile = ""
    private var semanticCatalogID: String?
    private var semanticDraft: ASRConnection?
    private let semanticCredentialStore: SemanticCredentialStore
    private let semanticConsentAckTimeout: Double
    private static let semanticConsentKey = "DaSheng.semanticConsent.v1.profile"
    let historyStore: HistoryStore

    private var process: Process?
    private var processExitSignal: DispatchSemaphore?
    private var inputPipe: Pipe?
    private var outputPipe: Pipe?
    private var errorPipe: Pipe?
    private var outputBuffer = Data()
    private var errorBuffer = Data()
    private var shouldStop = false
    private var systemPauseObservers: [NSObjectProtocol] = []
    static let systemPauseNotifications: [Notification.Name] = [
        NSWorkspace.willSleepNotification,
        NSWorkspace.screensDidSleepNotification,
        NSWorkspace.sessionDidResignActiveNotification,
    ]
    private var confirmationTimeoutTask: Task<Void, Never>?
    private var activeConfirmationToken: String?
    private var activeConfirmationIndex: Int?
    private var currentIntent = "未识别"
    private var currentTranscript = ""
    private var undoHideTask: Task<Void, Never>?
    private var hudUndoDeadlineNS: UInt64?
    private let hudUndoUptimeNS: () -> UInt64?
    private var thinkingFeedbackTask: Task<Void, Never>?
    private var thinkingFeedbackEligible = false
    private let thinkingFeedbackDelaySeconds: Double
    private let waitForThinkingFeedback: @MainActor (Double) async throws -> Void
    private static let cloudConsentKey = "DaSheng.cloudConsentEnabled"

    @MainActor
    init(
        thinkingFeedbackDelaySeconds: Double = 3,
        historyStore: HistoryStore? = nil,
        semanticCredentialStore: SemanticCredentialStore = .keychain,
        semanticConsentAckTimeout: Double = 2,
        hudUndoUptimeNS: @escaping () -> UInt64? = EngineClient.systemHUDUndoUptimeNS,
        waitForThinkingFeedback: @escaping @MainActor (Double) async throws -> Void = {
            try await Task.sleep(for: .seconds($0))
        }
    ) {
        self.hudUndoUptimeNS = hudUndoUptimeNS
        self.semanticCredentialStore = semanticCredentialStore
        self.semanticConsentAckTimeout = max(0.05, semanticConsentAckTimeout)
        self.waitForThinkingFeedback = waitForThinkingFeedback
        self.thinkingFeedbackDelaySeconds = max(
            0,
            thinkingFeedbackDelaySeconds
        )
        let resolvedHistoryStore = historyStore ?? HistoryStore()
        self.historyStore = resolvedHistoryStore
        historyRetention = resolvedHistoryStore.retention
        historyRetentionDays = resolvedHistoryStore.retentionDays
        cloudConsentEnabled = UserDefaults.standard.bool(
            forKey: Self.cloudConsentKey
        )
    }

    func start(launch: EngineLaunch? = EngineLocator.resolve()) {
        guard process == nil else {
            return
        }
        guard let launch else {
            status = .error
            errorMessage = "找不到 Python engine。开发模式请在项目根目录运行，或设置 DASHENG_ENGINE_EXECUTABLE。"
            return
        }

        let process = Process()
        let exited = DispatchSemaphore(value: 0)
        let inputPipe = Pipe()
        // 修改授权时，旧引擎先关闭管道应返回可处理的 EPIPE，而不是给 App 发 SIGPIPE。
        _ = fcntl(inputPipe.fileHandleForWriting.fileDescriptor, F_SETNOSIGPIPE, 1)
        let outputPipe = Pipe()
        let errorPipe = Pipe()
        process.executableURL = launch.executable
        process.arguments = launch.arguments
        process.currentDirectoryURL = launch.workingDirectory
        process.standardInput = inputPipe
        process.standardOutput = outputPipe
        process.standardError = errorPipe

        var environment = ProcessInfo.processInfo.environment
        if let resourceRoot = launch.resourceRoot?.path {
            environment["DASHENG_RESOURCE_ROOT"] = resourceRoot
        }
        process.environment = environment

        outputPipe.fileHandleForReading.readabilityHandler = { [weak self, weak process] handle in
            let data = handle.availableData
            guard !data.isEmpty else {
                return
            }
            Task { @MainActor in
                guard let self, let process, self.process === process, !self.shouldStop else { return }
                self.consumeOutput(data)
            }
        }
        errorPipe.fileHandleForReading.readabilityHandler = { [weak self, weak process] handle in
            let data = handle.availableData
            guard !data.isEmpty else {
                return
            }
            Task { @MainActor in
                guard let self, let process, self.process === process, !self.shouldStop else { return }
                self.consumeError(data)
            }
        }
        process.terminationHandler = { [weak self] terminated in
            exited.signal()
            Task { @MainActor in
                self?.handleTermination(terminated)
            }
        }

        do {
            try process.run()
        } catch {
            status = .error
            errorMessage = "无法启动语音引擎：\(error.localizedDescription)"
            return
        }

        self.process = process
        self.processExitSignal = exited
        self.inputPipe = inputPipe
        self.outputPipe = outputPipe
        self.errorPipe = errorPipe
        shouldStop = false
        status = .thinking
        errorMessage = nil
        installSystemPauseObservers(for: process)
    }

    private func installSystemPauseObservers(for monitoredProcess: Process) {
        let center = NSWorkspace.shared.notificationCenter
        systemPauseObservers = Self.systemPauseNotifications.map { name in
            center.addObserver(forName: name, object: nil, queue: .main) { [weak self, weak monitoredProcess] _ in
                Task { @MainActor in
                    guard let self, let monitoredProcess, self.process === monitoredProcess else { return }
                    self.send(type: "system_suspend")
                }
            }
        }
    }

    private func removeSystemPauseObservers() {
        let center = NSWorkspace.shared.notificationCenter
        systemPauseObservers.forEach { center.removeObserver($0) }
        systemPauseObservers.removeAll()
    }

    private func clearEngineTransport() {
        outputPipe?.fileHandleForReading.readabilityHandler = nil
        errorPipe?.fileHandleForReading.readabilityHandler = nil
        inputPipe = nil
        outputPipe = nil
        errorPipe = nil
        processExitSignal = nil
        outputBuffer.removeAll()
        errorBuffer.removeAll()
    }

    func stop(shutdownGrace: TimeInterval = 5, terminationGrace: TimeInterval = 0.5,
              requestShutdown: Bool = true) {
        shouldStop = true
        removeSystemPauseObservers()
        if let stopping = process, stopping.isRunning, let exited = processExitSignal {
            if requestShutdown { send(EngineCommand(type: "shutdown"), checkedWrite: true) }
            try? inputPipe?.fileHandleForWriting.close()
            inputPipe = nil
            // 先让引擎有机会完成临时文件清理；继续消耗输出，避免子进程写满管道等待。
            if exited.wait(timeout: .now() + shutdownGrace) == .timedOut, stopping.isRunning {
                stopping.terminate()
                _ = exited.wait(timeout: .now() + terminationGrace)
            }
        }
        let stillRunning = process?.isRunning == true
        if !stillRunning {
            process = nil
            clearEngineTransport()
            microphoneActive = false
        }
        // 旧引擎未退出时，不能把最后已知的录音状态显示为停止。
        privacyClearRequestID = nil
        engineReady = false
        audioLevel = 0
        audioBass = 0
        audioMid = 0
        audioHigh = 0
        isTranscribing = false
        asrTesting = false
        invalidateSemanticCatalog(notifyEngine: false)
        semanticTesting = false
        semanticEnabled = false
        semanticRevoking = false
        clearSemanticConsentRequest()
        status = stillRunning ? .error : .idle
        if stillRunning {
            errorMessage = "语音引擎还未退出，请稍后重试；未启动第二个引擎"
        }
        undoHideTask?.cancel()
        thinkingFeedbackTask?.cancel()
    }

    func restart() {
        stop()
        start()
    }

    func startRecording() {
        errorMessage = nil
        send(type: "start_recording")
    }

    func stopRecording() {
        send(type: "stop_recording")
    }

    func abort() {
        clearConfirmationTimeout()
        confirmation = nil
        cancelUnstartedActions()
        send(type: "abort")
        audioLevel = 0
        audioBass = 0
        audioMid = 0
        audioHigh = 0
        isTranscribing = false
        status = .idle
    }

    func submit(_ text: String) {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            return
        }
        send(type: "submit_text", text: trimmed)
    }

    func toggleMute() {
        isMuted.toggle()
        send(type: "set_muted", value: isMuted)
    }

    func toggleAutoHideDuringScreenShare() {
        autoHideDuringScreenShare.toggle()
    }

    func pauseMicrophone(seconds: Int?) {
        send(type: "pause_microphone", seconds: seconds)
        status = .paused
    }

    func resumeMicrophone() {
        send(type: "resume_microphone")
    }

    func requestPermissionStatus() {
        send(type: "request_permission_status")
    }

    func requestAudioState() {
        send(type: "get_audio_state")
    }

    func requestPrivacyStats() {
        send(type: "get_privacy_stats")
    }

    func clearPrivacyData(sendUsageClear: ((EngineCommand) -> Bool)? = nil) {
        historyStore.clear()
        privacyHistoryClearResult = historyStore.hasDeletionError ? .failed : .cleared

        let command = EngineCommand(type: "clear_privacy_usage")
        privacyClearRequestID = command.id
        privacyUsageClearResult = .unconfirmed
        let delivered = sendUsageClear?(command) ?? send(command, checkedWrite: true)
        if !delivered {
            privacyClearRequestID = nil
            privacyUsageClearResult = .notSent
        }
    }

    func setVolume(_ value: Double) {
        let clamped = min(100, max(0, Int(value.rounded())))
        volume = Double(clamped)
        send(type: "set_volume", volume: clamped)
    }

    func setSpeechRate(_ value: Double) {
        let clamped = min(1.6, max(0.8, value))
        speechRate = clamped
        send(type: "set_speech_rate", rate: clamped)
    }

    func setHistoryRetention(_ value: HistoryRetention) {
        historyRetention = value
        historyStore.setRetention(value)
    }

    func setHistoryRetentionDays(_ value: Int) {
        historyStore.setRetentionDays(value)
        historyRetentionDays = historyStore.retentionDays
    }

    func setCloudConsent(_ value: Bool) {
        cloudConsentEnabled = value
        UserDefaults.standard.set(value, forKey: Self.cloudConsentKey)
        send(type: "set_cloud_consent", value: value)
    }

    func answerConfirmation(
        index: Int,
        token: String,
        confirmed: Bool,
        sendCommand: ((EngineCommand) -> Void)? = nil
    ) {
        // 按钮持有渲染时的目标，不用晚到点击批准当时未展示的新卡。
        guard !token.isEmpty, let current = confirmation,
              current.index == index, current.token == token,
              current.expiresAt > Date() else { return }
        let command = EngineCommand(
            type: confirmed ? "confirm_execution" : "cancel_confirmation", index: index, token: token
        )
        if let sendCommand {
            sendCommand(command)
        } else {
            send(command)
        }
        clearConfirmationTimeout()
        confirmation = nil
    }

    private func scheduleConfirmationTimeout(for current: ConfirmationState) {
        confirmationTimeoutTask?.cancel()
        activeConfirmationToken = current.token
        activeConfirmationIndex = current.index
        let delay = max(0, current.expiresAt.timeIntervalSinceNow)
        let nanoseconds = UInt64(delay * 1_000_000_000)
        confirmationTimeoutTask = Task { [weak self] in
            try? await Task.sleep(nanoseconds: nanoseconds)
            guard !Task.isCancelled,
                  let self,
                  self.activeConfirmationToken == current.token else {
                return
            }
            self.expireConfirmation(current)
        }
    }

    private func expireConfirmation(_ current: ConfirmationState) {
        guard activeConfirmationToken == current.token else {
            return
        }
        send(type: "expire_confirmation", token: current.token)
        errorMessage = current.isAppAlias
            ? "确认超时，没有打开或记住应用。" : "确认超时，待执行步骤已自动取消"
        clearConfirmationTimeout()
        confirmation = nil
    }

    private func clearConfirmationTimeout() {
        confirmationTimeoutTask?.cancel()
        confirmationTimeoutTask = nil
        activeConfirmationToken = nil
        activeConfirmationIndex = nil
    }

    private func cancelUnstartedActions() {
        actions = actions.map { action in
            guard ["pending", "waiting_confirmation"].contains(action.status) else {
                return action
            }
            var cancelled = action
            cancelled.status = "cancelled"
            cancelled.message = "已取消，未执行"
            return cancelled
        }
    }

    private func clearPendingControls() {
        clearConfirmationTimeout()
        confirmation = nil
        cancelUnstartedActions()
        clearHUDUndo()
    }

    nonisolated static func systemHUDUndoUptimeNS() -> UInt64? {
        // 与 Python time.clock_gettime_ns(time.CLOCK_UPTIME_RAW) 相同的 Darwin 时钟。
        let now = clock_gettime_nsec_np(CLOCK_UPTIME_RAW)
        return now == 0 ? nil : now
    }

    func hudUndoRemainingNS(until deadlineNS: UInt64?) -> UInt64? {
        guard let deadlineNS else { return 5_000_000_000 } // 旧引擎没有绝对截止。
        guard let now = hudUndoUptimeNS(), now < deadlineNS else { return nil }
        return deadlineNS - now
    }

    private func clearHUDUndo() {
        undoHideTask?.cancel()
        hudUndoDeadlineNS = nil
        hudUndoToken = nil
    }

    func undoLast(token: String) {
        guard hudUndoToken == token else { return }
        let eligible = hudUndoRemainingNS(until: hudUndoDeadlineNS) != nil
        clearHUDUndo()
        if eligible { send(type: "undo_execution", token: token) }
    }

    func rerun(_ transcript: String) {
        clearConfirmationTimeout()
        actions = []
        confirmation = nil
        clearHUDUndo()
        send(type: "rerun_text", text: transcript)
    }

    func invalidateASRCatalog() {
        let catalog = asrCatalogID
        asrCatalogID = nil
        asrDraftConnection = nil
        asrModels = []
        asrDiscovering = false
        if let catalog {
            send(type: "discard_asr_catalog", token: catalog)
        }
    }

    func restoreASRConnectionIfNeeded() {
        guard engineReady, !asrProfile.isEmpty, asrRestoredProfile != asrProfile else { return }
        asrRestoredProfile = asrProfile
        guard let saved = ASRConnectionStore.read(asrProfile) else {
            asrStatus = "keychain"
            return
        }
        asrSavedEndpoint = saved.endpoint
        send(EngineCommand(type: "restore_asr_connection", token: asrProfile,
                           endpoint: saved.endpoint, apiKey: saved.apiKey))
    }

    private func legacyASRConnection() -> ASRConnection? {
        let launch = EngineLocator.resolve()
        return LegacyASRConnection.envFile(
            environment: ProcessInfo.processInfo.environment,
            home: FileManager.default.homeDirectoryForCurrentUser,
            project: launch?.workingDirectory,
            packaged: launch?.resourceRoot != nil
        ).flatMap(LegacyASRConnection.read)
    }

    func suggestedASREndpoint() -> String {
        if !asrProfile.isEmpty { return asrSavedEndpoint }
        return legacyASRConnection()?.endpoint ?? ""
    }

    private func resolveASRConnection(endpoint: String, key: String) -> ASRConnection? {
        let address = endpoint.trimmingCharacters(in: .whitespacesAndNewlines)
        let explicitKey = key.trimmingCharacters(in: .whitespacesAndNewlines)
        let saved = explicitKey.isEmpty && !asrProfile.isEmpty ? ASRConnectionStore.read(asrProfile) : nil
        return LegacyASRConnection.resolve(endpoint: address, explicitKey: explicitKey, saved: saved) {
            self.asrProfile.isEmpty ? self.legacyASRConnection() : nil
        }
    }

    func discoverASR(endpoint: String, key: String) {
        guard engineReady, !asrTesting, !asrDiscovering else { return }
        invalidateASRCatalog()
        guard let connection = resolveASRConnection(endpoint: endpoint, key: key) else {
            asrStatus = endpoint.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                ? "invalid_base_url" : "invalid_api_key"
            return
        }
        let command = EngineCommand(type: "discover_asr_models", endpoint: connection.endpoint, apiKey: connection.apiKey)
        asrCatalogID = command.id
        asrDraftConnection = connection
        asrDiscovering = true
        asrStatus = "listing"
        send(command)
    }

    func configureASR(mode: ASRMode, model: String) {
        guard engineReady, !asrTesting || mode == .offline else { return }
        if mode == .offline {
            invalidateASRCatalog()
            send(type: "configure_asr", text: mode.rawValue, token: asrModel)
            return
        }
        guard !asrDiscovering, let draft = asrDraftConnection, let catalog = asrCatalogID,
              !model.isEmpty, asrModels.contains(model) else { return }
        let profile = UUID().uuidString
        guard ASRConnectionStore.save(draft, profile: profile) else {
            asrStatus = "keychain"
            return
        }
        asrPendingProfile = profile
        asrTesting = true
        send(EngineCommand(type: "configure_asr", text: mode.rawValue, token: model,
                           profile: profile, catalog: catalog))
    }

    func invalidateSemanticCatalog(notifyEngine: Bool = true) {
        let id = semanticCatalogID
        semanticCatalogID = nil
        semanticModels = []
        semanticDraft = nil
        semanticDiscovering = false
        if semanticStatus == "listed" || semanticStatus == "listing" { semanticStatus = nil }
        if notifyEngine, let id {
            send(EngineCommand(type: "discard_semantic_catalog", token: id), checkedWrite: true)
        }
    }

    func discoverSemantic(endpoint: String, key: String) {
        guard engineReady, !semanticTesting, !semanticDiscovering, !semanticRevoking else { return }
        invalidateSemanticCatalog()
        let saved = semanticProfile.isEmpty || !key.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            ? nil : semanticCredentialStore.read(semanticProfile)
        guard let draft = SemanticConnectionDraft.resolve(endpoint: endpoint, explicitKey: key, saved: saved) else {
            semanticStatus = endpoint.isEmpty ? "invalid_base_url" : "invalid_api_key"
            return
        }
        let command = EngineCommand(type: "discover_semantic_models", endpoint: draft.endpoint, apiKey: draft.apiKey)
        semanticCatalogID = command.id
        semanticDraft = draft
        semanticDiscovering = true
        semanticStatus = "listing"
        if !send(command, checkedWrite: true) {
            invalidateSemanticCatalog()
            semanticStatus = "unavailable"
        }
    }

    func configureSemantic(model: String, thinking: Bool, control: SemanticThinkingControl,
                           consent: Bool, noTraining: Bool) {
        guard engineReady, !semanticTesting, !semanticDiscovering, !semanticRevoking, consent, noTraining,
              thinking || control.supportsDisabling, semanticModels.contains(model),
              let draft = semanticDraft, let catalog = semanticCatalogID else { return }
        let profile = UUID().uuidString
        guard semanticCredentialStore.save(draft, profile) else {
            semanticStatus = "keychain"
            return
        }
        UserDefaults.standard.removeObject(forKey: Self.semanticConsentKey)
        semanticPendingProfile = profile
        semanticTesting = true
        semanticStatus = "switching"
        let request = EngineCommand(type: "configure_semantic", value: true, token: model,
                                    profile: profile, catalog: catalog, thinking: thinking,
                                    thinkingControl: control.rawValue, consent: consent, noTraining: noTraining)
        beginSemanticConsentRequest(request, kind: .switchConnection)
    }

    private func clearSemanticConsentRequest() {
        semanticConsentRequest = nil
        semanticConsentTimeout?.cancel()
        semanticConsentTimeout = nil
    }

    private func beginSemanticConsentRequest(_ command: EngineCommand, kind: SemanticConsentKind) {
        clearSemanticConsentRequest()
        semanticConsentRequest = (kind, command.id)
        // 先建立时限；实际写入只尝试一次且不阻塞。旧引擎证实退权和样句结果分开。
        semanticConsentTimeout = Task { @MainActor [weak self] in
            guard let self else { return }
            do { try await Task.sleep(for: .seconds(self.semanticConsentAckTimeout)) } catch { return }
            guard self.semanticConsentRequest?.id == command.id else { return }
            self.isolateAfterSemanticIPCFailure()
        }
        guard let inputPipe,
              Self.writeSemanticControlFrame(command, to: inputPipe.fileHandleForWriting) else {
            isolateAfterSemanticIPCFailure()
            return
        }
    }

    private func isolateAfterSemanticIPCFailure() {
        let pending = semanticPendingProfile
        semanticPendingProfile = nil
        // 没有收到撤权确认时先封闭旧引擎，不等待钥匙串清理，也不自动恢复被撤回的同意。
        stop(shutdownGrace: 0, terminationGrace: 0.5, requestShutdown: false)
        semanticStatus = process?.isRunning == true
            ? "semantic_revocation_unverified" : "engine_stopped_after_semantic_ipc_failure"
        if let pending { semanticCredentialStore.remove(pending) }
    }

    func disableSemantic() {
        UserDefaults.standard.removeObject(forKey: Self.semanticConsentKey)
        semanticRestoredProfile = ""
        let pending = semanticPendingProfile
        semanticPendingProfile = nil
        invalidateSemanticCatalog(notifyEngine: false)
        let revoke = EngineCommand(type: "configure_semantic", value: false)
        semanticRevoking = true
        semanticStatus = "revoking"
        beginSemanticConsentRequest(revoke, kind: .withdraw)
        if let pending { semanticCredentialStore.remove(pending) }
    }

    private func handleSemanticSettings(_ event: EngineEvent) {
        if let request = semanticConsentRequest {
            guard request.kind == .withdraw, event.id == request.id,
                  event.value == "disabled" else { return }
            clearSemanticConsentRequest()
            semanticRevoking = false
            semanticEnabled = false
        }
        if let model = event.text { semanticModel = model }
        if let endpoint = event.endpoint { semanticEndpoint = endpoint }
        if let thinking = event.thinking { semanticThinking = thinking }
        if let control = event.thinkingControl.flatMap(SemanticThinkingControl.init(rawValue:)) {
            semanticThinkingControl = control
        }
        semanticTesting = event.active ?? false
        semanticStatus = event.code

        guard let profile = event.token else { return }
        defer { semanticProfile = profile }
        let requestedEnabled = event.value == "enabled"
        if let pending = semanticPendingProfile, !semanticTesting {
            semanticPendingProfile = nil
            if profile == pending && requestedEnabled && event.code == "applied" {
                UserDefaults.standard.set(profile, forKey: Self.semanticConsentKey)
                semanticRestoredProfile = profile
                semanticEnabled = true
                if !semanticProfile.isEmpty && semanticProfile != profile {
                    semanticCredentialStore.remove(semanticProfile)
                }
            } else {
                semanticCredentialStore.remove(pending)
                semanticEnabled = false
            }
            return
        }
        guard requestedEnabled, !profile.isEmpty,
              UserDefaults.standard.string(forKey: Self.semanticConsentKey) == profile else {
            semanticEnabled = false
            return
        }
        if event.code == "restored" {
            semanticEnabled = true
            return
        }
        if semanticRestoredProfile != profile {
            guard let saved = semanticCredentialStore.read(profile),
                  saved.endpoint == semanticEndpoint else {
                semanticEnabled = false
                semanticStatus = "keychain"
                return
            }
            semanticRestoredProfile = profile
            if !send(EngineCommand(type: "restore_semantic_connection", value: true,
                                   token: profile, endpoint: saved.endpoint, apiKey: saved.apiKey), checkedWrite: true) {
                semanticRestoredProfile = ""
                semanticStatus = "unavailable"
            }
        }
    }

    private func send(
        type: String,
        text: String? = nil,
        value: Bool? = nil,
        seconds: Int? = nil,
        volume: Int? = nil,
        rate: Double? = nil,
        index: Int? = nil,
        token: String? = nil
    ) {
        let command = EngineCommand(
            type: type,
            text: text,
            value: value,
            seconds: seconds,
            volume: volume,
            rate: rate,
            index: index,
            token: token
        )
        send(command)
    }

    static func writeSemanticControlFrame(_ command: EngineCommand, to writer: FileHandle) -> Bool {
        guard var frame = try? JSONEncoder().encode(command) else { return false }
        frame.append(0x0A)
        let fd = writer.fileDescriptor
        let flags = fcntl(fd, F_GETFL)
        guard flags >= 0, fcntl(fd, F_SETFL, flags | O_NONBLOCK) == 0 else { return false }
        // 所有写端调用都在 MainActor，旧 IPC 不会在此临时标志期间插入另一条写。
        let written = frame.withUnsafeBytes { Darwin.write(fd, $0.baseAddress, $0.count) }
        let restored = fcntl(fd, F_SETFL, flags) == 0
        return restored && written == frame.count
    }

    @discardableResult
    private func send(_ command: EngineCommand, checkedWrite: Bool = false) -> Bool {
        guard let inputPipe, var line = try? JSONEncoder().encode(command) else { return false }
        line.append(0x0A)
        if checkedWrite {
            do {
                try inputPipe.fileHandleForWriting.write(contentsOf: line)
            } catch {
                return false
            }
        } else {
            inputPipe.fileHandleForWriting.write(line)
        }
        return true
    }

    private func consumeOutput(_ data: Data) {
        outputBuffer.append(data)
        while let newline = outputBuffer.firstIndex(of: 0x0A) {
            let line = outputBuffer[..<newline]
            outputBuffer.removeSubrange(...newline)
            guard !line.isEmpty else {
                continue
            }
            do {
                let event = try JSONDecoder().decode(EngineEvent.self, from: Data(line))
                handle(event)
            } catch {
                errorMessage = "语音引擎事件格式错误"
            }
        }
    }

    private func consumeError(_ data: Data) {
        errorBuffer.append(data)
        while let newline = errorBuffer.firstIndex(of: 0x0A) {
            let line = errorBuffer[..<newline]
            errorBuffer.removeSubrange(...newline)
            if let text = String(data: Data(line), encoding: .utf8),
               !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errorMessage = text
            }
        }
    }

    func handle(_ event: EngineEvent) {
        switch event.type {
        case "engine_ready":
            asrRestoredProfile = ""
            invalidateASRCatalog()
            semanticEnabled = false
            semanticRestoredProfile = ""
            invalidateSemanticCatalog()
            engineReady = true
            status = .idle
            errorMessage = nil
            // 引擎重连后重放 App 的朗读选项；系统输出静音是另一个状态。
            send(type: "set_muted", value: isMuted)
            requestAudioState()
            requestPrivacyStats()
            send(type: "get_asr_settings")
            send(type: "get_semantic_settings")
            send(type: "set_cloud_consent", value: cloudConsentEnabled)
        case "state":
            if let raw = event.value, let next = AgentStatus(rawValue: raw) {
                status = next
                if next != .listening {
                    audioLevel = 0
                    audioBass = 0
                    audioMid = 0
                    audioHigh = 0
                }
            }
        case "recording":
            microphoneActive = event.active == true
            if event.active == true {
                transcript = ""
                reply = ""
                if event.continuesPlan != true {
                    actions = []
                }
                if event.continuesPlan == false {
                    clearConfirmationTimeout()
                }
                confirmation = nil
                status = .listening
            } else {
                audioLevel = 0
                audioBass = 0
                audioMid = 0
                audioHigh = 0
            }
        case "transcribing":
            isTranscribing = event.active == true
            if event.active == true {
                status = .thinking
            }
        case "audio_level":
            audioLevel = min(1, max(0, event.level ?? 0))
        case "audio_spectrum":
            audioBass = min(1, max(0, event.bass ?? 0))
            audioMid = min(1, max(0, event.mid ?? 0))
            audioHigh = min(1, max(0, event.high ?? 0))
        case "privacy_clear_result":
            guard let id = event.id, id == privacyClearRequestID,
                  let result = event.value.flatMap(PrivacyClearOutcome.init(rawValue:)),
                  [.cleared, .failed, .blocked].contains(result) else { break }
            privacyClearRequestID = nil
            privacyUsageClearResult = result
        case "privacy_stats":
            privacyUsage = PrivacyUsageStats(
                total: event.privacyTotal ?? 0,
                days: event.privacyDays ?? 7,
                categories: event.privacyCategories ?? [:],
                fileBytes: event.privacyBytes ?? 0,
                actionAuditBytes: event.privacyActionAuditBytes ?? 0,
                riskAuditBytes: event.privacyRiskAuditBytes ?? 0
            )
        case "transcript":
            let nextTranscript = event.text ?? ""
            transcript = nextTranscript
            if event.final != false {
                // 优先使用引擎的计划上下文；旧协议才按确认短语兼容。
                let continues = event.continuesPlan ?? isContinuationTranscript(nextTranscript)
                if !nextTranscript.isEmpty, !continues {
                    // 文本重跑不发 recording；只在已进入新一轮思考时清旧回复。
                    if event.continuesPlan == false, status == .thinking, !isTranscribing {
                        reply = ""
                    }
                    actions = []
                    confirmation = nil
                    clearConfirmationTimeout()
                }
                currentTranscript = nextTranscript
            }
        case "assistant_reply":
            reply = event.text ?? ""
        case "intent":
            currentIntent = event.intent?.intent ?? "未识别"
        case "plan":
            let previous = Dictionary(
                uniqueKeysWithValues: actions.map { ($0.id, $0) }
            )
            actions = (event.steps ?? []).map {
                let existing = previous[$0.index]
                return HUDAction(
                    id: $0.index,
                    description: $0.description,
                    risk: $0.risk,
                    status: existing?.status ?? "pending",
                    message: existing?.message
                )
            }
        case "plan_stopped":
            if let token = event.token, let activeConfirmationToken, token != activeConfirmationToken {
                break
            }
            clearConfirmationTimeout()
            confirmation = nil
            cancelUnstartedActions()
        case "action_started":
            if event.index == activeConfirmationIndex {
                clearConfirmationTimeout()
            }
            updateAction(
                index: event.index,
                description: event.description,
                risk: event.risk,
                status: "running",
                message: nil
            )
        case "action_finished":
            if let token = event.token, let activeConfirmationToken, token != activeConfirmationToken {
                break
            }
            updateAction(
                index: event.index,
                description: event.description,
                risk: event.risk,
                status: event.status ?? "failure",
                message: event.message
            )
        case "confirmation_required":
            if let index = event.index {
                if let position = actions.firstIndex(where: { $0.id == index }) {
                    actions[position].status = "waiting_confirmation"
                }
                confirmation = ConfirmationState(
                    index: index,
                    message: event.message ?? "高风险操作等待确认",
                    risk: event.risk ?? "R2",
                    token: event.token ?? "",
                    expiresAt: Date().addingTimeInterval(
                        max(0, event.timeoutSeconds ?? 30)
                    )
                )
            }
        case "app_alias_confirmation_closed":
            if let token = event.token, confirmation?.token == token {
                clearConfirmationTimeout()
                confirmation = nil
            }
        case "confirmation_expired":
            if let activeConfirmationToken, event.token != activeConfirmationToken {
                break
            }
            if activeConfirmationToken == event.token {
                clearConfirmationTimeout()
            }
            if confirmation?.token == event.token {
                confirmation = nil
            }
            errorMessage = event.message ?? "确认超时，待执行步骤已自动取消"
        case "confirmation_cancelled":
            if let activeConfirmationToken, event.token != activeConfirmationToken {
                break
            }
            if activeConfirmationToken == event.token {
                clearConfirmationTimeout()
            }
            if confirmation?.token == event.token {
                confirmation = nil
            }
            if let index = event.index {
                updateAction(
                    index: index,
                    description: actions.first(where: { $0.id == index })?.description ?? "待确认动作",
                    risk: actions.first(where: { $0.id == index })?.risk ?? "R3",
                    status: "cancelled",
                    message: event.message
                )
            }
            errorMessage = event.message ?? "播报已打断，待确认任务已取消"
        case "safety_blocked", "safety_paused":
            if let reason = event.reason,
               ["screen_locked", "screen_lock_unknown", "state_check_failed", "system_session_suspended", "lock_resume_required"].contains(reason) {
                clearPendingControls()
            }
            status = .paused
            audioLevel = 0
            notice = EngineNotice.safety(reason: event.reason, fallback: event.message)
        case "microphone_busy":
            status = .paused
            audioLevel = 0
            notice = EngineNotice(
                primary: event.message ?? "麦克风正在被其他 App 使用，请稍后重试",
                english: "Another app is using the microphone. Try again."
            )
        case "microphone_unavailable":
            guard !microphoneActive else { break }
            if event.code == "listener_release_unconfirmed" {
                notice = EngineNotice(
                    primary: "上轮停词助手尚未确认退出，录音已暂停。请退出并重开大圣。",
                    english: "The previous stop-word listener has not exited. Quit and reopen DaSheng."
                )
            } else if event.code == "no_device" {
                notice = EngineNotice(
                    primary: "找不到默认麦克风，请检查输入设备后重试。",
                    english: "No default microphone found. Check your input device and try again."
                )
            } else {
                notice = EngineNotice(
                    primary: "暂时无法确认麦克风可用，请检查输入设备后重试。",
                    english: "Microphone availability couldn’t be checked. Check your input device and try again."
                )
            }
        case "safety_resumed":
            errorMessage = nil
        case "undo_unavailable":
            clearHUDUndo()
        case "undo_available":
            clearHUDUndo()
            let deadline = event.undoDeadlineUptimeNS
            guard let token = event.token, !token.isEmpty,
                  hudUndoRemainingNS(until: deadline) != nil else { break }
            hudUndoDeadlineNS = deadline
            hudUndoToken = token
            undoHideTask = Task { [weak self] in
                guard !Task.isCancelled, self?.hudUndoToken == token else { return }
                if let remaining = self?.hudUndoRemainingNS(until: deadline) {
                    try? await Task.sleep(nanoseconds: remaining)
                }
                guard !Task.isCancelled, self?.hudUndoToken == token else { return }
                self?.clearHUDUndo()
            }
        case "turn_completed":
            if event.historyEligible == false {
                currentIntent = "未识别"
                break
            }
            let finalTranscript = event.transcript ?? currentTranscript
            if !finalTranscript.isEmpty {
                historyStore.add(
                    HistoryEntry(
                        transcript: finalTranscript,
                        intent: event.intent?.intent ?? currentIntent,
                        result: event.reply ?? reply,
                        duration: event.duration ?? 0
                    )
                )
            }
            currentIntent = "未识别"
        case "asr_catalog":
            guard let asrCatalogID, event.id == asrCatalogID else { return }
            asrDiscovering = false
            asrModels = event.models ?? []
            if asrModels.isEmpty { asrDraftConnection = nil }
            asrStatus = event.code
        case "asr_settings":
            asrMode = event.value.flatMap(ASRMode.init(rawValue:)) ?? .offline
            if let model = event.text {
                asrModel = model
            }
            asrStatus = event.code
            asrTesting = event.active ?? false
            if let profile = event.token {
                if let pending = asrPendingProfile, !asrTesting {
                    if profile == pending {
                        if !asrProfile.isEmpty && asrProfile != profile {
                            ASRConnectionStore.remove(asrProfile)
                        }
                        asrRestoredProfile = profile
                        asrSavedEndpoint = asrDraftConnection?.endpoint ?? asrSavedEndpoint
                    } else {
                        ASRConnectionStore.remove(pending)
                    }
                    asrPendingProfile = nil
                }
                asrProfile = profile
                if asrMode != .offline { restoreASRConnectionIfNeeded() }
            }
        case "semantic_catalog":
            guard let semanticCatalogID, event.id == semanticCatalogID else { return }
            semanticDiscovering = false
            semanticModels = event.code == "listed" ? (event.models ?? []) : []
            if semanticModels.isEmpty { semanticDraft = nil }
            semanticStatus = event.code == "listed" && semanticModels.isEmpty ? "models_empty" : event.code
        case "semantic_consent_ack":
            guard let request = semanticConsentRequest, request.kind == .switchConnection,
                  event.id == request.id, event.value == "retired" else { return }
            clearSemanticConsentRequest()
            semanticEnabled = false
        case "semantic_settings":
            handleSemanticSettings(event)
        case "semantic_route":
            if let code = event.code, !["proposal", "no_match", "discarded"].contains(code) {
                semanticStatus = code
            }
        case "asr_fallback":
            if event.code == "quota" {
                notice = EngineNotice(primary: "云端语音识别额度不足，已切回本地。可在「设置 → 语音识别」换模型。",
                                      english: "Cloud ASR quota exhausted. Switched to local. Change the model in Settings → Speech Recognition.")
            } else if event.active == true {
                notice = EngineNotice(primary: "这次云端转写未完成，已使用本地识别。",
                                      english: "Cloud transcription did not finish. Used offline recognition.")
            } else {
                notice = EngineNotice(primary: "这次云端转写未完成，请重试或在「设置 → 语音识别」检查状态。",
                                      english: "Cloud transcription did not finish. Retry or check Settings → Speech Recognition.")
            }
        case "audio_state":
            if let eventVolume = event.volume {
                volume = Double(eventVolume)
            }
        case "speech_rate":
            if let rate = event.rate {
                speechRate = rate
            }
        case "muted":
            isMuted = event.active ?? isMuted
        case "microphone_paused":
            if event.duration == 0 {
                status = .idle
            } else {
                status = .paused
            }
        case "error":
            status = .error
            audioLevel = 0
            audioBass = 0
            audioMid = 0
            audioHigh = 0
            errorMessage = event.message ?? event.code ?? "语音引擎错误"
        case "engine_stopped":
            engineReady = false
            privacyClearRequestID = nil
            microphoneActive = false
            if event.reason == "lock_requested" {
                clearPendingControls()
                isTranscribing = false
                audioLevel = 0
                audioBass = 0
                audioMid = 0
                audioHigh = 0
                status = .paused
                notice = EngineNotice(
                    primary: "锁屏请求后语音引擎已暂停。请自行解锁，再从大圣菜单重新启动语音引擎。",
                    english: "Unlock your Mac, then restart the voice engine from the DaSheng menu."
                )
            } else if !shouldStop {
                status = .error
                errorMessage = "语音引擎已停止"
            }
        default:
            break
        }
    }

    private func refreshThinkingFeedback() {
        // 仅给真实思考计时，不把识别或等待用户确认计进来。
        let eligible = status == .thinking && !isTranscribing && confirmation == nil
        guard eligible != thinkingFeedbackEligible else { return }
        thinkingFeedbackEligible = eligible
        thinkingFeedbackTask?.cancel()
        thinkingFeedbackTask = nil
        thinkingFeedbackVisible = false
        guard eligible else { return }

        let wait = waitForThinkingFeedback
        let delay = thinkingFeedbackDelaySeconds
        thinkingFeedbackTask = Task { [weak self] in
            guard !Task.isCancelled else { return }
            do { try await wait(delay) } catch { return }
            guard !Task.isCancelled, let self, self.thinkingFeedbackEligible else { return }
            self.thinkingFeedbackVisible = true
        }
    }

    private func updateAction(
        index: Int?,
        description: String?,
        risk: String?,
        status: String,
        message: String?
    ) {
        guard let index else {
            return
        }
        if let position = actions.firstIndex(where: { $0.id == index }) {
            actions[position].status = status
            actions[position].message = message
            return
        }
        actions.append(
            HUDAction(
                id: index,
                description: description ?? "任务步骤",
                risk: risk ?? "R1",
                status: status,
                message: message
            )
        )
    }

    private func isContinuationTranscript(_ text: String) -> Bool {
        ["确认执行", "取消任务", "1", "2"].contains(
            text.trimmingCharacters(in: .whitespacesAndNewlines)
        )
    }

    private func handleTermination(_ terminated: Process) {
        guard process === terminated else {
            return
        }
        removeSystemPauseObservers()
        process = nil
        clearEngineTransport()
        engineReady = false
        privacyClearRequestID = nil
        microphoneActive = false
        asrTesting = false
        invalidateSemanticCatalog(notifyEngine: false)
        semanticEnabled = false
        semanticTesting = false
        semanticRevoking = false
        clearSemanticConsentRequest()
        if semanticStatus == "semantic_revocation_unverified" || semanticStatus == "revoking" {
            semanticStatus = "engine_stopped_after_semantic_ipc_failure"
        }
        if !shouldStop {
            status = .error
            errorMessage = "语音引擎意外退出，退出码 \(terminated.terminationStatus)"
        }
    }
}

struct EngineLaunch {
    let executable: URL
    let arguments: [String]
    let workingDirectory: URL
    let resourceRoot: URL?
}

enum EngineLocator {
    static func resolve() -> EngineLaunch? {
        let environment = ProcessInfo.processInfo.environment
        if let rawExecutable = environment["DASHENG_ENGINE_EXECUTABLE"],
           !rawExecutable.isEmpty {
            let executable = URL(fileURLWithPath: rawExecutable)
            let workingDirectory = URL(
                fileURLWithPath: environment["DASHENG_PROJECT_ROOT"]
                    ?? FileManager.default.currentDirectoryPath
            )
            return EngineLaunch(
                executable: executable,
                arguments: [],
                workingDirectory: workingDirectory,
                resourceRoot: environment["DASHENG_RESOURCE_ROOT"].map {
                    URL(fileURLWithPath: $0)
                }
            )
        }

        if let resourceURL = Bundle.main.resourceURL {
            let bundled = resourceURL.appendingPathComponent("engine/dasheng-engine")
            if FileManager.default.isExecutableFile(atPath: bundled.path) {
                return EngineLaunch(
                    executable: bundled,
                    arguments: [],
                    workingDirectory: resourceURL,
                    resourceRoot: resourceURL
                )
            }
        }

        let sourceFile = URL(fileURLWithPath: #filePath)
        let candidates = [
            environment["DASHENG_PROJECT_ROOT"].map {
                URL(fileURLWithPath: $0)
            },
            URL(fileURLWithPath: FileManager.default.currentDirectoryPath),
            sourceFile.deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent(),
        ].compactMap { $0 }

        for candidate in candidates {
            let engineScript = candidate.appendingPathComponent("app_engine.py")
            let python = candidate.appendingPathComponent(".venv/bin/python")
            if FileManager.default.fileExists(atPath: engineScript.path),
               FileManager.default.isExecutableFile(atPath: python.path) {
                return EngineLaunch(
                    executable: python,
                    arguments: [engineScript.path],
                    workingDirectory: candidate,
                    resourceRoot: nil
                )
            }
        }
        return nil
    }
}


private struct EngineNotice {
    var primary: String
    var english: String? = nil

    static func safety(reason: String?, fallback: String?) -> Self? {
        let text: (String, String)
        switch reason {
        case "secure_input":
            text = ("检测到安全输入，已暂停麦克风与听写",
                    "Secure input detected. Microphone and dictation paused.")
        case "screen_locked":
            text = ("屏幕已锁定，已拒绝新的语音指令",
                    "Screen locked. New voice commands are blocked.")
        case "screen_lock_unknown":
            text = ("无法确认屏幕锁定状态，已暂停语音输入",
                    "Cannot verify screen lock. Voice input is paused.")
        case "state_check_failed":
            text = ("安全状态检查失败，已暂停语音输入",
                    "Safety check failed. Voice input is paused.")
        case "lock_resume_required":
            text = ("语音引擎仍在运行。解锁后按 Option + 空格即可开始新的录音。",
                    "The engine is still running. Unlock your Mac, then press Option + Space to start a new recording.")
        case "system_session_suspended":
            text = ("系统睡眠或会话切出，语音输入已暂停。返回桌面后按 Option + 空格继续。",
                    "Voice input paused while the Mac was asleep or switched sessions. Back at your desktop, press Option + Space.")
        default:
            return fallback.map { Self(primary: $0) }
        }
        return Self(primary: fallback ?? text.0, english: text.1)
    }
}
