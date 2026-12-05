# 多步编排与屏幕上下文实现计划

最后更新：2026-12-06 00:54:05（Asia/Shanghai）

## T42 单步执行器、校验与重试

1. 新增 `orchestration.py`，定义 `TaskStep`、`StepOutcome`、`TaskPlan`、`OrchestrationSession` 和稳定错误原因。
2. 为现有已验证动作建立单步适配器；每个结果必须显式标记成功或失败。
3. 实现失败重试 1 次、停止报告和屏幕原文不进入会话状态。
4. 用 2–5 步混合计划验证成功、失败重试和失败停止。
5. `make test` 通过后提交并打 `task-t42-step-executor`。

## T43 多动作计划、澄清与高风险确认

1. 从 `agent.multi_action` 的 `steps` 生成不超过 5 步的任务计划。
2. 展示计划并顺序执行；超过 5 步、未识别或不支持步骤明确拒绝。
3. 高风险步骤执行前暂停，只提供“确认执行/取消任务”两个选项。
4. 实现最多一个歧义问题、2–3 个选项和无效回复停止。
5. 输出多步成功率 fixture 与失败场景证据。
6. `make test` 通过后提交并打 `task-t43-multi-action`。

## T44 屏幕总结、解释与可溯源问答

1. 复用 T40/T41 的窗口捕获、OCR、脱敏和临时清理。
2. 增加 `screen.summarize`、`screen.explain`、`screen.qa` 的固定 prompt。
3. 使用现有 LLM 服务商、`temperature=0`，只发送脱敏文本。
4. 找不到答案时返回“没找到”，禁止编造；LLM 不稳定时停止。
5. 保留 3 次固定输入稳定性证据和失败/无结果测试。
6. `make test` 通过后提交并打 `task-t44-screen-context`。

## T45 跨 App 搬运与编排验收

1. 从选中文本或当前窗口 OCR 获取来源。
2. 可选调用 LLM 做总结/翻译/整理。
3. 激活明确且正在运行的目标 App，仅在安全可编辑焦点写入并回读校验。
4. “文档”歧义先问一次；`replace`、发送、退出和不可逆动作拒绝。
5. 输出 `reports/orchestration.md`：支持模式、成功率、失败样例、限制和 LLM 稳定性证据。
6. 完成完整回归、文档一致性、commit 和 `task-t45-cross-app-transfer`。
