# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng。最终目标是 macOS 语音智能体。当前已完成 MVP-1 纯语音聊天，并完成 3 条音量快路径增量。

本轮授权范围首先是完成真实模型转写与完整语音验收。真实麦克风、`whisper.cpp` 转写、Qwen 回复和 `say` 朗读均已完成，产品负责人确认一切正常；MVP-1 功能验收通过。

另按独立授权完成 SP-11 的音量控制 spike，验证 `osascript` 可设置并回读系统输出音量。当前新增授权只把其中 3 条音量快路径接入产品，形成第一个“语音控制电脑”闭环；其他系统控制能力仍不进入本轮。

## 02 最终交付

MVP-1 的最终交付是一个可在 macOS 终端启动的纯语音聊天程序，完成：

1. 麦克风录音。
2. 本地 `whisper.cpp` 转写。
3. LLM API 对话。
4. macOS `say` 朗读。

本任务可核验的交付是：

- `qwen`、`openai`、`deepseek`、`custom` OpenAI 兼容预设。
- `.env` 配置 API Key、模型和可选 base URL。
- `--list-models` 查询可用模型。
- `--ask-text` 不录音地验证 LLM。
- 完整语音路径在本地转写后请求 LLM，再用 `say` 朗读。

独立的 SP-11 技术验证交付是：

- `spikes/volume_probe.py`：只测试系统输出音量的可丢弃探针。
- `reports/volume_spike.md`：可行性、实测耗时、权限观察、坑和下一步建议。

本轮音量快路径增量的交付是：

- `fastpath.py`：只匹配音量数值、相对音量、静音/取消静音 3 条规则，包含归一化和护栏。
- 转写后命中快路径时执行音量操作并朗读确认；未命中继续调用原 LLM。
- `tests/test_fastpath.py`：覆盖正例、负例、执行失败和主链路分流。

## 03 当前状态

- 阶段与当前任务：MVP-1 与 T15–T24 均已 `PASSED`；下一步继续文件查找的 kind/时间参数。
- 前置任务：T09、T10、T12、T13 均已完成，T14 依赖满足；T15 无前置；T16 依赖 T15 已完成。
- 已完成：真实录音 5.69 秒；本地转写为“您好 请用一句话介绍你自己”；Qwen 返回非空回复；产品负责人听到 `say` 中文朗读并确认一切正常。
- SP-11 结果：`0`、`50`、`100`、`150` 四档全部成功；`150` 在执行前钳制为 `100`；最大设置耗时 192.0 ms；未观察到额外授权提示；输入音量未变，原输出音量和静音状态已恢复。
- T16 结果：3 条音量快路径、主链路分流和执行失败提示已完成；22 项回归通过；真实系统音量设置、相对增减、静音和取消静音均验证成功。
- T17 结果：曾将“应量”ASR 误识归一为“音量”；该自动猜测执行已在 T19 被更安全的澄清流程取代。
- T18 结果：文档一致性、完成即记录、任务级 annotated tag 和回退规则已固化；现有 GOAL 漂移已修复。
- T19 结果：终端会明确显示音量快路径或 LLM 路由；疑似音量指令未命中时直接要求重说，不再交给 LLM 假装执行；真实 ASR 文本回归已建立，完整回归 26 项通过。
- T21 结果：时间、日期、电量、磁盘、IP、当前音量和 CPU 状态查询已实现并真实验证；命中时显示“命中系统状态快路径”，不调用 LLM。
- T22 结果：只读 Spotlight 文件查找已实现；普通搜索不会误触发，超过 10 条只朗读前三项，不修改或打开文件。
- T23 结果：50 项审计为 3 项完成、2 项安全子集部分完成、12 项 `WAITING_USER`、33 项排除；独立审查无 Critical，3 个 Important 全部修复。
- T24 结果：Wi-Fi SSID 只读查询已实现；已连接、未连接和关闭状态均有明确回答，当前环境验证未触发额外权限。
- 下一步：继续实现 R079 的 kind 和时间范围过滤；其他人工项保持等待。
- WAITING_USER：13 项，见 [docs/WAITING_USER.md](WAITING_USER.md)。
- BLOCKED：无。
- 修改时间：2026-12-05 06:21:03（Asia/Shanghai）

## 04 唯一指针

- 最近完成任务：[docs/TASKS.md#t24](TASKS.md#t24)
- 上一项完成任务：[docs/TASKS.md#t23](TASKS.md#t23)
- 等待处理：[docs/WAITING_USER.md](WAITING_USER.md)
- 安全审查：[docs/REVIEW.md](REVIEW.md)
- 安全范围：[docs/SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md)
- 文档与 tag 规则：[docs/DOCUMENTATION.md](DOCUMENTATION.md)
- 音量 spike 报告：[reports/volume_spike.md](../reports/volume_spike.md)
- 验收报告：[docs/TEST-REPORT.md](TEST-REPORT.md)
- 交接记录：[docs/HANDOFF.md](HANDOFF.md)
- 产品需求草案：[docs/macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)
- MVP-1 语音链路：[docs/MVP-1语音链路.md](MVP-1语音链路.md)
- 项目规则：[AGENTS.md](../AGENTS.md)

## 05 开发原则

- 当前实现边界以本文件 01–03 和 `TASKS.md` 的 `PASSED` 记录为准：已完成 MVP-1、3 条音量快路径、路由提示、疑似漏命中澄清、只读系统状态安全子集和只读文件查找安全子集；其他系统控制、App、窗口、唤醒词、语音打断、GUI 和 `.app` 尚未授权。
- 单文件优先，函数清晰，中文注释。
- 一次只改一处；任务完成时立即更新文档、验证、提交并创建任务级 annotated tag。
- 安装依赖、换方案、申请 API Key 前先获得产品负责人同意。
- 每个改动提供面向非程序员的验证命令和预期结果。

## 06 执行规则

先读本文件，再按链接核对当前任务与证据。任务记录和验证结果先落盘，再刷新本文件。完成前必须执行 [文档一致性与任务完成规则](DOCUMENTATION.md)，确认当前能力表述、任务状态和 tag 一致后，才能进入下一任务。遇到产品负责人决定、依赖安装或凭据需求时记录 `WAITING_USER`，得到实际确认后再继续。
