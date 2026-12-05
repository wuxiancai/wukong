# 等待产品负责人处理

最后更新：2026-12-06 02:03:16（Asia/Shanghai）

T36 已完成 Top 50 全部意图的识别、护栏和正负例覆盖；T38–T41 已完成系统权限安全子集；T42–T45 已完成多步编排、屏幕上下文问答和跨 App 安全写入。本文列出的执行能力仍需权限、GUI、真实设备或产品决策。识别成功不等于执行授权；未接入执行的意图会在语音会话中明确提示“只完成识别”。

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

以下剩余 2 项需要真实听感、GUI 观察、权限配置、产品决策或安全确认。自动开发已跳过，必须逐项取得授权。

| Top 50 | 能力 | 需要用户处理的事项 | 解锁条件 |
|---:|---|---|---|
| 45 | `agent.stop` | T51 已实现流式接口与 Apple Speech 本地监听；真实检测一次成功但延迟约 21 秒，后续未稳定命中 | 需要可靠 AEC、独立麦克风或真正流式 ASR 后复测 |
| 48 | `file.open` | 人工观察 Finder/目标 App 打开结果 | 确认 GUI 路线和验收方式 |

## 已完成

| Top 50 | 能力 | 结果 |
|---:|---|---|
| 21 | `app.open` | T30 已完成精确 Spotlight 路径解析、固定参数打开和 Terminal 现场 GUI 验收 |
| 46 | `session.control` | T28 已完成连续会话、静音/恢复朗读、上一回复重播和退出安全子集；语速、详细程度和朗读中打断仍未授权 |
| 20 | `text.read_aloud` | T29 已完成剪贴板、上一条回复和长文本确认；T38 已完成选中文本读取；barge-in 和语速调整仍未授权 |
| 23 | `app.switch` | T39 已完成明确且正在运行 App 的 AppleEvents 切换；上一个/下一个应用循环仍未实现 |
| 09 | `sys.screenshot` | T40 已完成当前窗口截图到剪贴板；全屏、区域和永久保存仍未实现 |
| 39 | `screen.extract` | T41 已完成当前窗口纯文本 OCR 与脱敏；表格、代码、链接、全屏和性能目标仍未完成 |
| 37 | `screen.explain` | T44 已完成当前窗口脱敏文字解释；选中文本优先和复杂上下文未实现 |
| 38 | `screen.summarize` | T44 已完成当前窗口短/详细总结；长页面分块摘要未实现 |
| 40 | `screen.qa` | T44 已完成当前窗口可溯源问答；复杂多页和长文档未实现 |
| 42 | `agent.multi_action` | T42/T43 已完成 2–5 步本地计划、重试、停止报告、高风险逐步确认和一次澄清；20/20 合成 fixture 通过 |
| 43 | `agent.cross_app_transfer` | T45 已完成安全写入子集和 mock 回读验证；真实 Notes/微信/Numbers/提醒事项写入仍待产品负责人验收 |
| 31 | `browser.search` | T47 已完成系统默认浏览器 + Google、显式百度/必应和安全 HTTP(S) URL，并通过现场结果页验收 |
| 33 | `shortcut.run` | T48 已完成精确名称校验、独立高风险确认和真实“新建快捷指令”运行 |
| 35 | `custom.alias.create` | T49 已完成 `.dasheng/aliases.json` 持久化、完整口令精确匹配、覆盖确认和真实创建验收 |
| 44 | `agent.undo_last` | T50 已完成音量/静音和窗口 frame 的逆序恢复与校验；App/文件/网页等无快照动作不撤销 |

## 后续处理建议

1. 先处理不需要安装依赖的产品决策：48。
2. 再处理 GUI、权限和真实设备验证：45。
3. 每次只解锁一个能力，按“需求确认 → TDD → 真实验收 → 文档 → commit → annotated tag”流程执行。

## 明确排除项

私有 API、网络/蓝牙切换、电源、Shell、批量文件写入和删除类能力不在等待清单中；Accessibility、Automation、屏幕录制和 OCR 已按 T38–T41 授权完成安全子集，Top 20 App 覆盖与性能目标仍属于后续验证；详细原因见 [SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md)。

## 非 Top 50 设计等待

| 任务 | 事项 | 解锁条件 |
|---|---|---|
| T31 | ASR 真实变体统一处理代码和 corpus 已存在；`models/whisper` 缺 `config.json` 与权重，真实 Whisper 探针无法运行 | 产品负责人决定恢复 Whisper large-v3-turbo 模型后完成真实验收 |
