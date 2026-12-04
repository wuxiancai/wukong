# DaSheng 开发交接

最后更新：2026-12-05 06:32:18（Asia/Shanghai）

## 当前状态

MVP-1 已由 [T14](TASKS.md#t14) 完成真实麦克风端到端验收：录音、`whisper.cpp` 中文转写、Qwen 回复和 `say` 朗读均正常，产品负责人已确认。

独立技术验证 [T15](TASKS.md#t15) 和音量快路径增量 [T16](TASKS.md#t16) 均已完成。程序转写后会先匹配 3 条音量规则；命中时执行并朗读确认，未命中时继续走原 LLM。

T16 已真实验证：音量从 38 调到 30，调大到 40，再调小到 30；“静音”和“取消静音”成功；过去陈述不改变音量；“你好”不命中快路径。测试后恢复原音量 38 和未静音状态。

[T17](TASKS.md#t17) 记录了一次真实语音问题：Whisper 把“音量”识别成“应量”，旧规则因此未命中并由 LLM 回复，系统音量没有变化。该问题后续由 T19 改成更安全的澄清流程。

[T18](TASKS.md#t18) 固化了文档一致性规则：任务完成时立即更新 TASKS、GOAL 和受影响的当前状态文档；验证通过并 commit 后，必须在最终 commit 上创建任务级 annotated tag。回退优先使用 `git revert`，不得移动或删除已有 tag。

[T19](TASKS.md#t19) 完成路由提示与漏命中护栏：命中时显示“命中音量快路径”，普通文本显示“进入 LLM 聊天”；“应量调到30%”这类疑似音量指令未命中时显示“未命中音量快路径：疑似音量指令”，朗读“我没听清这条音量指令，请再说一次”，不会调用 LLM。

[T21](TASKS.md#t21) 完成只读系统状态查询：时间、日期、电量、磁盘、IP、当前音量和 CPU。命中时显示“命中系统状态快路径”，不调用 LLM。

[T22](TASKS.md#t22) 完成只读文件查找：使用 Spotlight `mdfind`，命中时显示“命中文件查找快路径”，不会打开或修改文件；超过 10 条只朗读前三项。

[T23](TASKS.md#t23) 完成安全范围最终审计和独立审查。无剩余的完整安全自动化项；14 个需要权限、GUI、真实设备或产品决策的条目记录在 [WAITING_USER.md](WAITING_USER.md)。

[T24](TASKS.md#t24) 完成 Wi-Fi SSID 只读查询：已连接、未连接和 Wi-Fi 关闭都有明确状态；当前真实环境返回“当前没有连接 Wi-Fi”，未触发额外权限。

[T25](TASKS.md#t25) 完成文件查找 kind/时间过滤：支持 PDF、图片、文档、代码，以及今天、昨天、最近 N 天、上周。

[T26](TASKS.md#t26) 完成快捷指令只读列表：支持列出和按名称过滤，最多朗读前五项，不执行 Shortcut。

[T27](TASKS.md#t27) 完成第二轮独立复审：修复 Wi-Fi 关闭判断、日期短语、自然周范围和正式 Top 50 说法；当前 62 项回归通过。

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

录音结束后可以说“音量调到30%”“大声一点”“小声一点”“静音”或“取消静音”。命中时终端显示“命中音量快路径”和“正在朗读确认...”，不会再请求 LLM。普通文本显示“进入 LLM 聊天”。

也可以问“现在几点”“今天几号”“还剩多少电”“磁盘还剩多少空间”“本机 IP”“我连的哪个 Wi-Fi”“当前音量多少”或“CPU 占用多少”。

还可以说“找一下 README 文件”“搜索下载文件夹里的 PDF”“找一下上周的报价单”或“找一下昨天的代码”，结果只读且限制长度。

也可以说“我有哪些快捷指令”“列出能跑的流程”或“有没有跟备份相关的”。

固定回归：

```bash
source .venv/bin/activate
python -m pytest
```

## 当前等待

11 项等待产品负责人统一处理，见 [WAITING_USER.md](WAITING_USER.md)。当前没有剩余 `SAFE_TODO`；私有 API、Accessibility/TCC、私有框架和高风险操作仍按 [SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md) 排除。

## 恢复入口

先读 [GOAL.md](GOAL.md)，再查看 [T27](TASKS.md#t27)、[WAITING_USER.md](WAITING_USER.md)、[REVIEW.md](REVIEW.md)、[SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md) 和 [TEST-REPORT.md](TEST-REPORT.md)。自动安全开发阶段结束，等待产品负责人明天处理人工项。
