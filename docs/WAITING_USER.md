# 等待产品负责人处理

最后更新：2026-12-07 21:36:16（Asia/Shanghai）

本文只列仍需产品负责人裁决、真实设备验收或外部条件的条目。任务完成状态和验证事实唯一以 [TASKS.md](TASKS.md) 为准；识别成功不等于执行授权。每个需本人处理的节点都有单独弹窗正文，见 [acceptance-prompts/](acceptance-prompts/)；指导器使用方式见 [ACCEPTANCE-RUNBOOK.md](ACCEPTANCE-RUNBOOK.md)。

## Top 50

当前没有 Top 50 等待项。产品负责人已接受 `agent.stop` 当前约 2 秒降级，低延迟核心改造不属于本批次。

## T90 R3 锁屏例外与现场验收

T90 已获准的代码范围仅为：多步计划最后一步 `sys.power/action=lock` 可由实时麦克风明确说“确认执行”放行；终端文本、历史重跑和其他 R3 语音仍不能授权。产品负责人已选择保留本机自用例外、冻结版 PRD §7.1 继续保持 GUI-only，并要求正式发布前用 ECR 记录差异；另选择仅对本次 T90 尝试用 Computer Use 可见的真实锁屏/登录画面作为视觉证据。如果无法捕获该画面仍记 blocked，探针仍为 `unknown`。

| 需要你处理 | 当前限制 | 弹窗/现场步骤 |
|---|---|---|
| T90 真实多步 R3 锁屏验收 | 新 App 已构建并通过签名/资源/Whisper 转写核验。Computer Use 重跑两步计划，HUD显示音量30%成功、R3/锁屏待确认及剩余10秒；随后卡片消失、HUD回到空闲并显示缺少 `LLM_API_KEY`。负责人本轮报告“我还是无法打断正在播报的回答”；没有记录实时确认、系统锁屏或登录画面，不能判通过。新记录：[evidence/T90/20261207-212228/record.json](../evidence/T90/20261207-212228/record.json)；构建摘要：[build-verification.md](../evidence/T90/20261207-212228/build-verification.md)，截图为当前聊天附件。旧构建保存在 `.build/macos-app.previous-20261207-211908`。 | 现场验收保持 `WAITING_USER`。先定位并恢复可重复的真实语音播报/打断路径；之后新建计划并单独弹窗引导本人实时语音确认。只有实际锁屏且 Computer Use 捕获锁屏/登录画面才算通过；过期卡片不重用、不自动重锁，`unknown` 不代替截图。 |
| T91 超时与打断接续现场核对 | 代码/F-24 草案为15秒；负责人选择保持15秒，但 F-24 冻结来源/六方签字仍缺。定向回归46项和当前代码完整 `make test`（Python 393 项、900 个子用例，Swift 35 项）通过。新构建卡片可见并在倒计时后关闭；负责人报告仍不能打断播报，HUD当时还显示缺少 `LLM_API_KEY`，因此未验证自动接续麦克风。14.9秒/15.0秒界面边界尚未测。 | 语音回答与打断恢复后，再由负责人现场验证：说“停”后 HUD 进入聆听，再本人说“确认执行”；倒计时保持原截止时间。不得放宽阈值或改判定逻辑。产品答复与决策：[evidence/T91/20261207-202753/record.json](../evidence/T91/20261207-202753/record.json)、[evidence/T91/20261207-205729/record.json](../evidence/T91/20261207-205729/record.json)；本轮阻塞记录见 [evidence/T90/20261207-212228/record.json](../evidence/T90/20261207-212228/record.json)。 |
| T93 审计日志现场核对 | 自动回归已通过；需在获准的 T90 链路核对真实 R2/R3 字段、来源和动作状态。 | 依赖 T90 实时现场链路；不读取、复制或展示用户敏感正文 |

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
- F-24 草案/UX 参考为15秒；负责人两次意见均保留15秒，第二次于 20:59:33 明确授权只改进“停”后自动接续录音，仍不暂停/延长倒计时。意见只作为当前交互决定，不是冻结版来源或六方签字。F-24 权威冻结来源与签字仍待补齐，不能将草案值复制到冻结列。
- 每个实测参数需真实数据文件、样本数和 Asia/Shanghai 采集时间；不适用必须写理由。六个角色签字不得由产品负责人代签。
- 红绿与依赖清单见 [RELEASE-GATE.md](RELEASE-GATE.md)；只读自检 `python3 scripts/check_frozen_prd.py` 当前应显示未通过，任何红项都不得改判定逻辑凑绿。
