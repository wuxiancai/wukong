# DaSheng 开发交接

最后更新：2026-12-08 00:25:41（Asia/Shanghai）

## 当前检查点

- 当前分支：`codex/orb-preset-2-hud`。工作树有本批尚未提交的实现和文档修改；保留全部现存更改，不清理、不覆盖。
- 当前任务入口：先读 [GOAL.md](GOAL.md)，再读 [TASKS.md](TASKS.md) 与 [WAITING_USER.md](WAITING_USER.md)。任务状态唯一以 `TASKS.md` 为准。
- 最近完整回归：当前代码 `make test` 通过，Python 410 项、910 个子用例，Swift 36 项；环境和固定命令见 [TEST-REPORT.md](TEST-REPORT.md)。
- `.build/macos-app/DaSheng.app` 已由当前工作树重建并通过 `scripts/verify_macos_app.sh`，Bundle SHA-256 为 `2fcb3c26a577ef3796dd55fcc8740c3daa26f856bf1d4c7f88129f5a37f9e047`；旧构建保留在 `.build/macos-app.previous-20261207-235700`。`.build/local-dist/DaSheng-local.zip` 已刷新，SHA-256 为 `6d4fd9864081d2f21054d9f3818572e06611b989084a5e0f6e42697b00898076`。
- 当前现场记录：[evidence/T90/20261207-212228/record.json](../evidence/T90/20261207-212228/record.json)。新 HUD 显示 R3/锁屏/前序音量30%，倒计时后回到空闲；负责人报告仍无法打断播报。当前 HUD 显示缺少 `LLM_API_KEY`，本轮没有实时确认、锁屏或重新登录；T90/T91 保持 `WAITING_USER`。锁屏公开探针仍 `unknown`，不作验收证据。
- T92 现场检查点：[evidence/T92/20261207-190308/record.json](../evidence/T92/20261207-190308/record.json) 与 [第一轮记录](../evidence/T92/20261207-183317/record.json)。真实安全输入在活动录音期间触发后，Computer Use 观察 HUD 停止录音并显示暂停，公开探针 true、麦克风未占用；取消空白表单后探针 false，负责人从菜单栏恢复，HUD 空闲且提示清除。锁屏信号仍 unknown，锁屏分支 blocked。
- T105 Wi-Fi 写入能力已按明确产品决定排除；只读状态查询仍可用。不得尝试网络切换。
- T111 本轮记录：[evidence/T111/20261207-191909/record.json](../evidence/T111/20261207-191909/record.json)。负责人确认 `jarvis` 按量付费 Key 映射，并授权本机模型改为 `qwen3.8-flash`；当前 `.env` 已更新且未读取密钥/调用付费 API。控制台截图只在当前聊天附件中；官方平台不训练说明已核对，但账户合同范围和 Chat Completions 区域未知，T111 保持 `WAITING_USER`。
- T91 修复检查点：负责人20:59:33通过弹窗授权有效 R2/R3 确认播报被“停”打断后自动进入下一轮实时录音；15秒继续计时，“停”不是确认。代码与完整回归通过，但本轮负责人报告仍无法打断播报；新 App 未能重现有 LLM 回答的可中断会话，且 HUD 显示缺少 `LLM_API_KEY`。现场接续及14.9/15.0秒边界仍待恢复后验收。
- T121 复审修复检查点：引导状态机、完整必验节点封存、统一验收日志 schema、封存后只读和 `pending_writeback` 幂等重试已实现；负责人已确认保留 3 个修复前 pass 轮次并追加 `invalidated: 待复核`。
- T90/T91/T93 检查点：App 专用 `.env` 已修复；普通回答“停”后自动聆听。终端真实语音确认触发 2/2 锁屏，负责人确认已锁屏并重新登录；截图失败按本人确认优先规则处理。T91 已通过 29.9/30.0 秒回归和最终 App 现场倒计时检查；F-24 仍为 30 秒临时值。T93 审计字段和权限已核对。
- T122 检查点：最新自用 ZIP 已重建并完成压缩包完整性、解包 App 签名、执行文件与 HUD 资源哈希核验。当前授权范围内无新的直接开发任务；T111、外部干净 Mac、冻结参数/签字按负责人决定留到正式发布版阶段。
- 完成后的具体顺序遵循 [DOCUMENTATION.md](DOCUMENTATION.md)。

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

预期最后显示 `410 passed, 910 subtests passed`，Swift Package 测试36项通过；具体数量以 `TEST-REPORT.md` 的最新聚合记录为准。

## 恢复入口

1. 读 [GOAL.md](GOAL.md) 确认当前授权和开放项。
2. 读 [TASKS.md](TASKS.md) 查任务状态、证据和 tag；不要从 `GOAL/HANDOFF/TEST-REPORT` 推断任务是否完成。
3. 读 [WAITING_USER.md](WAITING_USER.md) 查仍需产品负责人处理的条目。
4. 需要复测时查 [TEST-REPORT.md](TEST-REPORT.md)；需要技术边界时查对应 `reports/` 证据。
5. App 架构与交互边界见 [ARCHITECTURE.md](ARCHITECTURE.md)、[UX.md](UX.md)。
6. PRD 需求编号见 [macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)；冻结版未实现需求清单见 [prd_v1.0.md](prd_v1.0.md)，编号差异见 [PRD-TRACEABILITY.md](PRD-TRACEABILITY.md)。
