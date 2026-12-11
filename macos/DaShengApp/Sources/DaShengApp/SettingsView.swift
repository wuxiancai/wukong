import SwiftUI

struct SettingsView: View {
    @ObservedObject var engine: EngineClient
    @StateObject private var permissions = PermissionCenter()
    @EnvironmentObject private var language: AppLanguageStore
    @State private var showClearPrivacyConfirmation = false

    var body: some View {
        let clearCopy = LocalPrivacyClearCopy(language: language.language)
        Form {
            ASRSettingsView(engine: engine)
            SemanticSettingsView(engine: engine)
            Section(language.text("运行", "Runtime")) {
                Picker(
                    language.text("界面语言", "Interface Language"),
                    selection: $language.language
                ) {
                    ForEach(AppLanguage.allCases) { option in
                        Text(option.title).tag(option)
                    }
                }
                Picker(
                    language.text("字号", "Text Size"),
                    selection: $language.textSize
                ) {
                    ForEach(AppTextSize.allCases) { option in
                        Text(option.title(language: language.language)).tag(option)
                    }
                }
                Toggle(
                    language.text("静音朗读", "Mute speech"),
                    isOn: Binding(
                        get: { engine.isMuted },
                        set: { _ in engine.toggleMute() }
                    )
                )
                Toggle(
                    language.text(
                        "屏幕共享时自动隐藏 HUD",
                        "Auto-hide HUD during screen sharing"
                    ),
                    isOn: Binding(
                        get: { engine.autoHideDuringScreenShare },
                        set: { _ in engine.toggleAutoHideDuringScreenShare() }
                    )
                )
                Picker(
                    language.text("历史保留", "History retention"),
                    selection: Binding(
                        get: { engine.historyRetention },
                        set: { engine.setHistoryRetention($0) }
                    )
                ) {
                    ForEach(HistoryRetention.allCases) { option in
                        Text(
                            option.title(
                                language: language.language,
                                days: engine.historyRetentionDays
                            )
                        ).tag(option)
                    }
                }
                if engine.historyRetention == .days {
                    LabeledContent(
                        language.text("保留天数", "Retention days")
                    ) {
                        HStack(spacing: 8) {
                            TextField(
                                "",
                                value: Binding(
                                    get: { engine.historyRetentionDays },
                                    set: { engine.setHistoryRetentionDays($0) }
                                ),
                                format: .number
                            )
                            .labelsHidden()
                            .textFieldStyle(.roundedBorder)
                            .multilineTextAlignment(.trailing)
                            .monospacedDigit()
                            .frame(width: 58)
                            Stepper(
                                "",
                                value: Binding(
                                    get: { engine.historyRetentionDays },
                                    set: { engine.setHistoryRetentionDays($0) }
                                ),
                                in: HistoryStore.retentionDayRange
                            )
                            .labelsHidden()
                            Text(language.text("天", "days"))
                                .foregroundStyle(.secondary)
                        }
                    }
                    Text(
                        language.text(
                            "当前可配置 1–365 天，默认 7 天；该期限仍是临时值，尚未回填冻结参数 F-25。",
                            "Configurable from 1–365 days; the default of 7 days remains temporary and does not fill frozen parameter F-25."
                        )
                    )
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
                Toggle(
                    language.text("允许云端问答", "Allow cloud answers"),
                    isOn: Binding(
                        get: { engine.cloudConsentEnabled },
                        set: { engine.setCloudConsent($0) }
                    )
                )
                Text(
                    language.text(
                        "关闭时不会把问答、屏幕上下文或跨 App 内容发送给 LLM；本地命令仍可使用。",
                        "When off, questions, screen context, and cross-app content are not sent to the LLM. Local commands remain available."
                    )
                )
                    .font(.caption)
                    .foregroundStyle(.secondary)
                LabeledContent(language.text("系统音量", "System volume")) {
                    HStack {
                        Slider(
                            value: Binding(
                                get: { engine.volume },
                                set: { engine.volume = $0 }
                            ),
                            in: 0...100,
                            step: 1,
                            onEditingChanged: { editing in
                                if !editing {
                                    engine.setVolume(engine.volume)
                                }
                            }
                        )
                        Text("\(Int(engine.volume))%")
                            .monospacedDigit()
                            .frame(width: 42, alignment: .trailing)
                    }
                }
                LabeledContent(language.text("语速", "Speech rate")) {
                    HStack {
                        Slider(
                            value: Binding(
                                get: { engine.speechRate },
                                set: { engine.speechRate = $0 }
                            ),
                            in: 0.8...1.6,
                            step: 0.1,
                            onEditingChanged: { editing in
                                if !editing {
                                    engine.setSpeechRate(engine.speechRate)
                                }
                            }
                        )
                        Text(String(format: "%.1fx", engine.speechRate))
                            .monospacedDigit()
                            .frame(width: 42, alignment: .trailing)
                    }
                }
                Text(
                    language.text(
                        "语速偏好会应用到本机 say 朗读；详细听感仍需现场验收。",
                        "The speech-rate preference is applied to local say playback; final listening acceptance is still required."
                    )
                )
                    .font(.caption)
                    .foregroundStyle(.secondary)
                HStack {
                    Text(language.text("语音引擎", "Voice engine"))
                    Spacer()
                    Text(
                        engine.engineReady
                            ? language.text("已就绪", "Ready")
                            : language.text("未就绪", "Not ready")
                    )
                        .foregroundStyle(engine.engineReady ? .green : .secondary)
                    Button(language.text("重新启动", "Restart")) {
                        engine.restart()
                    }
                }
            }

            Section(language.text("权限", "Permissions")) {
                ForEach(PermissionKind.allCases) { kind in
                    PermissionRow(
                        kind: kind,
                        state: permissions.states[kind] ?? .unavailable,
                        request: { permissions.request(kind) },
                        openSettings: { permissions.openSettings(kind) }
                    )
                }
                HStack {
                    Spacer()
                    Button(language.text("重新检测", "Check again")) {
                        permissions.refresh()
                    }
                }
                if let message = permissions.lastMessage {
                    Text(message)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }

            Section(language.text("隐私", "Privacy")) {
                LabeledContent(
                    language.text(
                        "近 \(engine.privacyUsage.days) 天上云请求",
                        "Cloud requests in the last \(engine.privacyUsage.days) days"
                    )
                ) {
                    Text(
                        language.text(
                            "\(engine.privacyUsage.total) 次",
                            "\(engine.privacyUsage.total)"
                        )
                    )
                        .monospacedDigit()
                }
                LabeledContent(language.text("请求数据类型", "Requested data types")) {
                    Text(
                        engine.privacyUsage.categorySummary(
                            language: language.language
                        )
                    )
                        .multilineTextAlignment(.trailing)
                        .frame(maxWidth: 300, alignment: .trailing)
                }
                LabeledContent(
                    language.text(
                        "本地历史与审计占用",
                        "Local history and audit size"
                    )
                ) {
                    Text(
                        ByteCountFormatter.string(
                            fromByteCount: engine.historyStore.storageSizeBytes
                                + Int64(engine.privacyUsage.fileBytes)
                                + Int64(engine.privacyUsage.actionAuditBytes)
                                + Int64(engine.privacyUsage.riskAuditBytes),
                            countStyle: .file
                        )
                    )
                        .monospacedDigit()
                }
                HistoryDeletionNotice(store: engine.historyStore)
                if let result = engine.privacyHistoryClearResult {
                    LabeledContent(language.text("本机历史清除结果", "Local history clearing")) {
                        Text(result.title(language: language.language))
                    }
                }
                if let result = engine.privacyUsageClearResult {
                    LabeledContent(language.text("本地上云统计清除结果", "Local cloud usage stats clearing")) {
                        Text(result.title(language: language.language))
                    }
                }
                HStack {
                    Button(language.text("刷新统计", "Refresh stats")) {
                        engine.requestPrivacyStats()
                    }
                    Spacer()
                    Button(
                        clearCopy.action,
                        role: .destructive
                    ) {
                        showClearPrivacyConfirmation = true
                    }
                }
                Text(
                    language.text(
                        "仅在本机记录近 7 天发起的请求（含失败）的类别和时间。不保存原音或正文，不上传统计。",
                        "Only request categories and times for attempts in the last 7 days are recorded locally, including failed attempts. No audio or text is stored in these stats, and stats are never uploaded."
                    )
                )
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
        }
        .formStyle(.grouped)
        .frame(minWidth: 560, minHeight: 520)
        .confirmationDialog(
            clearCopy.question,
            isPresented: $showClearPrivacyConfirmation
        ) {
            Button(
                clearCopy.action,
                role: .destructive
            ) {
                engine.clearPrivacyData()
            }
            Button(language.text("取消", "Cancel"), role: .cancel) {}
        } message: {
            Text(clearCopy.retained)
        }
        .onAppear {
            permissions.refresh()
            engine.requestPermissionStatus()
            engine.requestPrivacyStats()
        }
    }
}

struct LocalPrivacyClearCopy {
    let action: String
    let question: String
    let retained: String

    init(language: AppLanguage) {
        switch language {
        case .simplifiedChinese:
            action = "清空本机历史和上云统计"
            question = "清空本机历史（包括转写和回复）及本地上云统计？"
            retained = "保留普通动作审计和风险审计。不删除云端服务商的记录，不改动上云授权、权限或语音别名。"
        case .english:
            action = "Clear local history and cloud usage stats"
            question = "Clear conversation history on this Mac, including transcripts and replies, and locally stored cloud usage stats?"
            retained = "Action and risk audit records are kept. Records at cloud providers are not deleted. Cloud consent, permissions, and voice aliases are unchanged."
        }
    }
}

private struct PermissionRow: View {
    let kind: PermissionKind
    let state: PermissionState
    let request: () -> Void
    let openSettings: () -> Void
    @EnvironmentObject private var language: AppLanguageStore

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Image(systemName: state.symbol)
                    .foregroundStyle(state == .granted ? .green : .secondary)
                Text(kind.title(language: language.language))
                    .font(.headline)
                Spacer()
                Text(state.title(language: language.language))
                    .foregroundStyle(.secondary)
                if state != .granted {
                    Button(language.text("申请", "Request")) {
                        request()
                    }
                }
                Button(language.text("系统设置", "System Settings")) {
                    openSettings()
                }
            }
            Text(kind.purpose(language: language.language))
                .font(.caption)
                .foregroundStyle(.secondary)
        }
        .padding(.vertical, 3)
        .accessibilityElement(children: .combine)
        .accessibilityLabel(
            "\(kind.title(language: language.language)), "
                + "\(state.title(language: language.language)), "
                + kind.purpose(language: language.language)
        )
    }
}
