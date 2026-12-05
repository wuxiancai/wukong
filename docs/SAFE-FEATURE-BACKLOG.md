# 安全自动化功能范围

最后更新：2026-12-06 00:07:46（Asia/Shanghai）

T36 已完成 Top 50 意图识别层，T38–T41 已完成系统权限安全子集，T42–T45 已完成 2–5 步本地编排、屏幕总结/解释/问答和跨 App 安全写入。`DONE`、`PARTIAL_SAFE` 仍表示已验证的执行子集；其余意图虽然已能识别，仍不因识别获得系统执行授权。

## 判定规则

| 状态 | 含义 |
|---|---|
| `DONE` | 已实现并有验证证据 |
| `SAFE_TODO` | 不依赖私有 API、Accessibility/TCC 或高风险操作，本轮连续开发 |
| `PARTIAL_SAFE` | 安全子集已实现；剩余槽位需要设备、参数验证或 GUI 验收 |
| `WAITING_USER` | 需要真实听感、GUI 观察、权限、设备、产品决策或人工确认，明天统一处理 |
| `EXCLUDED_TECH` | 明确依赖私有 API、Accessibility/TCC、屏幕录制或第三方特权依赖，不进入本轮 |
| `EXCLUDED_RISK` | R2/R3、不可逆、网络中断、系统电源或高安全风险，不进入本轮 |

本轮只自动完成 `SAFE_TODO`。其他状态不得被实现或写成 `PASSED`。

## Top 50 分类

| ID | 意图 | 状态 | 原因 / 下一步 |
|---:|---|---|---|
| 01 | `sys.volume.set` | DONE | 真实系统验证完成 |
| 02 | `sys.volume.relative` | DONE | 真实系统验证完成 |
| 03 | `sys.volume.mute` | DONE | 真实系统验证完成 |
| 04 | `sys.brightness.set` | EXCLUDED_TECH | 依赖私有 DisplayServices 或 CGEvent |
| 05 | `sys.appearance.toggle` | EXCLUDED_TECH | System Events / Automation 权限 |
| 06 | `sys.network.wifi` | EXCLUDED_RISK | 可能中断网络并需要管理员权限 |
| 07 | `sys.network.bluetooth` | EXCLUDED_TECH | 私有 API 或第三方 `blueutil` |
| 08 | `sys.focus.set` | EXCLUDED_TECH | Shortcuts / 自动化权限，SP-12 |
| 09 | `sys.screenshot` | PARTIAL_SAFE | T40 已支持当前窗口截图到剪贴板；全屏、区域和永久保存未实现 |
| 10 | `sys.power` | EXCLUDED_RISK | 锁屏/睡眠中断会话，SP-11 未完成 |
| 11 | `sys.media.control` | EXCLUDED_TECH | MediaRemote 私有框架 |
| 12 | `sys.status.query` | PARTIAL_SAFE | 所有安全只读状态查询已完成，包括 Wi-Fi SSID；亮度状态属于排除项 |
| 13 | `text.dictate` | PARTIAL_SAFE | T38 已支持当前焦点控件选中位置写入；连续口述、CGEvent 和剪贴板兜底未实现 |
| 14 | `text.edit.delete` | EXCLUDED_TECH | Accessibility / CGEvent |
| 15 | `text.edit.undo` | EXCLUDED_TECH | CGEvent / 当前 App 状态 |
| 16 | `text.rewrite.tone` | EXCLUDED_TECH | 依赖选区或剪贴板 |
| 17 | `text.rewrite.length` | EXCLUDED_TECH | 依赖选区或剪贴板 |
| 18 | `text.translate` | EXCLUDED_TECH | 依赖选区或剪贴板 |
| 19 | `text.format` | EXCLUDED_TECH | 依赖选区或剪贴板 |
| 20 | `text.read_aloud` | PARTIAL_SAFE | T29 已完成剪贴板、上一条回复和长文本确认；T38 已接入选中文本读取；barge-in 和语速调整仍未实现 |
| 21 | `app.open` | WAITING_USER | T30 实现和自动回归完成；等待 Terminal GUI 验收 |
| 22 | `app.quit` | EXCLUDED_RISK | R2、未保存文档、Apple Events |
| 23 | `app.switch` | PARTIAL_SAFE | T39 已支持明确且正在运行 App 的 Automation 激活；上一个/下一个应用循环未实现 |
| 24 | `window.tile` | PARTIAL_SAFE | T38 已支持当前前台窗口左右、上下、四角和居中；Top 20 App 覆盖矩阵未完成 |
| 25 | `window.size` | PARTIAL_SAFE | T38 已支持最大化、最小化、还原和全屏切换；Top 20 App 覆盖矩阵未完成 |
| 26 | `window.move_display` | EXCLUDED_TECH | Accessibility |
| 27 | `window.layout_multi` | EXCLUDED_TECH | Accessibility |
| 28 | `tab.manage` | EXCLUDED_TECH | Accessibility |
| 29 | `tab.navigate` | EXCLUDED_TECH | Accessibility |
| 30 | `app.menu_invoke` | PARTIAL_SAFE | T38 已支持当前 App 菜单递归查找和 `AXPress`；不可逆菜单拒绝，跨 App 解析未实现 |
| 31 | `browser.search` | PARTIAL_SAFE | T47 已支持系统浏览器 + Google/必应/百度搜索和安全 HTTP(S) URL；标签页控制未实现 |
| 32 | `window.hide_others` | EXCLUDED_TECH | Accessibility / System Events |
| 33 | `shortcut.run` | PARTIAL_SAFE | T48 已支持精确名称校验、高风险确认和无参数执行；参数化 Shortcut 未实现 |
| 34 | `shortcut.list` | DONE | 已实现只读列表和前五项摘要；不执行 Shortcut |
| 35 | `custom.alias.create` | PARTIAL_SAFE | T49 已支持完整口令精确匹配、私有持久化和覆盖确认；删除/列别名未实现 |
| 36 | `shell.run` | EXCLUDED_RISK | Shell 白名单仍为安全敏感操作 |
| 37 | `screen.explain` | PARTIAL_SAFE | T44 已支持当前窗口脱敏文字解释；选中文本优先和复杂多轮上下文未实现 |
| 38 | `screen.summarize` | PARTIAL_SAFE | T44 已支持当前窗口短/详细总结；长页面分块摘要未实现 |
| 39 | `screen.extract` | PARTIAL_SAFE | T41 已支持当前窗口纯文本 OCR 与脱敏；表格、代码、链接和全屏未实现 |
| 40 | `screen.qa` | PARTIAL_SAFE | T44 已支持当前窗口可溯源问答；复杂多页和长文档未实现 |
| 41 | `screen.translate` | EXCLUDED_TECH | Accessibility / ScreenCaptureKit TCC |
| 42 | `agent.multi_action` | PARTIAL_SAFE | T42/T43 已支持本地 2–5 步计划、校验、重试和逐步高风险确认；不支持步骤明确停止 |
| 43 | `agent.cross_app_transfer` | PARTIAL_SAFE | T45 已支持选中/窗口来源、变换、高风险确认、激活、写入和回读；真实 App 矩阵未执行 |
| 44 | `agent.undo_last` | PARTIAL_SAFE | T50 已支持音量/静音和窗口 frame 逆序撤销；其他动作无快照 |
| 45 | `agent.stop` | WAITING_USER | T51 已有流式接口和本地监听；TTS 共存时实时命中率/延迟未达标 |
| 46 | `session.control` | PARTIAL_SAFE | T28 已完成连续会话、静音/恢复朗读、重播和退出；语速、详细程度和朗读中打断仍需单独授权 |
| 47 | `file.find` | PARTIAL_SAFE | 已完成名称、位置、kind 和时间过滤及前三项摘要；HUD 列表属于排除的 GUI 能力 |
| 48 | `file.open` | PARTIAL_SAFE | T52 已支持白名单文件夹、用户目录内唯一文件和显式路径；指定 App 打开未实现 |
| 49 | `file.organize` | EXCLUDED_RISK | 批量文件写入和高风险 |
| 50 | `file.trash` | EXCLUDED_RISK | 删除到废纸篓，R3 |

## 80 条规则映射

- 本轮直接开发：R025、R026、R079。
- 已完成：R001–R009 的音量子集及 T19 的路由/漏命中护栏。
- 其余规则按 Top 50 对应能力状态处理，不因规则已写成文档就获得实现授权。

## M0 Spike 依赖

| Spike | 受影响能力 | 本轮处理 |
|---|---|---|
| SP-02 | barge-in、停止朗读 | `WAITING_USER`，需真实音频和人工听感 |
| SP-08/09/10 | AX、文本、窗口 | T38 固定夹具可行性通过；Top 20 App 矩阵和 150 ms 性能底线未完成 |
| SP-11 | 系统控制 | 音量已完成；时间/日期/电量等只读状态本轮可验证 |
| SP-12 | Shortcuts / Automation | `WAITING_USER` |
| SP-13 | 屏幕上下文 | T40/T41 已完成当前窗口捕获、OCR 和脱敏；功能通过，但完整 OCR P95 超 800 ms 目标 |
| SP-14/18 | 多步与安全确认 | T42–T45 已实现确定性计划、一次澄清、逐步高风险确认和失败停止；LLM 自主规划未采用 |

## 完成定义

当 R025、R026、R079 均实现、测试并在真实 macOS 环境验证后，本轮“可安全自动化功能”完成。所有 `WAITING_USER` 与排除项必须继续保留在本文档，不能标记为已完成。

当前状态：R025、R026 安全只读子集已完成；R079 已完成名称、位置、kind、时间与结果限制，HUD 属于排除的 GUI 能力；`session.control` 与 `text.read_aloud` 均已完成已批准的安全子集；T38 已增加 Accessibility 文本、窗口和菜单安全子集；T39–T41 已增加指定 App 切换、当前窗口截图和当前窗口纯文本 OCR；T42–T45 已增加多步编排、屏幕问答和跨 App 安全写入；没有剩余 `SAFE_TODO`。
