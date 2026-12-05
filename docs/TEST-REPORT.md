# DaSheng 测试报告

最后更新：2026-12-06 02:15:29（Asia/Shanghai）

<a id="t53"></a>

## T53 清理等待清单中的已完成项

- `docs/WAITING_USER.md` 删除全部已完成能力表和重复后续建议，只保留 T37、Top 50 `agent.stop` 与 T31。
- 已完成能力继续由 `docs/TASKS.md` 的 `PASSED` 记录承载，不再混入等待清单。
- `docs/GOAL.md` 同步校正过期的 Top 50 等待项数量。
- `make test` 通过：264 项测试、870 个子用例通过。
- USS `check-state.py docs` 和 `git diff --check` 通过。

<a id="t52"></a>

## T52 安全打开文件与文件夹

- 新增 `handle_file_open()`：下载、桌面、文稿、Applications 和 Finder 使用固定白名单目录。
- 显式路径只允许 `/Users/wuxiancai` 与 `/Applications` 内存在文件/文件夹；`resolve(strict=True)` 后再次检查真实路径边界。
- 自然语言文件搜索使用 Spotlight，只接受唯一结果；多个结果、空结果和越界结果均不执行。
- 使用固定 argv `/usr/bin/open <absolute-path>`，不接受 shell 拼接，不修改或删除文件。
- 现场验收真实打开 `/Users/wuxiancai/Documents/ChatGPT/wukong/README.md`，产品负责人确认默认 App 或 Finder 已打开。
- `.venv/bin/python -m pytest tests/test_fastpath.py tests/test_pipeline.py -q` 通过：133 项测试、54 个子用例通过。
- `make test` 通过：264 项测试、870 个子用例通过。

<a id="t51"></a>

## T51 流式中止与朗读中打断

- 新增 `streaming_asr.py`：流式后端协议和 Whisper 分块开发后端。
- 新增最小 macOS `.app` bundle `DaShengBargeIn.app`：Info.plist 同时包含语音识别和麦克风用途说明，并嵌入 Mach-O；ad-hoc deep signing 后通过 LaunchServices 启动。
- 新增 JSONL/pid 临时协议，监听进程只在 `.build` 写临时文件，关闭后删除；音频不落盘、不上传。
- `main.speak_text()` 在监听 ready 后启动 `say`，收到 `detected=true` 时终止朗读；等待用户的编排可直接用“停/取消”取消。
- 真实 TCC 首次尝试因缺少 usage description 崩溃；修复后授权成功，`on_device=true`。
- 真实音频结果：一次长朗读检测成功但耗时 `21330.35 ms`；开启 voice processing 后未命中；关闭后复测两轮 30 秒仍未稳定命中。
- 结论：流式接口和安全终止链路已实现，但实时打断延迟和命中率未达到 SP-02 目标。T51 保持 `WAITING_USER`，不创建 tag。
- 定向测试通过；`make test` 通过：257 项测试、870 个子用例通过。

<a id="t50"></a>

## T50 撤销最近编排动作

- 编排步骤成功后仅在结果校验通过时收集 `undo_snapshot`；会话等待、成功或失败都会保留已完成步骤的快照。
- 首版支持音量/静音和窗口 frame。恢复按逆序执行，每个快照最多尝试 2 次，并重新读取状态校验。
- 不支持快照的动作不进入撤销队列；无可用记录时明确返回“还没有可撤销的智能体动作”。
- 真实系统验证：原输出状态 `volume=56, muted=false`，编排到 37 后执行撤销，最终恢复为 `volume=56, muted=false`。
- 窗口 frame 恢复路径使用 `ax-set-frame` 并回读坐标/尺寸；当前通过 mock 单元测试验证。
- `.venv/bin/python -m pytest tests/test_undo.py tests/test_orchestration.py tests/test_pipeline.py -q` 通过：88 项测试、36 个子用例通过。
- `make test` 通过：249 项测试、870 个子用例通过。

<a id="t49"></a>

## T49 创建持久化语音别名

- 新增 `alias_store.py`：NFKC、去引号、长度/控制字符/保留口令校验，完整口令精确查表。
- `.dasheng/aliases.json` 使用版本 1 JSON、排序写入和原子替换；目录 `0700`、文件 `0600`，`.dasheng/` 已被 Git 忽略。
- 同一口令覆盖旧目标时返回 `overwritten` 信息，并要求走高风险确认。
- 主流程在 ASR 归一化之后、命令路由之前只对完整口令解析别名；别名解析失败不会中断普通命令。
- 产品负责人选择“测试时间 → 现在几点”并确认创建。真实文件写入成功，重新加载后精确解析为“现在几点”。
- `.venv/bin/python -m pytest tests/test_alias_store.py tests/test_pipeline.py tests/test_orchestration.py -q` 通过：84 项测试、40 个子用例通过。
- `make test` 通过：240 项测试、870 个子用例通过。

<a id="t48"></a>

## T48 运行指定快捷指令

- `shortcuts list` 仅用于读取准确名称；执行前要求名称与列表完全一致。
- “运行新建快捷指令”的槽位可能只捕获“新建”，执行适配器会从原始命令生成完整候选，并优先匹配列表中的“新建快捷指令”。
- 使用固定 argv `shortcuts run <name>`，不接受 shell 拼接、参数或模糊名称；失败时不输出底层命令 stderr。
- 执行被建模为高风险编排步骤，必须先显示确认选项。
- 产品负责人确认“确认运行”后，真实执行“新建快捷指令”返回成功，编排报告 1/1 步通过。
- `.venv/bin/python -m pytest tests/test_fastpath.py tests/test_pipeline.py tests/test_orchestration.py -q` 通过：147 项测试、77 个子用例通过。
- `make test` 通过：232 项测试、866 个子用例通过。

<a id="t47"></a>

## T47 浏览器搜索与网址打开

- 修正 `browser.search` 的查询槽位，“搜索 Swift 教程”现在提取为 `swift教程`，不再变成 `索swift教程`。
- 默认搜索引擎由产品负责人选择为 Google；构造 URL 使用固定 HTTPS 模板和 `quote_plus`，支持 Google、必应、百度。
- 网址打开只接受安全 HTTP(S) URL，拒绝 `file://`、JavaScript、账号密码和非法端口。
- 使用系统默认浏览器打开，未新增 App 权限或浏览器供应商。
- 产品负责人现场确认“搜索 Swift 教程”打开了 Google Swift 教程搜索结果页。
- `.venv/bin/python -m pytest tests/test_fastpath.py tests/test_pipeline.py tests/test_intent_matcher.py -q` 通过：127 项测试、788 个子用例通过。
- `make test` 通过：225 项测试、867 个子用例通过。

<a id="t30"></a>

## T30 安全打开应用现场验收

- 2026-12-06 01:21:14（Asia/Shanghai），`.venv/bin/python` 调用 `fastpath.handle_app_open("开个终端")`。
- `parse_app_open_target()` 返回 `Terminal`；Spotlight 去重后唯一路径为 `/System/Applications/Utilities/Terminal.app`。
- 固定参数 `/usr/bin/open <path>` 执行成功，返回“已打开 Terminal”。
- 产品负责人通过阻塞确认弹窗复测，选择“已看到前台”，确认 Terminal 到达前台且未出现额外 Accessibility、Automation 或管理员权限弹窗。
- 先前的解析、URL/文件拒绝、唯一路径、歧义、`open` 失败和主链路分流自动回归继续有效。

<a id="t45"></a>

## T45 跨 App 搬运与编排验收

- 新增 `cross_app.py`：来源优先读取选中文本；没有选中时回退当前窗口脱敏 OCR；可选总结/翻译/整理；目标 App 必须安装并正在运行。
- 写入目标 App 前触发高风险步骤确认；激活后写入当前焦点，并回读控件值确认内容存在。回读不一致时失败并可重试一次。
- 不按 Enter、不发送、不付款、不退出、不替换原文；目标没有安全可编辑焦点时明确失败。
- “文档”歧义只问一次，提供 TextEdit、备忘录、取消三个选项。
- 自动测试使用 mock 的 App 激活、写入和回读，没有向真实 Notes/微信/Numbers/提醒事项写入测试数据。
- `.venv/bin/python -m pytest tests/test_cross_app.py tests/test_orchestration.py tests/test_pipeline.py -q` 通过：31 项跨 App/编排测试、23 个子用例及 48 项主链路测试、14 个子用例通过。
- `make test` 通过：217 项测试、860 个子用例通过。
- `reports/orchestration.md` 已输出，包含支持模式、20/20 多步 fixture 数据、失败路径、澄清/确认行为和限制。

<a id="t44"></a>

## T44 屏幕总结、解释与可溯源问答

- 新增 `screen_context.py`，只接收 `read_current_window_text()` 的脱敏文本；屏幕原文不写入会话状态、日志或报告。
- 固定 system prompt 要求只能依据屏幕文字回答、找不到只回答“没找到”、禁止推测；上下文超过 12000 字时截断并明确标注。
- `screen.summarize`、`screen.explain`、`screen.qa` 已接入现有 LLM，请求固定 `temperature=0`，未引入供应商。
- 空屏幕不调用 LLM；屏幕权限失败、OCR 失败和 LLM 失败均返回明确中文提示。
- 稳定性探针：同一脱敏屏幕文本和问题连续请求 3 次，均返回“2026年12月20日”。
- `.venv/bin/python -m pytest tests/test_screen_context.py tests/test_pipeline.py tests/test_llm.py -q` 通过：59 项测试、14 个子用例通过。
- `make test` 通过：208 项测试、860 个子用例通过。

<a id="t43"></a>

## T43 多动作计划、澄清与高风险确认

- `tests/fixtures/orchestration_cases.json` 包含 20 条 2–5 步组合，全部由现有 `agent.multi_action` 确定性生成计划；计划步骤与预期一致并全部执行成功，合成成功率 `20/20 = 100%`。
- 超过 5 步被拒绝；不少于 2 步、连续步骤序号和不支持步骤显式失败均有测试。
- 任务开始前展示完整计划；每一步使用 `ok + validated` 双条件校验，共享前序结果。
- 高风险步骤在执行前单独暂停。连续两个高风险步骤会产生两次独立确认，不存在一次性全局确认。
- 计划失败时停止，不执行后续步骤，并报告已完成、失败原因、重试次数和未执行步骤。
- `default_browser` 歧义只问一次，提供 Google Chrome、Safari、取消任务 3 个选项；有效选择会更新计划后继续，无效回复直接停止，不再追问。
- 主链路验证 `音量调到30%，静音` 不调用 LLM；`静音、锁屏` 在执行锁屏前暂停，下一轮回答 `1` 后从原位置继续。
- `.venv/bin/python -m pytest tests/test_orchestration.py -q` 通过：23 项测试、23 个子用例通过。
- `.venv/bin/python -m pytest tests/test_pipeline.py -q` 通过：46 项测试、14 个子用例通过。
- `make test` 通过：200 项测试、860 个子用例通过。

<a id="t42"></a>

## T42 单步执行器、校验与重试

- 新增 `orchestration.py`：`TaskPlan` 限定 1–5 个连续步骤；`StepOutcome` 必须同时满足 `ok` 与 `validated`；`execute_plan` 顺序执行并共享已校验数据。
- 可恢复失败最多重试 1 次；不可恢复失败立即停止；第二次仍失败时报告已完成步骤、失败步骤、实际重试次数和未执行步骤。
- 未预期异常只输出通用原因，不把异常正文暴露给用户。
- 新增 `orchestration_actions.py`：把音量、状态、App 打开/切换、窗口、选中文本、屏幕截图/OCR、只读文件和快捷指令列表适配为编排步骤；未实现步骤显式失败。
- `PermissionCommandResult` 增加显式 `succeeded`，编排不再根据中文前缀猜成功。
- 固定屏幕问答稳定性探针使用同一脱敏文本连续调用现有 LLM 3 次，均返回“2026年12月20日”。
- `.venv/bin/python -m pytest tests/test_orchestration.py -q` 通过：15 项测试、3 个子用例通过。
- `make test` 通过：190 项测试、841 个子用例通过。

<a id="t41"></a>

## T41 Vision OCR、脱敏与权限矩阵

- 2026-12-06 00:28:05（Asia/Shanghai），`.venv/bin/python spikes/permission_spike.py vision-ocr` 对固定窗口中英文内容执行三轮“ScreenCaptureKit 捕获 + Vision OCR”。
- 要求识别的 3 行文本全部匹配，内容准确率 `100%`；额外识别出窗口标题，大小写出现 `DaSheng → Dasheng`，不影响要求内容。
- 原生窗口捕获 `677.03–821.85 ms`，原生 Vision OCR `745.71–1229.54 ms`，Python 到 helper 完整往返 P50 `2118.22 ms`、P95 `2483.81 ms`；临时图片目录删除通过。
- `screen.extract` 的 `scope=window`、`type=text` 已接入：先打印“正在读取 X”，再捕获、OCR、脱敏；原始文本不直接打印，结果不调用 LLM。
- 脱敏回归覆盖密码、银行卡号、身份证号、API Key 和私钥；包含敏感值的 OCR 假结果在展示前被替换为脱敏标记。
- 非纯文本、全屏、读取中屏幕权限撤销、Vision 执行失败和无文字均有明确中文降级。
- `.venv/bin/python -m pytest tests/test_permissions.py tests/test_pipeline.py -q` 通过：76 项测试、15 个子用例通过。
- `make test` 通过：175 项测试、838 个子用例通过。
- `reports/permission_matrix.md` 已输出，覆盖四类权限、申请时机、缺失/撤销降级、安全边界和证据入口。
- 性能限制：完整 OCR 往返 P95 明显超过 SP-13 的 800 ms 目标；真实网页、PDF、复杂背景和 Retina 多屏矩阵尚未验证。

<a id="t40"></a>

## T40 ScreenCaptureKit 当前窗口截图

- 2026-12-06 00:23:58（Asia/Shanghai），`.venv/bin/python spikes/permission_spike.py screen-capture` 使用项目内 AppKit 夹具验证当前窗口捕获。
- `SCShareableContent` 只选择夹具 PID `72204` 的活动窗口 `DaSheng AX Fixture`，Window ID `1714`，逻辑尺寸 `520 × 272`；读取前终端显示“正在读取 DaSheng AX Fixture”。
- 连续捕获 5 次均为有效 PNG，单帧 `15,258 bytes`；窗口信息枚举 `289.81 ms`，原生截图 P50 `448.79 ms`，Python 到 helper 往返 P50 `711.60 ms`、P95 `1017.64 ms`。
- 最后一个临时 PNG 写入独立命名的测试剪贴板，包含 1 个图像项；测试剪贴板随后释放。临时目录和 PNG 均已删除，`temp_deleted=true`。
- `sys.screenshot` 的 `scope=window` 已接入主流程：打印窗口名、捕获、复制到剪贴板并朗读确认；全屏、区域和永久保存不接管。
- 自动回归覆盖权限缺失、读取中撤销、全屏不接管、读取前提示、临时文件清理和主链路分流。
- `make test` 通过：169 项测试、838 个子用例通过。
- 限制：完整捕获往返 P95 已超过 SP-13 的 OCR 总预算；真实 App 矩阵和 OCR 总耗时留待 T41。

<a id="t39"></a>

## T39 AppleEvents Automation

- 2026-12-06 00:11:19（Asia/Shanghai），`.venv/bin/python spikes/permission_spike.py automation` 对 Finder 做无弹窗预检。Finder 正在运行，`AEDeterminePermissionToAutomateTarget(..., askUserIfNeeded=false)` 返回 `-1744`，即 `requires_consent`。
- 产品负责人确认可以弹窗后，`.venv/bin/python spikes/permission_spike.py automation --prompt` 触发 macOS 自动化授权；选择“允许”后首次激活成功。前台 App 从 ChatGPT 变为访达，包含授权交互耗时 `6710.69 ms`。
- 授权后再次运行无 `--prompt` 的探针，预检返回 `permission=allowed`、`status=0`，无系统弹窗，Finder 激活成功，耗时 `183.47 ms`。
- 通过真实意图槽位 `切到访达` 调用 `handle_automation_command`，返回“已切换到 Finder”，未进入 LLM。
- 已实现目标 PID 描述、权限预检、仅 `misc/actv` 激活事件、目标未运行保护、稳定错误码和中文降级。未使用 AppleScript 或 System Events。
- 撤销降级以“首次成功后下一次返回 `AUTOMATION_PERMISSION_DENIED`”的回归验证：每次操作重新检查权限，不缓存授权状态。
- `.venv/bin/python -m pytest tests/test_permissions.py -q` 通过：21 项测试。
- `make test` 通过：164 项测试、838 个子用例通过。

<a id="t38"></a>

## T38 Accessibility 权限与主流程接入

- 2026-12-06 00:06:40（Asia/Shanghai），`make build-permissions` 构建成功；`.venv/bin/python main.py --permission-status` 返回 `accessibility: true`，无额外授权弹窗。
- `.venv/bin/python spikes/permission_spike.py accessibility` 使用项目内 AppKit 夹具验证：窗口读、窗口 frame 写、选中文本读、选中文本写、焦点元素读取、菜单 `AXPress`、全屏进入与恢复。窗口目标 frame 和回读 frame 完全一致，菜单事件文件成功生成。
- 10 轮 Python 到独立 Swift helper 往返耗时：窗口读 P50 225.67 ms / P95 450.18 ms；窗口写 P50 267.96 ms / P95 430.11 ms；选中文本读 P50 262.94 ms / P95 322.24 ms；选中文本写 P50 288.08 ms / P95 313.72 ms；菜单调用 P50 155.61 ms / P95 159.81 ms。
- 上述耗时包含每个命令重新启动 Swift helper 的开销，高于 SP-08 的 150 ms 底线；进程内纯 AX 查询未单独测量，不能据此宣称达到 SP-08 性能目标。
- 主流程已按意图槽位接入当前窗口分屏/大小、选中文本读写、明确菜单路径和选中文本朗读；`intent_matcher.py` 未修改。选中文本写入通过 stdin 传递，正文不进入进程参数或终端回显。
- 权限缺失返回 `ACCESSIBILITY_PERMISSION_MISSING` 和系统设置引导；执行中被撤销返回 `AX_*` 错误并降级；helper 未构建、超时和无效 JSON 均转换为可恢复中文错误。
- 菜单路径含删除、移除、清空、发送、付款、关机、重启、退出等不可逆词时拒绝；安全输入状态和 `AXSecureTextField` 不读取、不写入；写入选中文本失败不再覆盖整个控件值。
- `make test` 通过：158 项测试、838 个子用例通过。覆盖权限缺失、执行中撤销、无效原生响应、窗口/菜单参数、正文不回显，以及“读一下选中的”绕过剪贴板朗读分支。
- 限制：SP-08 要求的 Top 20 App × 6 能力矩阵、跨显示器、Stage Manager 和 Retina 缩放矩阵尚未执行；`reports/accessibility_spike.md` 已明确标注。

<a id="t37"></a>

## T37 ASR 命令识别率与模式类路由

- 2026-12-05 23:13:47（Asia/Shanghai），`correct_command_text("打开生声模式")` 返回候选“深色模式”、归一文本“打开深色模式”、`confidence=low` 和 `requires_confirmation=true`。
- “打开深色模式”保持 exact；“切换到夜间模式”“换成亮色模式”归一为对应深色/浅色模式；“打开保护模式”“如果打开生声模式的话”和裸“生声模式”不纠正。
- 主链路回归确认低置信“生声模式”不调用 App 打开、不调用 LLM，并朗读“可能是「打开深色模式」，请再重复一次完整指令”。
- Whisper 初始提示已包含“打开深色模式、切换到浅色模式、外观模式、截图、专注模式”等统一命令词。
- 本地 ASR 观测 JSONL 只记录已确认的命令意图或受控命令族；普通私聊、密码/密钥、永久拒绝、显式口述、重复和引用语句不记录。文件在首次写入前完成 `fchmod(0600)`，权限无法保证时不写正文。
- 命令纠正性能：5 条代表性输入重复 200 轮，单条 P50 0.226 ms、P95 0.233 ms、最大 0.254 ms。
- 定向测试：`tests/test_asr_normalize.py` 14 项、54 个子用例通过；`tests/test_pipeline.py` 44 项、15 个子用例通过。
- `.venv/bin/python -m pytest -q`：143 项测试、838 个子用例通过。
- 独立复审经历三轮修复后最终无 Critical、Important 或 Minor；确认命令日志隐私、口述/引用保护、`0600` 写入顺序、低置信护栏和既有命令路由均通过。
- 真实麦克风识别率、日志字段和“生声模式”实际复测等待产品负责人运行固定命令集；合成和主链路回归不能替代真实麦克风数据。

<a id="t36"></a>

## T36 Top 50 意图识别与覆盖

- 2026-12-05 22:48:34（Asia/Shanghai），`.venv/bin/python -m pytest tests/test_intent_matcher.py -q` 通过：11 项测试、730 个子用例通过。
- 每条意图均有 2 个正例、2 个陈述负例、2 个疑问负例和 2 个否定负例；50 项合计 100 个正例、300 个负例。
- Top 50 清单中的 254 条明确说法全部命中预期意图；该检查已固化为自动测试。
- `.venv/bin/python -m pytest -q` 通过：135 项测试、806 个子用例通过。原有音量、状态、朗读、应用和文件回归全部通过。
- `.venv/bin/python main.py --classify-text "打开深色模式"` 返回 `sys.appearance.toggle`、`R013`、`R1` 和 `mode=dark`，未执行外观切换。
- 254 条文档示例预热后重复 100 轮，单条匹配 P50 0.139 ms、P95 0.144 ms、最大 0.149 ms，满足规则文档 P50 ≤30 ms 目标。
- `reports/coverage.md` 由 `.venv/bin/python tools/generate_intent_coverage.py` 生成；`COMPLETE` 根据 fixture、负例和 254 条文档示例实时计算，不是硬编码。
- 独立审查经过两轮修复后最终无 Critical、Important 或 Minor；永久拒绝的问号变体、真实主链路 App 快路径顺序、G-1 至 G-6 和官方多动作槽位均已复审确认。

<a id="t35"></a>

## T35 SP-07 组件探针

- 2026-12-05 21:46:52（Asia/Shanghai），M1 16 GB，内建麦克风与扬声器。预生成中文确认短语后用持续运行的 `sounddevice` 输出流播放，麦克风以确认音波形相关性检出首声。2 轮无声对照相关性均低于 0.05；10 轮预热后 20/20 轮有效，首声 P50 **61.91 ms**，P95 **63.79 ms**，最大 **63.92 ms**，20/20 ≤100 ms，音频流无丢块。此前一轮结果 P50 为 60.67 ms，结论一致。
- 最初的双工单流固定能量阈值探针稳态 0/20 检出，未用于声学结论。重测使用独立输入输出流和已知波形匹配。逐轮数据本地保存于 `reports/sp07-confirmation-correlation.json`，麦克风波形不落盘。
- 2026-12-05 21:19:23（Asia/Shanghai），独立只读音量对照 10/10 一致。现有系统命令 P50 637.18 ms，Core Audio 读取 P50 2.06 ms，第一次为 283.29 ms。使用内建输出，未执行设音量操作。
- 同日动态语音探针复用 `AVSpeechSynthesizer` 和同一 Tingting 音色。首次非空缓冲区 2030.44 ms，之后 5 次 P50 70.98 ms。这个采样点在播放之前，首声另验。
- 同日使用现有 Qwen 配置发送两个固定文本问题，共 10 次真实流式请求。首个正文 token P50 337.83 ms，首个可朗读分句 P50 394.66 ms，整段 P50 502.63 ms。该项发送测试文本，无用户录音。

### 流式转写 A/B · 2026-12-05 21:47:38（Asia/Shanghai）

使用同一套 12 句干净合成语料，覆盖普通话、数字、句中停顿与中英混说。Zipformer 使用隔离目录的 `sherpa-onnx 2.0.3` 及开发者发布的中英双语 int8 权重，已校验三份 ONNX 权重 SHA-256。Apple 使用机器已安装的本地简体中文模型。CER 按中文字和英文词计；表中的停嘴到 final 统计仅用完整回合，截断与错字单独记录。

| 探针配置 | 完整回合 | CER | 停嘴到 final P50 / P95（毫秒） |
| --- | ---: | ---: | ---: |
| 当前 Whisper 同语料对照 | 12/12 | 3.33% | 18,554.53 / 19,031.83（11 轮稳态，文件转写） |
| Zipformer 内建 200 ms 端点 | 2/12 | 82.22% | 603.89 / 610.63 |
| Zipformer 450 ms 能量端点 + 补帧 | 12/12 | 20.00% | 587.35 / 845.32 |
| Zipformer 热词与 350 ms 能量端点 + 补帧 | 12/12 | 26.67% | 975.36 / 2,404.91 |
| Apple SpeechAnalyzer 200 ms 能量端点 | 11/12 | 8.89% | 292.54 / 474.43 |
| Apple SpeechAnalyzer 380 ms 能量端点 | 12/12 | 2.22% | 455.59 / 472.00 |
| Apple SpeechAnalyzer 450 ms 能量端点 | 12/12 | 2.22% | 536.37 / 568.77 |

- 项目已有的本地 Qwen3-ASR 1.7B 4-bit 在模型预热后转写 1 秒“现在几点”，单次非流式转写为 **5.85 秒**；改为流式输出后首个结果仍为 **1.04 秒**、完整结果为 **1.23 秒**。该样本没有补充 12 句准确率矩阵，但首个结果已单独超过 600 ms 快路径总预算。
- 已知真实句尾的对照下，Zipformer 补帧后 CER 仍为 20.00%，Apple 为 2.22%，Apple 的 final 收尾 P50 为 90.40 ms。由此定位 Zipformer 当前失败同时涉及识别质量和端点，苹果候选主要受端点策略制约。
- Apple 380 ms 设置的端点 P50 为 382.70 ms，final 收尾 P50 为 76.42 ms。350 ms 停顿用例通过，改为 600 ms 后两次均提前停在“把音量”。12 句缩样中的两个识别单位误差均出自 Safari 转写。同时试过基于四个只读查询的中间文本缩短等待，该样本中没有触发较短端点。
- Apple SpeechAnalyzer 需要 macOS 26，原 SP-07 的 D1 是 M1 8 GB、macOS 14。兼容方案 `SFSpeechRecognizer` 在当前机报告支持设备端识别，语音识别权限状态仍未决定，本轮未请求系统权限。
- 本轮未做 D1 和完整设备／噪声矩阵实测。单项结果无法替代 SP-07 的真实录音到首声验收，改码门槛未通过。120 项产品回归及 73 个子用例通过。

在项目目录复测。第一条打印 20 个稳态首声样本，后两条分别打印同一组 12 句的端点、final 和 CER。

```bash
.venv/bin/python spikes/sp07_confirmation_probe.py
PYTHONPATH=reports/sp07-runtime/packages .venv/bin/python spikes/sp07_asr_probe.py --energy-end --threshold .45 --flush-ms 640
.venv/bin/python spikes/sp07_asr_probe.py --apple .38
```


<a id="t33"></a>

## T33 当前语音链路延迟

20 轮固定语句的耗时、分组统计和预算对照见 [延迟报告](../reports/latency.md)。业务代码回归 120 项测试和 73 个子用例通过。

<a id="t34"></a>

## T34 恢复 macOS 本机朗读

- 正常入口 `.venv/bin/python main.py --say-text "你好，我是大圣。"` 和以 `-f` 开头的测试文本均实际运行，系统 `say` 朗读完成，退出码为 0。
- 以固定 WAV 输入产品语音回合，真实 Whisper large-v3-turbo 识别“现在几点”，命中本机时间查询，由恢复后的 `say` 播放并清理录音。此次验收覆盖录音结束后的实际链路。
- `.venv/bin/python -m pytest -q` 共 120 项测试及 73 个子用例通过。朗读回归覆盖 Tingting、标准输入、选项样式文本和错误隐私。`pip check` 通过。

<a id="t32"></a>

## 历史 T32 本地语音模型切换

- `.venv/bin/python -m pytest -q`：121 项通过，73 个子用例通过。覆盖本地模型路径、简体中文和英文空格、录音自动清理、CustomVoice 播放参数、bfloat16 兼容、长文分段和朗读错误隐私。
- `.venv/bin/python -m pip check`：依赖检查通过。项目环境包含 `mlx-whisper 0.4.3` 与 `mlx-audio 0.6.9`。
- Apple Silicon 下用合成测试语音生成单声道 16 kHz Int16 WAV，设置 `HF_HUB_OFFLINE=1` 运行真实模型。识别“开个终端”“你好,请用一句话介绍你自己”“现在几点”“退出对话”。时间查询命中系统状态快路径，退出正常，无 LLM 请求。该探针替换了麦克风和 TTS，首次转写约 17.92 秒，同进程后续约 8.31–11.81 秒。
- `python main.py --say-text "你好，我是大圣。"`：原 Swift 裁剪版目录在首次验证中正确报告缺少 `speech_tokenizer/config.json` 和文本 tokenizer 文件。
- 旧 `models/ggml-small.bin` 在真实 ASR 测试通过后移除。

- 2026-12-05 19:06:46（Asia/Shanghai） 重新检查模型目录并运行独立朗读命令，仍收到相同缺文件提示。当时目录仍为面向 Swift 的裁剪权重。

- 2026-12-05 19:54:26（Asia/Shanghai） 用户提供的 MLX Community 8-bit 模型位于 `models/qwen3-tts-0.6b-8bit/`。执行 `HF_HUB_OFFLINE=1 .venv/bin/python main.py --say-text "你好，我是大圣。"`，真实模型加载、合成与阻塞播放成功退出，冷启动到播放结束约 44.70 秒。Transformers 在 tokenizer 加载时输出模型类型提示，语音仍生成并播放完成。
- 同一会话经真实扬声器向麦克风播放“现在几点”和“退出对话”测试语音。大圣真实录音并转写，第一轮命中时间查询，MLX-Audio 生成约 2.64 秒、24 kHz 的有效音频并由 MacBook Air 扬声器播放；第二轮正常退出。临时录音已清理。测试以程序模拟回车，禁用 LLM。
- 更新目录后重新执行固定回归和依赖检查，121 项测试与 73 个子用例通过，`pip check` 无问题。

## 历史验收

以下记录对应切换前的 Whisper small 与 macOS say 基线。

## 测试基线与环境

- 验收源码：T29 交付内容；任务标签 `task-t29-read-aloud`
- macOS：26.5.1
- 架构：arm64
- Python：3.12.14
- whisper.cpp：1.9.6
- 模型：`models/ggml-small.bin`
- 模型大小：487,601,967 字节
- 模型 SHA-256：`1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b`，与官方值一致

## 已通过检查

### 自动回归

执行：

```bash
source .venv/bin/activate
python -m pytest
```

结果：96 项测试全部通过，另有 41 个子用例通过。覆盖应用打开解析、Spotlight 路径校验、固定路径打开、终端同音变体、连续会话、静音/恢复朗读、上一回复重播、明确退出、剪贴板短文本、长文本确认/取消、常见 ASR 漂移与繁体变体、`say` stdin 与选项注入防护、剪贴板解码失败、音量三条快路径、系统状态、只读文件查找、快捷指令只读列表、路由与原有语音链路的回归。

### 应用打开安全子集

首次 Terminal 真实验收中，Whisper 把“终端”转成“中端”，并有“开一个中端”未命中。修复后增加应用领域提示和受限“中端/开一个”变体；Tingting 生成的“开个终端”经项目完整转写流程得到“开个终端。”并解析为 Terminal。自动回归通过；GUI 重试仍待产品负责人完成。

### 中文 ASR 漂移修复

首次剪贴板朗读真实验收中，同一句“朗读剪贴板内容”被转成“朗读简贴版内容”“朗讀簡帖板上的內容”等，未命中命令并进入 LLM。

根因分为三层：没有简体中文领域提示词、命令解析只接受少数精确简体短语，以及加入提示词后默认 token 时间戳输出会把提示词回显到结果中。修复后：

- `whisper-cli` 增加固定简体中文与命令词汇 `--prompt`。
- `whisper-cli` 增加 `-nt`，关闭 token 时间戳，避免提示词回显。
- 朗读解析器兼容常见繁体字、`简贴版/简帖版/简贴板` 和“一下/的”等填充词。
- 验收期间使用应用完整的 `-otxt/-of/-np/-nt` 参数重转写当时的临时 `reports/recording.wav`，得到“朗读剪贴板内容。”。该 WAV 会被后续录音覆盖，不作为当前磁盘上的永久证据。

独立复审修复 `say` 选项注入、异常泄漏和解码异常前，产品负责人已完成短文本复测和 624 字长文本“不读/全读”验收并回复通过。复审修复后，产品负责人又完成普通短文本和以 `-f` 开头的选项样式短文本复验，均确认通过；终端未显示剪贴板正文。

### 连续会话安全子集真实验收

产品负责人按 T28 清单在真实终端和麦克风环境运行 `python main.py`，依次验证：

1. 连续完成多轮录音、转写、回复和朗读，不再一轮后退出。
2. “再说一遍”只重播上一条助手回复，不重新执行原指令。
3. “别出声，只显示文字”后终端进入 `[静音模式]`，后续结果不朗读。
4. “恢复朗读”恢复语音输出。
5. “退出对话”结束连续会话并返回终端提示符。

产品负责人回复“通过”。本次未保存逐项终端原文；验收结论以产品负责人实际运行和回复为准。语速调整、详细/简短回复、barge-in 和朗读中停播不在本任务范围内。

### 音量快路径真实系统验证

在 macOS 26.5.1、arm64 上真实调用 `osascript`：

| 输入 | 结果 | 系统回读 |
|---|---|---|
| 音量调到30% | 音量 30% | `output volume:30` |
| 大声一点 | 音量 40% | `output volume:40` |
| 小声一点 | 音量 30% | `output volume:30` |
| 静音 | 已静音 | `output muted:true` |
| 取消静音 | 已取消静音 | `output muted:false` |
| 我昨天把音量调到30%了 | 不命中快路径 | 音量保持 30 |
| 你好 | 不命中快路径，继续聊天 | 不执行音量操作 |

测试后恢复原音量 38 和未静音状态。模拟 `osascript` 失败时，主链路返回中文错误，不会静默失败。

### ASR 同音误识与漏命中护栏

真实录音 [recording.txt](../reports/recording.txt) 的转写为：

```text
请把应量调到30%
```

当前行为：快路径返回未命中，但 `is_probable_volume_command()` 判定这是疑似音量指令。主链路显示“未命中音量快路径：疑似音量指令”，朗读“我没听清这条音量指令，请再说一次”，不调用 LLM，也不修改系统音量。真实只读验证中，音量设置前后均为 `output volume:50, output muted:false`。

路由测试同时确认：

- 命中音量快路径：显示“命中音量快路径”。
- 普通聊天：显示“进入 LLM 聊天”。
- 疑似音量漏命中：显示“未命中音量快路径：疑似音量指令”，不进入 LLM。

### 系统状态只读查询

真实 macOS 环境返回：

| 输入 | 结果 |
|---|---|
| 现在几点 | `现在是 02:28` |
| 今天几号 | `今天是 12月5日` |
| 今天星期几 | `今天是 12月5日，星期六` |
| 还剩多少电 | `电量 100%，已接通电源` |
| 磁盘还剩多少空间 | `磁盘剩余 12 GB` |
| 本机 IP | `本机 IP 192.168.31.144` |
| 当前音量多少 | `当前音量 80%` |
| CPU占用多少 | `CPU 占用 30%` |
| 我连的哪个 Wi-Fi | `当前没有连接 Wi-Fi` |

所有查询均命中本地系统快路径，不调用 LLM。命令失败会返回中文“状态查询失败”错误。

### 只读文件查找

- “找一下 README 文件”真实调用 Spotlight `mdfind`，返回只读文件摘要。
- 返回超过 10 条时只朗读前三个文件名。
- “搜索 Swift 教程”不会触发文件查找。
- Docker 教程、invoice 模板、PDF 疑问和 URL 不会误触发文件查找。
- 英文查询保留空格，含“里”的中文文件名不会被改写。
- 支持 PDF、图片、文档、代码，以及今天、昨天、最近 N 天、上周过滤。
- 真实查询“今天修改的 README 文件”返回 9 条结果摘要。

### 快捷指令只读列表

- 支持“我有哪些快捷指令”“列出能跑的流程”和“有没有跟备份相关的”。
- 真实 `shortcuts list` 返回 36 个名称，只朗读前五项。
- 不执行、创建或修改任何 Shortcut。
- 命令失败会返回“快捷指令查询失败”错误。
- 实现不包含打开、移动、重命名或删除文件。

第二轮独立审查发现的 Wi-Fi 关闭判断、日期词污染、自然周范围和正式 Top 50 说法均已修复并重新验证。

### 真实本地转写

使用 `Tingting` 生成已知中文语句：

```text
你好，我是大圣，现在测试中文语音转写。
```

转换成单声道 16 kHz、Int16、4.30 秒 WAV 后，真实 `whisper.cpp 1.9.6` 输出：

```text
你好,我是大圣,现在测试中文语音转写。
```

结果与测试句一致，标点格式不同，不影响语义。

### 真实 Qwen 与朗读

将上述转写文字发送给真实 Qwen `qwen-plus`，收到非空回复：

```text
你好大圣！语音转写测试收到了，声音很清楚。你可以继续说，我随时听着。
```

随后 `/usr/bin/say -v Tingting` 成功执行，退出码为 0。

### 真实麦克风端到端

产品负责人按以下流程完成实际测试：

1. 运行 `python main.py`。
2. 第一次回车后说：“您好，请用一句话介绍你自己。”
3. 第二次回车结束。
4. 终端显示识别结果和助手回复。
5. 听到 `Tingting` 中文朗读。

当时临时产物（已被后续录音覆盖，不作为当前磁盘证据）：

- `reports/recording.wav`：5.69 秒、1 声道、16 kHz、Int16
- `reports/recording.txt`：“您好 请用一句话介绍你自己”

产品负责人确认识别、助手回复和朗读均正常。

## 结论

MVP-1 完整验收通过；音量快路径、路由提示、ASR 漏命中护栏、安全系统状态查询、只读文件查找、快捷指令只读列表、连续会话安全子集和剪贴板朗读安全子集均已通过自动回归。连续会话与剪贴板朗读另经产品负责人真实终端和麦克风验收通过；T29 独立复审的 Critical/Important 已修复并完成修复后复验。
