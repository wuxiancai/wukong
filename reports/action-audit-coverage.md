# AC-05 已实现执行动作审计覆盖

[冻结版 §1.4](<../docs/macOS语音智能体 PRD 冻结版.md>) 要求执行层所有动作可审计、可分级。此表继承 [T207](../docs/TASKS.md#t207)，仅覆盖列出的生产入口和已核证范围，不是正式动作全集或 §7.5 完整率证据。拒绝、参数错误、不执行和仅识别不得当作执行成功。

| 已核生产路径 | 持久记录与可复用证据 |
|---|---|
| 语音单步 R0/R1：音量、状态查询、文件找/打开、App 与网页、外观、亮度、勿扰、夜览、输入法、媒体、快捷指令列表 | `main._audit_fastpath_action` 对已有回执写最小完成记录。字符串回执只记录处理器返回，不冒称系统动作成功。复用 [T195](../docs/TASKS.md#t195)、[T199](../docs/TASKS.md#t199) 与 [动作审计测试](../tests/test_action_audit.py)。 |
| 结构化单步：窗口、标签页、AX、AppleEvents、截图、Vision、屏幕理解、文本改写/撤销 | `main._audit_structured_action` 依处理结果记录成功或失败，敏感内容不进入最小记录。复用 [T197](../docs/TASKS.md#t197)、[T201](../docs/TASKS.md#t201)；仅看 OCR 发送保护应参考 [独立出站清册](egress-inventory.md)。 |
| 口述模式、朗读、会话控制、待确认任务停止、退出或最近动作撤销 | 复用具有真实 `performed` 或结构化结果的最小审计。无待办不写取消成功，无可朗读内容不写朗读成功。见 [T203](../docs/TASKS.md#t203)、[T205](../docs/TASKS.md#t205)、[T208](../docs/TASKS.md#t208)、[T210](../docs/TASKS.md#t210)。 |
| 多步 R0/R1 | 编排的单步尝试写起始与结果；重试使用不同动作 ID，开始审计失败不执行，结果审计失败不重试。复用 [T190](../docs/TASKS.md#t190) 与 [动作审计测试](../tests/test_action_audit.py)。 |
| 打包 App 的编排 R2/R3 | `HeadlessEngine._install_adapters` 挂接确认审计与 `EventingExecutor`，用 `risk_audit.append_event` 记确认来源及执行。复用 [T93](../docs/TASKS.md#t93)、[T355](../docs/TASKS.md#t355) 的结束失败不重试、[T356](../docs/TASKS.md#t356) 的显式凭据脱敏。 |
| 独立终端无参数启动的语音编排 R2/R3 | [T458](../docs/TASKS.md#t458) 补 `run_conversation` 的受控执行起止审计：同一 ID 填意图、风险和实际确认来源；开始登记失败不执行，结束失败不得自动重试。禁止把终端键入或脚本视作实时语音，也不等同 App 完整确认事件与正式现场。 |
| 系统输出音量设置滑块 | `SettingsView` 经 `EngineClient.setVolume` 到 `HeadlessEngine._dispatch_active`。 [T459](../docs/TASKS.md#t459) 以 R1 记录真实写入尝试及结果；敏感内容和实际档位不入日志，读取失败或已保护不记写入，审计起始失败阻断，结果写失败不重试。不是所有设置管理均已纳入。 |
| 永久排除或不开放的执行 | 键盘背光自 [T420](../docs/TASKS.md#t420) 的终版实现仅给不支持反馈，旧配置也不执行；不列入已实现音量/快捷指令路径。Wi-Fi/蓝牙写入同属已排除；本机 Wi-Fi 查询仍是只读执行。 |

正式差额：以正式候选逐入口、风险级和适用结果（分派、成功、失败、取消、过期）对账，防止漏记、重复或状态错误；按各自范围复用 F-26、S8 各证据，不替代正式完整率。App 本地隐私清理、云端开关、历史期限及 CLI 别名导入/导出等管理流程与执行动作分别归类；是否并入正式分母尚待确认，不自动加审计或记录额外个人资料。
