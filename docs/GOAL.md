# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng。最终目标是 macOS 语音智能体，但当前只开发 MVP-1：从终端运行、使用麦克风录音、本地转写、调用 LLM API 并朗读回复的纯语音聊天。

本轮授权范围是修复系统 Python 启动错误。真实失败现象为 `python main.py` 找不到项目 `.venv` 内的 `numpy`。修复已完成：同一命令会自动使用项目 `.venv`，并提供 `--version` 无麦克风检查；未修改录音方案，未接入 whisper.cpp、LLM 或 `say`。

## 02 最终交付

MVP-1 的最终交付是一个可在 macOS 终端启动的纯语音聊天程序，完成：

1. 麦克风录音。
2. 本地 `whisper.cpp` 转写。
3. LLM API 对话。
4. macOS `say` 朗读。

本任务可核验的交付是：

- 运行 `python main.py --version` 不再出现 `ModuleNotFoundError`。
- 系统 Python 启动后自动切换到项目 `.venv`。
- 固定回归测试覆盖本次真实失败。
- `README.md` 明确无需手动激活虚拟环境。

## 03 当前状态

- 阶段与当前任务：录音功能和启动环境修复均已完成。[T05](TASKS.md#t05) 状态为 `PASSED`，当前停在 whisper.cpp 安装与模型下载决策前。
- 前置任务：T01–T04 均已 `PASSED`，T05 的直接前置 T04 已满足。
- 已完成：T01 已提交为 `e6b290d`，T02 已提交为 `645dddb`，T03 已提交为 `9f3a268`，T04 已提交为 `78eecff`。T05 已通过真实失败回归和固定测试，待提交。
- 下一步：产品负责人下载 `ggml-small.bin` 后，确认是否允许通过 Homebrew 安装 `whisper.cpp==1.9.6`，然后创建转写任务。
- WAITING_USER：模型文件尚未下载；Homebrew 安装 `whisper.cpp` 尚未获得授权；LLM 供应商、模型和 API Key 仍未确认。
- BLOCKED：无。
- 修改时间：2026-12-04 22:53:17（Asia/Shanghai）

## 04 唯一指针

- 最近完成任务：[docs/TASKS.md#t05](TASKS.md#t05)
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
