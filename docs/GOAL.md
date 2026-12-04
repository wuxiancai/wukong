# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng。最终目标是 macOS 语音智能体，但当前只开发 MVP-1：从终端运行、使用麦克风录音、本地转写、调用 LLM API 并朗读回复的纯语音聊天。

本轮授权范围是接入 OpenAI 兼容 LLM API，并以 Qwen 为默认服务商。产品负责人提供 `https://maas.qianwenaiapi.com/compatible-mode/v1`，代码已支持通过 `.env` 更换服务商和模型；当前不接触真实 Key，不发起付费 API 调用。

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

- 阶段与当前任务：T11 OpenAI 兼容层已 `PASSED`，10 项回归测试通过；[T12](TASKS.md#t12) 真实 Qwen 调用为 `WAITING_USER`；[T09](TASKS.md#t09) 真实模型转写同为 `WAITING_USER`。
- 前置任务：T11 已完成；T12 等待 API Key；T09 等待模型文件。
- 已完成：T01–T08 已提交；T10 为 `f7f0ab0`；T11 已完成实现和模拟测试，待提交。
- 下一步：产品负责人在 `.env` 填入 Qwen Key 和可用模型名；随后执行 T12。模型下载完成后再执行 T09。
- WAITING_USER：模型文件仍在下载；Qwen API Key 尚未写入 `.env`。
- BLOCKED：无。
- 修改时间：2026-12-04 23:42:06（Asia/Shanghai）

## 04 唯一指针

- 最近完成任务：[docs/TASKS.md#t11](TASKS.md#t11)
- 等待验收：[docs/TASKS.md#t12](TASKS.md#t12)
- 等待验收：[docs/TASKS.md#t09](TASKS.md#t09)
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
