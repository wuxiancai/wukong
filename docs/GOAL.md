# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng，最终目标是 macOS 语音智能体。当前运行形态是从终端启动的纯语音程序，使用 `whisper.cpp` + `ggml-small.bin` 转写，LLM API 对话，macOS `say` 本机朗读。

当前授权范围包括：

- SwiftUI/AppKit macOS 原生外壳、Python headless 事件桥、菜单栏、HUD、执行与确认卡片、历史、设置和渐进权限引导。
- 方案 B 本机/受信任 Mac 自用包、Hardened Runtime、ad-hoc 签名、ZIP、校验值和 `reports/distribution.md`。
- 语音聊天、连续会话、剪贴板与上一条回复朗读。
- 音量、静音、只读系统状态（含 Wi-Fi 状态查询；Wi-Fi 开关/重启按产品负责人决定不开发）、文件查找和快捷指令列表安全子集。
- Accessibility 窗口、选中文本和菜单安全子集。
- 指定且正在运行 App 的 AppleEvents 切换。
- ScreenCaptureKit 当前窗口截图到剪贴板。
- Vision OCR 当前窗口文本提取、读取前提示和上云前脱敏。
- 2–5 步本地任务编排、失败停止、高风险逐步确认和一次澄清。
- 仅多步编排中 `sys.power/action=lock` 的 R3 步骤接受实时语音明确确认并执行；其他 R3 仍需 GUI，睡眠和关闭显示器仍未开放。
- 本机自用范围继续保留上述例外；产品负责人选择在冻结版 §7.1 GUI-only 基线不变的前提下保留该例外，并要求正式发布前以 ECR 记录差异。此选择不替代现场验收。
- 脱敏屏幕总结、解释、问答和跨 App 安全写入。
- Top 50 意图识别、护栏和安全执行边界。

详细任务状态、完成时间、验证证据和 tag 只记录在 [TASKS.md](TASKS.md)。

## 02 当前阶段

当前进入方案 B 自用包收尾与真实验收阶段：不加入 Apple Developer Program、不公证，只完成本机/受信任 Mac 安装、权限、真实功能和交付文档。

## 03 当前状态

- 当前任务：继续处理 [WAITING_USER.md](WAITING_USER.md) 中仍开放的验收项。
- 已完成任务状态与证据只查 [TASKS.md](TASKS.md)。
- 最近完整回归基线以 [TEST-REPORT.md](TEST-REPORT.md) 为准；当前代码 `make test` 已通过：Python 410 项、910 个子用例，Swift 36 项。最新 `.app` 和本机 ZIP 均已按当前代码重建并完成签名、解包、资源与校验值核验。
- 已完成：任务完成历史只记录在 [TASKS.md](TASKS.md)，本文件只保留当前状态。
- 前置：当前完整回归和构建核验见 [TEST-REPORT.md](TEST-REPORT.md)；产品负责人待处理节点只查 [WAITING_USER.md](WAITING_USER.md)。
- T90/T93 已完成：App 专用 `.env` 配置路径修复且密钥可用；普通回答被“停”打断后会自动聆听。终端真实麦克风识别“确认执行”，R3 两步计划 2/2 通过并真实锁屏，负责人确认后已解锁；负责人规定本人确认优先，不因缺少 Computer Use 截图重复动作。T93 审计链产出同 `audit_id`、R3、关键参数、voice 来源、状态和结果，目录/文件权限正确。
- T91 已完成：最终 App 与自动回归覆盖 29.9/30.0 秒边界、30 秒临时窗口和“停”后取消待确认动作并继续聆听。WAITING_USER：T111 已确认按量付费 `jarvis` Key 映射并获授权将本机模型改为 `qwen3.8-flash`；官方平台 API 不训练说明已核对，但账户合同适用范围和 Chat Completions 区域仍缺，FR-PRIV-08 未通过。T121 已修复步骤状态机、完整封存、统一审计 schema 与幂等回写，修复前 3 个 pass 轮次已按负责人决定保留并标记 `invalidated: 待复核`。外部干净 Mac 仍需产品负责人提供环境；F-00–F-36、NFR/S 场景与六方签字仍待真实来源与负责人。
- BLOCKED：T35 的流式识别改码门槛未通过；T92 锁屏拒执因公开屏幕锁定信号为 `unknown`，产品负责人已选择继续保持 blocked，等待可信公开信号或新的安全方案。
- 下一步：T122 完成最新本机包刷新后，当前授权范围内没有新的可直接开发任务。按产品负责人决定，T111 账户材料、外部 Mac 和 F-00–F-36/NFR/S 签字保留 `WAITING_USER`，待正式发布版阶段处理。
- 操作等待规则：需要产品负责人操作时，先播放提示音，再在当前回合显示无自动关闭时限的阻塞询问和详细步骤，收到实际回复后继续。
- Developer ID/公证路线已由产品负责人明确排除，不再作为当前等待项。
- 修改时间：2026-12-08 00:25:41（Asia/Shanghai）

开放等待项只记录在 [WAITING_USER.md](WAITING_USER.md)。

## 04 文档记录唯一性

- [TASKS.md](TASKS.md) 是任务状态、完成时间、范围、验证结果、证据和 tag 的唯一台账。
- [macOS 语音智能体 PRD](<macOS 语音智能体 PRD.md>) 只保存需求、需求编号、验收目标和产品边界，不记录完成状态。
- 每个实现任务必须写明 `PRD 需求：FR-*`；没有直接对应的任务必须写 `PRD 需求：无直接对应（原因）`。
- PRD 需求编号没有出现在 `TASKS.md` 中时，一律视为尚未建立开发任务，不能视为已完成。
- 本文件只保存当前阶段、当前授权范围、当前开放项和指针，不复制任务完成历史。
- [HANDOFF.md](HANDOFF.md) 只保存恢复入口和当前操作提示，不复制任务历史。
- [TEST-REPORT.md](TEST-REPORT.md) 只保存当前可复现测试基线、命令和聚合结果，不建立逐任务完成记录。
- [WAITING_USER.md](WAITING_USER.md) 只保存当前仍开放、需要产品负责人处理的条目；完成后立即删除。
- `reports/` 是特定验证的原始证据快照，可由 `TASKS.md` 引用，但不作为当前任务状态来源。

## 05 唯一指针

- 任务完成台账：[docs/TASKS.md](TASKS.md)
- 当前开放等待项：[docs/WAITING_USER.md](WAITING_USER.md)
- 产品需求唯一编号源：[docs/macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)
- 当前测试基线：[docs/TEST-REPORT.md](TEST-REPORT.md)
- 恢复交接：[docs/HANDOFF.md](HANDOFF.md)
- 文档规则：[docs/DOCUMENTATION.md](DOCUMENTATION.md)
- App 架构：[docs/ARCHITECTURE.md](ARCHITECTURE.md)
- App 交互基线：[docs/UX.md](UX.md)
- 冻结版未实现需求清单：[docs/prd_v1.0.md](prd_v1.0.md)
- 冻结版/草案编号差异：[docs/PRD-TRACEABILITY.md](PRD-TRACEABILITY.md)
- Top 50 意图基线：[docs/Top 50 意图清单.md](<Top 50 意图清单.md>)
- Top 50 原始覆盖证据：[reports/coverage.md](../reports/coverage.md)
- Accessibility 证据：[reports/accessibility_spike.md](../reports/accessibility_spike.md)
- AppleEvents 证据：[reports/appleevents_spike.md](../reports/appleevents_spike.md)
- ScreenCaptureKit 证据：[reports/screencapturekit_spike.md](../reports/screencapturekit_spike.md)
- Vision OCR 证据：[reports/vision_ocr_spike.md](../reports/vision_ocr_spike.md)
- 权限矩阵证据：[reports/permission_matrix.md](../reports/permission_matrix.md)
- 编排证据：[reports/orchestration.md](../reports/orchestration.md)
- 流式中止证据：[reports/streaming_stop.md](../reports/streaming_stop.md)

## 06 开发与执行规则

- 当前实现边界只以本文件 01–03、`TASKS.md` 的状态和 PRD 需求编号为准。
- 任务状态冲突时，以 `TASKS.md` 为唯一状态源；发现冲突必须删除重复记录并修正指针。
- 单文件优先，函数清晰，中文注释；只有真实复用或复杂逻辑才拆分。
- 一次只改一处；完成、验证、提交和 annotated tag 缺一不可。
- 安装依赖、更换方案、申请凭据或改变产品边界前先获得产品负责人同意。
- 每个改动提供面向非程序员的验证命令和预期结果。
- 先读本文件，再查 `TASKS.md` 中对应任务和 PRD 需求编号。
- 产品代码任务完成后，先补齐 `TASKS.md` 证据，再刷新本文件的当前状态；不得在其他文档追加同类完成历史。
- 发现重复记录时，停止进入下一任务，并在当前任务中完成唯一性修复。
