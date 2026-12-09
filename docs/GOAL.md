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
- 标签序号/标题跳转在浏览器不在前台时，先激活已运行的系统默认浏览器并复核前台，再选择标签。
- ScreenCaptureKit 当前窗口截图到剪贴板。
- Vision OCR 当前窗口文本提取、读取前提示和上云前脱敏。
- 2–5 步本地任务编排、失败停止、高风险逐步确认和一次澄清。
- 仅多步编排中 `sys.power/action=lock` 的 R3 步骤接受实时语音明确确认并执行；其他 R3 仍需 GUI，睡眠和关闭显示器仍未开放。
- 本机自用范围继续保留上述例外；产品负责人选择在冻结版 §7.1 GUI-only 基线不变的前提下保留该例外，并要求正式发布前以 ECR 记录差异。此选择不替代现场验收。
- 脱敏屏幕总结、解释、问答和跨 App 安全写入。
- Top 50 意图识别、护栏和安全执行边界。
- 当前前台标准 AX 控件内的安全文本编辑：删除上一句/上一段/最后 N 字/全部、撤销、重做和重复最近成功口述。

详细任务状态、完成时间、验证证据和 tag 只记录在 [TASKS.md](TASKS.md)。

## 02 当前阶段

当前进入方案 B 自用包收尾与真实验收阶段：不加入 Apple Developer Program、不公证，只完成本机/受信任 Mac 安装、权限、真实功能和交付文档。

## 03 当前状态

- 当前任务：T214/T215 已修复 ASR 误识别导致的多步四宫格口令漏命中；T218 已覆盖标签页切换的真实口语变体；T219 已兼容 macOS 本地化的 `Safari浏览器`/`终端` 前台名称；T220 已修复 Safari 实际标签栏读取；T221 已加入默认浏览器激活与前台复核；T222 已在首次激活未报告前台时增加一次有界重试。T165 序号切换真人语音复验已通过；最新 no-op 现场测试识别为“切换到Apple标签页”后进入云端不可用回退，失败记录已归档。T223 停录死锁修复真人验收通过；T224 已补充该 ASR 标题说法并通过本地路由回归、完整测试与 App 重建验签。T225 已修复真人复测暴露的 Safari 网页标签组误判；T165 本轮真人复测已登记，剩余未验证场景仍在等待清单。T174 已通过真实 HUD 确认关闭验收；T227 剩余取消时的听感，重新录音异常由 T216 处理。T160 真人验收因本地 whisper small 识别率不足被裁决保持 WAITING_USER，待 T217 云端高精度 ASR 后再验；T216 已修复播报时的麦克风交接，留待真人热键验证；T217 云端 ASR 为 PENDING。
- 已完成任务状态与证据只查 [TASKS.md](TASKS.md)。
- 最近完整回归基线以 [TEST-REPORT.md](TEST-REPORT.md) 为准；T216 `make test` 已通过：Python 641 项、1042 个子用例，Swift 45 项。`.build/macos-app/DaSheng.app` 已从 T216 工作树重建、验签并重启到空闲；本机 ZIP 仍是 T211 产物，待批次收口重建。
- 已完成：任务完成历史只记录在 [TASKS.md](TASKS.md)，本文件只保留当前状态。
- 前置：当前完整回归和构建核验见 [TEST-REPORT.md](TEST-REPORT.md)；产品负责人待处理节点只查 [WAITING_USER.md](WAITING_USER.md)。
- T126 的文本改写已通过自动回归、真实云端 smoke test、App 重建和签名核验；当前真实语音现场未取得有效证据，不把它记成现场通过，证据只查 [TASKS.md](TASKS.md)。
- T127 已验证终端与 App 两条录音链路都完整保留 180 秒 WAV；显式口述模式按句末自动分段且保留全部原字符。T128 已用本人真实语音完成现场，失败轮次和产品负责人接受 105 秒后的 pass 轮次均保留。
- BLOCKED：T35 的流式识别改码门槛未通过；T92 锁屏拒执因公开屏幕锁定信号为 `unknown`，产品负责人已选择继续保持 blocked，等待可信公开信号或新的安全方案。
- 下一步：T165 同名拒绝已补验，只留未验场景。T226 已完成关闭前绑定并复核原窗口，T174 不再复测，T227 只验点取消后的停播，T216 只需本人验证播报中按快捷键是否直接进入聆听；真人复验和其他本人验证项仍见 [WAITING_USER.md](WAITING_USER.md)，本机 ZIP 待批次收口刷新。T160 待 T217 云端 ASR 决策与接入后再验。
- 操作等待规则：需要产品负责人本人完成真实设备、账户、语音、Automation/系统授权、现场操作或签字时，直接登记到 `WAITING_USER.md` 并继续其他独立工作；只有产品边界或不可替代责任必须立即裁决时才显示阻塞询问。
- 产品负责人于 2026-12-08 23:58:35 授权：A/B/C 型裁决默认采用推荐项并记录，不再弹窗；只有必须本人完成的真实设备、账户、语音、现场操作或签字才弹窗等待。
- 产品负责人于 2026-12-09 00:28:00 更新等待方式：本人验证项保存为 `WAITING_USER`，等有空处理，不打断开发回合。
- Developer ID/公证路线已由产品负责人明确排除，不再作为当前等待项。
- 修改时间：2026-12-09 19:17:49（Asia/Shanghai）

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
- Top 20 App 适配矩阵：[APP-ADAPTER-MATRIX.md](APP-ADAPTER-MATRIX.md)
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
