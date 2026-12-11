# 项目继续开发入口

## 01 项目目标

项目代号为 DaSheng，最终目标是 macOS 语音智能体。当前运行形态是从终端启动的纯语音程序，使用 `whisper.cpp` + `ggml-small.bin` 转写，LLM API 对话，macOS `say` 本机朗读。

当前已交付基线与已授权能力包括：

- SwiftUI/AppKit macOS 原生外壳、Python headless 事件桥、菜单栏、HUD、执行与确认卡片、历史、设置和渐进权限引导。
- 方案 B 本机/受信任 Mac 自用包、Hardened Runtime、ad-hoc 签名、ZIP、校验值和 `reports/distribution.md`。
- 语音聊天、连续会话、剪贴板与上一条回复朗读。
- 音量、静音、只读系统状态（含 Wi-Fi 状态查询；Wi-Fi 开关/重启按产品负责人决定不开发）、文件查找和快捷指令列表安全子集。
- 键盘背光按产品负责人决定永久不开发；不影响屏幕亮度、输入法和夜览。
- Accessibility 窗口、选中文本和菜单安全子集。
- 指定且正在运行 App 的 AppleEvents 切换。
- 标签序号/标题跳转在浏览器不在前台时，先激活已运行的系统默认浏览器并复核前台，再选择标签。
- ScreenCaptureKit 当前窗口截图到剪贴板。
- Vision OCR 当前窗口文本提取、读取前提示和上云前脱敏。
- 2–5 步本地任务编排、失败停止、高风险逐步确认和一次澄清。
- 仅多步编排中 `sys.power/action=lock` 的 R3 步骤接受实时语音明确确认并执行；其他 R3 仍需 GUI，睡眠和关闭显示器仍未开放。
- 本机自用范围继续保留上述例外；产品负责人选择在冻结版 §7.1 GUI-only 基线不变的前提下保留该例外，并要求正式发布前以 ECR 记录差异。此选择不替代现场验收。
- 脱敏屏幕总结、解释、问答和跨 App 安全写入。
- Top 50 意图识别、护栏和安全执行边界。
- 当前前台标准 AX 控件内的安全文本编辑：删除上一句/上一段/最后 N 字/全部、撤销、重做和重复最近成功口述。

详细任务状态、完成时间、验证证据和 tag 只记录在 [TASKS.md](TASKS.md)。

## 02 当前阶段

方案 B 本机自用版已由产品负责人确认结案；保持已验收的自用包与旧分支不动。自 `codex/feat-next-cycle` 进入终版开发，以 [冻结版 PRD](<macOS语音智能体 PRD 冻结版.md>)、[未关闭项](prd_v1.0.md)和 [发布门槛](RELEASE-GATE.md)为准；已决定永久排除的能力按范围差异处理，不静默复活。产品负责人将 T92 改为锁屏不终止引擎或取消已开始的后台工作；检测到锁屏或安全输入时阻断前台交互；负责人接受本机登录会话中未观察到锁定提示时继续运行的兼容取舍，不把兼容判定当作已解锁证明，仍保留正式现场验收门槛；不因此改变开发者计划、签名公证或系统扩展的既有授权。产品负责人另批准在当前 App 保留已接单的计划：锁屏只放行本地只读白名单，前台步骤解锁后主动继续并重新确认（[T320](TASKS.md#t320)）。产品负责人另批准开发 [ASR 网关与设置](ASR-GATEWAY.md)；默认离线，真实账户、隐私、额度及真人验收仍归 T217。

产品负责人批准独立的云端语义兜底（冻结版 FR-NLU-06）：设置为 OpenAI 兼容接口，单独选模、授权和可关闭思考；先在已有低风险范围实现，不修改现有本机命令语法、不开放任意电脑动作、不继承 ASR 或问答授权，不批准开发中真实出站或计费测试。本机两层未命中后，只对符合授权范围的控制文字给出一条候选。本人明确确认且执行成功后，本机保存个人说法，随后精确命中即可离线执行。当前候选范围与验证入口见 [T576](TASKS.md#t576) 和 [T574](TASKS.md#t574)。

本机 App 打开优先用安装名；对唯一且身份可核验的本机候选（包括已安装并具备有效签名的第三方 App），先由本人点确认或语音确认，实际打开可核实后才在本机学习精确说法。不授权 App 内操作、快捷指令学习或新增外发用途，见 [T577](TASKS.md#t577)。

联网使用时仍坚持本地优先；断网时可执行的本地能力继续使用，依赖网络的明确提示不可用。终版不设最低离线能力数量；依[冻结版 §1.2 和 §8](<macOS语音智能体 PRD 冻结版.md>)，保留既有断网证据，未验的物理断网功能和场景不再补验、不标通过。联网的承诺能力和快路径／隐私独立证据仍按各自要求。

首版用户优先级见[冻结版 §2.1](<macOS语音智能体 PRD 冻结版.md>)；既有功能与无障碍验收照常，不由用户画像新增通用扩展平台。首版不接入 MCP，见[冻结版 §5.1](<macOS语音智能体 PRD 冻结版.md>)。

## 03 当前状态

- 当前任务：从《终版剩余清单》继续核对下一组无需真人即可闭合的条目；真人验证待办以 [WAITING_USER.md](WAITING_USER.md) 与剩余清单为准。已完任务以台账为准。
- 当前发布门槛：T92 沿用自用版在本机登录会话的兼容判定，不引入额外身份认证。终版 App 语音恢复见 [T301](TASKS.md#t301)，系统菜单与自动锁屏连续性见 [T302](TASKS.md#t302)、[T303](TASKS.md#t303)；App 主动锁屏见 [T316](TASKS.md#t316)，解锁后首次快捷键真人验收见 [T318](TASKS.md#t318)，锁屏只读与旧指令现场验证见 [T319](TASKS.md#t319)，新版锁屏续做现场验证见 [T321](TASKS.md#t321)，发布范围核对查 [WAITING_USER.md](WAITING_USER.md)。T92 整体仍是正式发布门槛。发布证据见 [发布证据工作单](RELEASE-BACKFILL.md)，未获正式验收，不发布。
- 已完成任务状态与证据只查 [TASKS.md](TASKS.md)。
- 当前源码回归见 [TEST-REPORT.md](TEST-REPORT.md)，离线状态查询复测见 [T330](TASKS.md#t330)。上次构建及可选离线预热见 [T329](TASKS.md#t329)，真人转写对照的授权与验收见 [T217](TASKS.md#t217)，此前锁屏同音回归见 [T308](TASKS.md#t308)；不将历史构建视为当前分支的验收包。
- 已完成：任务完成历史只记录在 [TASKS.md](TASKS.md)，本文件只保留当前状态。
- 前置：当前完整回归和构建核验见 [TEST-REPORT.md](TEST-REPORT.md)；产品负责人待处理节点只查 [WAITING_USER.md](WAITING_USER.md)。
- T126 的文本改写已通过自动回归、真实云端 smoke test、App 重建和签名核验；当前真实语音现场未取得有效证据，不把它记成现场通过，证据只查 [TASKS.md](TASKS.md)。
- T127 已验证终端与 App 两条录音链路都完整保留 180 秒 WAV；显式口述模式按句末自动分段且保留全部原字符。T128 已用本人真实语音完成现场，失败轮次和产品负责人接受 105 秒后的 pass 轮次均保留。
- BLOCKED：T35 流式识别门槛未通过；T92 的快捷键锁屏引擎证据见 [T295](TASKS.md#t295)；候选 App 其余锁屏路径和交互保护仍待验收，探针未知不等于已解锁。
- 下一步：发布前事项查 [WAITING_USER.md](WAITING_USER.md) 与 [范围差异与残余需求](prd_v1.0.md)；仅在有已授权、前置具备的任务后恢复续跑。继续保留交互安全门禁；不安装、提权或联系外部。
- 批次规则：每项完成测试、记录及本地 Git 后，立即单独向产品负责人汇报该项结果，再直接做下一项。只在全部可开发项完成、存在不可逆操作或确实缺本人才能提供的授权且无可做项时停；不逐项要求“继续”。
- 操作等待规则：需要产品负责人本人完成真实设备、账户、语音、Automation/系统授权、现场操作或签字时，直接登记到 `WAITING_USER.md` 并继续其他独立工作；只有产品边界或不可替代责任必须立即裁决时才显示阻塞询问。
- 产品负责人于 2026-12-08 23:58:35 授权：A/B/C 型裁决默认采用推荐项并记录，不再弹窗；只有必须本人完成的真实设备、账户、语音、现场操作或签字才弹窗等待。
- 产品负责人于 2026-12-09 00:28:00 更新等待方式：本人验证项保存为 `WAITING_USER`，等有空处理，不打断开发回合。
- Developer ID/公证路线已由产品负责人明确排除，不再作为当前等待项。
- 修改时间：2026-12-11 19:04:16（Asia/Shanghai）

开放等待项只记录在 [WAITING_USER.md](WAITING_USER.md)。

## 04 文档记录唯一性

- [TASKS.md](TASKS.md) 是任务状态、完成时间、范围、验证结果、证据和 tag 的唯一台账。
- [macOS 语音智能体 PRD](<macOS 语音智能体 PRD.md>) 只保存需求、需求编号、验收目标和产品边界，不记录完成状态。
- 每个实现任务必须写明 `PRD 需求：FR-*`；没有直接对应的任务必须写 `PRD 需求：无直接对应（原因）`。
- PRD 需求编号没有出现在 `TASKS.md` 中时，一律视为尚未建立开发任务，不能视为已完成。
- 本文件只保存当前阶段、当前授权范围、当前开放项和指针，不复制任务完成历史。
- [HANDOFF.md](HANDOFF.md) 只保存恢复入口和当前操作提示，不复制任务历史。
- [TEST-REPORT.md](TEST-REPORT.md) 只保存当前可复现测试基线、命令和聚合结果，不建立逐任务完成记录。
- [WAITING_USER.md](WAITING_USER.md) 只保存当前仍开放、需要产品负责人处理的条目；完成后立即删除。
- `reports/` 是特定验证的原始证据快照，可由 `TASKS.md` 引用，但不作为当前任务状态来源。

## 05 唯一指针

- 任务完成台账：[docs/TASKS.md](TASKS.md)
- 当前开放等待项：[docs/WAITING_USER.md](WAITING_USER.md)
- 产品需求唯一编号源：[docs/macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)
- 当前测试基线：[docs/TEST-REPORT.md](TEST-REPORT.md)
- 恢复交接：[docs/HANDOFF.md](HANDOFF.md)
- 文档规则：[docs/DOCUMENTATION.md](DOCUMENTATION.md)
- App 架构：[docs/ARCHITECTURE.md](ARCHITECTURE.md)
- App 交互基线：[docs/UX.md](UX.md)
- 冻结版未实现需求清单：[docs/prd_v1.0.md](prd_v1.0.md)
- 冻结版/草案编号差异：[docs/PRD-TRACEABILITY.md](PRD-TRACEABILITY.md)
- Top 50 意图基线：[docs/Top 50 意图清单.md](<Top 50 意图清单.md>)
- Top 50 原始覆盖证据：[reports/coverage.md](../reports/coverage.md)
- Accessibility 证据：[reports/accessibility_spike.md](../reports/accessibility_spike.md)
- AppleEvents 证据：[reports/appleevents_spike.md](../reports/appleevents_spike.md)
- ScreenCaptureKit 证据：[reports/screencapturekit_spike.md](../reports/screencapturekit_spike.md)
- Vision OCR 证据：[reports/vision_ocr_spike.md](../reports/vision_ocr_spike.md)
- Top 20 App 适配矩阵：[APP-ADAPTER-MATRIX.md](APP-ADAPTER-MATRIX.md)
- 权限矩阵证据：[reports/permission_matrix.md](../reports/permission_matrix.md)
- 编排证据：[reports/orchestration.md](../reports/orchestration.md)
- 流式中止证据：[reports/streaming_stop.md](../reports/streaming_stop.md)

## 06 开发与执行规则

- 当前实现边界只以本文件 01–03、`TASKS.md` 的状态和 PRD 需求编号为准。
- 任务状态冲突时，以 `TASKS.md` 为唯一状态源；发现冲突必须删除重复记录并修正指针。
- 单文件优先，函数清晰，中文注释；只有真实复用或复杂逻辑才拆分。
- 一次只改一处；完成、验证、提交和 annotated tag 缺一不可。
- 安装依赖、更换方案、申请凭据或改变产品边界前先获得产品负责人同意。
- 每个改动提供面向非程序员的验证命令和预期结果。
- 先读本文件，再查 `TASKS.md` 中对应任务和 PRD 需求编号。
- 产品代码任务完成后，先补齐 `TASKS.md` 证据，再刷新本文件的当前状态；不得在其他文档追加同类完成历史。
- 发现重复记录时，停止进入下一任务，并在当前任务中完成唯一性修复。
