# Top 20 App 适配矩阵

最后更新：2026-12-09 00:27:19（Asia/Shanghai）

## 1. 边界与证据

本文是 M0 `SP-08` 的只读盘点，不是“20×6 已实测通过”的声明。Top 20 清单来自 [M0 技术验证 spike 清单](M0%20技术验证%20spike%20清单.md)：

`Safari`、`Chrome`、`Arc`、`Microsoft Edge`、`Visual Studio Code`、`Xcode`、`Terminal`、`iTerm2`、`Notes`、`Mail`、`Slack`、`WeChat`、`Lark`、`Figma`、`Music`、`Finder`、`Preview`、`Reminders`、`Numbers`、`TextEdit`。

状态含义：

- `已验证`：有当前项目的真实 App 或固定夹具证据，且能定位到任务/测试。
- `机制`：产品已有通用 AX/AppleEvents 路径，但本轮没有按该 App 完成真实操作。
- `未测`：本轮没有足够的安全控件、窗口或真实操作条件，不能写成通过。
- `未安装`：当前机器没有该 App；不推测其 AX 树或能力。

## 2. 当前机器快照

2026-12-09 00:27:19（Asia/Shanghai）只读检查结果：

- 已安装：Safari、Google Chrome、Xcode、Terminal、Notes、Mail、WeChat、Music、Finder、Preview、Reminders、TextEdit，共 12 个。
- 主进程正在运行：Google Chrome、Terminal、Notes、Finder、TextEdit，共 5 个。
- 其余 8 个 App 未安装，不能填写真实 AX 结果。

安装检查只查看系统 App 目录，不打开 App；运行检查只读取进程。没有移动窗口、写入文本或执行菜单点击。

2026-12-09 00:30:23 运行只读探针 `.venv/bin/python scripts/probe_top20_accessibility.py`：

- 发现 5 个运行中的 Top 20 App。
- C1：Google Chrome、Terminal、Finder、TextEdit 成功读取窗口；Notes 当前无窗口。
- C5：5 个 App 均成功遍历菜单，只记录标题数量，不记录标题正文；这不等于已完成菜单 `AXPress` 调用。
- C6：Finder 为 `AXGroup`，TextEdit 为 `AXTextArea`；Chrome、Terminal、Notes 当前没有可读焦点元素。
- C2/C3/C4 未执行，未安装 App 未探测。

2026-12-09 00:36:33 增加 `ax-capabilities` 只读探测后，运行中 App 的 settable 结果：

- C2 frame settable：Chrome、Terminal、Finder、TextEdit 为 true；Notes 当前无窗口。
- C3/C4 选中文本可读/可写：当前只有 TextEdit 为 true。
- 这些是属性可写性，不是实际写回；真实 C2/C3/C4 仍需现场测试。

## 3. 动作与选择器

| 动作 | 当前安全选择器/入口 | 当前边界 |
|---|---|---|
| `app.open` | Spotlight 唯一解析 `.app` 路径，再用固定 `/usr/bin/open` | 只支持精确可解析名称；歧义或未安装失败 |
| `app.switch` | AppleEvents 激活明确且正在运行的 App，取得 PID | 未运行不自动启动；需要 Automation 授权 |
| `window.layout_multi` | 明确命名的 2 或 3 个已运行 App；PID 绑定到 `kAXWindowsAttribute` 的第一个窗口，再写 frame | 已验证 Finder/Terminal/TextEdit 的三栏 frame；其他 App 未按 App 实测 |
| `tab.manage` / `tab.navigate` | Safari、Chrome、Terminal 的精确 AX 菜单路径，唯一匹配才 `AXPress` | 关闭其他标签、按序号/标题跳转未开放 |
| 文本读取/编辑 | `kAXFocusedUIElementAttribute`、`kAXValueAttribute`、`kAXSelectedTextAttribute`、选区范围和内容令牌 | TextEdit 已验证；其他 App 的完整输入矩阵未测；安全输入 fail-closed |
| `app.menu_invoke` | 递归读取可见菜单标题，完整路径唯一后 `AXPress` | 删除、清空、发送、付款、关机、重启等不可逆词拒绝 |
| 屏幕读取 | ScreenCaptureKit 当前活动窗口；Vision OCR 后先脱敏 | 只读当前窗口，不后台录屏；未按 Top 20 App 做完整 OCR 矩阵 |

## 4. 20 × 6 能力矩阵

`C1` 读取窗口列表与 frame，`C2` 写窗口 frame，`C3` 读选中文本，`C4` 写文本，`C5` 遍历/调用菜单，`C6` 读取焦点元素与角色。

| App | 安装/运行 | C1 | C2 | C3 | C4 | C5 | C6 | 当前结论 |
|---|---|---|---|---|---|---|---|---|
| Safari | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；无本轮真实结果 |
| Google Chrome | 已安装 / 运行 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 标签页安全子集；其余未按 App 实测 |
| Arc | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| Microsoft Edge | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| Visual Studio Code | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| Xcode | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；无本轮真实结果 |
| Terminal | 已安装 / 运行 | 已验证 | 已验证 | 未测 | 未测 | 机制 | 机制 | T135 三栏 frame 已验证；标签页安全子集 |
| iTerm2 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| Notes | 已安装 / 运行 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；真实写入矩阵未测 |
| Mail | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；无本轮真实结果 |
| Slack | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| WeChat | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；真实写入矩阵未测 |
| Lark | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| Figma | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| Music | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 媒体控制独立；无窗口/文本矩阵结果 |
| Finder | 已安装 / 运行 | 已验证 | 已验证 | 未测 | 未测 | 机制 | 机制 | T135 frame 已验证；文本未测 |
| Preview | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；无本轮真实结果 |
| Reminders | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；真实写入矩阵未测 |
| Numbers | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| TextEdit | 已安装 / 运行 | 已验证 | 已验证 | 已验证 | 已验证 | 机制 | 已验证 | 真实文本编辑/窗口路径已验证；菜单矩阵未按 App 实测 |

计数：C1+C2 真实通过 3/20；C3+C4 真实通过 1/20；C5 真实按 App 通过 0/20；C6 真实通过 1/20。未安装的 8 个 App 不计为通过，也不计为失败能力。

## 5. 与 SP-08 硬门槛的关系

- SP-08 要求 C1+C2+C3+C4 全通至少 14/20；当前真实结果远低于该门槛，不能宣称达到 G-04。
- C5 要求至少 10/20；当前只有通用菜单遍历机制，没有 Top 20 的真实逐 App 结果。
- 单次 AX 查询 P95 的现有证据包含独立 Swift helper 启动成本，P95 为 155.61–450.18 ms，尚未达到 SP-08 的 150 ms 底线。
- 未适配 App 仍走现有明确失败/权限降级路径，不在本任务增加“点错也可继续”的通用兜底。

下一步应由真实 App 测试逐项填空，而不是把本矩阵中的 `机制` 改成 `已验证`。现场测试需要可恢复的测试窗口、非私人测试文本和可撤销的菜单动作。
