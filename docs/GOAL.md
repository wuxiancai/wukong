# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng。最终目标是 macOS 语音智能体，但当前只开发 MVP-1：从终端运行、使用麦克风录音、本地转写、调用 LLM API 并朗读回复的纯语音聊天。

本轮授权范围是利用模型下载等待时间接入 macOS `say` 朗读。固定 `Tingting`（zh_CN）音色和 `--say-text` 独立测试已完成，5 项回归测试通过；不依赖模型，不接入 LLM API。

## 02 最终交付

MVP-1 的最终交付是一个可在 macOS 终端启动的纯语音聊天程序，完成：

1. 麦克风录音。
2. 本地 `whisper.cpp` 转写。
3. LLM API 对话。
4. macOS `say` 朗读。

本任务可核验的交付是：

- `speak_text` 使用 `/usr/bin/say -v Tingting`。
- `python main.py --say-text "文字"` 可直接听到中文。
- 空文本或 `say` 失败时给出清楚错误。
- 固定回归测试覆盖朗读命令。

## 03 当前状态

- 阶段与当前任务：录音、本地转写代码、`whisper.cpp` 安装和 `say` 朗读均已完成；[T10](TASKS.md#t10) 状态 `PASSED`；[T09](TASKS.md#t09) 真实模型验收仍为 `WAITING_USER`。
- 前置任务：T10 的直接前置 T04 已 `PASSED`；T09 继续等待模型。
- 已完成：T01–T07 已提交；T08 已提交为 `85ec10f`；T10 已验证 `say` 和 5 项回归，待提交。
- 下一步：等待模型下载完成；收到通知后恢复 T09。LLM 供应商和 API Key 仍待产品负责人决定。
- WAITING_USER：模型文件仍在下载；LLM 供应商、模型和 API Key 仍未确认。
- BLOCKED：无。
- 修改时间：2026-12-04 23:28:07（Asia/Shanghai）

## 04 唯一指针

- 最近完成任务：[docs/TASKS.md#t10](TASKS.md#t10)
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
