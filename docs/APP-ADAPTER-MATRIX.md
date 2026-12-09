# Top 20 App 适配矩阵

最后更新：2026-12-09 20:46:01（Asia/Shanghai）

## 1. 边界与证据

本文是 M0 `SP-08` 的盘点和逐项验证记录，不是“20×6 已实测通过”的声明。Top 20 清单来自 [M0 技术验证 spike 清单](M0%20技术验证%20spike%20清单.md)：

`Safari`、`Chrome`、`Arc`、`Microsoft Edge`、`Visual Studio Code`、`Xcode`、`Terminal`、`iTerm2`、`Notes`、`Mail`、`Slack`、`WeChat`、`Lark`、`Figma`、`Music`、`Finder`、`Preview`、`Reminders`、`Numbers`、`TextEdit`。

状态含义：

- `已验证`：有当前项目的真实 App 或固定夹具证据，且能定位到任务/测试。
- `机制`：产品已有通用 AX/AppleEvents 路径，但本轮没有按该 App 完成真实操作。
- `未测`：本轮没有足够的安全控件、窗口或真实操作条件，不能写成通过。
- `未安装`：当前机器没有该 App；不推测其 AX 树或能力。

## 2. 当前机器快照

2026-12-09 00:27:19（Asia/Shanghai）安装盘点基线：

- 已安装：Safari、Google Chrome、Xcode、Terminal、Notes、Mail、WeChat、Music、Finder、Preview、Reminders、TextEdit，共 12 个。
- 当时运行 5 个主进程；下方运行状态以本次只读复查为准。
- 其余 8 个 App 未安装，不能填写真实 AX 结果。

安装检查只查看系统 App 目录，不打开 App；运行检查只读取进程。没有移动窗口、写入文本或执行菜单点击。

2026-12-09 19:23:44（Asia/Shanghai）运行只读探针 `.venv/bin/python scripts/probe_top20_accessibility.py`：

- 检出 7 个运行中的目标 App，均能只读列举菜单。没有点菜单，也未保存标题。
- C1：Chrome、Terminal、WeChat、Finder 有可读窗口；Safari、Notes、TextEdit 当时无窗口。
- C2：Chrome、Terminal、WeChat 的窗口 frame 属性可设置，未写入；C3/C4 本次未取得可读/可写的选区（与当时焦点有关）。
- C6：Chrome 和 Finder 有可读焦点角色；其余未取得。未打开未运行的 App，未读网页或文档正文。
- 当前定向回归 93 项、35 个子用例通过。只读结果不改下面较早取得的真实写回记录和 SP-08 通过数。

本轮 C5 补证：TextEdit 在隔离的临时文稿中通过已验签 App 的原生 helper 调用唯一的「编辑 → 全选」；命令前无选区，命令后选中完整测试字符串，正文未变，并丢弃临时文稿。Safari 复用 [T174](TASKS.md#t174) 已记录的真实菜单执行证据，不再触发关闭标签。两项均只证明各自的菜单路径。

## 3. 动作与选择器

| 动作 | 当前安全选择器/入口 | 当前边界 |
|---|---|---|
| `app.open` | Spotlight 唯一解析 `.app` 路径，再用固定 `/usr/bin/open` | 只支持精确可解析名称；歧义或未安装失败 |
| `app.switch` | AppleEvents 激活明确且正在运行的 App，取得 PID | 未运行不自动启动；需要 Automation 授权 |
| `window.layout_multi` | 明确命名的 2 或 3 个已运行 App；PID 绑定到 `kAXWindowsAttribute` 的第一个窗口，再写 frame | 已验证 Finder/Terminal/TextEdit 的三栏 frame；其他 App 未按 App 实测 |
| `tab.manage` / `tab.navigate` | Safari、Chrome、Terminal 的精确 AX 菜单路径，唯一匹配才 `AXPress` | 关闭其他标签需 R2 确认并复核原窗口；序号和标题走标准标签集合，剩余现场范围见 [T165](TASKS.md#t165) |
| 文本读取/编辑 | `kAXFocusedUIElementAttribute`、`kAXValueAttribute`、`kAXSelectedTextAttribute`、选区范围和内容令牌 | TextEdit 已验证；其他 App 的完整输入矩阵未测；安全输入 fail-closed |
| `app.menu_invoke` | 递归读取可见菜单标题，完整路径唯一后 `AXPress` | 删除、清空、发送、付款、关机、重启等不可逆词拒绝 |
| 屏幕读取 | ScreenCaptureKit 当前活动窗口；Vision OCR 后先脱敏 | 只读当前窗口，不后台录屏；未按 Top 20 App 做完整 OCR 矩阵 |

## 4. 20 × 6 能力矩阵

`C1` 读取窗口列表与 frame，`C2` 写窗口 frame，`C3` 读选中文本，`C4` 写文本，`C5` 遍历/调用菜单，`C6` 读取焦点元素与角色。

| App | 安装/运行 | C1 | C2 | C3 | C4 | C5 | C6 | 当前结论 |
|---|---|---|---|---|---|---|---|---|
| Safari | 已安装 / 运行（只读快照时无窗口） | 机制 | 机制 | 未测 | 未测 | 已验证 | 机制 | T174 真实安全门槛后的菜单路径已验证 |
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
| WeChat | 已安装 / 运行 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；真实写入矩阵未测 |
| Lark | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| Figma | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| Music | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 媒体控制独立；无窗口/文本矩阵结果 |
| Finder | 已安装 / 运行 | 已验证 | 已验证 | 未测 | 未测 | 机制 | 机制 | T135 frame 已验证；文本未测 |
| Preview | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；无本轮真实结果 |
| Reminders | 已安装 / 未运行主进程 | 机制 | 机制 | 未测 | 未测 | 机制 | 机制 | 通用 AX；真实写入矩阵未测 |
| Numbers | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 未安装 | 不推测 |
| TextEdit | 已安装 / 运行 | 已验证 | 已验证 | 已验证 | 已验证 | 已验证 | 已验证 | 窗口、文本和「编辑 → 全选」已有真实证据 |

计数：C1+C2 真实通过 3/20；C3+C4 真实通过 1/20；C5 真实按 App 通过 2/20；C6 真实通过 1/20。未安装的 8 个 App 不计为通过，也不计为失败能力。

## 5. 与 SP-08 硬门槛的关系

负责人已决定将此批量验证移到 [正式版发布前](RELEASE-GATE.md#发布门槛与未关闭差异)。本机自用不为凑数安装或验证闲置 App；以下是原指标，不视为已放行。

- SP-08 要求 C1+C2+C3+C4 全通至少 14/20；当前真实结果远低于该门槛，不能宣称达到 G-04。
- C5 要求至少 10/20；当前 TextEdit 和 Safari 有真实菜单证据，其余不据机制标通过。
- 单次 AX 查询 P95 的现有证据包含独立 Swift helper 启动成本，P95 为 155.61–450.18 ms，尚未达到 SP-08 的 150 ms 底线。
- 未适配 App 仍走现有明确失败/权限降级路径，不在本任务增加“点错也可继续”的通用兜底。

下一步应由真实 App 测试逐项填空，而不是把本矩阵中的 `机制` 改成 `已验证`。现场测试需要可恢复的测试窗口、非私人测试文本和可撤销的菜单动作。
