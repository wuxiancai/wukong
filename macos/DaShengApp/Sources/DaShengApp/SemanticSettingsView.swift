import SwiftUI

struct SemanticSettingsView: View {
    @ObservedObject var engine: EngineClient
    @EnvironmentObject private var language: AppLanguageStore
    @State private var endpoint = ""
    @State private var apiKey = ""
    @State private var model = ""
    @State private var catalogSheet: CloudModelCatalogChoice?
    @State private var thinking = false
    @State private var thinkingControl = SemanticThinkingControl.providerDefault
    @State private var noTraining = false
    @State private var confirm = false
    @FocusState private var keyFocused: Bool

    var body: some View {
        Section(language.text("云端语义兜底", "Cloud Command Interpretation")) {
            LabeledContent(language.text("状态", "Status"), value: currentStatus)
            if engine.semanticEnabled {
                LabeledContent(language.text("当前模型", "Active model"), value: engine.semanticModel)
                LabeledContent(language.text("当前目的地", "Active endpoint"), value: engine.semanticEndpoint)
                LabeledContent(language.text("当前思考设置", "Active thinking setting"), value: engine.semanticThinking
                    ? language.text("使用供应商默认设置", "Provider default")
                    : language.text("已请求关闭", "Off requested"))
            }
            Group {
                TextField("Base URL", text: $endpoint, prompt: Text("https://provider.example/v1"))
                SecureField("API Key", text: $apiKey,
                            prompt: Text(language.text("仅复用语义兜底同地址已存密钥", "Use a saved key for this purpose and address")))
                    .focused($keyFocused)
                HStack {
                    Button(language.text("获取模型列表", "Fetch models")) {
                        keyFocused = false
                        model = ""
                        engine.discoverSemantic(endpoint: endpoint, key: apiKey)
                    }.disabled(endpoint.isEmpty || engine.semanticDiscovering)
                    if engine.semanticDiscovering { ProgressView().controlSize(.small) }
                }
                if !engine.semanticModels.isEmpty {
                    LabeledContent(language.text("云端模型", "Cloud model")) {
                        Button(model.isEmpty ? language.text("选择模型…", "Choose a model…") : model) {
                            catalogSheet = engine.semanticCatalogChoice
                        }
                    }
                    Toggle(language.text("允许模型按供应商默认设置思考", "Allow provider-default thinking"), isOn: $thinking)
                    if !thinking {
                        Picker(language.text("关闭思考的兼容方式", "Thinking-off option"), selection: $thinkingControl) {
                            Text(language.text("未确定（暂不启用）", "Unknown (keeps service off)")).tag(SemanticThinkingControl.providerDefault)
                            Text("reasoning_effort = none").tag(SemanticThinkingControl.reasoningEffort)
                            Text("enable_thinking = false").tag(SemanticThinkingControl.enableThinking)
                        }
                        Text(language.text("仅选择该模型文档明确支持的方式；兼容接口没有通用关闭参数。大圣会检测接口是否报错，但无法独立核实模型内部是否思考。",
                                           "Choose only an option documented for this model. There is no universal off parameter. DaSheng can detect API errors but cannot independently verify internal reasoning."))
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    Toggle(language.text("我已确认该服务不将请求用于训练", "I verified that the provider does not use these requests for training"),
                           isOn: $noTraining)
                    Button(language.text("查看授权并测试启用…", "Review and test before enabling…")) {
                        keyFocused = false
                        confirm = true
                    }.disabled(model.isEmpty || !noTraining || (!thinking && !thinkingControl.supportsDisabling))
                }
            }.disabled(!engine.engineReady || engine.semanticTesting || engine.semanticRevoking)
            if !engine.semanticRevoking && (engine.semanticEnabled || engine.semanticTesting) {
                Button(language.text("关闭云端语义兜底", "Turn off cloud interpretation")) {
                    engine.disableSemantic()
                }
            }
            if engine.semanticTesting { ProgressView().controlSize(.small) }
            if let code = engine.semanticStatus { Text(notice(code)).font(.caption) }
            Text(language.text("获取列表不发送语音或指令。语义兜底与语音复识和问答的授权分别管理，默认关闭。",
                               "Fetching models sends no voice or command. Interpretation is off by default and uses permission separate from speech retry and Q&A."))
                .font(.caption).foregroundStyle(.secondary)
        }
        .onAppear { if endpoint.isEmpty { endpoint = engine.semanticEndpoint } }
        .onChange(of: engine.semanticEndpoint) { _, address in
            if endpoint.isEmpty { endpoint = address }
        }
        .onChange(of: endpoint) { _, _ in resetDraft() }
        .onChange(of: apiKey) { _, _ in resetDraft() }
        .onChange(of: engine.semanticStatus) { _, code in
            if code == "applied", engine.semanticEnabled { apiKey = "" }
        }
        .onChange(of: engine.semanticCatalogChoice) { _, choice in
            catalogSheet = choice
        }
        .sheet(item: $catalogSheet) { choice in
            SemanticModelSelectionSheet(choice: choice, currentSelection: model) { selection in
                if choice.accepts(selection, current: engine.semanticCatalogChoice) {
                    model = selection
                }
            }
        }
        .confirmationDialog(language.text("同意把符合条件的控制文字发给该供应商？", "Send eligible command text to this provider?"),
                            isPresented: $confirm, titleVisibility: .visible) {
            Button(language.text("同意并发送合成样句测试", "Agree and send a synthetic test sentence")) {
                engine.configureSemantic(model: model, thinking: thinking, control: thinkingControl,
                                         consent: true, noTraining: noTraining)
            }
            Button(language.text("取消", "Cancel"), role: .cancel) {}
        } message: {
            Text(language.text("目的地：\(endpoint)\n模型：\(model)\n测试只发送固定合成文字，可能产生费用。验过后，仅对本机不理解且通过隐私筛选的主动控制短句发送少量转写。候选命令需你确认。只有结果可核实且成功时才在本机记住说法；运行夜览快捷指令目前不自动记忆。不会发送录音、屏幕、历史或个人对象。你可以随时关闭。",
                               "Endpoint: \(endpoint)\nModel: \(model)\nTesting sends fixed synthetic text and may incur a charge. Once tested, only eligible short commands not understood locally may send a minimal transcript. You confirm a proposed command. Its phrasing is stored on this Mac only after a verified successful result. Running a Night Shift shortcut does not teach a phrase. No recordings, screen, history, or personal objects are sent. You can turn this off at any time."))
        }
    }

    private var currentStatus: String {
        if engine.semanticRevoking { return language.text("正在确认关闭", "Confirming withdrawal") }
        if engine.semanticStatus == "semantic_revocation_unverified" {
            return language.text("尚未确认关闭", "Withdrawal not verified")
        }
        return engine.semanticEnabled ? language.text("已启用（本地优先）", "On (local first)")
            : language.text("未启用", "Off")
    }

    private func resetDraft() {
        model = ""
        noTraining = false
        catalogSheet = nil
        engine.invalidateSemanticCatalog()
    }

    private func notice(_ code: String) -> String {
        if code.hasPrefix("http_"), let status = Int(code.dropFirst(5)), (100...599).contains(status) {
            return language.text("供应商返回 HTTP \(status)，请核对接入地址或服务状态。",
                                 "Provider returned HTTP \(status). Check the endpoint or service status.")
        }
        switch code {
        case "applied", "restored": return language.text("设置已应用。", "Settings applied.")
        case "revoking": return language.text("正在向引擎确认停止语义请求。", "Waiting for the engine to confirm withdrawal.")
        case "switching": return language.text("正在确认停止旧连接。", "Confirming withdrawal from the previous connection.")
        case "engine_stopped_after_semantic_ipc_failure":
            return language.text("未收到确认，已停止旧引擎。请重新启动大圣；语义不会自动启用。",
                                 "No reply. The previous engine has stopped. Restart DaSheng; interpretation will not turn back on automatically.")
        case "semantic_revocation_unverified":
            return language.text("无法确认旧引擎已停止；暂不启用任何新引擎。", "The previous engine has not confirmed shutdown; no new engine will start.")
        case "listing": return language.text("正在获取模型列表。", "Fetching models.")
        case "listed":
            let count = engine.semanticModels.count
            return language.text("已获取 \(count) 个模型；选择并确定后，再单独测试是否支持结构化输出。",
                                 "Loaded \(count) models. Choose one and confirm; structured output is tested separately.")
        case "testing": return language.text("正在测试合成文字；不会执行动作。", "Testing synthetic text; no action will be executed.")
        case "thinking_unsupported": return language.text("模型不支持或未遵循所选的关闭思考方式。", "The model rejected or did not honor the selected thinking-off option.")
        case "invalid_response":
            return engine.semanticCatalogChoice == nil
                ? language.text("供应商返回的内容不是支持的模型列表。", "The response was not a supported model catalog.")
                : language.text("模型未通过结构化结果校验。", "The model did not pass structured-response validation.")
        case "catalog_unsupported":
            return language.text("该地址不提供模型目录，请核对供应商的模型列表入口。", "This endpoint does not expose a model catalog. Check the provider's catalog endpoint.")
        case "catalog_incomplete":
            return language.text("供应商未返回完整的分页模型目录。", "The provider did not return every catalog page.")
        case "models_empty":
            return language.text("供应商返回了空的模型列表。", "The provider returned an empty model catalog.")
        case "response_limit":
            return language.text("供应商响应超出读取上限。", "The provider response exceeded the size limit.")
        case "network":
            return language.text("未能连接供应商，请检查网络或 HTTPS 接入地址。", "Could not reach the provider. Check the network or HTTPS endpoint.")
        case "timeout":
            return language.text("等待供应商响应超时，请稍后重试。", "The provider did not respond in time. Try again shortly.")
        case "authentication", "invalid_base_url", "invalid_api_key", "keychain":
            return language.text("请检查服务地址、API Key 或本机钥匙串。", "Check the endpoint, API key or local Keychain.")
        case "secure_input", "screen_locked", "screen_lock_unknown", "asr_session_paused", "state_check_failed":
            return language.text("请解锁并退出密码输入框后再试。", "Unlock the screen and leave secure input before trying again.")
        case "storage": return language.text("本机无法保存设置。", "Could not save local settings.")
        case "quota", "rate_limited": return language.text("服务额度不足或请求受限。", "Provider quota is exhausted or the request was rate-limited.")
        default: return language.text("本次未启用或未完成云端语义；本地命令仍可使用。", "Cloud interpretation was not enabled or didn't finish. Local commands still work.")
        }
    }
}

private struct SemanticModelSelectionSheet: View {
    @EnvironmentObject private var language: AppLanguageStore
    @Environment(\.dismiss) private var dismiss
    @State private var search = ""
    @State private var selection: String
    let choice: CloudModelCatalogChoice
    let confirm: (String) -> Void

    init(choice: CloudModelCatalogChoice, currentSelection: String, confirm: @escaping (String) -> Void) {
        self.choice = choice
        self.confirm = confirm
        _selection = State(initialValue: choice.models.contains(currentSelection) ? currentSelection : "")
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(language.text("选择云端语义模型（\(choice.models.count) 个）",
                               "Choose a model (\(choice.models.count) available)")).font(.headline)
            CloudModelCatalogList(models: choice.models, search: $search, selection: $selection)
            Text(language.text("确定仅选择模型，不测试、不启用，也不发送指令。",
                               "OK only selects a model. It does not test, enable or send any command."))
                .font(.caption).foregroundStyle(.secondary)
            HStack {
                Spacer()
                Button(language.text("取消", "Cancel")) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(language.text("确定", "OK")) {
                    confirm(selection)
                    dismiss()
                }.keyboardShortcut(.defaultAction).disabled(!choice.models.contains(selection))
            }
        }.padding(20).frame(width: 530)
    }
}
