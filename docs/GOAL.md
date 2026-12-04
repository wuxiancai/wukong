# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng。最终目标是 macOS 语音智能体，但当前只开发 MVP-1：从终端运行、使用麦克风录音、本地转写、调用 LLM API 并朗读回复的纯语音聊天。

本轮授权范围是 T04 最小麦克风录音。产品负责人已同意在项目 `.venv` 安装 `sounddevice` 和 `numpy`，并确认采用“第一次回车开始、第二次回车结束”。本任务已完成，当前停止边界是不接入 whisper.cpp、LLM 或 `say`；下一步安装或引入 whisper.cpp 前需要新的产品负责人确认。

## 02 最终交付

MVP-1 的最终交付是一个可在 macOS 终端启动的纯语音聊天程序，完成：

1. 麦克风录音。
2. 本地 `whisper.cpp` 转写。
3. LLM API 对话。
4. macOS `say` 朗读。

本任务可核验的交付是：

- 项目 `.venv` 能从 `requirements.txt` 安装录音依赖。
- 运行 `python main.py` 后按第一次回车开始录音，按第二次回车结束。
- 生成 `reports/recording.wav`，格式为单声道 16 kHz、16-bit PCM。
- `README.md` 提供非程序员可执行的安装、录音和播放验证步骤。

## 03 当前状态

- 阶段与当前任务：基础骨架和最小麦克风录音已完成。[T04](TASKS.md#t04) 状态为 `PASSED`，当前停在 whisper.cpp 安装决策前。
- 前置任务：T01、T02、T03 均已 `PASSED`，T04 的直接前置 T03 已满足。
- 已完成：T01 已提交为 `e6b290d`，T02 已提交为 `645dddb`，T03 已提交为 `9f3a268`。T04 已完成依赖安装、回车录音和 WAV 技术验证；产品负责人仍可试听 `reports/recording.wav` 做最终听感验收。
- 下一步：向产品负责人说明 whisper.cpp 和本地模型的安装方式、下载大小及验证办法，获得同意后创建 T05。
- WAITING_USER：是否允许安装或编译 `whisper.cpp`、下载哪个中文模型；LLM 供应商、模型和 API Key 仍未确认。
- BLOCKED：无。
- 修改时间：2026-12-04 22:44:50（Asia/Shanghai）

## 04 唯一指针

- 最近完成任务：[docs/TASKS.md#t04](TASKS.md#t04)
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
