# DaSheng 开发交接

最后更新：2026-12-07 11:02:25（Asia/Shanghai）

## 当前检查点

- 当前已授权 macOS App 外壳、渐进权限、菜单栏/HUD、完整交互界面和方案 B 自用分发。
- T64–T68 已完成 Shell、HUD、权限、完整交互界面和 ad-hoc App；T71 已完成分发脚本；T72 已完成双语和字号；T73 已完成 Computer Use 界面验收；T74 已完成方案 B 自用 ZIP；T75/T76 已修复真实时间查询和事件协议；T77 已完成真实麦克风与历史闭环；T78 已固化事件驱动等待规则；T79 已完成 SP-17、历史操作和 Carbon 全局快捷键验收；T80 已恢复核心权限；T81 已修复执行卡片状态；T82 已完成语音识别与自动化权限闭环；T83/T37 已完成真实麦克风命令复测；T85 已完成第 2 预设柔光薄雾透明球形 HUD；T86 已改为同源 WebGL 单球渲染；T87 已移除额外黑色圆形，并把 WebGL 尺寸恢复为 `1.0`。
- T88 已生成并迁入 [prd_v1.0.md](prd_v1.0.md)，T89 已建立冻结版/草案编号差异和 `F-00`–`F-36` 未回填清单，见 [PRD-TRACEABILITY.md](PRD-TRACEABILITY.md)；该文档不代替产品实现授权。
- T69/T70 已由产品负责人选择方案 B 后排除，不再等待 Developer ID 或公证。
- 默认转写已切换为 `whisper.cpp` + `models/whisper/ggml-small.bin`。
- 当前 App 包含历史重跑清除旧确认、Thinking 超时本地进度提示和动作族永久红线；草案思考阈值为 3 秒，冻结版 `⟨F-13⟩` 仍未回填。
- HUD 当前为 `.normal` 层级，不再永久置顶；菜单栏“显示 HUD”会显式带到前台。
- HUD 状态、转写、回复和卡片文字会按背景亮度自动使用白/黑字；采样不可用时白字加深色阴影。
- 当前自用 ZIP SHA-256 为 `e08f57fb7213683c93e54b74f75bc193d7a7c630948a8f5871d8b6c59fc094ba`。
- 自用构建默认使用已持久化的 Apple Development 身份，designated requirement 绑定 bundle ID 与证书，不再绑定 cdhash；首次迁移后各项 TCC 权限只需最后一次授权。
- `.build/macos-app/DaSheng.app` 已包含通过物理键盘验收的活动态全局 `Esc`，分发 ZIP 已从当前代码重建。
- 当前 NLU 基线：fixture 快路径 71.0%、官方示例 70.9%，300 个 fixture 负例零命中；该均衡 corpus 不代表真实流量。
- `.build/macos-app/DaSheng.app` 已包含通过 QuickTime 真实验收的麦克风占用让出，忙碌开始命令不会再残留到释放后执行。
- `.build/macos-app/DaSheng.app` 已通过深色/浅色外观真实语音切换和 System Events Automation 授权验收。
- `.build/macos-app/DaSheng.app` 已通过真实媒体暂停、继续、下一首和上一首验收。
- 供应商隐私公开证据见 [provider-privacy.md](../reports/provider-privacy.md)；当前默认接口仍不能确认不训练。产品负责人已明确开启本机云端问答，T111 仍独立等待账户级证据。
- 最近完整回归：`make test` 通过，Python 359 项及 893 个子用例、Swift 33 项测试。
- 当前隐私门槛新增 T111 供应商不训练证据和 T112 全本地问答产品决定，详细步骤只查 [WAITING_USER.md](WAITING_USER.md)。
- 任务状态、完成时间和证据只查 [TASKS.md](TASKS.md)。
- 当前开放项只查 [WAITING_USER.md](WAITING_USER.md)。
- 当前任务：T111 仍缺账户级不训练证据；云端问答保持开启，属于产品负责人在已知不确定性下的明确风险选择。
- 下一步：继续处理可执行 WAITING_USER；T97 等语音项仍因系统报告麦克风占用而暂缓。
- Top 50 `agent.stop` / T51 的真实短词命中已恢复，但 `2007.3 ms` 最佳延迟仍高于 `200 ms` 目标。
- T35 因流式识别门槛未通过而保持 `BLOCKED`。

## 启动

完整语音聊天：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py
```

最小 macOS 外壳：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong/macos/DaShengApp
DASHENG_ENGINE_DISABLE_SPEECH=1 swift run DaShengApp
```

构建和验证 ad-hoc App：

```bash
scripts/build_macos_app.sh
scripts/verify_macos_app.sh
```

产物位于 `.build/macos-app/DaSheng.app`。

本机自用 ZIP：

```bash
make package-local
```

产物位于 `.build/local-dist/DaSheng-local.zip`，安装步骤见 [docs/安装大圣（自用版）.md](../docs/安装大圣（自用版）.md)。

现场 GUI 证据见 [reports/gui_acceptance.md](../reports/gui_acceptance.md)。

连续会话中，每轮按第一次回车开始说话，按第二次回车结束；回复后进入下一轮。说“退出对话”结束程序。录音只用于本地转写，完成后自动清理。

常用连续会话控制：

- “别出声，只显示文字”：进入静音模式。
- “恢复朗读”：关闭静音模式。
- “再说一遍”：重播上一条助手回复，不重新执行指令。
- “退出对话”或“结束对话”：退出程序。

## 快速验证

只验证意图识别，不执行动作：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py --classify-text "打开深色模式"
```

预期输出包含 `sys.appearance.toggle`、`R013`、`R1` 和 `mode=dark`。

运行完整回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
make test
```

预期最后显示 `345 passed, 875 subtests passed`，具体数量以 `TEST-REPORT.md` 的最新聚合记录为准。

## 恢复入口

1. 读 [GOAL.md](GOAL.md) 确认当前授权和开放项。
2. 读 [TASKS.md](TASKS.md) 查任务状态、证据和 tag；不要从 `GOAL/HANDOFF/TEST-REPORT` 推断任务是否完成。
3. 读 [WAITING_USER.md](WAITING_USER.md) 查仍需产品负责人处理的条目。
4. 需要复测时查 [TEST-REPORT.md](TEST-REPORT.md)；需要技术边界时查对应 `reports/` 证据。
5. App 架构与交互边界见 [ARCHITECTURE.md](ARCHITECTURE.md)、[UX.md](UX.md)。
6. PRD 需求编号见 [macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)；冻结版未实现需求清单见 [prd_v1.0.md](prd_v1.0.md)，编号差异见 [PRD-TRACEABILITY.md](PRD-TRACEABILITY.md)。
