# 多步编排与屏幕上下文报告

最后更新：2026-12-06 01:05:02（Asia/Shanghai）

这是 2026-12-06 的阶段证据快照。下列能力状态、失败示例和测试数字只对应当时版本；例如锁屏与选区路径随后的变化不在这里维护。当前与正式差额分别见 [任务台账](../docs/TASKS.md)、[S1 正式范围](../docs/WAITING_USER.md#s1-正式一句话多系统动作waiting_user)。

## 结论

已实现确定性的 2–5 步任务计划、顺序执行、逐步校验、失败重试一次、停止汇报、高风险步骤单独确认、一次澄清、跨 App 安全搬运，以及屏幕总结/解释/可溯源问答。

多动作计划不调用 LLM；LLM 仅用于屏幕文字上的总结、解释、问答和跨 App 文本变换。未引入新的模型供应商。

## 支持的编排模式

| 模式 | 示例 | 执行方式 | 当前状态 |
|---|---|---|---|
| 系统组合 | “音量调到30%，静音” | 复用音量和静音单步入口 | 已接入 |
| App + 系统 | “打开终端，现在几点” | App 打开后执行状态查询 | 已接入 |
| App 切换 + 操作 | “切到终端，音量调到50%” | AppleEvents 激活后执行系统动作 | 已接入 |
| 窗口 + 查询 | “窗口放左边，当前音量多少” | Accessibility + 状态查询 | 已接入 |
| 只读信息组合 | “我有哪些快捷指令，今天几号” | Shortcuts 列表 + 状态查询 | 已接入 |
| 屏幕提取 | “提取当前窗口的文字” | ScreenCaptureKit + Vision + 脱敏 | 已接入 |
| 屏幕总结/问答 | “总结这个页面”“截止日期是哪天” | OCR 脱敏 + 现有 LLM | 已接入 |
| 跨 App 搬运 | “把选中的内容总结一下放到备忘录” | 读取 → 变换 → 确认 → 激活 → 写入 → 回读 | 安全子集已接入 |
| 高风险多步 | “静音、锁屏” | 低风险步骤执行后在锁屏前暂停确认 | 已接入确认；锁屏执行仍不支持 |

## 多步测试数据

`tests/fixtures/orchestration_cases.json` 包含 20 条计划，覆盖 2–5 步：

- 20/20 命中 `agent.multi_action`。
- 20/20 生成的步骤 Intent 与预期一致。
- 20/20 使用测试执行器完成全部步骤并通过校验。
- 合成计划执行成功率：**100%（20/20）**。

这是确定性计划与执行器数据，不等同于 20 次真实语音和真实系统副作用验收。

## 失败与重试

| 场景 | 行为 | 证据 |
|---|---|---|
| 可恢复失败第一次 | 自动重试 1 次 | `test_retries_retryable_failure_once_then_passes` |
| 第二次仍失败 | 立即停止，不执行后续步骤 | `test_stops_after_second_failure_and_reports_all_sections` |
| 不可恢复失败 | 不重试，直接停止 | `test_non_retryable_failure_stops_immediately` |
| 返回成功但未校验 | 按失败处理 | `test_unvalidated_success_is_treated_as_failure` |
| 未预期异常 | 通用错误报告，不泄漏异常正文 | `test_unexpected_exception_is_reported_and_retried_once` |
| 未接入步骤 | 显式失败，不静默跳过 | `test_registry_rejects_unimplemented_intent` |

失败报告包含已完成步骤、失败步骤、重试次数、原因和未执行步骤。

## 高风险确认与澄清

- 每个高风险步骤单独确认，确认后仅继续当前步骤。
- 连续两个高风险步骤会产生两次独立确认。
- 取消、无效回复或超过一次澄清上限都会停止任务。
- `default_browser` 询问 Chrome/Safari/取消三项。
- 跨 App 目的地“文档”询问 TextEdit/备忘录/取消三项。
- 澄清回复无法匹配时不再追问。

## 屏幕上下文

- 读取前显示“正在读取 X”。
- 临时 PNG 在成功、失败路径删除。
- OCR 文本先脱敏，再进入终端或现有 LLM。
- 固定 prompt 要求只依据屏幕文字回答、找不到只返回“没找到”、禁止推测。
- 上下文超过 12000 字截断。
- 同一脱敏文本和问题连续调用 3 次，事实答案均为“2026年12月20日”。
- 空屏幕不调用 LLM。

## 跨 App 安全子集

已实现：

1. 优先读取选中文本；没有选中时回退当前窗口脱敏 OCR。
2. 可选总结、翻译或整理。
3. 目标 App 必须已安装且正在运行。
4. 写入前要求高风险确认。
5. 写入后回读当前焦点值，内容必须存在。
6. 不按 Enter、不发送、不付款、不退出、不替换原文。

目的地映射：

- 备忘录 → Notes
- 微信 → WeChat
- Numbers → Numbers
- 提醒事项 → Reminders
- TextEdit → TextEdit

## 限制

- 自动测试使用注入执行器和 mock App 激活/写入，未在真实 Notes、微信、Numbers 或提醒事项中写入验证，避免污染用户数据。
- 跨 App 写入依赖目标 App 已有安全且可编辑的当前焦点；找不到时任务停止。
- 未实现新建备忘录、切换聊天会话或按菜单创建文档。
- App 退出、电源、Shell、文件整理/删除、Shortcut 执行仍不支持，即使出现在高风险确认后也会在步骤执行时失败。
- 屏幕 OCR 性能仍受 T41 的约 2.1–2.5 秒限制。
- 多步测试集是确定性的 20 条合成计划，不是 PRD 要求的 50 条真实语音端到端集。

## 验证命令

```bash
.venv/bin/python -m pytest tests/test_orchestration.py tests/test_cross_app.py tests/test_screen_context.py tests/test_pipeline.py -q
make test
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
```

最终完整回归：**217 tests passed，860 subtests passed**。
