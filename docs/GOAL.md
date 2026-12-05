# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng。最终目标是 macOS 语音智能体。当前已完成 MVP-1 纯语音聊天、3 条音量快路径增量、Accessibility 窗口/选中文本/菜单安全子集、指定 App 的 AppleEvents 切换、ScreenCaptureKit 当前窗口截图、Vision OCR 与脱敏、多步任务编排、跨 App 安全搬运和屏幕上下文问答，以及 Top 50 全部意图的归一化、护栏和识别覆盖。

当前语音链路采用 Whisper large-v3-turbo 转写和 macOS `say` 本机朗读。

新增授权范围是多步任务编排、跨 App 信息搬运和屏幕上下文问答/总结/提取；按 T42–T45 先完成可靠单步与校验，再推进多步和高风险确认。

历史 MVP-1 授权范围首先是完成真实模型转写与完整语音验收。真实麦克风、`whisper.cpp` 转写、Qwen 回复和 `say` 朗读均已完成，产品负责人确认一切正常；MVP-1 功能验收通过。

另按独立授权完成 SP-11 的音量控制 spike，验证 `osascript` 可设置并回读系统输出音量。当前新增授权只把其中 3 条音量快路径接入产品，形成第一个“语音控制电脑”闭环；其他系统控制能力仍不进入本轮。

## 02 最终交付

历史 MVP-1 的最终交付是一个可在 macOS 终端启动的纯语音聊天程序，完成：

1. 麦克风录音。
2. 本地 `whisper.cpp` 转写。
3. LLM API 对话。
4. macOS `say` 朗读。

历史 MVP-1 可核验的交付是：

- `qwen`、`openai`、`deepseek`、`custom` OpenAI 兼容预设。
- `.env` 配置 API Key、模型和可选 base URL。
- `--list-models` 查询可用模型。
- `--ask-text` 不录音地验证 LLM。
- 完整语音路径在本地转写后请求 LLM，再用 `say` 朗读。

独立的 SP-11 技术验证交付是：

- `spikes/volume_probe.py`：只测试系统输出音量的可丢弃探针。
- `reports/volume_spike.md`：可行性、实测耗时、权限观察、坑和下一步建议。

本轮音量快路径增量的交付是：

- `fastpath.py`：只匹配音量数值、相对音量、静音/取消静音 3 条规则，包含归一化和护栏。
- 转写后命中快路径时执行音量操作并朗读确认；未命中继续调用原 LLM。
- `tests/test_fastpath.py`：覆盖正例、负例、执行失败和主链路分流。

T36 Top 50 意图覆盖的最终交付是：

- `intent_matcher.py`：50 项意图的归一化、全局护栏、显式永久拒绝、优先级消歧、槽位和风险识别。
- 既有安全执行入口保持原逻辑；未接入执行的意图只返回“仅完成识别”提示，不执行系统操作。
- `tests/fixtures/intent_cases.json`：每项 2 个正例，以及陈述、疑问、否定各 2 个负例。
- `tests/test_intent_matcher.py`：50 项、400 个 fixture 样本及 Top 50 文档 254 条明确说法的自动回归。
- `reports/coverage.md`：逐项识别状态、执行边界、规则来源和测试数量。

T38 Accessibility 的最终交付是：

- `native/permission_helper.swift`、`native/accessibility_fixture.swift`：窗口 frame、选中文本、焦点控件和菜单 `AXPress` 适配器及固定夹具。
- `permissions.py`：权限预检、稳定错误码、中文降级、渐进式主链路由和敏感文本脱敏工具。
- `reports/accessibility_spike.md`：SP-08/SP-09/SP-10 当前夹具能力、耗时、限制和后续覆盖缺口。
- `tests/test_permissions.py`：权限缺失、执行中撤销、无效响应、文本不回显、窗口和菜单调用回归。

T39 AppleEvents Automation 的最终交付是：

- `native/permission_helper.swift`：无弹窗 Automation 预检、运行中 App 解析、`misc/actv` 激活事件和稳定错误码。
- `permissions.py`、`main.py`：指定 App 的渐进授权、中文降级和 `app.switch` 主链路分流。
- `reports/appleevents_spike.md`：Finder 首次授权、后续静默调用、耗时、撤销策略和边界。
- `tests/test_permissions.py`：权限缺失、目标未运行、调用后撤销、方向切换不接管和主链路回归。

T40 ScreenCaptureKit 的最终交付是：

- `native/permission_helper.swift`：指定 PID 的窗口枚举、ScreenCaptureKit PNG 捕获和剪贴板图像写入。
- `permissions.py`、`main.py`：读取前提示、当前窗口截图、剪贴板写入、临时文件清理和权限降级。
- `reports/screencapturekit_spike.md`：固定窗口捕获结果、耗时、清理证明和限制。
- `tests/test_permissions.py`：权限缺失、读取中撤销、全屏不接管、提示和主链路回归。

T41 Vision OCR 的最终交付是：

- `native/permission_helper.swift`：本地图片 OCR、窗口捕获后 OCR、中英文识别块和稳定错误码。
- `permissions.py`、`main.py`：读取前提示、当前窗口纯文本提取、统一脱敏和主链路分流。
- `reports/vision_ocr_spike.md`：真实夹具准确率、耗时、脱敏与性能限制。
- `reports/permission_matrix.md`：功能 × 权限 × 降级行为 × 证据的完整矩阵。

多步编排与屏幕上下文的最终交付是：

- `orchestration.py`：1–5 步计划、显式校验、失败重试、停止报告、高风险逐步确认和一次澄清。
- `orchestration_actions.py`：现有安全单步执行器适配。
- `screen_context.py`：脱敏屏幕总结、解释和可溯源问答。
- `cross_app.py`：选中文本/窗口 OCR 来源、可选变换、目标 App 安全写入与回读。
- `tests/fixtures/orchestration_cases.json`：20 条 2–5 步成功率 fixture。
- `reports/orchestration.md`：支持模式、测试数据、失败路径和限制。

## 03 当前状态

- T53 结果：`WAITING_USER` 已收敛为纯等待清单，删除全部已完成能力表和重复建议；当前只保留 T37、Top 50 `agent.stop` 与 T31。完整回归 264 项、870 个子用例通过。
- T46 结果：等待清单 Top 50 数量校正为 7 项，移除已完成能力的过期处理建议；`models/README.md` 删除已由产品负责人确认保留。
- T30 结果：真实 `handle_app_open("开个终端")` 唯一解析 Terminal 路径并返回“已打开 Terminal”；产品负责人现场复测选择“已看到前台”，没有额外权限弹窗。T30 已通过。
- T47 结果：浏览器搜索默认使用系统浏览器和 Google，支持显式百度/必应及安全 HTTP(S) URL；产品负责人现场确认 Google 搜索结果页打开。完整回归 225 项、867 个子用例通过。
- T48 结果：指定 Shortcut 已接入精确名称校验和独立高风险确认；产品负责人确认后真实运行“新建快捷指令”成功。完整回归 232 项、866 个子用例通过。
- T49 结果：持久化语音别名已完成。产品负责人确认“测试时间 → 现在几点”，真实 `.dasheng/aliases.json` 权限为 `0600` 且可重新加载解析。完整回归 240 项、870 个子用例通过。
- T50 结果：编排动作撤销安全子集已完成；真实音量从 56 调到 37 后逆序恢复为 56/未静音，窗口 frame 恢复由同一机制覆盖。完整回归 249 项、870 个子用例通过。
- T51 进展：流式 ASR 接口、Whisper 分块后端、Apple Speech 本地监听和 `say` 终止已实现；一次真实检测成功但延迟约 21 秒，后续两轮未稳定命中。实时打断保持 `WAITING_USER`。
- T52 结果：安全文件打开已完成，白名单文件夹和用户目录内唯一文件/文件夹可打开；越界、缺失和歧义路径拒绝。README 现场验收通过。完整回归 264 项、870 个子用例通过。
- T45 结果：跨 App 安全搬运已完成，支持选中文本/窗口 OCR 来源、可选 LLM 变换、高风险确认、目标 App 激活、写入和回读校验；不发送、不退出、不替换。真实用户 App 写入未执行，自动测试使用隔离依赖验证。完整回归 217 项、860 个子用例通过，见 [编排报告](../reports/orchestration.md)。
- T44 结果：当前窗口总结、解释和可溯源问答已接入；只发送脱敏 OCR 文本，固定 `temperature=0`，空屏幕直接返回“没找到”。固定输入连续 3 次事实一致；完整回归 208 项、860 个子用例通过。
- T43 结果：多动作计划、展示、顺序执行、失败停止、高风险逐步确认和一次澄清已完成。20 条 2–5 步 fixture 全部计划正确并执行成功，合成成功率 20/20；完整回归 200 项、860 个子用例通过。
- T42 结果：编排数据模型、现有安全单步适配器、显式校验、失败重试 1 次和停止报告已完成。`tests/test_orchestration.py` 15 项测试通过，完整回归 190 项、841 个子用例通过。LLM 稳定性探针使用固定脱敏屏幕文本连续请求 3 次，事实答案均为“2026年12月20日”。
- T41 结果：Vision OCR 固定窗口中英文三轮验证的内容准确率为 `100%`；`screen.extract` 当前窗口纯文本已接入，原始文本在终端和上云前统一脱敏。完整往返 P50 `2118.22 ms`、P95 `2483.81 ms`，高于 SP-13 的 800 ms 目标。完整回归 175 项、838 个子用例通过，见 [Vision OCR 报告](../reports/vision_ocr_spike.md)和[权限矩阵](../reports/permission_matrix.md)。
- T40 结果：ScreenCaptureKit 固定窗口捕获通过，连续 5 次均为有效 PNG；读取前提示、测试剪贴板写入和临时文件删除通过。`sys.screenshot` 当前窗口截图已接入剪贴板，全屏和永久保存不接管。完整回归 169 项、838 个子用例通过，见 [ScreenCaptureKit 报告](../reports/screencapturekit_spike.md)。
- T39 结果：Finder Automation 首次授权和后续静默激活通过；`app.switch` 已接入 AppleEvents，目标未运行或权限拒绝时中文降级。首次含授权交互耗时 `6710.69 ms`，后续激活 `183.47 ms`。完整回归 164 项、838 个子用例通过，见 [AppleEvents 报告](../reports/appleevents_spike.md)。
- T38 结果：Accessibility 窗口 frame 读写、选中文本读写、焦点元素读取、菜单遍历与 `AXPress`、全屏进入/恢复已通过固定夹具 spike 和主流程接入；权限缺失、撤销和无效原生响应均优雅降级。完整回归 158 项、838 个子用例通过。Top 20 App 矩阵和 SP-08 的 150 ms 性能底线尚未完成，见 [Accessibility 报告](../reports/accessibility_spike.md)。
- T37 结果：代码、自动回归和独立复审完成。新增本机 ASR JSONL 观测、统一命令提示、外观模式命令级候选纠正和低置信复述护栏；“打开生声模式”不再进入 App 或 LLM。完整回归 143 项、838 个子用例通过。真实麦克风命令集复测待产品负责人完成，见 [T37](TASKS.md#t37)。
- T36 结果：Top 50 全部 50 项意图识别完成；254/254 条文档示例命中预期意图。T36 按产品负责人批准的推荐方案完成 L1–L4、L7、L5、L6，缺失规则以“仅识别、不执行”补充。完整回归 135 项、806 个子用例通过，独立复审无剩余 findings，见 [T36](TASKS.md#t36) 和 [覆盖报告](../reports/coverage.md)。
- T34 结果：默认为 macOS `say` 的 Tingting 本机朗读，转写继续使用 Whisper large-v3-turbo，见 [T34](TASKS.md#t34)。
- 历史 T32：Whisper large-v3-turbo 和 MLX-Audio／Qwen3-TTS 8-bit 链路的验收见 [T32](TASKS.md#t32)。
- T33 结果：当前链路的 20 轮延迟测量完成，两类路径均超出 SP-07 首声预算，转写耗时最高。详见 [延迟报告](../reports/latency.md)。
- 当前任务：无；原等待清单中除 T37 外，可完成项已处理，剩余 T31/T51 需要外部模型或实时识别性能突破。
- 等待任务：T37“改善 ASR 命令识别率与模式类路由”为 `WAITING_USER`，等待真实麦克风命令集复测。
- T31 结果：统一 ASR 代码、语料和自动回归已经存在，T30 现场验收已完成；真实 Whisper 探针因 `models/whisper` 缺文件无法执行。产品负责人正在自行恢复 Whisper large-v3-turbo，执行代理不得下载、覆盖或清理模型目录。T31 为 `WAITING_USER`，不创建 tag。
- 阻塞任务：T35“SP-07 候选方案先行验证”为 `BLOCKED`。预加载确认声通过，现有 ASR 候选未满足门槛。
- 前置任务：T09、T10、T12、T13 均已完成，T14 依赖满足；T15 无前置；T16 依赖 T15 已完成。
- 历史 MVP-1 已完成：真实录音 5.69 秒；本地转写为“您好 请用一句话介绍你自己”；Qwen 返回非空回复；产品负责人听到 `say` 中文朗读并确认一切正常。
- SP-11 结果：`0`、`50`、`100`、`150` 四档全部成功；`150` 在执行前钳制为 `100`；最大设置耗时 192.0 ms；未观察到额外授权提示；输入音量未变，原输出音量和静音状态已恢复。
- T16 结果：3 条音量快路径、主链路分流和执行失败提示已完成；22 项回归通过；真实系统音量设置、相对增减、静音和取消静音均验证成功。
- T17 结果：曾将“应量”ASR 误识归一为“音量”；该自动猜测执行已在 T19 被更安全的澄清流程取代。
- T18 结果：文档一致性、完成即记录、任务级 annotated tag 和回退规则已固化；现有 GOAL 漂移已修复。
- T19 结果：终端会明确显示音量快路径或 LLM 路由；疑似音量指令未命中时直接要求重说，不再交给 LLM 假装执行；真实 ASR 文本回归已建立，完整回归 26 项通过。
- T21 结果：时间、日期、电量、磁盘、IP、当前音量和 CPU 状态查询已实现并真实验证；命中时显示“命中系统状态快路径”，不调用 LLM。
- T22 结果：只读 Spotlight 文件查找已实现；普通搜索不会误触发，超过 10 条只朗读前三项，不修改或打开文件。
- T23 结果：50 项审计为 3 项完成、2 项安全子集部分完成、12 项 `WAITING_USER`、33 项排除；独立审查无 Critical，3 个 Important 全部修复。
- T24 结果：Wi-Fi SSID 只读查询已实现；已连接、未连接和关闭状态均有明确回答，当前环境验证未触发额外权限。
- T25 结果：文件查找已支持 PDF、图片、文档、代码类型及今天、昨天、最近 N 天、上周过滤；真实只读查询和 54 项回归通过。
- T26 结果：快捷指令只读列表和名称过滤已实现；最多朗读前五项，不执行 Shortcut；真实查询和 59 项回归通过。
- T27 结果：第二轮独立审查的 4 个 Important 和关键 Minor 已全部修复；当前 62 项回归通过，原始 Top 50 正例已覆盖。
- T28 结果：连续会话、静音/恢复朗读、上一回复重播和明确退出已实现；完整回归 66 项通过、16 个子用例通过；产品负责人真实运行并回复“通过”。
- T29 结果：剪贴板朗读、上一条回复、长文本确认/取消、静音和错误边界已实现；ASR 漂移与提示词回显已修复；独立复审发现并修复 `say` 选项注入、错误泄漏和解码异常。完整回归 84 项通过、20 个子用例通过；普通短文本、选项样式短文本和 624 字长文本均真实验收通过。
- T30 进展：应用解析、Spotlight 唯一路径校验、固定参数打开和主链路分流已实现；首次真实验收发现“终端→中端”和“开一个”漏命中，已增加领域提示与受限变体；完整回归 96 项通过、41 个子用例通过。
- T31 进展：[实现计划](superpowers/plans/2026-12-05-asr-normalization.md) 已批准，开始由独立代理逐任务实现与审查。
- 下一步：产品负责人可运行真实语音验收“音量调到30%，静音”“总结这个页面”“把选中的内容总结一下放到备忘录”等固定命令。真实 App 写入前仍会高风险确认。T37 真实麦克风命令集复测继续等待产品负责人；T31/T30 的真实变体与 Terminal GUI 验收不受本轮权限任务影响。
- WAITING_USER：T37 等待真实麦克风复测，T31 等待 Whisper 模型完成恢复；Top 50 仅剩 `agent.stop` 等待可靠 AEC、独立麦克风或真正流式 ASR，见 [docs/WAITING_USER.md](WAITING_USER.md)。
- BLOCKED：T35 改码门槛未通过，现有候选存在识别准确性、语音截断或系统版本限制。
- 修改时间：2026-12-06 02:15:29（Asia/Shanghai）

## 04 唯一指针

- 当前任务：无
- 编排设计：[多步编排与屏幕上下文短设计](superpowers/specs/2026-12-06-orchestration-design.md)
- 编排计划：[T42–T45 实现计划](superpowers/plans/2026-12-06-orchestration.md)
- Accessibility 报告：[reports/accessibility_spike.md](../reports/accessibility_spike.md)
- AppleEvents 报告：[reports/appleevents_spike.md](../reports/appleevents_spike.md)
- ScreenCaptureKit 报告：[reports/screencapturekit_spike.md](../reports/screencapturekit_spike.md)
- Vision OCR 报告：[reports/vision_ocr_spike.md](../reports/vision_ocr_spike.md)
- 权限矩阵：[reports/permission_matrix.md](../reports/permission_matrix.md)
- 流式中止报告：[reports/streaming_stop.md](../reports/streaming_stop.md)
- 权限设计：[系统权限能力短设计](superpowers/specs/2026-12-05-system-permissions-design.md)
- 权限计划：[系统权限分阶段实现计划](superpowers/plans/2026-12-05-system-permissions.md)
- 等待复测任务：[docs/TASKS.md#t37](TASKS.md#t37)
- 原任务：[docs/TASKS.md#t31](TASKS.md#t31)
- 阻塞任务：[docs/TASKS.md#t35](TASKS.md#t35)
- 最近完成任务：[docs/TASKS.md#t53](TASKS.md#t53)
- 上一项完成任务：[docs/TASKS.md#t52](TASKS.md#t52)
- 意图覆盖：[reports/coverage.md](../reports/coverage.md)
- 等待处理：[docs/WAITING_USER.md](WAITING_USER.md)
- 安全审查：[docs/REVIEW.md](REVIEW.md)
- 安全范围：[docs/SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md)
- 文档与 tag 规则：[docs/DOCUMENTATION.md](DOCUMENTATION.md)
- 音量 spike 报告：[reports/volume_spike.md](../reports/volume_spike.md)
- 验收报告：[docs/TEST-REPORT.md](TEST-REPORT.md)
- 交接记录：[docs/HANDOFF.md](HANDOFF.md)
- 产品需求草案：[docs/macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)
- MVP-1 语音链路：[docs/MVP-1语音链路.md](MVP-1语音链路.md)
- 项目规则：[AGENTS.md](../AGENTS.md)

## 05 开发原则

- 当前实现边界以本文件 01–03 和 `TASKS.md` 的 `PASSED` 记录为准：已完成 MVP-1、3 条音量快路径、路由提示、疑似漏命中澄清、只读系统状态安全子集、只读文件查找安全子集、连续会话/静音/重播/退出安全子集、剪贴板/上一条回复/选中文本朗读安全子集、当前前台窗口与安全菜单 Accessibility 安全子集、指定且正在运行 App 的 AppleEvents 切换、当前窗口截图到剪贴板、当前窗口纯文本 OCR 与脱敏、2–5 步本地编排、高风险逐步确认、脱敏屏幕问答以及跨 App 安全写入，以及 Top 50 全部意图识别与护栏。Top 50 中未接入执行的 Shell、文件和其他系统控制只做识别，不得把识别结果当作执行授权。
- 单文件优先，函数清晰，中文注释。
- 一次只改一处；任务完成时立即更新文档、验证、提交并创建任务级 annotated tag。
- 安装依赖、换方案、申请 API Key 前先获得产品负责人同意。
- 每个改动提供面向非程序员的验证命令和预期结果。

## 06 执行规则

先读本文件，再按链接核对当前任务与证据。任务记录和验证结果先落盘，再刷新本文件。完成前必须执行 [文档一致性与任务完成规则](DOCUMENTATION.md)，确认当前能力表述、任务状态和 tag 一致后，才能进入下一任务。遇到产品负责人决定、依赖安装或凭据需求时记录 `WAITING_USER`，得到实际确认后再继续。
