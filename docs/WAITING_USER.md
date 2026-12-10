# 等待产品负责人处理

最后更新：2026-12-10 13:16:05（Asia/Shanghai）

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

## T217 开发版云端识别真人验收

开发版验收入口见 [T315](TASKS.md#t315)。先核对所选供应商账户区域、当前 ASR 接口的音频处理条款及额度／计费；按 [语音识别网关](ASR-GATEWAY.md) 在设置内填地址与密钥并获取列表，弹窗选模型点「确定」，先测试合成样句，再测本人短口令的识别、延迟和误触发。不在聊天发送密钥，不替代 T111。

## T321 锁屏续做计划

| 任务 | 需要你操作 | 预期 |
| --- | --- | --- |
| T321 | 隔离测试开始后，点  → 锁定屏幕，等约 5 秒再自行解锁。 | 已完成步骤不重跑，锁屏时本地只读部分继续，桌面部分待新确认。 |

## T92 锁屏连续性和交互恢复

自用版解锁后语音及原快捷键锁屏进程存活证据已保留，无须重复。开发候选 App 主动锁屏及手动恢复语音见 [T316](TASKS.md#t316)，无须重测。系统自动锁屏后首次热键报时已真人通过（[T318](TASKS.md#t318)），无须重测。已开始的本地只读工作继续与旧指令不重放也已在真实锁屏下通过隔离现场验收（[T319](TASKS.md#t319)），不再安排同一台机器重复测试。正式发布仍需核对兼容取舍和发布覆盖范围。安全输入、已检测锁定和切换会话仍需受保护；兼容放行不是锁态证明。测试不替换现有自用包。

## 方案 B 外部干净 Mac

需要你提供一台受信任的 Apple Silicon Mac 或新用户账户，至少 macOS 14；本机 Computer Use 无法跨机器自动化。可用 [分发报告](../reports/distribution.md) 中的最新本机包作后续干净 Mac 验收；当前未在干净 Mac 实验。逐步清单与 `tccutil reset SERVICE com.dasheng.voice-agent` 命令原文见 [CLEAN-MAC-ACCEPTANCE.md](CLEAN-MAC-ACCEPTANCE.md)；这些会撤销授权的命令只由你在测试账户操作，开发者不代跑、不输入密码。

弹窗：[T84-clean-mac.md](acceptance-prompts/T84-clean-mac.md)。包任务指针为 T108/本批最新重建产物，不是 T84（T84 是流式停止验收）。

## 冻结参数、NFR、场景与签字

[FROZEN-PARAMETERS.csv](FROZEN-PARAMETERS.csv) 已建立 `F-00`–`F-36` 37 行工作表，只填来源可定位的信息；未证实的正式冻结值保持待确认，草案列明确分开。冻结版 §13 已登记 F-00–F-36；F-36 仍需八份正式 ADR 的状态、结论和批准证据；§15 未满足项及采集顺序见 [发布证据工作单](RELEASE-BACKFILL.md)；NFR-01–20、S1–S10 与六方签字仍须正式核验。不能用旧任务 PASSED、草案值、自动测试或本次未提供的数据填绿。

- 单项弹窗由 `./.venv/bin/python scripts/render_frozen_parameter_prompt.py F-24` 生成；F-00 至 F-36 逐条询问，不把一次答复套用到其他参数。
- F-24 草案/UX 参考现为 30 秒临时值；负责人于 2026-12-07 23:38:33 明确选择 B。该意见只作为当前交互决定，不是冻结版来源或六方签字。F-24 权威冻结来源与签字仍待补齐，不能将临时值复制到冻结列。
- 每个实测参数需真实数据文件、样本数和 Asia/Shanghai 采集时间；不适用必须写理由。六个角色签字不得由产品负责人代签。
- 红绿与依赖清单见 [RELEASE-GATE.md](RELEASE-GATE.md)；只读自检 `python3 scripts/check_frozen_prd.py` 当前应显示未通过，任何红项都不得改判定逻辑凑绿。
