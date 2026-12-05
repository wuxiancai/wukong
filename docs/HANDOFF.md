# DaSheng 开发交接

最后更新：2026-12-06 02:23:12（Asia/Shanghai）

## 当前检查点

- 当前没有已授权的产品代码开发项。
- 最近完整回归：`make test` 通过，264 项测试及 870 个子用例通过。
- 任务状态、完成时间和证据只查 [TASKS.md](TASKS.md)。
- 当前开放项只查 [WAITING_USER.md](WAITING_USER.md)。
- T31 等待产品负责人恢复 Whisper large-v3-turbo；执行代理不得下载、覆盖或清理 `models/whisper`。
- T37 等待真实麦克风命令复测。
- Top 50 `agent.stop` / T51 等待可靠 AEC、独立麦克风或真正流式 ASR。
- T35 因流式识别门槛未通过而保持 `BLOCKED`。

## 启动

完整语音聊天：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py
```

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

预期最后显示 `264 passed, 870 subtests passed`，具体数量以 `TEST-REPORT.md` 的最新聚合记录为准。

## 恢复入口

1. 读 [GOAL.md](GOAL.md) 确认当前授权和开放项。
2. 读 [TASKS.md](TASKS.md) 查任务状态、证据和 tag；不要从 `GOAL/HANDOFF/TEST-REPORT` 推断任务是否完成。
3. 读 [WAITING_USER.md](WAITING_USER.md) 查仍需产品负责人处理的条目。
4. 需要复测时查 [TEST-REPORT.md](TEST-REPORT.md)；需要技术边界时查对应 `reports/` 证据。
5. PRD 需求编号见 [macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)。
