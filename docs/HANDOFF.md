# DaSheng 开发交接

最后更新：2026-12-05 02:01:46（Asia/Shanghai）

## 当前状态

MVP-1 已由 [T14](TASKS.md#t14) 完成真实麦克风端到端验收：录音、`whisper.cpp` 中文转写、Qwen 回复和 `say` 朗读均正常，产品负责人已确认。

独立技术验证 [T15](TASKS.md#t15) 和音量快路径增量 [T16](TASKS.md#t16) 均已完成。程序转写后会先匹配 3 条音量规则；命中时执行并朗读确认，未命中时继续走原 LLM。

T16 已真实验证：音量从 38 调到 30，调大到 40，再调小到 30；“静音”和“取消静音”成功；过去陈述不改变音量；“你好”不命中快路径。测试后恢复原音量 38 和未静音状态。

[T17](TASKS.md#t17) 修复了一次真实语音问题：Whisper 把“音量”识别成“应量”，旧规则因此未命中并由 LLM 回复，系统音量没有变化。现在快路径会把“应量”归一为“音量”，真实转录“请把应量调到30%”已验证能执行。

[T18](TASKS.md#t18) 固化了文档一致性规则：任务完成时立即更新 TASKS、GOAL 和受影响的当前状态文档；验证通过并 commit 后，必须在最终 commit 上创建任务级 annotated tag。回退优先使用 `git revert`，不得移动或删除已有 tag。

## 如何运行

完整语音聊天：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
python main.py
```

按第一次回车后开始说话，按第二次回车结束。录音保存在 `reports/recording.wav`。

语音控制音量：

```bash
python main.py
```

录音结束后可以说“音量调到30%”“大声一点”“小声一点”“静音”或“取消静音”。命中时终端显示“正在朗读确认...”，不会再请求 LLM。

固定回归：

```bash
source .venv/bin/activate
python -m pytest
```

## 当前等待

无。3 条音量规则已完成；其他系统控制、App、窗口、GUI 和唤醒词仍需另立任务。

## 恢复入口

先读 [GOAL.md](GOAL.md)，再查看 [T18](TASKS.md#t18)、[DOCUMENTATION.md](DOCUMENTATION.md)、[TEST-REPORT.md](TEST-REPORT.md) 和 [fastpath.py](../fastpath.py)。本轮授权已完成，后续变更从新的增量任务开始。
