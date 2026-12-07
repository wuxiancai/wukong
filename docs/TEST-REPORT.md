# DaSheng 测试报告

最后更新：2026-12-08 00:25:41（Asia/Shanghai）

## 记录边界

本文只保存当前可复现的测试环境、命令、聚合结果和已知缺口，不保存逐任务完成历史。任务状态、完成时间、定向测试证据和 tag 只查 [TASKS.md](TASKS.md)；具体技术探针的原始测量见 `reports/`。

## 当前基线

- 最近完整回归：`make test`，2026-12-08 00:14:24（Asia/Shanghai）。
- 结果：Python 410 项测试通过，910 个子用例通过；Swift Package 36 项测试通过。
- 本机构建：`.build/macos-app/DaSheng.app` Bundle SHA-256 为 `2fcb3c26a577ef3796dd55fcc8740c3daa26f856bf1d4c7f88129f5a37f9e047`；自用 ZIP SHA-256 为 `6d4fd9864081d2f21054d9f3818572e06611b989084a5e0f6e42697b00898076`，大小 `464,030,077` 字节。
- 批次状态：当前代码完整 `make test` 已通过；新的 `.build/macos-app/DaSheng.app` 已重建并通过签名、Info.plist、资源与 Whisper 转写核验。旧构建保留于 `.build/macos-app.previous-20261207-211908`；本机 ZIP 仍是旧代码版本，批次收口前需刷新。当前 App 的现场 HUD 显示缺少 `LLM_API_KEY`，因此本轮未形成可重复的语音回答验收。新构建细节见 `evidence/T90/20261207-212228/build-verification.md`。
- 文档检查：USS `check-state.py docs` 通过。
- 补丁检查：`git diff --check` 通过。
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
410 passed, 910 subtests passed
```

文档一致性：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
git diff --check
```

预期：两条命令均无错误输出，退出码为 0。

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

- T90：新构建历史重跑显示 R3/锁屏/音量30%待确认卡片，截图时剩余10秒；之后 HUD 回到空闲。负责人报告仍无法打断播报；未观察到实时确认、系统锁屏或重新登录。屏幕锁定探针为 `unknown`，不作证据。
- T91/T93：当前代码完整自动回归和新 App 构建核验通过。负责人报告无法打断播报，且当前 HUD 缺少 `LLM_API_KEY`，真实停播接续/实时确认及审计字段现场核对保持等待。
- T92：真实系统安全输入在活动录音中已触发自动停止；公开探针在输入期间为 true、麦克风未占用，取消后探针回 false；负责人显式恢复后 HUD 空闲且暂停提示清除。锁屏拒执仍因公开状态探针为 `unknown` 而 blocked，产品负责人选择继续保持 blocked；现场细节见 `TASKS.md`。
- T111：当前供应商接口缺少账户级不训练证据，产品决定尚待弹窗记录。
- 冻结参数 `F-00`–`F-36`、§15 自检证据、NFR/S 场景数据与六方签字仍未齐全。
- 外部干净 Mac 安装与渐进授权检查等待产品负责人提供受信任设备或新账户。
- T51：Apple Speech 在真实 TTS 朗读中已连续 4 次命中，单说“停”可用；最佳 `cue-to-exit` 为 `2007.3 ms`，仍高于 `200 ms` 目标。
- T35：流式识别候选没有达到改码门槛，当前保持 `BLOCKED`。
- Accessibility 仍未完成 Top 20 App × 6 能力矩阵和 SP-08 的 150 ms 性能底线。
- Vision OCR 完整往返 P95 仍高于 SP-13 的 800 ms 目标。
- 跨 App 安全写入的真实 Notes、微信、Numbers、提醒事项矩阵仍需产品负责人现场验收。
- T97 截图验收留下的桌面和下载 PNG 尚未删除。

开放等待项只以 [WAITING_USER.md](WAITING_USER.md) 为准。
