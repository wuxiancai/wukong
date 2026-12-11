import SwiftUI

struct ASRSettingsView: View {
    @ObservedObject var engine: EngineClient
    @EnvironmentObject private var language: AppLanguageStore
    @State private var model = ""
    @State private var showModelPicker = false
    @State private var search = ""
    @State private var endpoint = ""
    @State private var apiKey = ""
    @FocusState private var keyFocused: Bool

    private var connectionCopy: ASRConnectionCopy { ASRConnectionCopy(language: language.language) }

    var body: some View {
        Section(language.text("语音识别", "Speech Recognition")) {
            LabeledContent(language.text("识别方式", "Recognition mode"), value: language.text("本地优先", "Local first"))
            LabeledContent(language.text("云端复识", "Cloud retry"), value: engine.asrMode == .localRepair
                ? language.text("已启用", "On") : language.text("未启用", "Off"))
            TextField(language.text("Base URL", "Base URL"), text: $endpoint,
                      prompt: Text("https://maas.qianwenaiapi.com/compatible-mode/v1"))
            SecureField(language.text("API Key", "API Key"), text: $apiKey,
                        prompt: Text(connectionCopy.keyPlaceholder))
                .focused($keyFocused)
            HStack {
                Button(language.text("获取模型列表", "Fetch models")) {
                    keyFocused = false
                    model = ""
                    engine.discoverASR(endpoint: endpoint, key: apiKey)
                }
                .disabled(!engine.engineReady || engine.asrDiscovering || engine.asrTesting || endpoint.isEmpty)
                if engine.asrDiscovering { ProgressView().controlSize(.small) }
            }
            Text(language.text(
                "获取列表只查询模型目录，不上传录音。密钥在测试启用时保存在本机钥匙串；若地址不变，可留空复用已保存的密钥或旧配置里的千问 ASR 密钥。",
                "Fetching queries the catalog only and uploads no audio. The key is saved locally in Keychain when testing and enabling. For the same address, leave the field blank to use the saved key or the Qianwen ASR key from your previous configuration."
            )).font(.caption).foregroundStyle(.secondary)
            LabeledContent(language.text("云端模型", "Cloud model"),
                           value: engine.asrModel.isEmpty ? language.text("未选择", "Not selected") : engine.asrModel)
            if engine.asrMode != .offline || engine.asrTesting {
                Button(language.text("关闭云端复识", "Turn off cloud retry")) {
                    engine.configureASR(mode: .offline, model: engine.asrModel)
                }
            }
            if engine.asrTesting {
                ProgressView().controlSize(.small)
            }
            if let status = engine.asrStatus {
                Text(statusText(status)).font(.caption)
            }
        }
        .onAppear {
            engine.restoreASRConnectionIfNeeded()
            if endpoint.isEmpty { endpoint = engine.suggestedASREndpoint() }
        }
        .onChange(of: endpoint) { _, _ in clearSelection() }
        .onChange(of: apiKey) { _, _ in clearSelection() }
        .onChange(of: engine.asrStatus) { _, code in
            if code == "applied" { apiKey = "" }
            if code == "listed", !engine.asrModels.isEmpty {
                search = ""
                model = ""
                showModelPicker = true
            }
        }
        .sheet(isPresented: $showModelPicker) {
            modelPicker
        }
    }

    private var modelPicker: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(language.text("选择云端模型", "Choose a cloud model")).font(.headline)
            CloudModelCatalogList(models: engine.asrModels, search: $search, selection: $model)
            Text(language.text(
                "启用时只发送本机合成样句测试，不打开麦克风。测试通过后，如果本地没听懂或有歧义，会把这一次主动录音发给所选供应商转写一次。本地听懂的不发送；听写、待确认回复、唤醒和锁屏时不发送。",
                "Enabling sends a generated test sample, without opening the microphone. Once tested, an unclear manual recording may be sent once to this provider for transcription. Clear local commands, dictation, confirmation replies, wake recordings and locked sessions are not sent."
            )).font(.caption).foregroundStyle(.secondary)
            HStack {
                Spacer()
                Button(language.text("取消", "Cancel")) {
                    engine.invalidateASRCatalog()
                    showModelPicker = false
                }
                    .keyboardShortcut(.cancelAction)
                Button(language.text("同意并测试启用云端复识", "Agree, test and enable cloud retry")) {
                    engine.configureASR(mode: .localRepair, model: model)
                    showModelPicker = false
                }.keyboardShortcut(.defaultAction).disabled(model.isEmpty)
            }
        }.padding(20).frame(width: 530)
    }

    private func clearSelection() {
        model = ""
        engine.invalidateASRCatalog()
    }

    private func statusText(_ code: String) -> String {
        if code.hasPrefix("http_"), let status = Int(code.dropFirst(5)) {
            return language.text("供应商 HTTP \(status)。请核对接入地址、权限或服务状态。", "Provider returned HTTP \(status). Check the endpoint, access, or service status.")
        }
        return switch code {
        case "applied": language.text("已应用设置。", "Settings applied.")
        case "testing": language.text("正在识别本机合成的示例。", "Transcribing a generated sample.")
        case "configuration": connectionCopy.configuration
        case "invalid_base_url": language.text("Base URL 格式无效，未发送请求。请使用供应商的 HTTPS 接入地址。", "Invalid Base URL. No request was sent. Enter the provider’s HTTPS endpoint.")
        case "invalid_api_key": language.text("API Key 为空或包含空格、换行等无效字符，未发送请求。请重新复制完整 Key。", "The API key is empty or contains invalid characters. No request was sent. Copy the complete key again.")
        case "screen_locked": language.text("屏幕已锁定，解锁后再试。", "Unlock the screen and try again.")
        case "screen_lock_unknown", "state_check_failed": language.text("大圣无法确认当前会话状态，未发送请求。", "DaSheng could not verify the session state. No request was sent.")
        case "asr_session_paused": language.text("大圣因锁屏或睡眠暂停。返回桌面后，从菜单点「恢复麦克风」再试。", "DaSheng is paused. Return to the desktop and select Resume microphone from the menu.")
        case "secure_input": language.text("系统仍在保护密码输入。退出密码输入框后再点「确定」。", "Secure input is still active. Leave the password field before confirming.")
        case "listing": language.text("正在获取模型列表。", "Fetching model list.")
        case "catalog_unsupported": language.text("供应商的这个地址不提供模型列表，请核对其官方目录入口。", "This endpoint does not expose a model catalog. Check the provider’s official catalog endpoint.")
        case "listed": language.text("请从列表选择一个模型。", "Choose a model from the list.")
        case "models_empty": language.text("供应商为此连接返回了空模型列表。", "The provider returned no models for this connection.")
        case "keychain": language.text("无法读取或保存本机钥匙串。请确认允许大圣访问。", "Could not read or write Keychain. Check DaSheng access.")
        case "catalog_incomplete": language.text("供应商没有返回完整的分页目录。", "The provider did not return every catalog page.")
        case "invalid_response": language.text("响应不是支持的目录或转写格式。请核对供应商接口。", "The response was not a supported catalog or transcription format. Check the provider protocol.")
        case "response_limit": language.text("供应商模型目录响应超过读取上限。", "The provider catalog exceeded the response limit.")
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

struct ASRConnectionCopy {
    let keyPlaceholder: String
    let configuration: String

    init(language: AppLanguage) {
        switch language {
        case .simplifiedChinese:
            keyPlaceholder = "已有密钥且地址未改，可留空"
            configuration = "填写供应商的 HTTPS Base URL（不带查询参数）。已有密钥且地址不变时可留空；新增连接或更换地址时，填写对应的 API Key。"
        case .english:
            keyPlaceholder = "Saved key, same address? Leave blank."
            configuration = "Enter the provider’s HTTPS Base URL without query parameters. If the address has not changed, leave the API Key field blank to reuse your saved key. For a new connection or address, enter its API key."
        }
    }
}

struct CloudModelCatalogChoice: Identifiable, Equatable {
    let id: String
    let models: [String]

    func accepts(_ selection: String, current: Self?) -> Bool {
        guard let current, current.id == id else { return false }
        return models.contains(selection) && current.models.contains(selection)
    }
}

// 两种云端设置共用目录展示；选定模型后如何授权由各自的设置页负责。
struct CloudModelCatalogList: View {
    @EnvironmentObject private var language: AppLanguageStore
    let models: [String]
    @Binding var search: String
    @Binding var selection: String

    static func matching(_ models: [String], search: String) -> [String] {
        search.isEmpty ? models : models.filter { $0.localizedCaseInsensitiveContains(search) }
    }

    var body: some View {
        let entries = Self.matching(models, search: search)
        TextField(language.text("搜索模型", "Search models"), text: $search)
        ScrollView {
            LazyVStack(spacing: 0) {
                if entries.isEmpty {
                    Text(language.text("没有匹配的模型。", "No matching models."))
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
                ForEach(entries, id: \.self) { id in
                    Button {
                        selection = id
                    } label: {
                        HStack {
                            Image(systemName: selection == id ? "checkmark.circle.fill" : "circle")
                                .accessibilityHidden(true)
                            Text(id).multilineTextAlignment(.leading)
                            Spacer()
                        }.contentShape(Rectangle()).padding(.vertical, 5)
                    }.buttonStyle(.plain)
                        .accessibilityAddTraits(selection == id ? .isSelected : [])
                }
            }
        }.frame(height: 240)
    }
}
