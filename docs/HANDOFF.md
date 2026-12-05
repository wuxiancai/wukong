# DaSheng 开发交接

最后更新：2026-12-06 02:15:29（Asia/Shanghai）

## 当前状态

[T53](TASKS.md#t53) 已清理等待清单：`docs/WAITING_USER.md` 只保留 T37、Top 50 `agent.stop` 和 T31，已完成能力不再混排；GOAL 的等待项数量已同步。完整回归 264 项、870 个子用例通过。

[T30](TASKS.md#t30) 已完成现场 GUI 验收。真实 `开个终端` 唯一解析 `/System/Applications/Utilities/Terminal.app`，返回“已打开 Terminal”；产品负责人通过阻塞弹窗确认“已看到前台”，无额外权限弹窗。下一项是收尾 T31。

[T31](TASKS.md#t31) 的代码、语料和自动回归已存在，但真实 Whisper 探针因 `models/whisper` 缺 `config.json` 与权重无法运行。产品负责人正在自行恢复 Whisper large-v3-turbo，执行代理不得下载、覆盖或清理该目录；T31 保持 `WAITING_USER`。

[T47](TASKS.md#t47) 已完成浏览器搜索：默认系统浏览器 + Google，显式百度/必应和安全 HTTP(S) URL；产品负责人现场确认搜索结果页打开。下一项是 Top 50 `33 shortcut.run`。

[T48](TASKS.md#t48) 已完成指定 Shortcut 运行：精确名称校验、独立高风险确认、固定 argv 执行和失败降级。产品负责人确认后真实运行“新建快捷指令”成功。下一项是 Top 50 `35 custom.alias.create`。

[T49](TASKS.md#t49) 已完成持久化语音别名：`.dasheng/aliases.json`、`0600`、原子写入、完整口令精确匹配和覆盖确认。真实验收别名为“测试时间 → 现在几点”。下一项是 Top 50 `44 agent.undo_last`。

[T50](TASKS.md#t50) 已完成撤销最近编排动作：音量/静音和窗口 frame 按逆序恢复并校验；真实音量 56→37→56 恢复通过。下一项是 Top 50 `45 agent.stop`。

[T51](TASKS.md#t51) 已实现流式 ASR 接口、Whisper 分块后端、Apple Speech 本地监听和 `say` 终止。真实一次成功但延迟约 21 秒，后续两轮 30 秒未稳定命中，因此保持 `WAITING_USER`，不创建 tag。下一项是 Top 50 `48 file.open`。

[T52](TASKS.md#t52) 已完成安全文件打开：白名单文件夹、用户目录内显式路径和唯一搜索结果；README 现场打开通过。除 T37 外，原等待清单中可完成项已处理；正式剩余 T31（模型）与 T51（实时识别性能）。

[T42](TASKS.md#t42) 已完成编排核心和现有安全单步适配器：结果必须显式校验，可恢复失败最多重试 1 次，仍失败时报告已完成、失败原因和未执行步骤。固定屏幕问答探针连续 3 次返回一致事实。当前下一任务是 T43 多动作计划。

[T43](TASKS.md#t43) 已完成多动作计划、高风险逐步确认和一次澄清。20 条 2–5 步 fixture 全部计划正确并完成执行；超过 5 步、重复澄清和静默跳过均被禁止。下一任务是 [T44](TASKS.md#t44) 屏幕总结、解释与可溯源问答。

[T44](TASKS.md#t44) 已完成屏幕总结、解释与可溯源问答。只使用当前窗口 OCR 后的脱敏文本，固定 `temperature=0`；空屏幕直接“没找到”，权限或 LLM 失败均明确降级。下一任务是 [T45](TASKS.md#t45) 跨 App 搬运与最终编排报告。

[T45](TASKS.md#t45) 已完成跨 App 安全搬运：来源读取、可选 LLM 变换、高风险写入确认、目标 App 激活、写入和回读校验。不发送、不退出、不替换原文；真实用户 App 写入未自动执行。报告见 [orchestration.md](../reports/orchestration.md)。T42–T45 全部完成。

[T38](TASKS.md#t38) 已完成 Accessibility 固定夹具 spike 和主流程接入。窗口 frame 读写、选中文本读写、焦点元素读取、菜单 `AXPress`、全屏进入/恢复均通过；权限缺失、执行中撤销和无效原生响应会返回中文提示。报告见 [accessibility_spike.md](../reports/accessibility_spike.md)。

T38 的限制已明确记录：独立 Swift helper 进程往返 P95 为 155.61–450.18 ms，未达到 SP-08 的 150 ms 底线；Top 20 App × 6 能力矩阵尚未执行。当前不宣称完成全 App 覆盖。下一任务是 [T39](TASKS.md#t39) AppleEvents Automation。

[T39](TASKS.md#t39) 已完成 Finder Automation 首次授权和后续静默激活。首次包含授权交互耗时 `6710.69 ms`，后续激活 `183.47 ms`；`app.switch` 已接入 AppleEvents，目标未运行、权限拒绝和撤销后下一次调用均有中文降级。报告见 [appleevents_spike.md](../reports/appleevents_spike.md)。下一任务是 [T40](TASKS.md#t40) ScreenCaptureKit。

[T40](TASKS.md#t40) 已完成 ScreenCaptureKit 当前窗口截图。固定夹具连续 5 次捕获均得到有效 PNG，临时图片已删除，测试剪贴板写入成功；`sys.screenshot` 当前窗口截图已接入主流程并复制到剪贴板。报告见 [screencapturekit_spike.md](../reports/screencapturekit_spike.md)。下一任务是 [T41](TASKS.md#t41) Vision OCR 与脱敏。

[T41](TASKS.md#t41) 已完成 Vision OCR 当前窗口纯文本提取。三轮夹具 OCR 的 3 条要求文本全部正确，临时图片删除，原始文字在终端展示和上云前统一脱敏；完整权限矩阵见 [permission_matrix.md](../reports/permission_matrix.md)。四类系统权限任务 T38–T41 均已通过、提交和打 tag。

性能限制：T41 完整 OCR 往返 P95 为 `2483.81 ms`，高于 SP-13 的 800 ms 目标；T38 helper 往返也未达到 SP-08 的 150 ms 底线。当前功能可用，但不能宣称性能门槛已通过。

历史 MVP-1 已由 [T14](TASKS.md#t14) 完成真实麦克风端到端验收：录音、`whisper.cpp` 中文转写、Qwen 回复和 `say` 朗读均正常，产品负责人已确认。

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

[T28](TASKS.md#t28) 完成连续会话安全子集：程序不再一轮退出，支持静音/恢复朗读、上一回复重播和“退出对话”结束。自动化回归 66 项通过、16 个子用例通过；产品负责人已在真实终端和麦克风环境验收通过。

[T29](TASKS.md#t29) 完成剪贴板与上一条回复朗读安全子集。Whisper 中文漂移、提示词回显、`say` 选项注入、异常泄漏和解码异常均已修复；回归 84 项通过、20 个子用例通过，普通短文本、选项样式短文本和 624 字长文本均经产品负责人验收通过。

[T30](TASKS.md#t30) 已按 [Native 实现计划](superpowers/plans/2026-12-05-app-open.md) 完成实现，提交 `525ea4b`。首次验收发现“终端→中端”和“开一个”漏命中，已增加领域提示与受限变体；回归 96 项通过、41 个子用例通过，当前等待修复后 GUI 验收。

[T31](TASKS.md#t31) 的方案 B、短设计和 Subagent-driven [实现计划](superpowers/plans/2026-12-05-asr-normalization.md) 已批准，当前按独立实现/审查代理逐任务执行。

[T34](TASKS.md#t34) 已恢复 macOS `say` 的 Tingting 本机朗读。当前转写模型和运行命令见 [README](../README.md#运行环境)。历史 Qwen TTS 验收见 [T32](TASKS.md#t32)。

[T33](TASKS.md#t33) 已完成当前链路的延迟测量。结果、测量限制和复测命令见 [延迟报告](../reports/latency.md)。

[T35](TASKS.md#t35) 已完成本轮独立探针。整链路改码门槛仍未通过，现有产品代码可继续使用。候选取舍和复测命令见 [测试报告](TEST-REPORT.md#t35)。

[T36](TASKS.md#t36) 已完成 Top 50 全部意图识别覆盖。50 项均有 2 个正例和陈述、疑问、否定各 2 个负例；清单中的 254 条明确说法全部命中预期意图。未接入执行的意图在主链路只显示和朗读“仅完成识别”，永久拒绝表达进入独立 `blocked` 分支，不调用 LLM。逐项状态见 [reports/coverage.md](../reports/coverage.md)。

[T37](TASKS.md#t37) 已接入 ASR 命令纠正与观测：统一 Whisper 提示增加外观命令词；“打开生声模式”会低置信提示“可能是打开深色模式”，不进入 App 或 LLM；普通私聊、密码、密钥、口述和引用语句不写观测日志。代码和自动回归完成，等待真实麦克风命令复测。

## 如何运行

完整语音聊天：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
python main.py
```

连续会话中，每轮按第一次回车开始说话，按第二次回车结束；回复后回到下一轮。说“退出对话”结束程序。录音在本地转写后自动清理。

连续会话控制：

- 说“别出声，只显示文字”进入静音模式，终端显示 `[静音模式]`，后续只显示文字。
- 说“恢复朗读”关闭静音模式。
- 说“再说一遍”只重播上一条助手回复，不重新执行上一条指令。
- 说“退出对话”或“结束对话”结束连续会话。

验证单句意图识别：

```bash
python main.py --classify-text "打开深色模式"
```

终端应输出 `sys.appearance.toggle`、`R013`、`R1` 和 `mode=dark`，不执行外观切换。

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

T37 需要产品负责人在真实麦克风环境复测“打开深色模式”“打开浅色模式”“打开生声模式”等固定命令，并查看 `reports/asr_observations.jsonl`。Top 50 识别本身已完成；尚未接入执行的能力仍按 [WAITING_USER.md](WAITING_USER.md) 和 [SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md) 处理。T31 仍在实现，完成后统一重验 T30 Terminal。

## 恢复入口

先读 [GOAL.md](GOAL.md)，再查看等待项 [T31](TASKS.md#t31)、[T51](TASKS.md#t51)、[T35](TASKS.md#t35)、[T37](TASKS.md#t37)、[流式报告](../reports/streaming_stop.md)、[编排报告](../reports/orchestration.md)、[权限矩阵](../reports/permission_matrix.md)、[WAITING_USER.md](WAITING_USER.md) 和 [LESSONS.md](LESSONS.md)。
