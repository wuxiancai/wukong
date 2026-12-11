import Foundation

// 只给生产算法喂模拟的 AX 回读，不创建或激活窗口。
@main
struct GridFrameProbe {
    static func main() throws {
        let target = CGRect(x: 2529, y: 32, width: 2529, height: 705)
        func check(_ note: String, dx: CGFloat = 0, dy: CGFloat, cap: CGFloat = 705,
                   ignoreShrink: Bool = false, expectedWrites: [CGFloat], rejects: Bool = false) throws {
            var frame = CGRect(x: 10, y: 50, width: 520, height: 268)
            var writes: [CGFloat] = []
            var moves = 0
            var restores = 0
            var rejected = false
            do {
                try arrangeVerifiedGridFrame(
                    to: target, readFrame: { frame },
                    resize: { size in
                        writes.append(size.height)
                        frame.size.width = size.width
                        if !ignoreShrink || writes.count == 1 { frame.size.height = min(size.height, cap) }
                    },
                    move: { origin in
                        moves += 1
                        frame.origin = CGPoint(x: origin.x + dx, y: origin.y + dy)
                    },
                    restore: { restores += 1; return "" }
                )
            } catch let error as JSONError {
                precondition(error.code == "AX_WINDOW_FRAME_UNVERIFIED", note)
                rejected = true
            }
            precondition(writes == expectedWrites && moves == writes.count, note)
            precondition(rejected == rejects && restores == (rejects ? 1 : 0), note)
            if !rejected { precondition(target.contains(frame), note) }
        }
        try check("合法留白不再写入", dy: 22, cap: 452, expectedWrites: [705])
        try check("跨底边，按实际留白缩一次", dy: 22, expectedWrites: [705, 683])
        try check("写入缩高无效，必须按回读拒绝", dy: 22, ignoreShrink: true,
                  expectedWrites: [705, 683], rejects: true)
        try check("顶部偏移过大", dy: 72, expectedWrites: [705], rejects: true)
        try check("上边越界", dy: -3, expectedWrites: [705], rejects: true)
        try check("左侧偏移", dx: -3, dy: 22, expectedWrites: [705], rejects: true)
        try check("右侧越界", dx: 3, dy: 22, expectedWrites: [705], rejects: true)
    }
}
