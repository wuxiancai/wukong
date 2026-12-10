import SwiftUI

struct ASRSettingsView: View {
    @ObservedObject var engine: EngineClient
    @EnvironmentObject private var language: AppLanguageStore
    @State private var mode = ASRMode.offline
    @State private var model = ASRMode.cloudModels[0]

    var body: some View {
        Section(language.text("语音识别", "Speech Recognition")) {
            LabeledContent(language.text("当前方式", "Active mode"), value: engine.asrMode.title(language))
            Picker(language.text("识别方式", "Recognition mode"), selection: $mode) {
                ForEach(ASRMode.allCases, id: \.self) { item in
                    Text(item.title(language)).tag(item)
                }
            }
            if mode != .offline {
                Picker(language.text("云端模型", "Cloud model"), selection: $model) {
                    ForEach(ASRMode.cloudModels, id: \.self) { Text($0).tag($0) }
                }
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
                .disabled(!engine.engineReady || (engine.asrTesting && mode != .offline))
                if engine.asrTesting { ProgressView().controlSize(.small) }
            }
            if let status = engine.asrStatus {
                Text(statusText(status)).font(.caption)
            }
        }
        .onAppear(perform: sync)
        .onChange(of: engine.asrMode) { _, _ in sync() }
        .onChange(of: engine.asrModel) { _, _ in sync() }
    }

    private func sync() {
        mode = engine.asrMode
        model = engine.asrModel
    }

    private func statusText(_ code: String) -> String {
        switch code {
        case "applied": language.text("已应用设置。", "Settings applied.")
        case "testing": language.text("正在识别本机合成的示例。", "Transcribing a generated sample.")
        case "configuration": language.text(
            "请在本机 .env 配置 DASHENG_ASR_BASE_URL 和 DASHENG_ASR_API_KEY。",
            "Configure DASHENG_ASR_BASE_URL and DASHENG_ASR_API_KEY in the local .env."
        )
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
