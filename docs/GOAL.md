# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng。最终目标是 macOS 语音智能体，但当前只开发 MVP-1：从终端运行、使用麦克风录音、本地转写、调用 LLM API 并朗读回复的纯语音聊天。

本轮授权范围是完成真实模型转写与完整语音验收。模型、真实 `whisper.cpp` 转写、Qwen 回复和 `say` 朗读均已验证；仅剩产品负责人使用真实麦克风完成一次现场对话。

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

## 03 当前状态

- 阶段与当前任务：T09 真实转写已 `PASSED`；真实 Qwen 和 `say` 也通过。当前唯一任务为 [T14](TASKS.md#t14)，状态 `WAITING_USER`，执行真实麦克风现场验收。
- 前置任务：T14 的直接前置 T09、T10、T12、T13 均已完成。
- 已完成：T01–T08 已提交；T10 为 `f7f0ab0`，T11 为 `81b2d8e`，T12 为 `f7457aa`，T13 为 `2c7a748`；T09 真实转写已验证，待提交。
- 下一步：产品负责人运行 `python main.py`，说一句中文并确认完整回复与朗读。
- WAITING_USER：真实麦克风端到端验收尚未执行。
- BLOCKED：无。
- 修改时间：2026-12-05 00:43:49（Asia/Shanghai）

## 04 唯一指针

- 当前任务：[docs/TASKS.md#t14](TASKS.md#t14)
- 验收报告：[docs/TEST-REPORT.md](TEST-REPORT.md)
- 交接记录：[docs/HANDOFF.md](HANDOFF.md)
- 产品需求草案：[docs/macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)
- MVP-1 语音链路：[docs/MVP-1语音链路.md](MVP-1语音链路.md)
- 项目规则：[AGENTS.md](../AGENTS.md)

## 05 开发原则

- 当前只做 MVP-1 纯语音聊天，不提前实现系统控制、App 操作、唤醒词、语音打断、GUI 或 `.app`。
- 单文件优先，函数清晰，中文注释。
- 一次只改一处，每完成一个任务提交一次。
- 安装依赖、换方案、申请 API Key 前先获得产品负责人同意。
- 每个改动提供面向非程序员的验证命令和预期结果。

## 06 执行规则

先读本文件，再按链接核对当前任务与证据。任务记录和验证结果先落盘，再刷新本文件。按任务依赖推进；遇到产品负责人决定、依赖安装或凭据需求时记录 `WAITING_USER`，得到实际确认后再继续。
