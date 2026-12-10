# 等待产品负责人处理

最后更新：2026-12-10 13:16:05（Asia/Shanghai）

本文只列仍需产品负责人裁决、真实设备验收或外部条件的条目。任务完成状态和验证事实唯一以 [TASKS.md](TASKS.md) 为准；识别成功不等于执行授权。每个需本人处理的节点都有单独弹窗正文，见 [acceptance-prompts/](acceptance-prompts/)；指导器使用方式见 [ACCEPTANCE-RUNBOOK.md](ACCEPTANCE-RUNBOOK.md)。

当前保留的 T111、外部干净 Mac、冻结参数/NFR/S/六方签字三项，按产品负责人决定统一留到正式发布版阶段处理；当前自用交付不因此改绿。

产品负责人于 2026-12-09 00:28:00 授权：需要本人完成的验证直接登记为 `WAITING_USER`，开发者继续处理其他独立工作，不弹阻塞窗、不结束开发回合。

## Top 50

当前没有 Top 50 等待项。产品负责人已接受 `agent.stop` 当前约 2 秒降级，低延迟核心改造不属于本批次。

## NLU 整数成数口令：声音与实际音量（WAITING_USER）

[T468](TASKS.md#t468) 只闭合机器证据。等负责人主动进行小验收，届时按已验整合版本构建独立签名候选并标明对应提交；当前不预约、不运行、不替换现用 App，也无需先启用云端。本人验收：在候选说「把音量调到七成」，核对系统输出确为 70%；再说「不要把音量调到三成」，核对系统音量仍为 70%。只回报结果，勿提交录音；测试后可手动恢复原音量。不重复机器已经验证的别名、超限、审计或一次复识。

## T111 供应商隐私门槛

产品负责人已选择 B，并指定 Qwen AI Platform 按量付费接口和 `qwen3.8-flash`；后续弹窗已确认 DaSheng 使用描述为 `jarvis` 的按量付费 Key，并授权只修改本机 `.env` 的非密钥模型字段。官方 API 安全页给出平台级不训练承诺；Computer Use 复核负责人提供的 API Keys 页面，但页面没有此 Chat Completions 调用的服务区域或账户合同范围。FR-PRIV-08 仍未通过，云端问答保持此前开启状态。

| 任务 | 需要你选择 | 弹窗/后续 |
|---|---|---|
| T111 FR-PRIV-08 | 需要官方材料明确覆盖按量付费 Chat Completions、`qwen3.8-flash`、输入/输出和服务区域的适用范围。不得提供账号凭证。 | [T111-privacy.md](acceptance-prompts/T111-privacy.md)；当前轮结论与证据：[provider-evidence-template.md](../evidence/T111/20261207-191909/provider-evidence-template.md)、[provider-policy-review.md](../evidence/T111/20261207-191909/provider-policy-review.md)、[record.json](../evidence/T111/20261207-191909/record.json)。Computer Use 截图为当前聊天附件，不能本地导出。 |

负责人此前选择 A 并提供了 API Keys 页面 URL及“已付费”说明。该页面已由 Computer Use 复核，确认按量付费 Key 映射，但没有区域或账户合同字段；A 不需要密码或密钥。下一步只需提供官方条款 URL/控制台页面名称及其显示的服务区域和适用范围；若没有材料，请在弹窗选择 B，保持 blocked。无论如何不得把“未知区域”写成已知或标记通过。

弹窗：[T111-privacy.md](acceptance-prompts/T111-privacy.md)。

## T217 开发版云端识别真人验收

| 任务 | 需要你选择 | 现场步骤 |
| --- | --- | --- |
| T217 | 旧版离线及按量云端首轮已有证据，Wi-Fi 只读口令也不重测；仍需核对真实供应商、账户适用协议及正式验收覆盖范围。 | 只补尚未覆盖的联网授权场景，按[当前本地优先与显式同意说明](ASR-GATEWAY.md#local-first-repair)操作。旧版[三句指南](acceptance-prompts/T217-ASR.md)仅作历史证据，不按旧模式重跑；选模和合成样句不替代真人验收。 |

## T92 锁屏连续性和交互恢复

自用版解锁后语音及原快捷键锁屏进程存活证据已保留，无须重复。开发候选 App 主动锁屏及手动恢复语音见 [T316](TASKS.md#t316)，无须重测。系统自动锁屏后首次热键报时已真人通过（[T318](TASKS.md#t318)），无须重测。已开始的本地只读工作继续与旧指令不重放也已在真实锁屏下通过隔离现场验收（[T319](TASKS.md#t319)），不再安排同一台机器重复测试。正式发布仍需核对兼容取舍和发布覆盖范围。安全输入、已检测锁定和切换会话仍需受保护；兼容放行不是锁态证明。测试不替换现有自用包。

## FR-PRIV-06／FR-UI-06 正式候选录音指示（WAITING_USER）

待负责人主动进行同签名正式候选验证：只补未覆盖的 HUD 隐藏、实际屏幕共享和麦克风权限变化。用无私人内容的测试场景，核对采集开启时仍可辨认录音指示、停录后恢复，禁止采集时不显示录音。无需提交录音或截图，不重测 [T338](TASKS.md#t338) 的本机 TextEdit 全屏与菜单暂停，不追加物理断网验证。目前不操作权限、共享或前台。

## FR-TRG-04 实体键盘、输入源与快捷键冲突（WAITING_USER）

待负责人主动：在正式发布范围确认后，只补未覆盖的实体键盘、输入源和系统快捷键冲突；用同一签名候选核对现有默认键及系统注册失败时的菜单/HUD入口。不重测 [T79](TASKS.md#t79) 的跨 App 键或 [T318](TASKS.md#t318) 的解锁后首个热键；不开新权限、不代改快捷键或抢占已注册键。

## FR-STATE-01 正式视觉状态（WAITING_USER）

待负责人主动：同一签名正式候选只核对未覆盖的真正暂停、需要权限的系统场景及其恢复提示，按承诺显示设备范围留下结果。不重做 T338 录音与 T316 确认卡的已验行为，不为此主动更改真实权限、开麦或提交画面。视觉映射替身见 [T480](TASKS.md#t480)，不是现场证据。

## 方案 B 外部干净 Mac

需要你提供一台受信任的 Apple Silicon Mac 或新用户账户，至少 macOS 14；本机 Computer Use 无法跨机器自动化。可用 [分发报告](../reports/distribution.md) 中的最新本机包作后续干净 Mac 验收；当前未在干净 Mac 实验。逐步清单与 `tccutil reset SERVICE com.dasheng.voice-agent` 命令原文见 [CLEAN-MAC-ACCEPTANCE.md](CLEAN-MAC-ACCEPTANCE.md)；这些会撤销授权的命令只由你在测试账户操作，开发者不代跑、不输入密码。

弹窗：[T84-clean-mac.md](acceptance-prompts/T84-clean-mac.md)。包任务指针为 T108/本批最新重建产物，不是 T84（T84 是流式停止验收）。

## 冻结参数、NFR、场景与签字

[FROZEN-PARAMETERS.csv](FROZEN-PARAMETERS.csv) 已建立 `F-00`–`F-36` 37 行工作表，只填来源可定位的信息；未证实的正式冻结值保持待确认，草案列明确分开。冻结版 §13 已登记 F-00–F-36；F-36 仍需八份正式 ADR 的状态、结论和批准证据；§15 未满足项及采集顺序见 [发布证据工作单](RELEASE-BACKFILL.md)；NFR-01–20、S1–S10 与六方签字仍须正式核验。不能用旧任务 PASSED、草案值、自动测试或本次未提供的数据填绿。

- 单项弹窗由 `./.venv/bin/python scripts/render_frozen_parameter_prompt.py F-24` 生成；F-00 至 F-36 逐条询问，不把一次答复套用到其他参数。
- F-24 草案/UX 参考现为 30 秒临时值；负责人于 2026-12-07 23:38:33 明确选择 B。该意见只作为当前交互决定，不是冻结版来源或六方签字。F-24 权威冻结来源与签字仍待补齐，不能将临时值复制到冻结列。
- 每个实测参数需真实数据文件、样本数和 Asia/Shanghai 采集时间；不适用必须写理由。六个角色签字不得由产品负责人代签。
- 红绿与依赖清单见 [RELEASE-GATE.md](RELEASE-GATE.md)；只读自检 `python3 scripts/check_frozen_prd.py` 当前应显示未通过，任何红项都不得改判定逻辑凑绿。
