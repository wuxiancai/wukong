# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng。最终目标是 macOS 语音智能体，但当前只开发 MVP-1：从终端运行、使用麦克风录音、本地转写、调用 LLM API 并朗读回复的纯语音聊天。

本轮授权范围是准备本地 `whisper.cpp` 与模型目录。系统 Python 启动错误已经修复；当前只创建下载位置、官方地址和忽略规则，不代替产品负责人下载大文件，不安装 `whisper.cpp`，不接入 LLM 或 `say`。

## 02 最终交付

MVP-1 的最终交付是一个可在 macOS 终端启动的纯语音聊天程序，完成：

1. 麦克风录音。
2. 本地 `whisper.cpp` 转写。
3. LLM API 对话。
4. macOS `say` 朗读。

本任务可核验的交付是：

- `models/` 明确记录 `ggml-small.bin` 的官方地址、大小、SHA-256 和目标位置。
- `third_party/` 明确记录 Homebrew 安装方式及手动源码下载位置。
- 模型和本地编译资源不会进入 Git。

## 03 当前状态

- 阶段与当前任务：录音、启动环境修复与本地资源目录已完成。[T06](TASKS.md#t06) 状态为 `PASSED`，当前等待产品负责人下载模型并确认 `whisper.cpp` 安装。
- 前置任务：T01–T05 均已 `PASSED`，T06 的直接前置 T05 已满足。
- 已完成：T01 为 `e6b290d`，T02 为 `645dddb`，T03 为 `9f3a268`，T04 为 `78eecff`，T05 为 `274608e`。
- 下一步：产品负责人下载 `models/ggml-small.bin`；确认后通过 Homebrew 安装 `whisper.cpp 1.9.6`，再创建转写任务。
- WAITING_USER：模型文件尚未下载；Homebrew 安装 `whisper.cpp` 尚未获得授权；LLM 供应商、模型和 API Key 仍未确认。
- BLOCKED：无。
- 修改时间：2026-12-04 22:53:46（Asia/Shanghai）

## 04 唯一指针

- 最近完成任务：[docs/TASKS.md#t06](TASKS.md#t06)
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
