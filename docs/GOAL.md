# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng，最终目标是 macOS 语音智能体。当前运行形态是从终端启动的纯语音程序，使用 `whisper.cpp` + `ggml-small.bin` 转写，LLM API 对话，macOS `say` 本机朗读。

当前授权范围包括：

- SwiftUI/AppKit macOS 原生外壳、Python headless 事件桥、菜单栏、HUD、执行与确认卡片、历史、设置和渐进权限引导。
- Developer ID 签名、Hardened Runtime、公证、DMG、干净环境验证和 `reports/distribution.md`。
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

当前进入 macOS App 外壳与分发基础阶段：先完成 PRD 需求映射，再建立 App 阶段可审阅任务，随后验证原生 UI、权限归属、资源打包和分发生命周期。

## 03 当前状态

- 当前任务：T69/T70 等待外部签名与干净 Mac；当前外壳没有剩余可直接完成的发布硬门槛。
- 最近完成任务：见 [TASKS.md](TASKS.md)。
- 最近完整回归：`make test` 通过，Python 279 项测试及 870 个子用例、Swift 12 项测试通过。
- 已完成：任务完成历史只记录在 [TASKS.md](TASKS.md)，本文件只保留当前状态。
- WAITING_USER：T69 等待 Developer ID/公证凭据；T70 等待公证包和干净 Mac；T64–T67/T72 只剩真实麦克风、TCC 授予/撤销、多屏、真实屏幕共享、VoiceOver 实际朗读、跨 App 全局快捷键和真实历史条目；T37 等待真实麦克风命令复测；T51 等待可靠 AEC、独立麦克风或真正流式 ASR。
- BLOCKED：T35 的流式识别改码门槛未通过。
- 前置：T68 已生成签名有效的 ad-hoc App；T71 已准备构建、公证和卸载脚本；T72 已完成双语和字号；T73 已完成 Computer Use 可执行范围的界面现场验收。
- 下一步：完成外部 Developer ID 公证和现场验收；T57 等核心语音改动受“不改核心逻辑”边界约束，需要另行授权。
- 外部账号、真实麦克风和最终干净 Mac 验收在对应任务中保持 `WAITING_USER`，不阻塞本地外壳与构建脚本。
- 修改时间：2026-12-06 08:58:26（Asia/Shanghai）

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
