import AppKit
import SwiftUI

struct HistoryView: View {
    @ObservedObject var store: HistoryStore
    let rerun: (String) -> Void
    @EnvironmentObject private var language: AppLanguageStore
    @State private var copyFailed = false

    var body: some View {
        VStack(spacing: 0) {
            if store.entries.isEmpty {
                ContentUnavailableView(
                    language.text("还没有会话", "No conversations yet"),
                    systemImage: "clock.arrow.circlepath",
                    description: Text(
                        language.text(
                            "完成一次语音或文本输入后会显示在这里。",
                            "Completed voice or text turns appear here."
                        )
                    )
                )
            } else {
                ScrollView {
                    LazyVStack(spacing: 0) {
                        ForEach(store.entries) { entry in
                            HistoryRow(
                                entry: entry,
                                copy: { copy(entry.transcript) },
                                rerun: { rerun(entry.transcript) },
                                delete: { store.delete(id: entry.id) }
                            )
                            Divider()
                        }
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            HistoryDeletionNotice(store: store)
            if copyFailed {
                Label(
                    language.text("未能复制历史记录。", "Could not copy the history entry."),
                    systemImage: "exclamationmark.triangle"
                )
                .foregroundStyle(.red)
                .padding(.vertical, 4)
            }
            if store.hasWriteError {
                Label(
                    language.text("最新记录未保存，原有历史未更改。", "The latest entry could not be saved. Existing history is unchanged."),
                    systemImage: "exclamationmark.triangle"
                )
                .foregroundStyle(.red)
                .padding(.vertical, 4)
            }
            Divider()
            HStack {
                Text(
                    language.text(
                        "最多保留最近 100 条，仅存储在本机。",
                        "Keeps the latest 100 entries locally."
                    )
                )
                    .font(.caption)
                    .foregroundStyle(.secondary)
                Spacer()
                Button(
                    language.text("清空历史", "Clear history"),
                    role: .destructive
                ) {
                    store.clear()
                }
                .disabled(store.entries.isEmpty && !store.hasDeletionError)
            }
            .padding()
        }
        .frame(minWidth: 680, minHeight: 480)
    }

    private func copy(_ text: String) {
        let board = NSPasteboard.general
        copyFailed = !writeHistoryCopy(
            text, clear: { _ = board.clearContents() },
            write: { board.setString($0, forType: .string) }
        )
    }
}

func writeHistoryCopy(_ text: String, clear: () -> Void, write: (String) -> Bool) -> Bool {
    clear()
    return write(text)
}

private struct HistoryRow: View {
    let entry: HistoryEntry
    let copy: () -> Void
    let rerun: () -> Void
    let delete: () -> Void
    @EnvironmentObject private var language: AppLanguageStore

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(entry.transcript)
                    .font(.headline)
                    .lineLimit(2)
                Spacer()
                Text(entry.timestamp, format: .dateTime.month().day().hour().minute())
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            Text(entry.result)
                .font(.system(size: 13))
                .lineLimit(3)
            HStack(spacing: 14) {
                Label(
                    "\(language.text("意图", "Intent")): \(entry.intent)",
                    systemImage: "tag"
                )
                Label(
                    String(format: "%.0f ms", entry.duration * 1000),
                    systemImage: "timer"
                )
                Spacer()
                Button(language.text("复制", "Copy"), action: copy)
                Button(language.text("重跑", "Rerun"), action: rerun)
                Button(
                    language.text("删除", "Delete"),
                    role: .destructive,
                    action: delete
                )
            }
            .font(.caption)
        }
        .padding(.vertical, 4)
        .accessibilityAction(
            named: Text(language.text("复制", "Copy"))
        ) {
            copy()
        }
        .accessibilityAction(
            named: Text(language.text("重跑", "Rerun"))
        ) {
            rerun()
        }
        .accessibilityAction(
            named: Text(language.text("删除", "Delete"))
        ) {
            delete()
        }
    }
}

struct HistoryDeletionNotice: View {
    @ObservedObject var store: HistoryStore
    @EnvironmentObject private var language: AppLanguageStore

    var body: some View {
        if store.hasDeletionError {
            Label(
                language.text("历史记录未能删除，请重试。", "Could not delete history. Please try again."),
                systemImage: "exclamationmark.triangle"
            )
            .foregroundStyle(.red)
            .padding(.vertical, 4)
        }
    }
}
