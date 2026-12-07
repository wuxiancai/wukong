# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng，最终目标是 macOS 语音智能体。当前运行形态是从终端启动的纯语音程序，使用 `whisper.cpp` + `ggml-small.bin` 转写，LLM API 对话，macOS `say` 本机朗读。

当前授权范围包括：

- SwiftUI/AppKit macOS 原生外壳、Python headless 事件桥、菜单栏、HUD、执行与确认卡片、历史、设置和渐进权限引导。
- 方案 B 本机/受信任 Mac 自用包、Hardened Runtime、ad-hoc 签名、ZIP、校验值和 `reports/distribution.md`。
- 语音聊天、连续会话、剪贴板与上一条回复朗读。
- 音量、静音、只读系统状态、文件查找和快捷指令列表安全子集。
- Accessibility 窗口、选中文本和菜单安全子集。
- 指定且正在运行 App 的 AppleEvents 切换。
- ScreenCaptureKit 当前窗口截图到剪贴板。
- Vision OCR 当前窗口文本提取、读取前提示和上云前脱敏。
- 2–5 步本地任务编排、失败停止、高风险逐步确认和一次澄清。
- 脱敏屏幕总结、解释、问答和跨 App 安全写入。
- Top 50 意图识别、护栏和安全执行边界。

详细任务状态、完成时间、验证证据和 tag 只记录在 [TASKS.md](TASKS.md)。

## 02 当前阶段

当前进入方案 B 自用包收尾与真实验收阶段：不加入 Apple Developer Program、不公证，只完成本机/受信任 Mac 安装、权限、真实功能和交付文档。

## 03 当前状态

- 当前任务：T117 HUD 文字背景自适应已完成；当前没有依赖已满足的 P0/P1 收口项，等待产品负责人集中处理现场验收与授权。
- 最近完成任务：T117 完成 HUD 文字背景自适应；T116 将 HUD 改为普通窗口层级；T114 建立快路径覆盖与误触发基线；T110 补齐永久安全红线的动作族同义覆盖；T109 加入 Thinking 超时本地进度反馈；T108 从 T107 代码刷新本机自用包与校验值；T107 修复历史重跑继承旧确认导致新命令被吞；T106 完成所有 LLM payload 递归脱敏；T105 加入 Wi-Fi 控制；T104 加入云端同意门禁；T103 修复历史操作入口；T94/T100/T101 完成自动实现。T84、T90、T92、T95–T99、T104、T105 仍等待产品负责人现场操作或最终参数确认。详细证据只查 [TASKS.md](TASKS.md)。
- 最近完整回归：`make test` 通过，Python 353 项测试及 893 个子用例、Swift 33 项测试通过。
- 已完成：任务完成历史只记录在 [TASKS.md](TASKS.md)，本文件只保留当前状态。
- WAITING_USER：T90 需要真实操作 R3 卡片；T92 需要真实密码框、锁屏和恢复操作；T95 需要批准 System Events Automation 并验证外观切换；T96 需要真实媒体状态听感；T97 需要真实截图范围与保存；T98 需要真实语速听感；T99 需要真实历史设置切换和磁盘检查；T104 需要云端同意选择与重启验证；T105 需要真实 Wi-Fi 断开/恢复；T111 需要确认默认 `maas.qianwenaiapi.com` 接口的账户级不训练证据；T112 需要决定是否引入全本地问答模型；T113 需要物理键盘验证活动态全局 Esc；T115 需要真实会议软件验证麦克风占用让出；需要决定接受当前约 2 秒的打断降级，或批准 AEC/真正流式 ASR 的核心改造；外部干净 Mac 验收仍需产品负责人提供环境；冻结版 `F-00`–`F-36` 和六方签字仍需产品负责人回填。
- BLOCKED：T35 的流式识别改码门槛未通过。
- 前置：T74 已生成自用 ZIP；T75/T76 已修复真实时间查询和事件协议；T77 已完成真实麦克风与历史闭环；T78 已确认辅助功能重新授权；T79 已修复 Carbon 全局热键并完成 SP-17；T80 已恢复核心权限；T81 已修复执行卡片状态；T82 已完成语音识别与自动化权限闭环；T83/T37 已完成真实麦克风命令复测；T85–T87 已完成球形 HUD 视觉基线；T89 已建立冻结版追溯；T94/T100/T101/T107–T110/T114 已完成自动实现；T115 已有代码候选，等待硬件验收。
- 下一步：当前没有依赖已满足的自动开发项。先由产品负责人集中处理 T90/T92/T95–T99/T104/T105 的现场验收与授权；T90 通过后再启动 T91/T93。
- 操作等待规则：需要产品负责人操作时，先播放提示音，再在当前回合显示无自动关闭时限的阻塞询问和详细步骤，收到实际回复后继续。
- Developer ID/公证路线已由产品负责人明确排除，不再作为当前等待项。
- 修改时间：2026-12-07 08:48:51（Asia/Shanghai）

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
