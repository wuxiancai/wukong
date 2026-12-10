import SwiftUI

struct ASRSettingsView: View {
    @ObservedObject var engine: EngineClient
    @EnvironmentObject private var language: AppLanguageStore
    @State private var mode = ASRMode.offline
    @State private var model = ""
    @State private var endpoint = ""
    @State private var apiKey = ""

    var body: some View {
        Section(language.text("语音识别", "Speech Recognition")) {
            LabeledContent(language.text("当前方式", "Active mode"), value: engine.asrMode.title(language))
            Picker(language.text("识别方式", "Recognition mode"), selection: $mode) {
                ForEach(ASRMode.allCases, id: \.self) { item in
                    Text(item.title(language)).tag(item)
                }
            }
            TextField(language.text("Base URL", "Base URL"), text: $endpoint,
                      prompt: Text("https://maas.qianwenaiapi.com/compatible-mode/v1"))
            SecureField(language.text("API Key", "API Key"), text: $apiKey,
                        prompt: Text(language.text("粘贴百炼 API Key", "Paste the Model Studio API key")))
            HStack {
                Button(language.text("获取模型列表", "Fetch models")) {
                    model = ""
                    engine.discoverASR(endpoint: endpoint, key: apiKey)
                }
                .disabled(!engine.engineReady || engine.asrDiscovering || engine.asrTesting || endpoint.isEmpty)
                if engine.asrDiscovering { ProgressView().controlSize(.small) }
            }
            Text(language.text(
                "获取列表只查询模型目录，不上传录音。密钥在测试启用时保存在本机钥匙串；若地址不变，可留空使用已保存的密钥。",
                "Fetching queries the catalog only and uploads no audio. The key is saved locally in Keychain when testing and enabling. For the same address, leave the field blank to use the saved key."
            )).font(.caption).foregroundStyle(.secondary)
            Picker(language.text("云端模型", "Cloud model"), selection: $model) {
                Text(language.text("未选择", "Not selected")).tag("")
                ForEach(engine.asrModels, id: \.self) { Text($0).tag($0) }
            }
            .disabled(engine.asrModels.isEmpty || engine.asrTesting)
            if !engine.asrModel.isEmpty {
                LabeledContent(language.text("已配置模型", "Configured model"), value: engine.asrModel)
            }
            if mode != .offline {
                Text(language.text(
                    "测试使用大圣生成的示例音频，不打开麦克风。启用后，符合所选策略的主动录音会发送给阿里云；唤醒、听写和待确认回复仍只在本机转写。",
                    "The test sends a generated sample and does not open your microphone. Once enabled, eligible manual recordings go to Alibaba Cloud. Wake audio, dictation and pending confirmations stay local."
                )).font(.caption).foregroundStyle(.secondary)
            }
            HStack {
                Button(mode == .offline
                    ? language.text("应用纯离线", "Apply offline mode")
                    : language.text("同意上传并测试启用", "Allow upload, test and enable")) {
                    engine.configureASR(mode: mode, model: model)
                }
                .disabled(!engine.engineReady || (mode != .offline && (engine.asrTesting || model.isEmpty || !engine.asrModels.contains(model))))
                if engine.asrTesting { ProgressView().controlSize(.small) }
            }
            if let status = engine.asrStatus {
                Text(statusText(status)).font(.caption)
            }
        }
        .onAppear {
            engine.restoreASRConnectionIfNeeded()
            sync()
            if endpoint.isEmpty { endpoint = engine.asrSavedEndpoint }
        }
        .onChange(of: engine.asrMode) { _, _ in sync() }
        .onChange(of: endpoint) { _, _ in clearSelection() }
        .onChange(of: apiKey) { _, _ in clearSelection() }
        .onChange(of: engine.asrStatus) { _, code in
            if code == "applied" { apiKey = "" }
        }
    }

    private func sync() {
        mode = engine.asrMode
    }

    private func clearSelection() {
        model = ""
        engine.invalidateASRCatalog()
    }

    private func statusText(_ code: String) -> String {
        switch code {
        case "applied": language.text("已应用设置。", "Settings applied.")
        case "testing": language.text("正在识别本机合成的示例。", "Transcribing a generated sample.")
        case "configuration": language.text(
            "填写千问 AI 平台按量付费地址，或百炼工作空间的 /api/v1 地址，再填入对应的 API Key。",
            "Enter the Qianwen AI pay-as-you-go URL or a Model Studio workspace /api/v1 URL and its API key."
        )
        case "listing": language.text("正在获取模型列表。", "Fetching model list.")
        case "catalog_reference": language.text("此连接未返回实时目录。这里显示官方 ASR 候选，请选择后测试账户是否可调用。", "The catalog is unavailable. Choose a documented ASR model and test whether your account can use it.")
        case "catalog_unsupported": language.text("这个地址没有返回模型目录，请检查接入地址。", "This address does not expose a model catalog. Check the endpoint.")
        case "listed": language.text("请从列表选择一个模型。", "Choose a model from the list.")
        case "models_empty": language.text("这个工作空间没有当前版本支持的同步 ASR 模型。", "No supported synchronous ASR models were found for this workspace.")
        case "keychain": language.text("无法读取或保存本机钥匙串。请确认允许大圣访问。", "Could not read or write Keychain. Check DaSheng access.")
        case "quota": language.text("云端额度不足。可更换模型后重新测试。", "Cloud quota exhausted. Select another model and test again.")
        case "rate_limited": language.text("云端请求受限，请稍后再试。", "Cloud request rate limited; try again later.")
        case "authentication": language.text("云端拒绝访问，请检查密钥或模型权限。", "Cloud access denied. Check the API key or model access.")
        case "timeout", "network": language.text("云端连接未完成，请检查网络。", "Cloud connection failed. Check the network.")
        case "sample": language.text("本机无法生成测试音频，请检查中文系统语音。", "Could not make a sample. Check your system Mandarin voice.")
        case "storage": language.text("设置未能保存，请检查本机配置目录。", "Settings could not be saved. Check the local settings folder.")
        default: language.text("这次未能启用或使用云端识别。", "Cloud speech recognition could not be enabled or used.")
        }
    }
}
