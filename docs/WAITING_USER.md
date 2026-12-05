# 等待产品负责人处理

最后更新：2026-12-06 02:15:29（Asia/Shanghai）

本文只列仍需产品负责人处理、真实设备验收或外部条件的条目。已完成能力记录在 [TASKS.md](TASKS.md)，不保留在本清单中。识别成功不等于执行授权；未接入执行的意图会在语音会话中明确提示“只完成识别”。

## T37 ASR 真实麦克风复测

在产品负责人实际运行以下语音命令后，才能把 T37 标记为 `PASSED` 并创建 `task-t37-asr-command-correction`：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
python main.py
```

依次说：

1. “打开深色模式”
2. “打开浅色模式”
3. “打开生声模式”

预期：

- 前两条保持精确意图 `sys.appearance.toggle`。
- “生声模式”显示 `ASR候选纠正：打开深色模式（低置信）`，要求重复，不尝试打开 App，不调用 LLM。
- `tail -n 20 reports/asr_observations.jsonl` 只出现命令记录；密码、密钥、普通私聊、口述和引用语句不应出现。

## Top 50 等待项

| Top 50 | 能力 | 需要用户处理的事项 | 解锁条件 |
|---:|---|---|---|
| 45 | `agent.stop` | T51 已实现流式接口与 Apple Speech 本地监听；真实检测一次成功但延迟约 21 秒，后续未稳定命中 | 需要可靠 AEC、独立麦克风或真正流式 ASR 后复测 |

## 明确排除项

私有 API、网络/蓝牙切换、电源、Shell、批量文件写入和删除类能力不在等待清单中；Accessibility、Automation、屏幕录制和 OCR 已按 T38–T41 授权完成安全子集，Top 20 App 覆盖与性能目标仍属于后续验证；详细原因见 [SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md)。

## 非 Top 50 设计等待

| 任务 | 事项 | 解锁条件 |
|---|---|---|
| T31 | ASR 真实变体统一处理代码和 corpus 已存在；`models/whisper` 缺 `config.json` 与权重，真实 Whisper 探针无法运行 | Whisper large-v3-turbo 模型恢复完成后进行真实验收 |
