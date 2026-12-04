# DaSheng 开发交接

最后更新：2026-12-05 01:25:45（Asia/Shanghai）

## 当前状态

MVP-1 已由 [T14](TASKS.md#t14) 完成真实麦克风端到端验收：录音、`whisper.cpp` 中文转写、Qwen 回复和 `say` 朗读均正常，产品负责人已确认。

独立技术验证 [T15](TASKS.md#t15) 也已完成。SP-11 音量探针 `python spikes/volume_probe.py` 实测 `0`、`50`、`100`、`150` 四档全部成功；`150` 在执行前钳制为 `100`，设置耗时 159.6–192.0 ms，未观察到额外授权提示，输入音量未变，结束后恢复了原输出音量和静音状态。

当前系统把 `0` 音量回读为静音，设置非零音量会恢复未静音。这个行为目前只记录在音量 spike 中，没有集成到产品。

## 如何运行

完整语音聊天：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
python main.py
```

按第一次回车后开始说话，按第二次回车结束。录音保存在 `reports/recording.wav`。

单独复验系统音量：

```bash
python spikes/volume_probe.py
```

终端会依次显示 `0`、`50`、`100`、`100`（请求 150 被钳制）的回读值，结束后恢复原音量并生成 [volume_spike.md](../reports/volume_spike.md)。

## 当前等待

无。系统音量只完成了技术验证；是否进入产品、何时接入系统控制，需要另立任务并获得产品负责人授权。

## 恢复入口

先读 [GOAL.md](GOAL.md)，再查看 [T15](TASKS.md#t15)、[volume_spike.md](../reports/volume_spike.md)、[T14](TASKS.md#t14) 和 [TEST-REPORT.md](TEST-REPORT.md)。MVP-1 与音量 spike 均已完成，后续变更从新的增量任务开始。
