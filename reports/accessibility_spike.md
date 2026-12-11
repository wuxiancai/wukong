# Accessibility 权限 Spike 报告

- 验证时间：2026-12-06 00:06:40（Asia/Shanghai）
- 环境：macOS 26.5.1、arm64、Swift 6.3.3、Python 3.12.14
- 结论：Accessibility 窗口 frame 读写、选中文本读写、焦点元素读取、菜单遍历与 `AXPress` 在当前系统上可行。
- 本次只验证项目内固定夹具，不等于完成 SP-08 要求的 Top 20 App 覆盖矩阵。

## 验证方法

构建项目内 Swift 适配器和 AppKit 夹具：

```bash
make build-permissions
```

启动固定夹具并执行真实 Accessibility 操作：

```bash
.venv/bin/python spikes/permission_spike.py accessibility
```

探针验证以下行为：

1. 无弹窗读取夹具窗口列表、标题、位置和尺寸。
2. 把窗口写到屏幕左半区，并回读实际 frame。
3. 读取当前选中的 8 个字符。
4. 通过标准输入把“DaSheng AX 写入成功”写入选中位置，再从控件回读。
5. 递归查找 `dasheng-ax-fixture/Test Action` 菜单项并执行 `AXPress`。
6. 进入全屏并恢复到普通窗口。

每次读写执行 10 轮，表中为 Python 到独立 Swift helper 的完整进程往返耗时。

## 结果

| 能力 | 结果 | P50 | P95 | 最大 |
|---|---:|---:|---:|---:|
| 读取窗口列表与 frame | 通过 | 225.67 ms | 450.18 ms | 450.18 ms |
| 写入窗口 frame | 通过，实际 frame 与目标一致 | 267.96 ms | 430.11 ms | 430.11 ms |
| 读取选中文本 | 通过，长度 8 | 262.94 ms | 322.24 ms | 322.24 ms |
| 写入选中文本 | 通过，回读一致 | 288.08 ms | 313.72 ms | 313.72 ms |
| 遍历并调用菜单 | 通过，事件文件已生成 | 155.61 ms | 159.81 ms | 159.81 ms |
| 全屏进入与恢复 | 两次状态回读均通过 | 两次固定等待合计 1.6 s | - | 完整探针周期 3.05 s |

窗口目标为 `x=0, y=30, width=2528, height=1410`，回读 frame 与目标完全一致。当前主屏逻辑宽度为 5120，因此 2528 是该屏幕左半区，不是全屏宽度。

## 权限与安全行为

- `status` 使用无弹窗预检，不申请权限。
- 只有窗口、文本或菜单操作实际执行时才检查 Accessibility；缺失时返回稳定错误码 `ACCESSIBILITY_PERMISSION_MISSING`，Python 转换为系统设置引导。
- 每次操作都重新检查权限，不缓存“已授权”；执行过程中被撤销会返回 `AX_*` 错误，不崩溃。
- 选中文本写入通过 stdin 传给 Swift helper，不把正文放入进程参数。
- 检测到安全输入状态或 `AXSecureTextField` 时不读取、不写入。
- 菜单路径包含删除、移除、清空、发送、付款、关机、重启、退出等不可逆词时直接拒绝；磁盘格式化也拒绝。
- 写入选中文本失败时不再回退为覆盖整个控件值，避免误删已有内容。

自动回归覆盖：

- 权限缺失时的中文引导。
- 执行中撤销时的降级提示。
- 无效 helper JSON。
- 选中文本不回显。
- 窗口、调整大小和菜单调用参数。
- “读一下选中的”不再被剪贴板朗读分支截走。

## 判定与限制

- 功能可行性通过，可以进入主流程接入；当前已接入 `window.tile`、`window.size`、`text.read_aloud(selection)`、`text.dictate` 和 `app.menu_invoke`。
- 独立 helper 进程往返的 P95 为 155.61–450.18 ms，高于 SP-08 的 150 ms 底线。该数据包含每次重新启动 Swift helper 的开销，不等于进程内单次 AX 查询耗时，但就是当前主流程的实际调用成本；本报告不宣称已达到 SP-08 性能目标。
- SP-08 的 Top 20 App × 6 只读支持矩阵见 [APP-ADAPTER-MATRIX.md](../docs/APP-ADAPTER-MATRIX.md)；真实逐 App 结果仍受未安装 App 和现场条件限制，不能据矩阵宣称这些 App 覆盖度达到 G-04。
- 当前机器报告两块屏幕，但本轮只验证包含夹具窗口的主屏，未执行跨显示器移动、Stage Manager 或不同 Retina 缩放矩阵。
- ScreenCaptureKit 和 Vision OCR 尚未在本任务中调用。
