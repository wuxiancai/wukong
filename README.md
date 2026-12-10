# DaSheng 语音智能体

DaSheng 的最终目标是 macOS 语音智能体。当前可用能力包括 **MVP-1 纯语音聊天、连续会话、剪贴板朗读、安全系统状态查询、3 条音量快路径、Accessibility 安全子集、指定 App 的 AppleEvents 切换、当前窗口截图、Vision OCR 脱敏、2–5 步任务编排、屏幕问答和跨 App 安全搬运**，以及 **Top 50 意图的归一化、护栏和识别覆盖**。macOS 原生外壳已有菜单栏、HUD、权限、历史、设置和本机自用安装包；当前采用未公证的方案 B，仅适合本机或受信任 Mac。

当前版本可以完成麦克风录音、本地 Whisper small 转写和 macOS `say` 朗读，也支持 3 条音量语音指令。云端问答仅在用户明确开启后使用。

## 当前范围

当前语音链路：

```text
终端启动 -> 连续会话 -> 麦克风录音 -> 本地 Whisper small 转写
-> 3 条音量快路径
   命中 -> osascript 执行 -> macOS `say` 朗读确认
   疑似音量指令未命中 -> 提示重说，不调用 LLM
-> Accessibility 权限指令
   窗口、选中文本、菜单 -> 项目内 Swift helper -> 系统权限检查与执行
-> AppleEvents 权限指令
   切换明确且正在运行的 App -> Automation 预检 -> Finder 激活事件
-> ScreenCaptureKit 权限指令
   截当前窗口 -> 打印“正在读取 X” -> 临时 PNG -> 复制图像 -> 删除临时文件
-> Vision OCR 权限指令
   提取当前窗口文字 -> 打印“正在读取 X” -> 捕获 -> OCR -> 脱敏 -> 删除临时文件
-> 多步编排
   2–5 步本地计划 -> 展示计划 -> 逐步校验/重试 -> 高风险逐步确认
-> 跨 App 搬运
   选中文本/窗口 OCR -> 可选变换 -> 高风险确认 -> 激活目标 App -> 写入/回读，不发送
-> Top 50 意图识别
   已接入执行的意图 -> 原有安全入口
   尚未接入执行的意图 -> 朗读“仅完成识别”提示，不执行
   普通文本 -> LLM API 回复 -> macOS `say` 朗读 -> 等待下一轮
```

当前使用边界（本机说明，不是正式发布文案）：

- 截图支持当前窗口、全屏和选区，可本机保存或复制，仍受系统屏幕录制权限和安全检查约束。
- 不执行 Wi-Fi 或蓝牙写入，不控制键盘背光；Wi-Fi 状态只读，无法读取网络名称时如实提示。
- 不提供全本地自由问答；使用云端能力须单独获得授权。首版不接入 MCP，不影响现有快捷指令与语音别名。
- 未接入的能力不因被识别而自动执行；正式对外承诺与分发仍以经核准的发布范围为准。

当前范围的唯一入口见 [docs/GOAL.md](docs/GOAL.md)。[docs/MVP-1语音链路.md](docs/MVP-1语音链路.md) 是后续音量增量之前的历史基线。

## macOS 原生外壳（自用版）

当前提供未公证的自用 ZIP：

```text
.build/local-dist/DaSheng-local.zip
```

详细安装步骤见 [安装大圣（自用版）](docs/安装大圣（自用版）.md)。也可以在项目根目录启动开发版：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong/macos/DaShengApp
swift run DaShengApp
```

预期：

- 菜单栏出现 DaSheng 波形图标。
- 屏幕顶部出现无边框 HUD，显示“空闲”或“正在处理”。
- HUD 或菜单栏点击麦克风后可以开始/停止录音。
- 在任意 App 中按 `Option+Space` 可开始/停止录音；该快捷键使用系统热键注册，不需要“输入监控”。
- Python engine 通过本地 stdin/stdout 事件协议通信，不启动网络服务。

当前自用版已经包含状态、录音/转写状态、回复摘要、执行卡片、高风险确认、撤销入口、最近 100 条本地历史、权限页和基础设置；支持简体中文/英文和字号三档切换。语速偏好已经进入设置界面，但现有 `say` 核心仍使用默认语速，完整生效属于后续语音核心任务。该包没有 Developer ID 或 Apple 公证，其他用户首次打开可能需要手动放行。

本机自用构建默认复用已持久化的 Apple Development 签名身份。从旧 ad-hoc 包首次迁移时，麦克风、辅助功能、屏幕录制、语音识别和自动化各需要最后一次授权；之后重建使用同一 designated requirement，不再因 cdhash 变化反复申请。

当前版本不内置全本地自由问答模型：关闭云端问答时只提供本地命令、本地转写和规则路由；复杂自由问答使用用户显式开启的云端接口。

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

语音识别模型放在 `models/whisper/ggml-small.bin`，由 `whisper.cpp` 加载。[官方 whisper.cpp small 模型](https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin)

朗读使用 macOS 自带的 `say`，默认中文音色为 Tingting。

## Accessibility 权限

窗口、选中文本和菜单操作使用项目内 Swift helper。只有实际执行这些命令时才检查或申请辅助功能权限，程序启动时不会请求。

第一次使用前构建 helper：

```bash
make build-permissions
```

检查当前权限状态，不触发系统弹窗：

```bash
python main.py --permission-status
```

预期看到类似输出：

```text
{"accessibility": true, "ok": true, "screen_capture": true, "vision_ocr": true}
```

当前支持：

- “窗口放左边 / 右半屏 / 居中 / 左上角”等当前前台窗口移动。
- “最大化 / 最小化 / 还原窗口 / 全屏显示”等当前前台窗口大小。
- “终端和 Safari 左右分屏”“Safari、终端和 Finder 三栏平铺”，以及“左上放终端、右上放 Safari、左下放 Finder、右下放备忘录”等 2–4 个已运行 App 的安全布局。
- Safari、Google Chrome 或 Terminal 中“切换到第 3 个标签页”“跳到完整标题那个标签页”等标准 `AXTabGroup` 操作；同名标题有歧义时拒绝，网页正文不写入日志。
- “关闭其他标签页”会先进入单步 R2 高风险确认；确认后只调用当前 App 中唯一匹配的“Close Other Tabs / 关闭其他标签页”菜单项，取消、超时、缺失或多候选均不执行。
- “读一下选中的”读取当前焦点控件的选中文本并朗读，正文不显示在终端。
- “帮我写：……”写入当前焦点控件的选中位置，正文不会出现在命令行参数中。
- “打开文件菜单里的保存”等明确菜单路径调用；删除、移除、清空、发送、付款、关机、重启和退出类菜单拒绝执行。

如果权限缺失，程序会提示打开：

```text
系统设置 → 隐私与安全性 → 辅助功能
```

允许当前终端后重试。权限被撤销后，下一次操作会重新检查并降级，不需要重启程序。

固定夹具验证：

```bash
python spikes/permission_spike.py accessibility
```

命令会启动一个项目内测试窗口，验证窗口 frame、选中文本、菜单和全屏操作，结束后自动关闭。结果和限制见 [Accessibility spike 报告](reports/accessibility_spike.md)。

## AppleEvents Automation

“切到访达”“切换到终端”这类明确目标会通过 AppleEvents 激活已经在运行的 App。目标未运行时只提示先打开，不会擅自启动。

第一次切换某个 App 时，macOS 可能显示自动化授权弹窗。允许后，同一个 App 的后续切换不再弹窗：

```bash
python main.py
```

听到提示后说：

```text
切到访达
```

预期终端显示“命中 AppleEvents 快路径”和“已切换到 Finder”。

如果权限被拒绝或撤销，终端会提示：

```text
系统设置 → 隐私与安全性 → 自动化
```

允许当前终端后重试。程序每次切换都重新检查权限，不缓存授权状态。

独立验证：

```bash
python spikes/permission_spike.py automation
```

已授权时只做无弹窗 Finder 激活；尚未授权时使用：

```bash
python spikes/permission_spike.py automation --prompt
```

结果见 [AppleEvents spike 报告](reports/appleevents_spike.md)。

## 浏览器搜索

浏览器搜索默认使用系统默认浏览器和 Google：

```text
搜索 Swift 教程
搜一下 Swift 教程
```

也可以明确搜索引擎：

```text
在百度搜索 Swift 教程
在必应查 Swift 教程
```

“打开 github.com”这类显式 HTTP(S) 网址会直接交给系统默认浏览器。文件、文件夹和文件类型表达仍走本地文件查找；`file://`、JavaScript、带账号密码的 URL 会被拒绝。

## 运行快捷指令

“运行新建快捷指令”等命令会先读取本机 Shortcut 列表，只接受名称精确匹配，并在执行前显示独立高风险确认。确认后使用固定参数运行：

```text
快捷指令：指定名称
参数：无
```

当前不传参数，也不会创建、修改、删除或导入 Shortcut。

## 自定义语音别名

可以创建只在本项目生效的精确语音别名：

```text
记住，测试时间就是现在几点
```

别名保存在 `.dasheng/aliases.json`，目录权限 `0700`、文件权限 `0600`，并已被 Git 忽略。创建别名属于高风险步骤，终端会先显示映射并要求确认。之后完整说出“测试时间”，程序会按“现在几点”路由。

多个说法可以一次绑定到同一条安全动作序列：

```text
以后我说收工、下班或回家就打开终端、打开Safari和打开Finder
```

三个说法会先全部校验，再原子写入同一目标；保护词、重复说法或任一无效项都会拒绝整批写入。触发别名后仍由既有计划执行器处理，原动作的 R2 确认和风险分级不会降低。

当前支持完整口令精确匹配，以及别名 JSON 的安全导入/导出：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py --export-aliases .build/aliases-export.json
.venv/bin/python main.py --import-aliases .build/aliases-export.json
```

导入会严格校验版本、别名和目标，并与现有配置合并；无效文件不会覆盖现有配置。内部别名目录权限为 `0700`；导出不修改既有目标目录权限，新建的直接目标目录权限为 `0700`，写入的别名文件权限为 `0600`。终端只显示数量和覆盖数，不打印别名正文。当前仍不提供模糊别名、列表、删除或自定义意图 DSL。

## 选择输入设备

先列出当前可输入设备，再用完整名称设置环境变量：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py --list-input-devices
DASHENG_INPUT_DEVICE="你的设备完整名称" .venv/bin/python main.py
DASHENG_INPUT_DEVICE_INDEX=1 .venv/bin/python main.py
```

列表只读取设备信息，不打开录音流。设备名不存在或出现多个同名输入设备时，程序会明确失败，不会猜测目标设备。

屏幕亮度可通过用户创建的 Shortcut 接入：

```bash
DASHENG_BRIGHTNESS_SHORTCUT="你的亮度快捷指令名称" .venv/bin/python main.py
```

Shortcut 会收到 `0`–`100` 的临时文本输入；未配置或名称不存在时不会执行亮度操作。

专注模式使用两个独立的用户 Shortcut：

```bash
DASHENG_FOCUS_ON_SHORTCUT="你的开启专注快捷指令名称" \
DASHENG_FOCUS_OFF_SHORTCUT="你的关闭专注快捷指令名称" \
.venv/bin/python main.py
```

“专注模式60分钟”会把 `60` 作为临时文本输入传给开启 Shortcut；“关闭专注模式”运行关闭 Shortcut 且不传输入。未配置、名称不存在或运行失败时不会执行，也不会进入 LLM。程序只报告 Shortcut 调用结果，真实专注模式状态仍需现场确认。

输入法和夜览也通过用户创建的 Shortcut 接入：

```bash
DASHENG_INPUT_METHOD_SHORTCUT="切换输入法快捷指令名称" \
DASHENG_NIGHT_SHIFT_ON_SHORTCUT="开启夜览快捷指令名称" \
DASHENG_NIGHT_SHIFT_OFF_SHORTCUT="关闭夜览快捷指令名称" \
.venv/bin/python main.py
```

“切换到中文输入法”会把 `中文` 作为临时文本输入传给输入法 Shortcut，“切换输入法”不传输入。夜览使用独立的开启/关闭 Shortcut。键盘背光不在支持范围内。未配置、名称不存在、参数无效或运行失败时不会执行，也不会进入 LLM；真实系统状态仍需现场确认。

### 可选：使用 macOS 原生输入法切换

设置 `DASHENG_NATIVE_INPUT_SOURCE=1` 可测试明确目标（中文、英文、拼音或五笔）。设置了 `DASHENG_INPUT_METHOD_SHORTCUT` 时仍优先使用快捷指令；无目标的「切换输入法」也保留快捷指令路径。原生路径要求普通文本框在前台和已有辅助功能授权，不会自动启用输入法或模拟按键；缺失或多匹配时明确拒绝。图形版的单次启动与验收见 [T157 输入法步骤](docs/acceptance-prompts/T157-system-shortcuts.md)。

## 流式中止

已实现可替换流式 ASR 接口、Whisper 分块后端和 Apple Speech 本地关键词监听。朗读时会启动 `.app` bundle 形式的本地监听器，若检测到“停/停止/取消”会终止 `say`；等待确认或澄清的编排也可以直接取消。

当前真实限制：扬声器播放自身 TTS 时，Apple Speech 的最短停止延迟约 2 秒。短词“停”已连续命中，但未达到 200 ms 目标；当前自用版本接受该降级，低延迟 AEC、独立麦克风或真正流式 ASR 转入后续版本。详情见 [流式中止报告](reports/streaming_stop.md)。

## 撤销最近动作

“撤销刚才的操作”会按逆序恢复最近编排任务中已经验证的可逆状态：

- 输出音量和静音。
- 当前窗口的坐标与尺寸。

每个恢复动作都会校验实际状态。音量、外观恢复失败时可以自动重试 1 次；窗口恢复结果未确认时不自动再移动，请先检查原窗口。失败时会报告已恢复的部分。App 打开、网页搜索、文本写入、文件操作和跨 App 搬运不会生成撤销快照。

## 打开文件与文件夹

“打开下载文件夹”“打开桌面”会打开白名单目录。显式路径也可打开，但只允许 `/Users/wuxiancai` 和 `/Applications` 下存在且唯一的文件或文件夹。

按自然语言搜索文件时必须得到唯一结果；多个结果会要求你说完整路径，不会猜测。当前不支持指定某个 App 打开文件。

## 当前窗口截图

说“截当前窗口”时，程序只捕获当前前台 App 的活动窗口：

1. 终端先显示 `正在读取 <窗口标题>`。
2. 使用 ScreenCaptureKit 生成本地临时 PNG。
3. 把图像复制到剪贴板。
4. 立即删除临时文件。

“截个图”默认指全屏，当前不会执行；“截图保存到桌面”也不会创建永久文件。当前安全子集只支持窗口截图到剪贴板。

独立验证：

```bash
python spikes/permission_spike.py screen-capture
```

该命令会打开项目内测试窗口，连续捕获 5 次，验证 PNG、测试剪贴板和临时文件清理。结果见 [ScreenCaptureKit spike 报告](reports/screencapturekit_spike.md)。

## 当前窗口文字提取

说“提取当前窗口的文字”时，程序会：

1. 终端先显示 `正在读取 <窗口标题>`。
2. 捕获当前活动窗口的临时 PNG。
3. 使用 Vision 识别中英文纯文本。
4. 在终端展示前对密码、银行卡号、身份证号和密钥脱敏。
5. 删除临时图片。

当前只支持纯文本；表格、代码、链接、全屏 OCR 和把结果上传到 LLM 都不在范围内。超过 2000 个字符时终端只展示前 2000 字并标注截断，语音只报总字符数。

独立验证：

```bash
python spikes/permission_spike.py vision-ocr
```

完整权限、降级行为与证据见 [权限矩阵](reports/permission_matrix.md)，OCR 结果见 [Vision OCR spike 报告](reports/vision_ocr_spike.md)。

## 多步任务与跨 App 搬运

一句话包含 2–5 个已支持动作时，程序会先显示计划，再按顺序执行。每个步骤必须通过结果校验；可恢复失败自动重试 1 次，第二次仍失败时停止并列出：

- 已完成步骤。
- 失败步骤和原因。
- 未执行步骤。

示例：

```text
音量调到30%，静音
打开终端，现在几点
窗口放左边，当前音量多少
```

高风险步骤在执行前单独暂停，例如锁屏、退出 App、Shell、文件整理/删除、Shortcut 和跨 App 写入。每次只确认当前高风险步骤。

“把选中的内容总结一下放到备忘录新建一条”会执行安全子集：

1. 读取当前选中文本；没有选中时尝试当前窗口 OCR。
2. 可选使用现有 LLM 总结、翻译或整理。
3. 激活已安装且正在运行的目标 App。
4. 高风险确认后写入当前安全可编辑焦点，并回读验证。

不会按 Enter、发送消息、付款、退出 App 或替换原文。目标 App 没有安全输入焦点时会停止并说明失败原因。

屏幕总结和问答只使用脱敏后的 OCR 文本。完整支持模式、20/20 多步测试数据与限制见 [编排报告](reports/orchestration.md)。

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
DASHENG_CLOUD_CONSENT=1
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

终端模式必须显式设置 `DASHENG_CLOUD_CONSENT=1` 才会发送云端问答；默认 `0`。App 模式使用设置页中的“允许云端问答”开关。

终端一次只接受一种模式。可运行 `./.venv/bin/python main.py --help` 查看用法；拼错选项、缺少值或叠加模式时会直接报错，不进入录音。

不录音，只验证一句话命中的 Top 50 意图：

```bash
python main.py --classify-text "打开深色模式"
```

应输出类似：

```json
{"matched": true, "text": "打开深色模式", "intent": "sys.appearance.toggle", "slots": {"mode": "dark"}, "rid": "R013", "risk": "R1", "path": "fast", "confidence": 0.95}
```

该命令只显示识别结果，不执行外观、系统或文件操作。

多步指令还可只读预览计划：

```bash
./.venv/bin/python main.py --preview-plan "音量调到30%，锁屏"
```

应看到 `executed: false`，第一步为音量 R1，第二步为锁屏 R3、需要确认；反过来的锁屏顺序显示 `invalid_plan`。预览只识别结构化多步和跨 App 候选，不代表系统权限或实时状态已通过，也不会读选中文字、启动确认、调整音量或锁屏。请单独使用此参数，不与问答、朗读等命令组合。

离线评测已标注的录音，不打开麦克风，只使用本地 Whisper：

1. 准备 16 kHz、单声道 Int16 WAV 和同目录的 `cases.json`。每条需填相对于清单的 WAV 路径（也支持绝对路径）、人工标准文本和场景，如下：

   ```json
   [{"wav":"fixture.wav","reference":"现在几点","cohort":"quiet"}]
   ```

2. 从项目目录运行 `./.venv/bin/python -m tools.evaluate_local_asr /路径/cases.json`。结果按 `quiet`（安静）、`office55`（约 55 dB）、`cafe65`（约 65 dB）、`mixed`（中英混说）分组，只显示样本、失败、字词和错误数。工具不测量背景噪声，场景归类由实验记录提供。
3. `error_rate` 是总编辑次数除以总参考字词数（中文按字、英文按词，忽略标点、空白和大小写）。若某组有转写失败，组内错误率为 `null`，命令返回非零，不用剩余样本替它报分。输出不含原文、转写、文件名；合成录音可以验证工具，却不能验收真人识别率。

ASR 观测日志：

- 正常语音会话只把已确认命令意图或受控命令族的原始转写、纠正结果、候选词、意图和路由写入本机 `reports/asr_observations.jsonl`。
- 文件权限设置为仅当前用户可读写，并已被 Git 忽略。
- 日志不包含音频、剪贴板正文、密码、API Key、普通私聊、显式口述或引用内容。
- 查看最近记录：

```bash
tail -n 20 reports/asr_observations.jsonl
```

如果出现“打开生声模式”这类低置信候选，程序会提示“可能是「打开深色模式」”，要求重新说一次完整指令；不会把它当成 App 打开，也不会交给 LLM。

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
正在使用本地 Whisper small 转写...
识别结果：你好，我想测试语音功能。
```

录音在本地转写完成后自动清理。识别结果显示在终端，进入普通聊天时会把识别文本发给配置的 LLM，朗读在本机合成。

显式说“口述模式”后，普通转写只插入当前安全 AX 文本控件的可验证光标位置，不会进入 LLM。“帮我写”和重复上次口述也不会覆盖选中文字；请先把光标放到插入位置。若无法确认是否已写入，请先检查当前文本，不会自动重试。长口述完成后按句末标点自动分段，默认每 3 句一段；原始字符、标点和尾部内容都会保留。临时阈值可在启动命令前通过 `DASHENG_DICTATION_PARAGRAPH_SENTENCES=2` 这类环境变量调整为 1–20，当前不是冻结参数。

要改写，请先在当前应用选中这次要改写的文字，再明确说改写指令。没有选区时不会用上次口述去猜目标；改写后如需恢复，请回原应用检查它的撤销功能，大圣不会向当前焦点写入旧改写快照。

一轮结束后程序不会退出，而是等待下一轮。每轮仍按两次 Enter。连续会话控制：

- 说“再说一遍”重播上一条助手回复，不重新执行原指令。
- 普通问答后说“详细点 / 说详细点 / 展开说说”会基于上一轮问题和回复请求更完整说明。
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

深色/浅色外观切换已接入系统执行。说“打开深色模式”“打开浅色模式”或“切换外观”时，程序执行后回读系统模式；首次执行可能需要在“系统设置 → 隐私与安全性 → 自动化权限”中允许当前终端或 DaSheng 控制 System Events。

媒体控制已接入固定系统媒体键：“暂停播放 / 继续播放”发送播放/暂停键，“下一首 / 上一首”发送对应媒体键。首次使用前需要当前终端或 DaSheng 具备辅助功能权限；播放/暂停是切换键，回复只表示按键已发送，不宣称播放器当前一定处于某个绝对状态。

截图支持当前窗口、全屏和用户选区。未指定范围时默认只截当前窗口；显式说“截全屏”才会捕获整个屏幕。默认复制到剪贴板，也可说“保存到桌面 / 下载 / 文稿”。全屏和选区仍受系统屏幕录制权限约束，取消选区不会产生文件。

设置中的 0.8x–1.6x 语速已经应用到本机 `say -r`，1.0x 保持系统默认参数，不额外改变既有朗读。

设置中的“历史保留”可选择保留 `1–365` 天或不保存转写，默认保留 7 天；选择不保存会删除本地历史文件，之后新会话只保留在当前界面，不再写入磁盘。旧版“保留 7 天”配置会自动迁移；当前默认值和可配置范围仍是临时机制，不回填冻结参数 `F-25`。

设置中的“隐私”区显示近 7 天上云请求次数和数据类型，以及本地历史、上云统计、动作审计和风险审计文件占用。统计文件只含时间戳和四类固定类别，不保存问答、屏幕或选中文本正文；确认清理会删除历史转写与上云统计，但保留云端同意、权限、语音别名及动作/风险审计。

设置中的“允许云端问答”默认关闭。关闭时普通问答、屏幕上下文和跨 App 内容不会发送给 LLM，本地系统命令仍可使用；需要复杂问答时请手动开启。

开启云端问答后，最终 HTTP 请求中的密码、密钥、银行卡号和身份证号等敏感样式文本会先本地脱敏，再发送。

Wi-Fi 开关与重启已按产品决定永久排除，不执行网络切换。只保留 Wi-Fi 状态只读查询；R016 仅完成识别，并明确提示未执行。

多步任务默认有 30 秒执行 deadline；超时后不会启动后续步骤，并会列出已完成、超时和未执行的步骤。可用 `DASHENG_TASK_TIMEOUT_SECONDS` 覆盖。高风险确认默认 30 秒倒计时，可用 `DASHENG_CONFIRMATION_TIMEOUT_SECONDS` 覆盖；两个 30 秒都是当前临时值，不是冻结参数。

云端问答请求默认 5 秒超时。网络或服务失败后会短时熔断，期间直接提示服务暂不可用，不继续占用网络等待；本地音量、状态、文件查找和快捷指令等快路径仍可使用。普通云端问答连续失败时，程序会保留会话并提示检查网络、云端开关或服务状态；成功回复后计数清零。请求超时、熔断时长和连续失败引导阈值可分别用 `DASHENG_LLM_TIMEOUT_SECONDS`、`DASHENG_LLM_CIRCUIT_SECONDS`、`DASHENG_LLM_FAILURE_GUIDANCE_THRESHOLD` 配置；默认 `5`、`30`、`3` 都是当前临时值，不是冻结参数。

如果一句话命中尚未接入执行的 Top 50 意图，例如“把窗口移到另一个屏幕”，终端显示 `命中意图识别：...`，并朗读“已识别意图：...；该能力当前只完成识别，尚未接入执行”。程序不会把“识别成功”当作“操作成功”。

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

普通文本会在终端显示“进入 LLM 聊天”，再请求 LLM 回复并使用 macOS `say` 朗读。

如果 macOS 第一次弹出麦克风权限请求，需要允许终端或 Python 使用麦克风。若没有声音或提示没有输入设备，打开“系统设置 → 隐私与安全性 → 麦克风”，允许当前终端应用访问麦克风后重新运行。

不录音，只测试中文朗读：

```bash
python main.py --say-text "你好，我是大圣。"
```

应该听到 Tingting 音色说“你好，我是大圣”。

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
- 任务完成历史只记录在 `docs/TASKS.md`；其他文档只更新当前状态或指针。
- 通过验证后提交一次本地 Git commit，并在最终 commit 上创建任务级 annotated tag。
- tag 不得移动或删除；回退优先使用 `git revert`。
- 安装依赖、更换方案或配置 API Key 前先询问产品负责人。

完整规则见 [AGENTS.md](AGENTS.md) 和 [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md)，项目当前状态见 [docs/GOAL.md](docs/GOAL.md)，任务状态见 [docs/TASKS.md](docs/TASKS.md)。

固定回归验证：

```bash
source .venv/bin/activate
python -m pytest
```

## 数据与隐私

- API Key 只能放在本地 `.env`，不得提交到 Git。
- 临时录音为 `*.wav`，不会提交到 Git。
- 屏幕截图临时文件使用 `0600` 权限，读取完成后立即删除。
- OCR 原始文本在终端展示或发送给 LLM 前先脱敏；纯粹的文字提取保持本地，不上云。
- 屏幕问答和总结只向现有 LLM 服务商发送脱敏文本，`temperature=0`；屏幕原文不写入日志或会话历史。
- 录音和运行数据不会提交到 Git；经过确认的技术报告 `reports/volume_spike.md` 除外。
- 每轮录音使用独立临时目录，转写成功或失败时都会自动清理。
- 多步编排和常用单步动作的 R0/R1 执行在 `~/Library/Application Support/DaSheng/audit/action-events.jsonl` 记录最小执行元数据，不含转写、参数或正文；纯字符串系统动作只表示处理器返回，不推断成功。R2/R3 继续使用独立强审计。动作审计属于合规记录，不随“清空本机隐私数据”删除。文本改写、撤销、朗读、会话控制和停止只记录结果状态，不记录正文或目标。

## 当前状态

默认本地语音链路使用 `whisper.cpp` 和 `ggml-small.bin` 转写，并用 macOS `say` 的 Tingting 音色在本机朗读。

历史 MVP-1 验收任务见 [T14](docs/TASKS.md#t14)。

当前已支持连续会话、静音/恢复朗读、上一回复重播、明确退出、剪贴板上一条回复朗读、长文本确认、选中文本读取、窗口分屏与大小、安全菜单调用、明确且正在运行的 App 切换、浏览器搜索、指定 Shortcut 运行、自定义语音别名、最近音量和窗口状态撤销、文件与白名单文件夹打开、本机截图及其权限检查、当前窗口纯文本 OCR 与脱敏、2–5 步任务编排、屏幕总结/解释/问答、跨 App 安全写入、音量快路径、显式 Shortcut 的屏幕亮度/专注/输入法/夜览适配器、路由提示、疑似漏命中澄清、只读系统状态查询（含 Wi-Fi 状态，网络名称须可读取）、只读文件查找和快捷指令只读列表。Top 50 意图已全部具备识别、护栏和正负例覆盖，但未接入执行的意图只会安全提示。上述说明只涵盖现有能力和适用条件；不将同类功能、未接入意图或本机验收外推为正式支持。

Top 50 当前任务状态只查 [docs/TASKS.md](docs/TASKS.md)；[reports/coverage.md](reports/coverage.md) 是 2026-12-05 的原始覆盖证据快照，不代表后续执行状态。

Top 20 App 的动作、AX 选择器和当前真实边界见 [APP-ADAPTER-MATRIX.md](docs/APP-ADAPTER-MATRIX.md)；其中“机制”不等于逐 App 已验证。
