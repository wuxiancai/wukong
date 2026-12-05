# DaSheng 语音智能体

DaSheng 的最终目标是 macOS 语音智能体。当前已完成 **MVP-1 纯语音聊天、连续会话、剪贴板朗读、安全系统状态查询和 3 条音量快路径**。

当前版本可以完成麦克风录音、本地 Whisper large-v3-turbo 转写、LLM 对话和 MLX-Audio 朗读，也支持 3 条音量语音指令。

## 当前范围

当前语音链路：

```text
终端启动 -> 连续会话 -> 麦克风录音 -> 本地 Whisper large-v3-turbo 转写
-> 3 条音量快路径
   命中 -> osascript 执行 -> MLX-Audio 朗读确认
   疑似音量指令未命中 -> 提示重说，不调用 LLM
   普通文本 -> LLM API 回复 -> MLX-Audio 朗读 -> 等待下一轮
```

当前明确不做：

- 除音量设置、相对音量和静音外的其他系统控制
- App 操作
- 唤醒词
- 语音打断
- GUI
- 打包成 `.app`

当前范围的唯一入口见 [docs/GOAL.md](docs/GOAL.md)。[docs/MVP-1语音链路.md](docs/MVP-1语音链路.md) 是后续音量增量之前的历史基线。

## 运行环境

- Apple Silicon Mac
- Python 3.12
- `sounddevice 0.5.6`
- `numpy 2.5.5`
- `pytest 9.2.0`

第一次使用时，在项目根目录依次执行：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

程序启动时会自动使用项目里的 `.venv`，不需要每次手动激活。

本地模型文件放置如下。使用模型仓库的完整目录结构，子目录内的配置和权重保持成套。

| 用途 | 路径 | 模型来源 |
| --- | --- | --- |
| 语音识别 | `models/whisper/` | [MLX 格式的 Whisper large-v3-turbo](https://huggingface.co/mlx-community/whisper-large-v3-turbo)，包含 `config.json` 和 `weights.safetensors` |
| 语音朗读 | `models/qwen3-tts-0.6b-8bit/` | [MLX Community 的 Qwen3-TTS 0.6B CustomVoice 8-bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-8bit)，包含根目录配置、权重与 tokenizer 文件，以及 `speech_tokenizer/` 内的配置和权重 |

两个模型均从指定目录读取。朗读首次使用时加载模型，同一会话后续朗读复用模型。默认音色为 Vivian，由模型自动选择语言。

## 运行

在项目根目录执行：

先创建本地配置：

```bash
cp .env.example .env
open -e .env
```

在 `.env` 中填写：

```text
LLM_PROVIDER=qwen
LLM_API_KEY=你的 API Key
LLM_MODEL=qwen-plus
```

`.env` 已被 Git 忽略，不会提交 API Key。

查看当前服务商和 Key 可用的模型：

```bash
python main.py --list-models
```

不录音，单独验证 LLM：

```bash
python main.py --ask-text "请用一句话介绍你自己。"
```

程序应输出：

```text
助手回复：……
```

内置服务商预设：

- `qwen`：`https://maas.qianwenaiapi.com/compatible-mode/v1`
- `openai`：`https://api.openai.com/v1`
- `deepseek`：`https://api.deepseek.com/v1`
- `custom`：使用 `.env` 中的 `LLM_BASE_URL`

切换模型时修改 `LLM_MODEL`；切换服务商时同时修改 `LLM_PROVIDER`、`LLM_API_KEY` 和 `LLM_MODEL`。不同服务商的模型名不同，可先用 `--list-models` 查询。

完整语音聊天运行：

```bash
python main.py
```

程序会显示版本号和当前麦克风，例如：

```text
DaSheng 语音智能体 0.1.0
输入设备：MacBook Air麦克风
准备好了吗？按 Enter 开始录音...
```

录音步骤：

1. 第一次按 Enter，开始录音。
2. 对着麦克风说一句话。
3. 第二次按 Enter，结束录音。

结束后应看到类似输出：

```text
录音时长：3.25 秒
正在使用本地 Whisper large-v3-turbo 转写...
识别结果：你好，我想测试语音功能。
```

录音在本地转写完成后自动清理。识别结果显示在终端，进入普通聊天时会把识别文本发给配置的 LLM，朗读在本机合成。

一轮结束后程序不会退出，而是等待下一轮。每轮仍按两次 Enter。连续会话控制：

- 说“再说一遍”重播上一条助手回复，不重新执行原指令。
- 说“别出声，只显示文字”进入静音模式，终端显示 `[静音模式]`，之后只显示文字。
- 说“恢复朗读”关闭静音模式。
- 说“退出对话”或“结束对话”结束程序。

朗读明确来源的文字：

- 说“朗读剪贴板内容”读取并朗读当前剪贴板中的文本。
- 说“读一下上一条回复”重播上一条助手回复。
- 剪贴板超过 500 字时先询问；说“全读”才读，说“不读”取消。
- 剪贴板正文不会显示在终端、写入文件、发送给 LLM 或保存到 Git。

随后程序先匹配以下 3 条音量快路径：

- 音量调到 `30%`。
- 大声一点 / 小声一点。
- 静音 / 取消静音。

命中时终端显示“命中音量快路径”，执行系统音量操作并朗读简短确认，例如“音量 30%”。

如果文本明显像音量指令但没有命中，例如“应量调到30%”，终端显示“未命中音量快路径：疑似音量指令”，朗读“我没听清这条音量指令，请再说一次”，不会调用 LLM。

系统状态查询支持：

- “现在几点”
- “今天几号 / 今天星期几”
- “还剩多少电”
- “磁盘还剩多少空间”
- “本机 IP”
- “我连的哪个 Wi-Fi”
- “当前音量多少”
- “CPU 占用多少”
- “我有哪些快捷指令 / 有没有跟备份相关的”

命中时终端显示“命中系统状态快路径”，结果来自本机命令或系统信息，不调用 LLM。

只读文件查找支持“找一下 README 文件”“搜索下载文件夹里的 PDF”“找一下上周的报价单”“找一下昨天的代码”等表达。支持 PDF、图片、文档、代码类型，以及今天、昨天、最近 N 天、上周时间过滤。命中时显示“命中文件查找快路径”，最多朗读前三项；不会打开、移动、重命名或删除文件。

普通文本会在终端显示“进入 LLM 聊天”，再请求 LLM 回复并使用 MLX-Audio 朗读。

如果 macOS 第一次弹出麦克风权限请求，需要允许终端或 Python 使用麦克风。若没有声音或提示没有输入设备，打开“系统设置 → 隐私与安全性 → 麦克风”，允许当前终端应用访问麦克风后重新运行。

不录音，只测试中文朗读：

```bash
python main.py --say-text "你好，我是大圣。"
```

模型加载后应该听到 Vivian 音色说“你好，我是大圣”。该命令也可独立检查本地 TTS 模型文件是否齐全。

如果不启动麦克风，只检查 Python 环境和版本，执行：

```bash
python main.py --version
```

应只看到：

```text
DaSheng 语音智能体 0.1.0
```

## 开发和验证规则

- 每次改动都提供「如何验证」的命令和预期结果。
- 一次只改一处。
- 任务完成时立即同步任务、GOAL 和其他当前状态文档。
- 通过验证后提交一次本地 Git commit，并在最终 commit 上创建任务级 annotated tag。
- tag 不得移动或删除；回退优先使用 `git revert`。
- 安装依赖、更换方案或配置 API Key 前先询问产品负责人。

完整规则见 [AGENTS.md](AGENTS.md) 和 [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md)，项目当前状态见 [docs/GOAL.md](docs/GOAL.md)。

固定回归验证：

```bash
source .venv/bin/activate
python -m pytest
```

## 数据与隐私

- API Key 只能放在本地 `.env`，不得提交到 Git。
- 临时录音为 `*.wav`，不会提交到 Git。
- 录音和运行数据不会提交到 Git；经过确认的技术报告 `reports/volume_spike.md` 除外。
- 每轮录音使用独立临时目录，转写成功或失败时都会自动清理。

## 当前状态

默认本地语音链路使用 Whisper large-v3-turbo 转写，以及 MLX-Audio 配合 Qwen3-TTS 0.6B CustomVoice 8-bit 朗读。麦克风转写、系统时间查询与扬声器朗读已实测通过。

历史 MVP-1 验收记录见 [测试报告](docs/TEST-REPORT.md#历史验收)。

当前已支持连续会话、静音/恢复朗读、上一回复重播、明确退出、剪贴板上一条回复朗读、长文本确认、音量快路径、路由提示、疑似漏命中澄清、只读系统状态查询（含 Wi-Fi SSID）、只读文件查找和快捷指令只读列表。后续功能需要另立任务，不自动扩展到选中文本读取、barge-in、朗读中停播、语速调整、App、窗口、GUI、私有 API 或高风险系统控制。
