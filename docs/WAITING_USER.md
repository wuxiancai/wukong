# 等待产品负责人处理

最后更新：2026-12-09 03:03:00（Asia/Shanghai）

本文只列仍需产品负责人裁决、真实设备验收或外部条件的条目。任务完成状态和验证事实唯一以 [TASKS.md](TASKS.md) 为准；识别成功不等于执行授权。每个需本人处理的节点都有单独弹窗正文，见 [acceptance-prompts/](acceptance-prompts/)；指导器使用方式见 [ACCEPTANCE-RUNBOOK.md](ACCEPTANCE-RUNBOOK.md)。

当前保留的 T111、外部干净 Mac、冻结参数/NFR/S/六方签字三项，按产品负责人决定统一留到正式发布版阶段处理；当前自用交付不因此改绿。

产品负责人于 2026-12-09 00:28:00 授权：需要本人完成的验证直接登记为 `WAITING_USER`，开发者继续处理其他独立工作，不弹阻塞窗、不结束开发回合。

## Top 50

当前没有 Top 50 等待项。产品负责人已接受 `agent.stop` 当前约 2 秒降级，低延迟核心改造不属于本批次。

## T111 供应商隐私门槛

产品负责人已选择 B，并指定 Qwen AI Platform 按量付费接口和 `qwen3.8-flash`；后续弹窗已确认 DaSheng 使用描述为 `jarvis` 的按量付费 Key，并授权只修改本机 `.env` 的非密钥模型字段。官方 API 安全页给出平台级不训练承诺；Computer Use 复核负责人提供的 API Keys 页面，但页面没有此 Chat Completions 调用的服务区域或账户合同范围。FR-PRIV-08 仍未通过，云端问答保持此前开启状态。

| 任务 | 需要你选择 | 弹窗/后续 |
|---|---|---|
| T111 FR-PRIV-08 | 需要官方材料明确覆盖按量付费 Chat Completions、`qwen3.8-flash`、输入/输出和服务区域的适用范围。不得提供账号凭证。 | [T111-privacy.md](acceptance-prompts/T111-privacy.md)；当前轮结论与证据：[provider-evidence-template.md](../evidence/T111/20261207-191909/provider-evidence-template.md)、[provider-policy-review.md](../evidence/T111/20261207-191909/provider-policy-review.md)、[record.json](../evidence/T111/20261207-191909/record.json)。Computer Use 截图为当前聊天附件，不能本地导出。 |

负责人此前选择 A 并提供了 API Keys 页面 URL及“已付费”说明。该页面已由 Computer Use 复核，确认按量付费 Key 映射，但没有区域或账户合同字段；A 不需要密码或密钥。下一步只需提供官方条款 URL/控制台页面名称及其显示的服务区域和适用范围；若没有材料，请在弹窗选择 B，保持 blocked。无论如何不得把“未知区域”写成已知或标记通过。

弹窗：[T111-privacy.md](acceptance-prompts/T111-privacy.md)。

## 方案 B 外部干净 Mac

需要你提供一台受信任的 Apple Silicon Mac 或新用户账户，至少 macOS 14；本机 Computer Use 无法跨机器自动化。先前本地包的 SHA-256 与校验记录见 [reports/distribution.md](../reports/distribution.md)，但它早于当前代码，须批次收口重建后再用于干净 Mac 验收。逐步清单与 `tccutil reset SERVICE com.dasheng.voice-agent` 命令原文见 [CLEAN-MAC-ACCEPTANCE.md](CLEAN-MAC-ACCEPTANCE.md)；这些会撤销授权的命令只由你在测试账户操作，开发者不代跑、不输入密码。

弹窗：[T84-clean-mac.md](acceptance-prompts/T84-clean-mac.md)。包任务指针为 T108/本批最新重建产物，不是 T84（T84 是流式停止验收）。

## 冻结参数、NFR、场景与签字

[FROZEN-PARAMETERS.csv](FROZEN-PARAMETERS.csv) 已建立 `F-00`–`F-36` 37 行工作表，只填来源可定位的信息；冻结值均保持待确认，草案列明确分开。冻结版 §13 目前只到 F-35，而 §14 引用 F-36；§15 的 27 个自检项、NFR-01–20、S1–S10 和六方签字仍缺真实来源/数据/责任人。不能用旧任务 PASSED、草案值、自动测试或本次未提供的数据填绿。

- 单项弹窗由 `./.venv/bin/python scripts/render_frozen_parameter_prompt.py F-24` 生成；F-00 至 F-36 逐条询问，不把一次答复套用到其他参数。
- F-24 草案/UX 参考现为 30 秒临时值；负责人于 2026-12-07 23:38:33 明确选择 B。该意见只作为当前交互决定，不是冻结版来源或六方签字。F-24 权威冻结来源与签字仍待补齐，不能将临时值复制到冻结列。
- 每个实测参数需真实数据文件、样本数和 Asia/Shanghai 采集时间；不适用必须写理由。六个角色签字不得由产品负责人代签。
- 红绿与依赖清单见 [RELEASE-GATE.md](RELEASE-GATE.md)；只读自检 `python3 scripts/check_frozen_prd.py` 当前应显示未通过，任何红项都不得改判定逻辑凑绿。

## Top 20 App 真实验证

T139 已完成只读支持矩阵，T140/T142 已提供运行中 App 的 C1/C5/C6 以及 C2/C3/C4 settable 脱敏探针，但真实 20×6 AX 矩阵尚未完成：当前 20 个候选中 8 个未安装，C2/C3/C4 实际写回、C5 的 `AXPress` 和逐 App 核对需要现场操作。需要产品负责人在有空时提供可用的 Top 20 App 环境，配合逐项验证；未完成前只保留 [APP-ADAPTER-MATRIX.md](APP-ADAPTER-MATRIX.md) 中的 `机制`/`未测` 状态，不标记 SP-08 通过。

## T144 输入设备真实验证

输入设备选择机制、名称/索引配置和 `--list-input-devices` 只读枚举已有自动回归，但需要产品负责人有空时用真实内置麦克风、耳机/外接设备和蓝牙设备验证设备名称唯一性、切换后的录音以及录音中拔插失败边界；未完成前不把 FR-AUD-04 记作现场通过。

## T135 Automation 真实激活授权

T135 的三栏 frame 写回已用 Finder、Terminal、TextEdit 验证，但完整“打开并布局三个 App”的 AppleEvents 激活阶段本轮遇到 macOS Automation 授权超时。下次在现场运行该命令时，如果系统弹出 Automation 授权，需要产品负责人本人允许后重跑；未完成前不把完整激活链路记作现场通过。

## T148 / FR-SYS-02 屏幕亮度适配器

公开 IOKit 亮度入口在当前 macOS 26.5.1 SDK 中不可用，系统没有 `brightness` CLI。T151 已提供 `DASHENG_BRIGHTNESS_SHORTCUT` 适配器；需要你提供一个明确命名的 Shortcut，并现场确认它能接收 `0`–`100` 文本输入和改变目标显示器亮度，或接受屏幕亮度继续只做识别。未完成前 FR-SYS-02 保持 `WAITING_USER`。

| 任务 | 需要你选择 | 弹窗/后续 |
|---|---|---|
| T148 FR-SYS-02 | 提供并现场验证快捷指令亮度适配器，或接受仅识别 | T151 适配器已实现；当前无真实 Shortcut/视觉验证，不实现私有 API |

## T154 / FR-SYS-05 专注模式 Shortcut 现场验收

T153 已实现开启和关闭两个显式 Shortcut 适配器，自动回归只证明配置、名称、输入和主链路由正确，不能证明系统真的进入或退出专注模式。需要你提供两个明确命名的 Shortcut，并现场核对模式视觉变化；不提供、记录或提交任何账号密钥。

| 任务 | 需要你选择 | 弹窗/后续 |
|---|---|---|
| T154 FR-SYS-05 | 提供并现场验证专注模式开启/关闭 Shortcut，或接受继续仅识别 | [T154-focus-shortcut.md](acceptance-prompts/T154-focus-shortcut.md)；适配器代码见 `fastpath.py` 和 `tests/test_focus_shortcut.py` |

## T157 / FR-SYS-09 输入法、夜览与键盘背光现场验收

T156 已实现三类显式 Shortcut 适配器并通过自动回归，但没有证明真实输入法、夜览状态或键盘背光发生变化。需要你准备对应 Shortcut 后在有空时现场验证；不提供、记录或提交账号密钥。

| 任务 | 需要你选择 | 弹窗/后续 |
|---|---|---|
| T157 FR-SYS-09 | 提供并现场验证输入法、夜览和键盘背光 Shortcut，或接受继续仅识别 | [T157-system-shortcuts.md](acceptance-prompts/T157-system-shortcuts.md)；适配器代码见 `fastpath.py` 和 `tests/test_system_shortcuts.py` |

## T160 / FR-APP-03 四个 App 的 2×2 现场布局验收

T159 已通过自动回归证明 `tl/tr/bl/br` frame 调用顺序、重复/缺失/失败停止和五步计划；仍需在真实桌面准备四个运行中 App，确认窗口实际分布与 Automation 授权。

| 任务 | 需要你选择 | 弹窗/后续 |
|---|---|---|
| T160 FR-APP-03 | 准备四个运行中 App 并现场验证 2×2 布局，或接受当前仅自动回归 | [T160-four-app-grid.md](acceptance-prompts/T160-four-app-grid.md)；实现见 `window_layout.py` 和 `tests/test_window_layout.py` |

## T165 / FR-APP-04 真实 App 标签页序号与标题

T164 已通过自动回归和 native helper 构建证明标准 `AXTabGroup` 枚举、序号边界、唯一标题匹配、已选中状态和 `AXPress` 路径；仍需在真实 Safari、Chrome 或 Terminal 上确认 AX 结构与切换效果。

| 任务 | 需要你选择 | 弹窗/后续 |
|---|---|---|
| T165 FR-APP-04 | 准备多标签 App 并现场验证序号/标题切换，或接受当前仅自动回归 | [T165-tab-index-title.md](acceptance-prompts/T165-tab-index-title.md)；实现见 `native/permission_helper.swift`、`tab_control.py` 和 `tests/test_tab_control.py` |

## T174 / FR-APP-04 关闭其他标签页 R2 现场验收

T173 已把“关闭其他标签页”接入单步 R2 确认，但尚未在真实浏览器中点击确认并观察标签关闭结果。

| 任务 | 需要你选择 | 弹窗/后续 |
|---|---|---|
| T174 FR-APP-04 | 准备多标签 App 并现场验证 R2 关闭其他标签页，或接受当前仅自动回归 | [T174-close-other-tabs.md](acceptance-prompts/T174-close-other-tabs.md)；实现见 `tab_control.py`、`main.py` 和 `tests/test_pipeline.py` |

## T183 / FR-PRIV-07 本地隐私仪表盘现场验收

T182 已实现本地统计、设置页数据绑定和确认后清理；T192 又把动作/风险审计文件大小只读纳入“本地历史与审计占用”。Python 与 Swift 回归通过。Computer Use 连续两次在桌面初始化阶段超时，尚未观察设置页文字、统计刷新和真实清理结果，因此 T183 保持 `WAITING_USER`。

| 任务 | 需要你完成 | 弹窗/后续 |
|---|---|---|
| T183 FR-PRIV-07 | 在 App 设置中核对隐私区，刷新统计；在清理确认框先取消一次，再确认一次并观察历史文件与上云统计归零，动作/风险审计仍保留。 | [T183-privacy-dashboard.md](acceptance-prompts/T183-privacy-dashboard.md)；实现见 `privacy_usage.py`、`action_audit.py`、`risk_audit.py`、`SettingsView.swift` 和 `tests/test_privacy_usage.py` |
