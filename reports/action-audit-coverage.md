# AC-05 已实现执行动作审计覆盖

最后更新：2026-12-09 03:39:12（Asia/Shanghai）

## 覆盖口径

本清单只覆盖当前 `docs/GOAL.md` 授权的语音与多步编排执行路径。识别、参数校验失败、只读问答、被红线拒绝或尚未开放执行的动作不会产生“已执行”审计；它们不能被写成行动成功证据。

## 执行路径映射

| 执行路径 | 审计入口 | 任务与回归证据 |
|---|---|---|
| 多步编排 R0/R1 | `orchestration.py:516` 写 `action_started`，`orchestration.py:588` 写 `action_finished`；风险仅接受 `action_audit.LOW_RISK_LEVELS` | T190；`tests/test_action_audit.py::test_low_risk_orchestration_audits_without_content`、`test_start_audit_failure_blocks_low_risk_execution`、`test_finish_audit_failure_does_not_reexecute_low_risk_action` |
| 单步快速路径 R0/R1 | `main.py:1151` 的 `_audit_fastpath_action` 只在处理器命中后写完成态 | T195/T199；`tests/test_action_audit.py::test_single_step_fastpath_audit_records_completion_only`、`test_single_step_fastpath_audit_skips_unhandled_action`、`test_single_step_audit_failure_does_not_rerun_action` |
| 结构化单步结果 | `main.py:1170` 的 `_audit_structured_action` 映射 `succeeded/ok` 或 `failed/failed` | T197/T201/T203/T205；`tests/test_action_audit.py::test_structured_single_step_audit_maps_success_and_failure`、`test_structured_single_step_audit_failure_returns_warning` |
| 窗口、标签页、AX、AppleEvents、截图、Vision、屏幕理解 | 对应处理结果在 `main.py:1446`、`main.py:1493`、`main.py:1811`、`main.py:1862`、`main.py:1888`、`main.py:1916`、`main.py:1949` 写入结构化完成态 | T197；各处理器主链路测试与结构化审计回归 |
| 外观、亮度、专注、输入法/夜览/键盘背光、媒体控制 | 对应纯字符串结果在 `main.py:1546` 至 `main.py:1602` 经快速路径完成态审计；不推断业务成功 | T199；`tests/test_pipeline.py` 中外观与媒体集成测试 |
| 文本改写与改写撤销 | `main.py:1684`、`main.py:1779` 写结构化结果 | T201；改写成功/失败、撤销成功/失败与正文隔离回归 |
| 口述模式、朗读、会话控制、最近动作撤销 | `main.py:1278`、`main.py:1384`、`main.py:1400`、`main.py:1413`、`main.py:2087` 写最小完成态；朗读只在 `ReadAloudResult.performed=True` 后记录，会话只在 `SessionCommandResult.performed=True` 后记录 | T203/T205/T208/T210；成功朗读、no-op、静音、退出、重播与正文隔离回归 |
| 待确认任务停止 | `main.py:1311` 在编排确实取消后写成功；语音外层停止在 `main.py:2099`，无待办时只拒绝 no-op，不写成功 | T205；`tests/test_pipeline.py::PipelineTest::test_stop_command_cancels_pending_orchestration`、`test_stop_without_pending_orchestration_does_not_record_success` |
| 退出连续会话 | `main.py:1400` 写 `session.control`；审计写失败在结束前可见 | T205；`tests/test_pipeline.py::PipelineTest::test_exit_command_ends_continuous_session_without_llm`、`test_exit_command_surfaces_audit_failure_before_ending` |
| R2/R3 高风险动作 | `app_engine.py:1033` 与 `app_engine.py:1160` 使用独立强审计；`risk_audit.py:42` 拒绝非 R2/R3 记录 | T93；`tests/test_risk_audit.py`、`tests/test_app_engine.py` 的高风险审计回归 |
| 纯识别、阻止执行、参数错误、无待办停止 | `intent_matcher.py:71` 至 `intent_matcher.py:116` 区分 `recognized_only`/`partial_existing`；`main.py:2104` 处理 permanent blocked | Top 50 识别、护栏、参数校验与 T205 no-op 回归；这些路径不写执行成功 |

## 仍不能声明完成的边界

- 冻结版安全红线集数量仍是 `⟨F-26⟩`，没有正式来源与签字，不能声明红线集 100% 通过。
- 冻结版中尚未授权实现的 PTT、唤醒词、VAD、AEC、Shell、通用 AX 兜底和完整 App 矩阵没有执行路径，不适用“已实现动作审计”，也不能写成 AC-05 全量完成。
- GUI 设置维护（隐私清理、云端同意、历史期限）和 CLI 别名导入/导出属于独立管理流程，本清单不把它们冒充语音执行动作；若产品负责人要求把这些纳入 AC-05，需要另立范围任务。

结论：当前 GOAL 内已实现的语音与多步编排执行动作，要么进入低风险最小审计，要么进入 R2/R3 强审计；无执行路径不会伪造成功记录。AC-05 仍保持“部分实现”，直至冻结红线集、未实现功能和上述管理流程范围得到正式裁决。
