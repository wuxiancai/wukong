【条目】T154 / FR-SYS-05 专注模式 Shortcut 现场验收
【为什么要你本人做】自动回归只能证明程序正确调用已命名的 Shortcut，不能证明 macOS 专注模式真的切换；需要你观察当前账户的系统状态。
【事实】T153 已实现 `DASHENG_FOCUS_ON_SHORTCUT` 和 `DASHENG_FOCUS_OFF_SHORTCUT`。开启请求带分钟数时会把该整数作为文本输入，关闭请求不传输入；未配置或名称不存在时不运行。
【选项】A=提供并现场验证两个 Shortcut；B=接受当前只做识别，暂不宣称 FR-SYS-05 现场通过。建议先试 A。
【前置检查】在“快捷指令”App 中分别创建开启和关闭专注模式的 Shortcut，并确认它们单独运行时能看到菜单栏专注图标变化。
【操作步骤】
1. 先单独运行两个 Shortcut，确认它们能真实开启和关闭目标专注模式。
2. 用 `DASHENG_FOCUS_ON_SHORTCUT="开启 Shortcut 名称" DASHENG_FOCUS_OFF_SHORTCUT="关闭 Shortcut 名称" .venv/bin/python main.py` 启动。
3. 说“专注模式60分钟”，观察终端显示“命中专注模式快捷指令”，并确认开启 Shortcut 收到文本 `60`、系统进入目标模式。
4. 说“关闭专注模式”，确认关闭 Shortcut 未收到文本输入，系统退出目标模式。
【预期结果】两条请求都不进入 LLM；终端给出明确结果；系统模式视觉状态与 Shortcut 的真实行为一致。
【失败判定】名称不存在、Shortcut 失败、模式未变化、关闭时收到输入、进入 LLM 或程序宣称与系统状态不一致，均记为失败。
【回滚方法】停止终端程序；如仍处于专注模式，手动运行关闭 Shortcut 或从菜单栏退出专注模式。程序不会自动创建、删除或修改 Shortcut。
【证据采集】保留终端输出、Shortcut 输入截图或日志、系统专注状态截图，并记录 Asia/Shanghai 时间和操作人；结果写入 `evidence/T154/` 并回写 `TASKS.md`。
