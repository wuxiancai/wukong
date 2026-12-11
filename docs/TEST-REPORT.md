# DaSheng 测试报告

最后更新：2026-12-11 18:14:49（Asia/Shanghai）

## 记录边界

本文只保存当前可复现的测试环境、命令、聚合结果和已知缺口，不保存逐任务完成历史。任务状态、完成时间、定向测试证据和 tag 只查 [TASKS.md](TASKS.md)；具体技术探针的原始测量见 `reports/`。

## 当前基线

- 最近完整回归：`make test`，2026-12-11 18:14:49（Asia/Shanghai）。沙箱禁止非本机 IP 连接；SwiftPM 使用外层沙箱。
- 结果：Python 1649 项通过，9 项既有权限夹具跳过，1373 个子用例通过；Swift Package 126 项通过。
- 原生权限 helper：本机兼容判定回归使用隔离编译的原生 helper；下面的 App 与自用 ZIP 仍是既有验签构建，未替换。
- 当前分支上一次开发候选构建见 [T329](TASKS.md#t329)。
- 历史本机构建：`.build/macos-app/DaSheng.app` 是既有验签构建（不含终版分支最新源代码），当时 `scripts/verify_macos_app.sh` 通过 Info.plist、严格签名、资源、PortAudio commit/哈希/运行版本、Homebrew 路径隔离和 Whisper 合成语音转写核验。App 主程序 SHA-256 `8c9c2eeedfedc5c0d2f46751eeb3032364f50b25a05f41935767f13bf186f962`；helper SHA-256 `f19e3b99a2c6f2939256619d98086c976e9551bad97c34b5c1125328ea12ddcb`。
- 音频后端：`sounddevice==0.5.6` 使用官方 PortAudio commit `1240f06f0227ae3d0b4967f41012221c3d7cb6cf`。`make portaudio-fixed` 会重复构建/安装固定库到存在的项目与 App 构建虚拟环境；`make test` 自动执行该步骤。运行版本应显示 `PortAudio V19.7.0-devel, revision 1240f06`。最终 App 内库架构为 arm64，包内 SHA-256 `2d13c4773f0582ed8c5833884a1ac74c1c44ccfef6fbff5b2e5d6eb4b35089b7`。
- 当前 ZIP：`.build/local-dist/DaSheng-local.zip`，大小 `464,171,574` 字节，SHA-256 `27d5b26f32194c7e2d1778869ac79bf9b8fc736b4a1bc0c4f82b39df74487767`；此 ZIP 为结案自用版，不含后续终版改动；校验及安装见 [分发报告](../reports/distribution.md)。
- 文档检查：USS `check-state.py docs`、等待清单双向集合回归、PRD 编号覆盖均通过；`prd_v1.0.md` 只保留残余缺口。
- 补丁检查：`git diff --check` 通过。
- 当前快路径基线：54 项意图、108 正例、324 负例；fixture fast 79 / escalate 29，官方示例 254/254 命中、fast 180 / escalate 74。该均衡语料不代表真实流量，`F-20`/`F-28` 未冻结。
- 平台：macOS，Apple Silicon。
- Python：3.12。
- 转写：Whisper small / `whisper.cpp`。
- 模型：`models/whisper/ggml-small.bin`，大小为 `487,601,967` 字节，SHA-256 为 `1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b`。
- 朗读：macOS `say`。
- HUD：`WKWebView` + `ai-orb-replica.html` 同源 WebGL 渲染器，注入第 2 套柔光薄雾 `HUDOrbSettings.json`；整体亮度为 `0.13`，画布 100% 透明，WebGL 尺寸倍率为 `1.0`，没有额外黑色底层。

## 固定命令

完整回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
make test
```

预期：

```text
1649 passed, 9 skipped, 1373 subtests passed
```

Swift 完整回归应同时显示 `126 tests`、`0 failures`。`make test` 先调用固定 PortAudio 构建/版本安装脚本。

文档一致性：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
git diff --check
```

预期：两条命令均无错误输出，退出码为 0。

AX 窗口选择定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_native_text_edit.py
```

预期：`6 passed`，覆盖辅助窗口前置时三栏、尺寸写回和能力探测仍选择主窗口。

Safari 标签栏 AX 定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_native_tabs.py tests/test_tab_control.py
```

预期：`14 passed, 13 subtests passed`，覆盖网页式 `AXTabGroup` 干扰项被忽略、`AXOpaqueProviderGroup` 标签栏枚举、`AXValue` 选中态、已选中不重复点击、越界和歧义拒绝。真实 Safari 探针可用 `.build/dasheng-permissions ax-tabs --pid <Safari PID>` 核对 4 个非空标签。

PRD 编号覆盖：

```bash
comm -23 \
  <(rg -o 'FR-[A-Z]+-[0-9]+|NFR-[0-9]+' 'docs/macOS 语音智能体 PRD.md' | sort -u) \
  <(rg -o 'FR-[A-Z]+-[0-9]+|NFR-[0-9]+' docs/TASKS.md | sort -u)
```

预期：无输出，表示每个 PRD 编号都能在任务台账中检索到。

意图分类烟测：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py --classify-text "打开深色模式"
```

预期：输出包含 `sys.appearance.toggle`、`R013`、`R1` 和 `mode=dark`，不执行外观切换。

安全文本改写定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_text_rewriting.py tests/test_text_editing.py tests/test_permissions.py tests/test_pipeline.py tests/test_intent_matcher.py
```

预期：`192 passed, 800 subtests passed`，覆盖五种获准改写、直接正式/口语命令、未批准变体拒绝、云端前后上下文变化、失败不改原文和改写撤销。

长口述与 180 秒录音定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_text_editing.py tests/test_long_dictation.py tests/test_pipeline.py tests/test_app_engine.py
```

预期：`145 passed, 13 subtests passed`；两条录音链路都输出 `2,880,000` 帧且保留首尾样本。

普通文本 AX 上下文定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_pipeline.py tests/test_permissions.py tests/test_text_editing.py tests/test_text_rewriting.py
```

预期：`183 passed, 25 subtests passed`；普通口述、重复、删除、撤销均携带当前上下文令牌，受限控件保留选中文本降级。

两 App 窗口布局定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_window_layout.py tests/test_intent_matcher.py tests/test_pipeline.py
```

预期：`121 passed, 794 subtests passed`；左右/上下槽位、失败停止和主链路绕过 LLM 均通过。

多步双 App 布局定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_intent_matcher.py -k multi_action_splits_apps
.venv/bin/python -m pytest -q tests/test_orchestration.py -k window_layout_step
```

预期：三步计划携带 App 列表与布局方向；布局执行失败会停止后续步骤。

标签页安全子集定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_tab_control.py tests/test_permissions.py -k 'tab or menu_titles'
```

预期：只有唯一匹配的标签页菜单项被调用；未适配 App、关闭其他标签和缺失/多候选菜单均不执行。

单目标废纸篓定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q \
  tests/test_file_trash.py \
  tests/test_permissions.py::AccessibilityPermissionTest::test_trash_path_uses_fixed_native_command \
  tests/test_pipeline.py::PipelineTest::test_file_trash_creates_r3_confirmation_without_executing
```

预期：`8 passed, 7 subtests passed`；单目标校验、固定原生命令、R3 计划生成和语音来源拒绝均通过。

三 App 三栏布局定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q \
  tests/test_window_layout.py \
  tests/test_intent_matcher.py \
  tests/test_pipeline.py
```

预期：`127 passed, 796 subtests passed`；三栏顺序、三等分位置、重复/失败停止和主链路绕过 LLM 均通过。

三 App 打开并三栏布局定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q \
  tests/test_intent_matcher.py \
  tests/test_orchestration.py \
  tests/test_pipeline.py
```

预期：`171 passed, 819 subtests passed`；四步计划、重复 App 拒绝和现有两 App 路径均通过。

语音别名配置定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_alias_store.py tests/test_cli_alias_config.py
```

预期：`10 passed, 4 subtests passed`；导入合并、无效配置不覆盖、权限继承和 CLI 输出均通过。

别名创建优先级定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q \
  tests/test_intent_matcher.py \
  tests/test_orchestration.py \
  tests/test_pipeline.py
```

预期：`172 passed, 819 subtests passed`；别名创建与普通多动作分流正确。

Top 20 适配矩阵结构检查：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python - <<'PY'
from pathlib import Path
text = Path("docs/APP-ADAPTER-MATRIX.md").read_text(encoding="utf-8")
print("apps_found=20" if text.count("| Safari |") else "apps_found=missing")
PY
```

预期：矩阵包含 20 个 App 和 C1–C6；详细结构检查结果见 [APP-ADAPTER-MATRIX.md](APP-ADAPTER-MATRIX.md)。

Top 20 运行中 App 只读探针：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python scripts/probe_top20_accessibility.py
```

预期：输出脱敏 JSON，包含当前运行中的 Top 20 App、C1 窗口数量、C5 菜单标题数量和 C6 焦点角色；不包含标题或正文。

AX 可写性只读探针：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python scripts/probe_top20_accessibility.py
```

预期：`c2_c3_c4` 只包含 settable/readable 布尔值，不包含窗口、菜单或控件正文。

输入设备选择定向回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python -m pytest -q tests/test_audio_input.py tests/test_long_dictation.py
```

预期：`6 passed, 2 subtests passed`；默认输入、精确名称、歧义拒绝和终端/App 设备参数均通过。

输入设备列表定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_audio_input.py tests/test_cli_audio_devices.py tests/test_long_dictation.py
```

预期：`8 passed, 2 subtests passed`；设备过滤、JSON CLI、默认/精确选择和录音参数均通过。

输入设备索引定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_audio_input.py tests/test_cli_audio_devices.py tests/test_long_dictation.py
```

预期：`10 passed, 5 subtests passed`；索引、冲突、越界、输出设备和录音参数均通过。

屏幕亮度 Shortcut 定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_brightness_shortcut.py
```

预期：`5 passed`；未配置/名称不存在拒绝、临时输入传递和主链路不进入 LLM 均通过。

专注模式 Shortcut 定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_focus_shortcut.py
```

预期：`6 passed`；开启/关闭配置、可选分钟输入、无时长开启、未配置/名称不存在/运行失败拒绝和主链路不进入 LLM 均通过。

输入法、夜览与键盘背光 Shortcut 定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_system_shortcuts.py
```

预期：`8 passed, 10 subtests passed`；目标输入、无输入循环、夜览独立 Shortcut、键盘值/动作、无效参数、名称不存在、运行失败和主链路不进入 LLM 均通过。

四 App 2×2 布局定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_window_layout.py tests/test_intent_matcher.py tests/test_orchestration.py tests/test_pipeline.py
```

预期：`186 passed, 850 subtests passed`；四 App frame 顺序、重复/未运行拒绝、五步打开/平铺、现有两/三 App 路径和主链路不进入 LLM 均通过。

多说法语音别名定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_alias_store.py tests/test_intent_matcher.py tests/test_orchestration.py tests/test_pipeline.py
```

预期：`190 passed, 852 subtests passed`；多说法解析、整批原子校验、保护词/重复拒绝、同目标绑定和 R2 计划复用均通过。

标签页 AX 序号/标题定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_permissions.py tests/test_tab_control.py tests/test_intent_matcher.py tests/test_pipeline.py
```

预期：`196 passed, 834 subtests passed`；标签组读取、序号/唯一标题、已选中状态、越界/歧义/无标签组拒绝和主链路不进入 LLM 均通过。

连续云端失败引导定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_pipeline.py
```

预期：`101 passed, 13 subtests passed`；连续失败不退出、阈值引导、成功清零和本地快路径继续可用均通过。

意图执行状态元数据定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_intent_matcher.py -k execution_status
.venv/bin/python tools/generate_intent_coverage.py
```

预期：`1 passed`；覆盖报告中的“已执行 / 部分执行 / 等待 GUI / 仅识别”与当前路由一致。

关闭其他标签页 R2 定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_tab_control.py tests/test_orchestration.py tests/test_pipeline.py
```

预期：`163 passed, 53 subtests passed`；确认前不调用菜单、确认后唯一菜单执行、取消/超时/缺失/失败停止均通过。

云端超时与熔断配置定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_llm.py -k 'timeout_env or circuit_duration'
```

预期：`2 passed, 6 subtests passed`；合法覆盖、非法回退、实际超时传入和熔断到期时间均通过。

任务与确认超时配置定向回归：

```bash
.venv/bin/python -m pytest -q tests/test_orchestration.py -k 'timeouts_accept_env or timeout_env_is_used or confirmation_deadline_uses_env'
```

预期：`3 passed, 6 subtests passed`；默认、覆盖、非法回退、任务 deadline 和确认 deadline 均通过。

真实语音入口：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py
```

预期：终端引导录音、显示转写结果，并按意图执行安全本地路径或进入 LLM 聊天。

## 当前测试层级

- fast path、意图归一化、风险护栏和主链路由单元测试。
- 音量、状态查询、文件查找、快捷指令列表和应用打开回归。
- 连续会话、剪贴板、朗读、别名和撤销回归。
- Accessibility、AppleEvents、ScreenCaptureKit 和 Vision OCR 的原生适配器测试，使用固定夹具或 mock 验证权限缺失、撤销和失败降级。
- 2–5 步编排 fixture、失败重试、停止汇报、高风险确认和一次澄清回归。
- 屏幕问答只使用脱敏文本，并覆盖权限、OCR、空屏幕和 LLM 失败。
- 后台监听、流式 ASR 接口和 `say` 终止接口回归。
- HUD JSON 解码、真实 `audio_level`/频谱事件、识别态派生、透明非激活窗口、单球底层尺寸和资源打包验证。

逐项测试命令、定向结果和完成证据不在此重复，统一见 `TASKS.md` 的任务记录。

## 当前已知缺口

- T92：真实系统安全输入在活动录音中已触发自动停止；公开探针在输入期间为 true、麦克风未占用，取消后探针回 false；负责人显式恢复后 HUD 空闲且暂停提示清除。锁屏持续运行已取到源码引擎真机证据，本机兼容恢复另以原生 helper 和注入宿主暂停验证。公开探针仍为 `unknown`；终版 App 真人语音验收见 T301；候选 App 主动锁屏等尚未完整验收。现场细节见 `TASKS.md`。
- T111：当前供应商接口缺少账户级不训练证据，产品决定尚待弹窗记录。
- FR-SYS-02：当前 macOS 没有可用公开亮度 API 或 `brightness` CLI；T151 适配器已实现，本机快捷指令与终端语音证据见 [T148](TASKS.md#t148)；不等同于菜单栏持久配置或外接显示器验证。
- FR-SYS-05：T153 适配器已实现并通过自动回归；本机勿扰开关现场证据见 [T154](TASKS.md#t154)；不等同于验证自动到期。
- FR-SYS-09：T156 已实现输入法、夜览和键盘背光的显式 Shortcut 适配器；中文／英文输入法与夜览开关证据见 [T157](TASKS.md#t157)；键盘背光历史适配器的自动测试不计现场验收。
- FR-APP-03：T159 已实现四个明确运行中 App 的 2×2 直接布局及五步打开/平铺；本机两条现场路线已验证，证据见 T160。
- FR-EXT-03：T162 已支持多条说法原子绑定到同一安全目标；独立 YAML/动作 DSL 和图形化编辑器仍未实现。
- FR-APP-04：T164 已支持标准 `AXTabGroup` 的序号和唯一标题切换；现场证据见 [T165](TASKS.md#t165)；Terminal 的菜单式操作独立，关闭其他标签仍须 R2 确认。
- §8 连续失败：T168 已实现可配置连续云端失败引导，默认 3 次仅作临时值；`F-27` 的真实冻结次数和文案仍待产品负责人确认。
- T126：真实云端改写的 smoke test 已成功；新增真实语音现场被环境无关说话覆盖，因此没有新的真实语音闭环证据。安全 AX 写回复用 T123 已验证路径，不能把自动回归替代为长口述或真实语音验收。
- T128：T127 已证明句末分段与 180 秒录音缓冲不截断；本人真实语音 engine log 约 `105.058` 秒，产品负责人明确接受该时长并要求标记成功。该裁决只适用于当前本机自用，不是冻结参数，不回填 `F-17`。
- 冻结参数 `F-00`–`F-36`、§15 自检证据、NFR/S 场景数据与六方签字仍未齐全。
- 外部干净 Mac 安装与渐进授权检查等待产品负责人提供受信任设备或新账户。
- T51：Apple Speech 在真实 TTS 朗读中已连续 4 次命中，单说“停”可用；最佳 `cue-to-exit` 为 `2007.3 ms`，仍高于 `200 ms` 目标。
- T35：流式识别候选没有达到改码门槛，当前保持 `BLOCKED`。
- Accessibility 已有 Top 20 App × 6 的只读支持矩阵，但真实逐 App 矩阵仍未完成；SP-08 的 150 ms 性能底线仍未达到，详情见 [APP-ADAPTER-MATRIX.md](APP-ADAPTER-MATRIX.md)。
- Vision OCR 完整往返 P95 仍高于 SP-13 的 800 ms 目标。
- 跨 App 安全写入的真实 Notes、微信、Numbers、提醒事项矩阵仍需产品负责人现场验收。
- T97 截图验收留下的桌面和下载 PNG 尚未删除。

开放等待项只以 [WAITING_USER.md](WAITING_USER.md) 为准。
