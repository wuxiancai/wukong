import SwiftUI

struct SemanticSettingsView: View {
    @ObservedObject var engine: EngineClient
    @EnvironmentObject private var language: AppLanguageStore
    @State private var endpoint = ""
    @State private var apiKey = ""
    @State private var model = ""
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
                    Picker(language.text("选择模型", "Choose a model"), selection: $model) {
                        Text(language.text("未选择", "Not selected")).tag("")
                        ForEach(engine.semanticModels, id: \.self) { Text($0).tag($0) }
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
        .confirmationDialog(language.text("同意把符合条件的控制文字发给该供应商？", "Send eligible command text to this provider?"),
                            isPresented: $confirm, titleVisibility: .visible) {
            Button(language.text("同意并发送合成样句测试", "Agree and send a synthetic test sentence")) {
                engine.configureSemantic(model: model, thinking: thinking, control: thinkingControl,
                                         consent: true, noTraining: noTraining)
            }
            Button(language.text("取消", "Cancel"), role: .cancel) {}
        } message: {
            Text(language.text("目的地：\(endpoint)\n模型：\(model)\n测试只发送固定合成文字，可能产生费用。验过后，仅对本机不理解且通过隐私筛选的主动控制短句发送少量转写。不会发送录音、屏幕、历史或个人对象。你可以随时关闭。",
                               "Endpoint: \(endpoint)\nModel: \(model)\nTesting sends fixed synthetic text and may incur a charge. Once tested, only eligible short commands not understood locally may send a minimal transcript. No recordings, screen, history, or personal objects are sent. You can turn this off at any time."))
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
        engine.invalidateSemanticCatalog()
    }

    private func notice(_ code: String) -> String {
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
        case "listed": return language.text("请选择支持结构化输出的模型。", "Select a model that supports structured outputs.")
        case "testing": return language.text("正在测试合成文字；不会执行动作。", "Testing synthetic text; no action will be executed.")
        case "thinking_unsupported": return language.text("模型不支持或未遵循所选的关闭思考方式。", "The model rejected or did not honor the selected thinking-off option.")
        case "invalid_response": return language.text("模型未通过结构化结果校验。", "The model did not pass structured-response validation.")
        case "catalog_unsupported", "catalog_incomplete", "models_empty":
            return language.text("供应商未返回可用的模型列表。", "The provider did not return a usable model catalog.")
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
