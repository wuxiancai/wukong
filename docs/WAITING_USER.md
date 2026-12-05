# 等待产品负责人处理

最后更新：2026-12-06 00:11:36（Asia/Shanghai）

T36 已完成 Top 50 全部意图的识别、护栏和正负例覆盖；T38 已完成 Accessibility 固定夹具 spike 和窗口、选中文本、菜单安全子集。本文列出的执行能力仍需权限、GUI、真实设备或产品决策。识别成功不等于执行授权；未接入执行的意图会在语音会话中明确提示“只完成识别”。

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

## T39 Finder Automation 授权

AppleEvents helper 已通过无弹窗预检，Finder 当前返回 `requires_consent`（`-1744`）。需要产品负责人在场执行：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python spikes/permission_spike.py automation --prompt
```

macOS 出现“当前终端想要控制 Finder”或同类自动化授权弹窗时，请选择“允许”。预期随后输出：

- `permission: allowed`
- `activation_attempted: true`
- `active: true`
- 前台 App 变为 Finder

在该授权完成并复核后续静默调用、撤销降级前，T39 保持 `WAITING_USER`，不会把 `app.switch` 接入主流程。

以下剩余 9 项需要真实听感、GUI 观察、权限配置、产品决策或安全确认。自动开发已跳过，必须逐项取得授权。

| Top 50 | 能力 | 需要用户处理的事项 | 解锁条件 |
|---:|---|---|---|
| 21 | `app.open` | T30 实现与自动回归完成；需实际说“开个终端”并观察 Terminal 激活 | Terminal GUI 验收通过 |
| 23 | `app.switch` | AppleEvents 预检已实现；等待 Finder 自动化授权和真实激活验收 | T39 Automation 授权及撤销测试通过 |
| 31 | `browser.search` | 确认默认浏览器行为和人工验收方式 | 人工打开测试 URL |
| 33 | `shortcut.run` | 准备测试 Shortcut 并完成 SP-12 权限验证 | 指定 Shortcut，确认自动化权限 |
| 35 | `custom.alias.create` | 确认别名持久化格式、冲突规则和交互 | 产品决策完成 |
| 42 | `agent.multi_action` | 确认多步风险、确认点和失败恢复 | SP-14/18 完成 |
| 44 | `agent.undo_last` | 设计撤销栈、可逆范围和跨动作语义 | 产品与技术方案确认 |
| 45 | `agent.stop` | 完成 SP-02 barge-in 和真实音频测试 | 人工验证停播延迟 |
| 48 | `file.open` | 人工观察 Finder/目标 App 打开结果 | 确认 GUI 路线和验收方式 |

## 已完成

| Top 50 | 能力 | 结果 |
|---:|---|---|
| 46 | `session.control` | T28 已完成连续会话、静音/恢复朗读、上一回复重播和退出安全子集；语速、详细程度和朗读中打断仍未授权 |
| 20 | `text.read_aloud` | T29 已完成剪贴板、上一条回复和长文本确认；T38 已完成选中文本读取；barge-in 和语速调整仍未授权 |

## 后续处理建议

1. 先处理不需要安装依赖的产品决策：21、23、31、35、44、48。
2. 再处理权限和真实设备验证：33、42、45。
3. 每次只解锁一个能力，按“需求确认 → TDD → 真实验收 → 文档 → commit → annotated tag”流程执行。

## 明确排除项

私有 API、屏幕录制、网络/蓝牙切换、电源、Shell、批量文件写入和删除类能力不在等待清单中；Accessibility 已按 T38 授权完成安全子集，Top 20 App 覆盖与性能目标仍属于后续验证；详细原因见 [SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md)。

## 非 Top 50 设计等待

| 任务 | 事项 | 解锁条件 |
|---|---|---|
| T31 | ASR 真实变体统一处理，新增 `pypinyin==0.55.0` 与 `zhconv==1.4.3` | 实现与独立审查进行中，完成后重验 T30 Terminal |
