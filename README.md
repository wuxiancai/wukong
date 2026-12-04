# DaSheng 语音智能体

DaSheng 的最终目标是 macOS 语音智能体。当前只开发 **MVP-1：纯语音聊天**。

当前版本是项目骨架，只会打印版本号。它还不能录音、转写、调用 LLM 或朗读。

## 当前范围

MVP-1 只验证这一条链路：

```text
终端启动 -> 麦克风录音 -> 本地 whisper.cpp 转写
-> LLM API 回复 -> macOS say 朗读
```

当前明确不做：

- 系统控制
- App 操作
- 唤醒词
- 语音打断
- GUI
- 打包成 `.app`

详细范围见 [docs/MVP-1语音链路.md](docs/MVP-1语音链路.md)。

## 运行环境

- macOS
- Python 3.12
- 当前版本不需要第三方 Python 包

可以使用已经安装的 Python 3.12，也可以在项目目录创建独立环境：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

虚拟环境是可选步骤；当前版本不安装依赖。

## 运行

在项目根目录执行：

```bash
python3 main.py
```

当前预期输出：

```text
0.1.0
```

## requirements.txt

`requirements.txt` 目前只记录后续计划依赖，没有启用安装项。

安装 Python 第三方依赖前，必须先与产品负责人确认。`whisper.cpp` 和本地模型也不在当前骨架中。

## 开发和验证规则

- 每次改动都提供「如何验证」的命令和预期结果。
- 一次只改一处。
- 每完成一个任务提交一次本地 Git commit。
- 安装依赖、更换方案或配置 API Key 前先询问产品负责人。

完整规则见 [AGENTS.md](AGENTS.md)，项目当前状态见 [docs/GOAL.md](docs/GOAL.md)。

## 数据与隐私

- API Key 只能放在本地 `.env`，不得提交到 Git。
- 临时录音为 `*.wav`，不会提交到 Git。
- `reports/`、缓存和本地虚拟环境不会提交到 Git。

## 下一步

当前只确认 Python 入口能运行。下一步需要产品负责人确认两件事：

1. 是否允许安装 `sounddevice` 等录音依赖。
2. 终端里采用什么方式开始和结束录音。

确认后再实现麦克风录音；不会提前接入系统控制、GUI 或 API Key。
