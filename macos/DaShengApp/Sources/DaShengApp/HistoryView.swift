import AppKit
import SwiftUI

struct HistoryView: View {
    @ObservedObject var store: HistoryStore
    let rerun: (String) -> Void

    var body: some View {
        VStack(spacing: 0) {
            if store.entries.isEmpty {
                ContentUnavailableView(
                    "还没有会话",
                    systemImage: "clock.arrow.circlepath",
                    description: Text("完成一次语音或文本输入后会显示在这里。")
                )
            } else {
                List {
                    ForEach(store.entries) { entry in
                        HistoryRow(
                            entry: entry,
                            copy: { copy(entry.transcript) },
                            rerun: { rerun(entry.transcript) },
                            delete: { store.delete(id: entry.id) }
                        )
                    }
                }
            }
            Divider()
            HStack {
                Text("最多保留最近 100 条，仅存储在本机。")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                Spacer()
                Button("清空历史", role: .destructive) {
                    store.clear()
                }
                .disabled(store.entries.isEmpty)
            }
            .padding()
        }
        .frame(minWidth: 680, minHeight: 480)
    }

    private func copy(_ text: String) {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(text, forType: .string)
    }
}

private struct HistoryRow: View {
    let entry: HistoryEntry
    let copy: () -> Void
    let rerun: () -> Void
    let delete: () -> Void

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
                Label(entry.intent, systemImage: "tag")
                Label(
                    String(format: "%.0f ms", entry.duration * 1000),
                    systemImage: "timer"
                )
                Spacer()
                Button("复制", action: copy)
                Button("重跑", action: rerun)
                Button("删除", role: .destructive, action: delete)
            }
            .font(.caption)
        }
        .padding(.vertical, 4)
    }
}
