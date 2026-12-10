# DaSheng 语音智能体任务

状态值：`PENDING`、`IN_PROGRESS`、`PASSED`、`WAITING_USER`、`BLOCKED`、`EXCLUDED`。

本文是任务状态、完成时间、验证证据、PRD 需求映射和 tag 的唯一台账。其他文档不得复制同一任务完成历史。

PRD 覆盖规则：每个任务必须写 `PRD 需求：FR-*`，没有直接对应时写 `PRD 需求：无直接对应（原因）`。PRD 编号没有出现在本文时，视为尚未建立开发任务。

## 后续任务依赖

执行顺序按直接前置串行推进；无共享文件或状态依赖的验证可以并行运行，代码写回仍按单一可审阅任务提交。

```text
T89 冻结版追溯与唯一指针
├─ T90 R3 锁屏语音确认例外与关键参数复述
│  ├─ T91 确认超时与倒计时
│  └─ T93 R2/R3 审计日志
└─ T92 锁屏持续运行与交互保护（T294；本机兼容判定 T300）

T94 单任务超时
T95 外观模式切换
T96 媒体控制
T97 截图范围与保存位置
T98 语速真实应用
T99 历史保留与不保存模式
T100 详细追问
T101 云端超时与熔断
T107 历史重跑清除待确认编排（T90 + T103）
└─ T108 刷新本机自用包与校验指针
T109 Thinking 超时进度反馈
T110 永久安全红线同义覆盖
T111 确认供应商不用于训练
T112 全本地问答模式决策
T113 活动态全局 Esc 中止
T114 快路径覆盖与误触发基线
T115 麦克风占用检测与让出
T116 HUD 改为普通窗口层级
T117 HUD 文字背景自适应
T118 WAITING_USER 清单与任务台账对齐
T119 稳定本地签名身份
T120 WAITING_USER 批量验证流程
T123 冻结版安全文本编辑
T124 显式口述模式与指令消歧
T125 口述模式安全加固
T126 安全文本改写闭环（T123 + T125）
T127 长口述句末分段与 180 秒不截断（T125）
└─ T128 本人连续 3 分钟语音现场验收
T129 对齐冻结版缺口盘点与唯一任务台账
T130 普通口述写入的 AX 上下文安全加固（T123 + T125 + T126）
T131 两个已运行 App 的安全窗口布局（T38/T39）
T132 多步计划中的双 App 打开与布局（T131）
T133 Safari/Chrome/Terminal 标签页安全子集
T134 单目标 R3 删除到废纸篓（T91 + T93）
T135 三个明确命名 App 的安全三栏布局（T131 + T132）
T136 三个 App 的打开与三栏布局多步计划（T135）
T137 语音别名配置安全导入与导出
T138 修正别名创建短语的意图优先级
T139 Top 20 App × 动作/AX 选择器适配矩阵只读盘点
T140 SP-08 运行中 Top 20 App 只读探针
T141 刷新 T127–T140 批次后的本机自用 ZIP
T142 SP-08 AX 可写性只读探测
T143 刷新 T142 后的本机自用 ZIP
T144 精确选择输入设备并安全回退到默认设备
T145 刷新 T144 后的本机自用 ZIP
T146 输入设备列表 CLI
T147 刷新 T146 后的本机自用 ZIP
T148 屏幕亮度公开 API 可行性核对
T149 输入设备索引配置与冲突拒绝
T150 刷新 T149 后的本机自用 ZIP
T151 屏幕亮度 Shortcut 适配器
T152 刷新 T151 后的本机自用 ZIP
T212 会话控制 no-op 复核收口
T213 AX 主窗口选择修复与 T135 现场复核（T135 + T212）
T214 ASR 误识别短语归一化与四宫格口令回归
T215 四宫格口令英文/中文误识别别名补充
T216 麦克风自占用误报导致 App 录音被拦
T217 云端高精度 ASR 评估与接入
T224 修复 ASR 标题说法“切换到 Apple 标签页”漏出本地路由
T225 排除 Safari 网页内部标签组
T223 修复 macOS 录音停止时 PortAudio/CoreAudio 死锁
T222 标签激活未立即前台时重试一次
T221 标签序号/标题切换前激活默认浏览器
T220 Safari 实际标签栏 AX 选择修复
T219 标签页安全子集兼容 macOS 本地化 App 名
T218 标签页切换意图覆盖真实口语变体
T211 刷新 T210 后的本机自用 ZIP
T210 会话重复 no-op 审计语义
T209 刷新 T208 后的本机自用 ZIP
T208 朗读 no-op 与失败审计语义
T207 AC-05 已实现执行动作审计覆盖清单
T206 刷新 T205 后的本机自用 ZIP
T205 停止与退出审计语义修正
T204 刷新 T203 后的本机自用 ZIP
T203 朗读、会话控制与撤销动作审计
T202 刷新 T201 后的本机自用 ZIP
T201 文本改写与撤销动作审计
T200 刷新 T199 后的本机自用 ZIP
T199 纯字符串系统动作审计
T198 刷新 T197 后的本机自用 ZIP
T197 结构化单步动作审计
T196 刷新 T195 后的本机自用 ZIP
T195 单步快速路径 R0/R1 动作审计
T194 对齐 T183 隐私审计验收提示
T193 刷新 T192 后的本机自用 ZIP
T192 隐私仪表盘纳入审计存储占用
T191 刷新 T190 后的本机自用 ZIP
T190 多步编排 R0/R1 动作审计
T189 校正冻结版异常降级残余状态
T188 刷新 T187 后的本机自用 ZIP
T187 错误态与权限态 Esc 返回空闲
T186 刷新 T185 后的本机自用 ZIP
T185 Esc 取消待确认动作与倒计时
T184 刷新 T182 后的本机自用 ZIP
T183 本地隐私仪表盘现场验收
T182 本地隐私仪表盘与一键清理
T181 刷新 T180 后的本机自用 ZIP
T180 可配置转写历史保留天数
T179 刷新 T178 后的本机自用 ZIP
T178 任务 deadline 与确认倒计时可配置
T177 刷新 T176 后的本机自用 ZIP
T176 云端请求超时与熔断时长可配置
T175 刷新 T173 后的本机自用 ZIP
T174 关闭其他标签页 R2 现场验收
T226 关闭其他标签页确认目标绑定与复核
T227 HUD 确认按钮及确认、取消即时停播
T228 修复夜览口令误走 App 路由
T229 夜览词表提示与更易辨认的中文口令
T230 接入可选的公开原生输入法
T231 刷新 T230 后的本机自用包
T232 修复四宫格口令的顿号停顿
T233 四宫格自动打开口令中未运行的 App
T234 修复布局上下颠倒及窗口超格误报
T235 修复 App 名在四角口令中被多步编排丢弃
T236 四角口令补真实 ASR 名称变体
T237 四宫格兼容窗口顶部留白而不允许跨格
T238 刷新四宫格验收后的本机自用 ZIP
T173 关闭其他标签页的 R2 确认路径
T172 刷新 T171 后的本机自用 ZIP
T171 修正意图执行状态元数据与覆盖报告
T170 刷新快路径覆盖与意图数量基线
T169 刷新 T168 后的本机自用 ZIP
T168 连续云端问答失败引导与本地降级
T167 同步当前开发边界与审计状态
T166 刷新 T164 后的本机自用 ZIP
T165 真实 App 标签页序号/标题验收
T164 按序号或标题切换 AX 标签页
T163 刷新 T162 后的本机自用 ZIP
T162 多说法语音别名绑定同一动作序列
T161 刷新 T159 后的本机自用 ZIP
T160 四个 App 的 2×2 现场布局验收
T159 四个已运行 App 的 2×2 窗口布局
T158 刷新 T156 后的本机自用 ZIP
T157 输入法、夜览与键盘背光现场验收
T156 输入法、夜览与键盘背光 Shortcut 适配器
T155 刷新 T153 后的本机自用 ZIP
T154 专注模式 Shortcut 现场验收
T153 专注模式 Shortcut 适配器
```

`T94`、`T95`–`T101` 不依赖 T90 的实现前置；涉及真实系统授权或人工操作的验收分别登记为 `WAITING_USER`。

<a id="t214"></a>



<a id="t239"></a>

<a id="t396"></a>

### T396 A1 关闭勿扰：确认候选执行成功 · 修改时间 2026-12-10 21:13:38（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-05、FR-PRIV-04（A1 关闭执行的真人子项；语音准确率及发布父项仍开）
- 完成时间：2026-12-10 21:13:38（Asia/Shanghai）
- 直接前置：[T393](#t393)、[T394](#t394)、[T395](#t395)。
- 范围：在已严格验签的 T395 候选 `5a986c3`，负责人确认识别命中后，勿扰实际正常关闭；仅关闭执行子项通过。此前同机终端对照不是 App 执行证据，本次使用真人回执另行确认。
- 验证入口：负责人同轮反馈出现多次语音误识；这不是准确率、单次命中率、延迟、迟到回执或自动到期的验收，不推断误识根因，不读取或记录用户日志、录音或实际说法。A1 仍保留识别差额、其他未验现场与独立出站；未验证物理断网。文档、锚点及差异校验通过；未操作 App 或供应商。
- Tag：`task-t396-accept-a1-focus-close-execution`

<a id="t395"></a>

### T395 A1 关闭勿扰不继承引擎输入管道 · 修改时间 2026-12-10 21:09:14（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-05、FR-PRIV-04（现有关闭执行路径自动分项；真人关闭尚未验）
- 完成时间：2026-12-10 21:09:14（Asia/Shanghai）
- 直接前置：[T393](#t393)、[T394](#t394)；独立提交 `9cb7036`。
- 范围：同一 Mac 上负责人对既有关闭指令进行独立终端对照：空 stdin 0.29 秒，持开输入管道 10 秒时 10.27 秒；符合候选引擎 stdin 仍开导致等待的假设，但不是候选执行成功的证明。仅关闭勿扰的运行进程用 DEVNULL；列表、开启、输入文件和其他快捷指令的 stdin、参数、60 秒上限、超时提示、权限与重试策略均不改。
- 验证入口：在无 .env 的隔离树系统禁网并拦真实快捷指令等执行，定向运行 focus_shortcut、brightness_shortcut、system_shortcuts 和 offline_voice_routing，跳过四个调用真实安全态的旧入口；30 项、10 子例通过。另以假进程持开父管道、验证子进程收到 EOF。严格后台白名单相对 a817f7e 通过 1027→1029，1135 子例、3 个真实会话跳过不变；33 个旧隔离夹具失败（含子例）逐项同一集合，非全绿。本任务未代验候选关闭；当前清单继续保留同版现场与独立出站，冻结参数不动。
- Tag：`task-t395-detach-focus-close-stdin`

<a id="t394"></a>

### T394 A1 关闭勿扰超时明确提示未确认 · 修改时间 2026-12-10 21:03:50（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-05、FR-PRIV-04（本地失败提示自动分项；退出勿扰现场仍未通过）
- 完成时间：2026-12-10 21:03:50（Asia/Shanghai）
- 直接前置：[T154](#t154)、[T393](#t393)；独立提交 `797684c`。
- 范围：候选 `3eddb6e` 真人语音已识别关闭指令，调用约 60 秒后返回失败；负责人同机在快捷指令 App 与终端直接执行均正常，但只证明这两个入口，不证明候选内执行或根因。现仅把关闭调用超时区别成未能确认系统状态、请在控制中心检查；现有预算内 60 秒上限、命名指令、配置、授权、其他失败与成功行为不变。
- 验证入口：在无 .env 的隔离树系统禁网、系统 Shortcuts 等进程不可执行，先只叠测试：超时 1 红，其余 3 绿；再叠修复：`.venv/bin/python -m pytest -q tests/test_focus_shortcut.py tests/test_brightness_shortcut.py tests/test_system_shortcuts.py tests/test_offline_voice_routing.py -k "not main_routes and not voice_night_shift"`，28 项、10 子用例通过，4 项旧会话／入口用例排除。确认最多一次调用现有指令，无包内重试、网页或云降级。未重打包或代验，本地关闭执行、迟到回执与自动到期继续开放，不据此声明断网或零出站。
- Tag：`task-t394-report-unconfirmed-focus-close`

<a id="t393"></a>

### T393 A1 内屏亮度与定时勿扰开启现场分项 · 修改时间 2026-12-10 21:00:21（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04、FR-SYS-02、FR-SYS-05（A1 现场分项，不关闭发布父项）
- 完成时间：2026-12-10 21:00:21（Asia/Shanghai）
- 直接前置：[T388](#t388)、[T392](#t392)、[T148](#t148)、[T154](#t154)。
- 范围：在当前签名候选 `3eddb6e` 的这一次本机配置，负责人确认内建屏亮度实际变化正常，且五分钟勿扰指令确实开启。仅验这次菜单栏入口；不记录实际亮度、不外推默认配置继承、百分比校准、外接屏或其他专注模式。
- 验证入口：核对负责人的两条现场回执及关闭时画面：仅见识别和思考状态，关闭及迟到回执仍未取得有效结果；五分钟是本次指令参数，不证明自动到期。未验证断网和零出站，不替代正式发布验收。只归档现有证据并校验文档、引用和差异；未执行 App、录音、网络或读取实际数据。
- Tag：`task-t393-accept-a1-brightness-and-focus-start`

<a id="t392"></a>

### T392 A1 相对音量现场与外观、媒体已有证据复用 · 修改时间 2026-12-10 20:56:06（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04、FR-SYS-01（A1 真人与证据复用，不关闭发布父项）
- 完成时间：2026-12-10 20:56:06（Asia/Shanghai）
- 直接前置：[T389](#t389)、[T390](#t390)、[T259](#t259)、[T95](#t95)、[T96](#t96)。
- 范围：同一 T387 签名候选 `3eddb6e` 上，负责人单独用相对下调口令，确认实际音量降低；不保存设备数值或原口令，不推断精确步长回读、断网或零出站。第三组直接复用既有 T95 深浅色切换、T96 现有播放器播放／暂停／前后曲真人证据，不要求重复，不扩到其他设备、应用或在线媒体。
- 验证入口：对照负责人现场回执和 [T95](#t95)／[T96](#t96) 的旧版真人结果。只归档该子范围；当前签名候选其余未覆盖入口与独立出站仍待证。未使用真实设备、数据或网络代验，文档一致性和差异通过。
- Tag：`task-t392-accept-a1-relative-volume`

<a id="t391"></a>

### T391 补齐 A1 的明确电量查询短句 · 修改时间 2026-12-10 20:55:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-10、FR-PRIV-04（首组源码子项；发布候选尚未验证）
- 完成时间：2026-12-10 20:55:45（Asia/Shanghai）
- 直接前置：[T21](#t21)、[T389](#t389)、[T390](#t390)；独立提交 `ad60501`。
- 范围：仅新增三个完整的只读电量查询短句，共用既有 R025 匹配、槽位及执行，不扩大模糊匹配或权限。原有精确短句保留，明确网页要求不改为本机查询。没听懂则提示重说；真正的本机读取失败不转云或网页。
- 验证入口：在无 .env 的隔离树中，经系统禁网及系统调用拦截执行 `.venv/bin/python -m pytest -q tests/test_offline_voice_routing.py tests/test_models_gateway.py tests/test_llm_transport.py tests/test_wifi_status_routing.py tests/test_intent_matcher.py`：194 项及 816 子用例通过，三个持久设置状态下 ASR／问答实发边界各为零；Swift 全量 91 项通过。后台白名单使用更严隔离复跑净基线及候选：通过 1021→1023，1135 子用例通过、3 项真实会话跳过；33 个失败（含子用例）集合前后一致，系隔离限制已知夹具（本机 helper、临时主目录和可执行预检），不是全量通过。临时适配只替换五个朗读 X_OK、清环境审计路径及一个忙麦测试的安全态，未提交到仓库。没有读写真实电量、录音、联网、构建候选或代替本人复测。
- Tag：`task-t391-a1-exact-battery-status`

<a id="t390"></a>

### T390 A1 状态查询补验：电池电量 · 修改时间 2026-12-10 20:52:23（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04（A1 首组现有本地入口的真人子项）
- 完成时间：2026-12-10 20:52:23（Asia/Shanghai）
- 直接前置：[T21](#t21)、[T327](#t327)、[T388](#t388)、[T389](#t389)。
- 范围：在 T387 签名候选 `3eddb6e`，负责人通过现有受支持的明确口令完成内建电池电量查询，确认回复正常且正确；已有报时与 Wi-Fi 真人证据继续复用。
- 验证入口：首轮另一种问法只提示重说；净源码替身复现为该说法未在精确别名中，不归因 ASR，别名整改不在本任务。保留结论，不记录实测口令、设备读数、音频或截图。两个云开关的实际状态未单独回报，未验证物理断网或 App 出站；FR-PRIV-04 整项、F-03/F-08 和其他五组不作结论。仅归档现场证据，文档状态与差异检查通过。
- Tag：`task-t390-accept-a1-battery-status`

<a id="t389"></a>

### T389 复核 A1 六组本机动作与两类云请求门禁 · 修改时间 2026-12-10 20:50:23（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04（自动分项；同签名 App 真人验证、独立出站观察仍开放）
- 完成时间：2026-12-10 20:50:23（Asia/Shanghai）
- 直接前置：[T104](#t104)、[T333](#t333)、[T366](#t366)、[T377](#t377)、[T388](#t388)；独立测试提交 `3655971`。
- 范围：按负责人批准的 A1 六组只补现有本机动作和未授权上云的自动证据，复用已有合格真人结果；不承诺自由问答、网页或任意第三方快捷指令。不改运行实现、F-03、F-08、冻结原稿或正式覆盖。代表动作均用替身，ASR／问答各一次合成正控证实拦截真实发送代码路径；随后分别验证初始未启用、仅还原旧连接、撤回授权时两种请求都为零。含糊语音提醒重说，不开网页、不补识、不问答。
- 验证入口：在无 .env 的隔离工作树用系统禁网执行 `.venv/bin/python -m pytest -q -rs tests/test_offline_voice_routing.py tests/test_models_gateway.py tests/test_llm_transport.py tests/test_wifi_status_routing.py`，152 项通过；未跑全量/Swift（只改 Python 测试），未请求供应商、读取真实设备数据、启动 App 或录音。不等于正式包的断网和进程级出站实测。
- Tag：`task-t389-a1-offline-consent-boundaries`

<a id="t388"></a>

### T388 收口 T387 净快照回归、隔离候选和历史观察 · 修改时间 2026-12-10 20:42:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（证据归档；不替代冻结版、正式 ASR 或前台真人验收）。
- 完成时间：2026-12-10 20:42:16（Asia/Shanghai）
- 直接前置：[T385](#t385)、[T386](#t386)、[T387](#t387)。
- 范围：仅记录证据分层。负责人在旧 `fa2270e` 验收界面反馈「正常」，只证明本地优先可见、地址已填、Key 留空；未查询模型目录、未发请求、未录音、未完成真实 ASR 验收。另从 `3eddb6e` 净源码构建的隔离候选已严格验签；离线 headless 只证实引擎就绪、ASR 未启用及空统计，未打开 GUI 或调用供应商。两份证据不互相替代。
- 验证入口：12 号在 `3eddb6e` 独立净快照验证，系统禁网 Python 白名单 1039 项、1157 子用例和 Swift 全量 91 项通过；未跑前台原生窗口组，不写作完整 make test。五个旧朗读替身仅模拟系统 say 的 X_OK 预检，真实执行仍禁止；`test_task_timeout_env_is_used_by_new_plan` 清环境时，仅在隔离插件把审计输出指到该用例临时合成文件。两项为运行适配、不改或提交生产和原测试。正式冻结版静态核对仍 3/27 通过、24 项未满足；该净 PRD 有 328 个占位，不覆盖用户工作树或历史 338 的旧记录，不据此改冻结参数。
- Tag：`task-t388-record-candidate-and-validation-boundaries`

<a id="t387"></a>

### T387 T217 验收入口改指现行本地优先说明 · 修改时间 2026-12-10 20:21:24（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（验收文档同步，不更改产品范围或 F-21 等冻结参数）。
- 完成时间：2026-12-10 20:21:24（Asia/Shanghai）
- 直接前置：[T217](#t217)、[T333](#t333)。
- 范围：保留旧离线及按量云端证据不重测，当前未完成的现场项指向现行本地优先与显式同意说明。保留历史指南及真实供应商、账户适用协议和正式覆盖缺口。
- 验证入口：核对 `docs/WAITING_USER.md` T217 的当前说明和历史证据两个链接及锚点，文档一致性与差异检查通过。仅文档，未访问真实配置、供应商或 App，也未进行现场验证。
- Tag：`task-t387-point-asr-validation-to-current-flow`

<a id="t386"></a>

### T386 说明同地址可留空复用原 ASR 密钥 · 修改时间 2026-12-10 20:19:54（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04（既有授权和复用策略的双语提示，不更改授权）。
- 完成时间：2026-12-10 20:19:54（Asia/Shanghai）
- 直接前置：[T366](#t366)、[T377](#t377)；独立提交 `17463e2`。
- 范围：密钥占位和配置说明明确：已有密钥且地址未改可留空，新增连接或更换地址需对应密钥。仅中英文文案和测试，不改变复识、保存地址、模型目录、测试请求或上传授权。
- 验证入口：隔离目录执行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter LegacyASRConnectionTests`，双语提示和既有合成复用回归通过；系统禁网 Swift 全量 91 项通过。没有读取真实 .env/钥匙串或访问供应商；剩余清单正式项不变。
- Tag：`task-t386-explain-when-asr-key-is-reused`

<a id="t385"></a>

### T385 明确本机文件查找不误走网页或云端 · 修改时间 2026-12-10 20:19:22（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-02（既有只读检索安全分流的自动分项，不验收 L7 正式范围）。
- 完成时间：2026-12-10 20:19:22（Asia/Shanghai）
- 直接前置：[T22](#t22)、[T333](#t333)；12 号独立修正链 `656b48f`、`2ce3ad0`、`9ab2283`、`aa33f6b`。
- 范围：仅有明确本机线索时用既有文件查找并沿用 Spotlight 解析、类型过滤和查找目录；显式网页/引擎与原普通搜索不抢占。被拒绝、空结果或权限问题不转网页、云问答或云复识。
- 验证入口：隔离目录执行 `./scripts/test_offline_background.sh`，含新路由替身。系统禁网并禁止真正的 mdfind、open、say、afconvert 和 App；5 个旧朗读替身仅在隔离测试树模拟系统 say 存在性预检，此适配不合入。结果 1039 项、1157 子用例通过；额外 18 条指定解析/目录断言通过，生产 `fastpath.py` 字节未改。未读真实索引、未录音、未打开浏览器。
- Tag：`task-t385-route-unambiguous-local-file-searches-locally`

<a id="t384"></a>

### T384 历史一键复制按系统写入结果提示失败 · 修改时间 2026-12-10 20:12:31（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-07、NFR-12（仅失败提示，系统级恢复仍开放）。
- 完成时间：2026-12-10 20:12:31（Asia/Shanghai）
- 直接前置：[T369](#t369)；独立提交 `ddf4798`。
- 范围：保持用户主动历史复制的清空→写入顺序，系统返回 false 时显示「未能复制历史记录」，不报成功、不声称原剪贴板仍在；不读原内容、不增加存储路径或权限。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter HistoryCopyFeedbackTests`，模拟写入 false 先红后绿，成功和失败均保持原顺序。系统禁网 Swift 全量 90 项，未调用真实剪贴板或起 App。
- Tag：`task-t384-report-history-copy-write-failure`

<a id="t383"></a>

### T383 设置页分别报告本机历史与上云统计清理结果 · 修改时间 2026-12-10 20:09:01（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03、FR-PRIV-07（本机清除回执自动分项）。
- 完成时间：2026-12-10 20:09:01（Asia/Shanghai）
- 直接前置：[T379](#t379)；独立提交 `44505dc`。
- 范围：保留先清本机历史再通知引擎清本地上云统计的顺序和原有删除范围、授权、安全门禁；单独呈现成功、失败、未确认或受阻。刷新与归零不充当清除回执，缺失/过时 id 或断线后的确认均不报成功。
- 验证入口：系统禁网隔离运行后台 Python 白名单 1012 项、1157 子用例，Swift 全量 89 项；覆盖普通刷新、结果为零、锁屏/安全输入/未知、无引擎、两个方向部分成功与旧/无 id 回执。只用合成临时数据，不读写用户历史或执行真实清除。
- Tag：`task-t383-report-local-clear-results-separately`

<a id="t382"></a>

### T382 盘点终版已知生产出站并明确正式实测差额 · 修改时间 2026-12-10 20:08:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-07（静态清点，不代替签名产物出站实测）。
- 完成时间：2026-12-10 20:08:47（Asia/Shanghai）
- 直接前置：[T357](#t357)、[T359](#t359)、[T377](#t377)、[T380](#t380)；独立文档提交 `688e4fa`。
- 范围：分类盘点 ASR、问答、屏幕文字及 OS/第三方交接；保留正式产物、所属进程及第三方实测试项，不把明确业务请求当作遥测。
- 验证入口：查看[出站清册](../reports/egress-inventory.md)，其中 15 个本地链接/任务锚点和文档一致性检查通过；不重开已有禁网分项，无实际网络、样本或权限变更。
- Tag：`task-t382-inventory-production-network-egress`

<a id="t381"></a>

### T381 HUD 撤销入口绑定原快照和一次性凭据 · 修改时间 2026-12-10 20:06:34（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-05、FR-AGENT-03（旧点击与部分重试自动分项，正式 F-15 保持开放）。
- 完成时间：2026-12-10 20:06:34（Asia/Shanghai）
- 直接前置：[T370](#t370)、[T258](#t258)；12 号独立提交 `47157c3`。
- 范围：旧、过期、无凭据的 HUD 点击不能撤销新任务，也不回退为文本；携带当前凭据的专用请求在执行器核对现行 5 秒时限与安全状态，凭据一次性，不写持久日志。部分撤销失败后，用户仍可如原设计用新的明确语音指令重试剩余步骤，不重新开放旧按钮。
- 验证入口：系统禁网隔离运行后台 Python 白名单 1005 项、1157 子用例、Swift 全量 86 项；T258 部分撤销回归、过期/缺凭据/旧点击及合成锁屏、中途失败、合法新语音重试均通过。未操作真实音量、麦克风或桌面；未更改现有 5 秒或现场验收。
- Tag：`task-t381-bind-hud-undo-to-offered-record`

<a id="t380"></a>

### T380 在屏幕文本实际发出前复核安全会话 · 修改时间 2026-12-10 20:04:56（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04、FR-PRIV-07（屏幕出站门禁自动分项，不关闭正式网络盘点或场景验收）。
- 完成时间：2026-12-10 20:04:56（Asia/Shanghai）
- 直接前置：[T377](#t377)、[T359](#t359)。
- 范围：将现有会话保护复核接至传输的发送前回调。锁屏、安全输入或未知状态时阻止发送，不计上云次数或供应商失败，并在本地显示已停止；保留云授权二次确认，安全会话正常发送一次；已经发出的请求不追溯。
- 验证入口：隔离目录运行 `.venv/bin/python -m pytest -q tests/test_pipeline.py tests/test_screen_context.py tests/test_llm.py tests/test_llm_transport.py`，3 个风险子例先红后绿，禁网定向 184 项、55 子用例；后台白名单 1004 项、1157 子用例，Swift 85 项。屏幕与传输只用替身，未接触前台/真实屏幕，没有 Swift 代码改动。
- Tag：`task-t380-recheck-screen-safety-before-cloud-send`

<a id="t379"></a>

### T379 准确说明本机历史和上云统计清理范围 · 修改时间 2026-12-10 20:01:33（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03、FR-PRIV-07（仅设置页清理文案）。
- 完成时间：2026-12-10 20:01:33（Asia/Shanghai）
- 直接前置：[T341](#t341)、[T357](#t357)；独立提交 `18ae505`。
- 范围：中英文设置按钮与确认框说明只清本机历史（含转写和回复）和上云使用统计，保留普通动作/风险审计，不删除服务商记录，不改上云同意、权限或别名。删除行为、范围、授权、两部分调用顺序不变；组合清理的两部分结果反馈仍开放。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter LocalPrivacyClearCopy`，应通过双语纯文案检查；系统禁网 Swift 全量 85 项通过。未按下真实按钮，不读删实际数据。
- Tag：`task-t379-describe-local-privacy-clear-scope`

<a id="t378"></a>

### T378 单目标废纸篓步骤绑定原确认对象身份 · 修改时间 2026-12-10 20:00:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-07（单目标 R3 对象核对分项，不验收 L7 正式范围）。
- 完成时间：2026-12-10 20:00:46（Asia/Shanghai）
- 直接前置：[T134](#t134)；12 号独立提交 `54626f0`。
- 范围：在原一次性 GUI 确认步骤绑定文件系统设备、inode 与创建时间；执行前保留主目录、保护目录和符号链接边界，缺身份、路径换靶或读不到属性均不执行。最后核对与原生按路径移入废纸篓不是原子操作。
- 验证入口：隔离目录运行 `.venv/bin/python -m pytest -q tests/test_file_trash.py tests/test_orchestration.py tests/test_risk_audit.py -k "not validation_accepts_project_file_and_rejects_unsafe_targets"`，系统禁网 82 项、59 子用例，替身换靶先红后绿。跳过旧固定路径用例，避免探测真实主目录及 /tmp/outside.txt。mover 全程 Mock，仅临时合成夹具可更名，未操作真实文件或废纸篓。
- Tag：`task-t378-bind-trash-to-confirmed-file-identity`

<a id="t377"></a>

### T377 撤回后废弃旧 ASR 模型目录与合成测试草稿 · 修改时间 2026-12-10 19:59:28（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04（自动分项，不替代正式账号和发送范围验收）。
- 完成时间：2026-12-10 19:59:28（Asia/Shanghai）
- 直接前置：[T333](#t333)、[T345](#t345)；独立提交 `acb6833`。
- 范围：切纯离线或取消相应草稿后，未派发的旧目录及下一页不发送；已经发送的请求不能追回，但旧回调不更新或激活配置。编辑草稿不关闭已生效的合规连接，纯离线仍可手动取新目录。
- 验证入口：隔离目录执行 `.venv/bin/python -m pytest -q tests/test_models_gateway.py`，4 个时序先红后绿，98 项定向通过；系统禁网 Python 白名单 1002 项、1147 子用例，Swift 全量 84 项通过。未读取真实密钥、录音或联网。
- Tag：`task-t377-revoke-stale-asr-discovery`

<a id="t376"></a>

### T376 历史写盘成功后才更新列表和淘汰旧项 · 修改时间 2026-12-10 19:56:41（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-07（自动稳定性分项，不确认正式容量、天数或适用范围）。
- 完成时间：2026-12-10 19:56:41（Asia/Shanghai）
- 直接前置：[T67](#t67)、[T341](#t341)、[T342](#t342)；独立提交 `380dc18`。
- 范围：现有最近 100 条与保留期限不变。新增写入失败保留原有列表和落盘信息，单独提示最新记录未保存，不误报删除失败；下次成功按原先顺序淘汰最旧项。清空、过期和不保存规则不变。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter HistoryWriteTests`，临时文件夹占位模拟故障先红后绿，按顺序保存并重新打开核对。系统禁网 Swift 全量 84 项通过，无真实历史或 App 启动。
- Tag：`task-t376-commit-history-before-updating-list`

<a id="t375"></a>

### T375 校验空闲 CPU、常驻内存与 GUI 冷启动样本口径 · 修改时间 2026-12-10 19:54:42（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-14、NFR-17、NFR-20（仅工具准备；正式 F-21 与量测开放）。
- 完成时间：2026-12-10 19:54:42（Asia/Shanghai）
- 直接前置：[T360](#t360)；独立提交 `3db9c9e`。
- 范围：沿用只读 CSV 校验器，分组要求同一候选 SHA、设备、macOS 和配置；口径是 App、引擎及自己的子进程，失败单独计数不填测量值，拒重复表头和错误采样终点。GUI 冷启动不能拿 engine_ready 或 Whisper 首句冒充；不采样、不产生发布判定，不改变旧延迟及 100 个成功样本规则。
- 验证入口：隔离目录执行 `.venv/bin/python -m pytest -q tests/test_release_latency_samples.py tests/test_release_backfill.py tests/test_release_gap_references.py tests/test_frozen_parameter_prompt.py`，系统禁网、只用合成 CSV 的 23 项通过。资源返回 0 只表示口径通过校验，旧模式失败行与样本数规则通过回归。
- Tag：`task-t375-validate-release-resource-sample-scope`

<a id="t374"></a>

### T374 移除发布关口已完成的 S2 夹具待办 · 修改时间 2026-12-10 19:53:53（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（终版剩余清单对账，不改变发布门槛）。
- 完成时间：2026-12-10 19:53:53（Asia/Shanghai）
- 直接前置：[T340](#t340)、[T333](#t333)。
- 范围：移除发布关口①重复遗留的 S2 夹具定位与复验待办；保留正式 FR/AC 全集、通过记录和 A2 中正式承诺的其他 App 与显示条件。非代码调整，不重开已验夹具或历史真人验收。
- 验证入口：打开 `docs/终版剩余清单.md`，应见关口①保留、已完成夹具短语移出，A2 中的正式 App/显示范围保留；文档一致性和差异检查通过。
- Tag：`task-t374-prune-completed-grid-fixture-gate`

<a id="t373"></a>

### T373 处理器安装失败不占用 Option+Space · 修改时间 2026-12-10 19:52:44（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TRG-04（自动分项，不替代实体热键冲突/兼容验证）。
- 完成时间：2026-12-10 19:52:44（Asia/Shanghai）
- 直接前置：[T372](#t372)；独立提交 `483eb6c`。
- 范围：只有处理器安装与系统录音热键注册均成功才标为可用；安装失败不尝试占键，随后注册失败沿用现有清理，复用 T372 的本地替代提示。默认键、Esc 判断和锁屏逻辑不变。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter GlobalRecordingHotKeyRequiresHandlerAndRegistration`，应见失败跳过注册、清理、两步成功清提示的替身断言通过。系统禁网 Swift 全量 83 项通过，未请求实际系统热键、权限或麦克风。
- Tag：`task-t373-guard-hotkey-handler-installation`

<a id="t372"></a>

### T372 解释 Option+Space 注册失败并给出本地入口 · 修改时间 2026-12-10 19:50:59（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TRG-04（自动分项，不代替实体热键冲突验收）。
- 完成时间：2026-12-10 19:50:59（Asia/Shanghai）
- 直接前置：[T318](#t318)；12 号独立提交 `32c1c86`。
- 范围：仅全局录音键注册返回失败时显示菜单「开始说话」/点击 HUD 球的本地替代，后续成功注册后清除；独立于录音和安全提示。没有新增热键重试或修改 Esc、锁屏与解锁。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter UnavailableGlobalHotKey` 应通过，另系统禁网 Swift 全量 82 项；未启动 App、注册真实热键、开启麦克风或变更权限。
- Tag：`task-t372-explain-hotkey-registration-failure`

<a id="t371"></a>

### T371 拒绝别名导入 JSON 重复键 · 修改时间 2026-12-10 19:50:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-EXT-04（既有别名导入安全子集）。
- 完成时间：2026-12-10 19:50:27（Asia/Shanghai）
- 直接前置：[T137](#t137)、[T138](#t138)、[T162](#t162)；独立提交 `d7a7c2c` 的重复键部分。
- 范围：重复 JSON 别名键或顶层字段在解码前不可静默合并；损坏文件、规范化冲突、混入无效条目及替换失败不改变旧映射；有效导入继续按原规则合并并报告覆盖。落盘权限逻辑未变，不开发 DSL 或任意 Shell。
- 验证入口：隔离目录运行 `.venv/bin/python -m pytest -q tests/test_alias_store.py tests/test_cli_alias_config.py tests/test_intent_matcher.py -k alias`，16 项、11 子用例通过；系统禁网后台白名单 983 项、1147 子用例。只用临时文件和合成别名；未读取实际配置或执行快捷指令。
- Tag：`task-t371-reject-duplicate-voice-alias-json`

<a id="t370"></a>

### T370 新音量直写废弃旧音量撤销 · 修改时间 2026-12-10 19:49:49（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-05（自动行为分项，不调整 F-15 或覆盖全部竞态）。
- 完成时间：2026-12-10 19:49:49（Asia/Shanghai）
- 直接前置：[T73](#t73)；12 号独立提交 `21f1f56`。
- 范围：音量快路径直写开始前清掉同资源的旧快照；已分派但返回失败也清掉，混合计划其他资源仍可撤销，查询不作废；无剩余快照时通知 HUD。
- 验证入口：隔离目录执行 `./scripts/test_offline_background.sh` 和系统禁网的 Swift 全量，Python 981 项、1142 子用例，Swift 81 项通过；桥接断言仅在无剩余快照时发送一次撤销不可用。未访问真实音量或前台。
- Tag：`task-t370-expire-stale-volume-undo`

<a id="t369"></a>

### T369 核对剪贴板写入边界及截图失败提示 · 修改时间 2026-12-10 19:47:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-12（范围核对及替身测试，不代表完整恢复率通过）。
- 完成时间：2026-12-10 19:47:16（Asia/Shanghai）
- 直接前置：[T123](#t123)；独立提交 `3d2664a`。
- 范围：AX 失败或上下文失效不回退到剪贴板。截图剪贴板发布失败时明确提示可改存文件；保持不重试、不报成功。原生截图和历史复制先清空再写入，最终写入失败仍可能清掉原内容，未修复，不关闭 NFR-12。
- 验证入口：按[剪贴板证据](../reports/nfr-12-clipboard-scope.md)运行 6 条命令用例，应见 6 项、5 个子用例通过；系统禁网，并禁止执行 pbcopy、pbpaste、osascript 和原生辅助程序，只用替身，未接触真实剪贴板。
- Tag：`task-t369-verify-clipboard-boundary`

<a id="t368"></a>

### T368 HUD 步骤的 VoiceOver 标签保留操作细节 · 修改时间 2026-12-10 19:47:02（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-10（自动分项，不代替真人 VoiceOver 与覆盖率验收）。
- 完成时间：2026-12-10 19:47:02（Asia/Shanghai）
- 直接前置：[T365](#t365)；独立提交 `b5f4edc`。
- 范围：HUD 步骤的辅助功能标签包含动作、状态和非重复的说明；不改可见状态或动作执行。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter EngineSafetyNoticeTests`，应见动作说明、中英文状态与取消用例通过；系统禁网 Swift 全量 81 项通过，未打开前台或音频。
- Tag：`task-t368-read-hud-action-details`

<a id="t367"></a>

### T367 动态同音应用只提示，不误开 · 修改时间 2026-12-10 19:44:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04、FR-NLU-04（应用名识别的安全分项）。
- 完成时间：2026-12-10 19:44:26（Asia/Shanghai）
- 直接前置：[T366](#t366)；12 号独立提交 `d3e1d62`。
- 范围：精确匹配失败且只有动态同音时，请用户重说完整应用名；保留固定别名纠错、精确打开、现有权限控制。未经确认不打开猜测出的应用。
- 验证入口：隔离目录运行 `./scripts/test_offline_background.sh`，含新路由用例；本轮系统禁网 Python 976 项及 1136 子用例、Swift 全量 80 项全部通过。没有启用真实网络或麦克风，没有运行前台桌面夹具；不代替现场验收。
- Tag：`task-t367-ask-before-homophone-app-open`

<a id="t366"></a>

### T366 复用本机旧千问 ASR 连接，不迁移同意 · 修改时间 2026-12-10 19:44:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-PRIV-04。
- 完成时间：2026-12-10 19:44:26（Asia/Shanghai）
- 直接前置：[T333](#t333)；11 号独立提交 `579cacf`。
- 范围：本地优先处理不变；设置可预填本机旧连接，只读取配对的 ASR 专用参数，已存的钥匙串连接优先；地址改动不会复用旧密钥。旧授权不迁移，未单独同意则不上云，仍可关闭云端复识。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter LegacyASRConnectionTests`，3 项应通过；系统禁网另有 Gateway 92 项通过。未启用真实云端、未操作现有 App；现场供应商验收另计。
- Tag：`task-t366-reuse-local-asr-connection`

<a id="t365"></a>

### T365 取消的 HUD 步骤不再显示待执行 · 修改时间 2026-12-10 19:28:43（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-03（已取消状态展示的自动分项）。
- 完成时间：2026-12-10 19:28:43（Asia/Shanghai）
- 直接前置：[T363](#t363)。
- 范围：取消状态使用「已取消」／「Cancelled」，与说明一致，VoiceOver 使用同一标题；不改动作分派、停止逻辑、已完成及运行中标记。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter testSystemPauseMarksOnlyUnstartedStepsCancelled`；旧标签先失败，修正后禁网 Swift 全量 77 项通过。不重跑真实取消行为；未替换正在用的 App。
- Tag：`task-t365-show-cancelled-action-badge`

<a id="t364"></a>

### T364 启动默认右上角通过真人验收 · 修改时间 2026-12-10 19:28:02（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-01（默认启动位置的本机验收分项）。
- 完成时间：2026-12-10 19:28:02（Asia/Shanghai）
- 直接前置：[T362](#t362)。
- 现场：负责人启动严格验签的隔离候选（源码 `f45a492`）后确认「右上角验收成功」。本轮不要求语音、录音或授权，不替换现有安装。
- 范围：仅验主屏默认起始位置，不要求重验此前全屏与录音提示。
- Tag：`task-t364-accept-live-top-right-startup`

<a id="t363"></a>

### T363 真人验证取消快捷指令后未执行余步 · 修改时间 2026-12-10 19:26:32（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-04、S6（取消后停止执行分项，非整项）。
- 完成时间：2026-12-10 19:26:32（Asia/Shanghai）
- 直接前置：[T354](#t354)、[T361](#t361)。
- 现场：验收包 `39230da` 用本地语音提交三步后点击取消。负责人截图显示仅报时成功，快捷指令与日期查询均显示已取消、未执行。相应验收状态日志仅有第 1 步分派与成功、第 2 步要求确认，无第 2、3 步分派。本次未重跑桌面动作。
- 边界：执行行为通过；截图右侧仍显示「待执行」，与本行「已取消，未执行」矛盾，界面状态标签另列 FR-UI-03 待修，不阻碍本执行分项结案。
- Tag：`task-t363-accept-live-shortcut-cancellation`

<a id="t362"></a>

### T362 大圣 HUD 的启动默认位置改为屏幕右上 · 修改时间 2026-12-10 19:24:38（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-01（启动摆放的局部变更与自动验证）。
- 完成时间：2026-12-10 19:24:38（Asia/Shanghai）
- 范围：无有效保存坐标时，HUD 在主屏可用区域右上角留 20 点间距，小区域自动压缩间距。保留有效拖动坐标、窗口层级、焦点与屏幕隐藏策略，不改变其他 App 窗口。
- 验证入口：隔离目录运行 `swift test --disable-sandbox --package-path macos/DaShengApp --filter HUDDefaultOrigin`，负坐标显示器与小可用区两个几何用例通过；禁网 Swift 全量 77 项通过。此条只关闭实现和自动验证，实际视觉需验收包现场观察。
- Tag：`task-t362-default-hud-to-top-right`

<a id="t361"></a>

### T361 真人通过 S1 音量、外观与报时三步语音编排 · 修改时间 2026-12-10 19:22:10（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-01、FR-UI-03（S1 本机真人代表组合，不填 F-08／F-17）。
- 完成时间：2026-12-10 19:22:10（Asia/Shanghai）
- 直接前置：[T253](#t253)、[T255](#t255)。
- 现场：验收包基于 `39230da`。负责人用一条语音规定音量 30%、深色外观和报时，截图三步按序成功，报时 19:21，负责人反馈 3/3 通过。受限本地验收日志对应一次本地转写、三步成功事件按序各一次；未重跑实际设置。
- 范围：只关闭此代表组合；其他正式动作组合、风险分级覆盖与样本不作外推。
- Tag：`task-t361-accept-live-three-step-system-plan`

<a id="t360"></a>

### T360 量测本地快路径纯文本意图匹配 · 修改时间 2026-12-10 19:21:28（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-09、F-19（现有固定文本集的阶段数据；不作发布指标验收）。
- 完成时间：2026-12-10 19:21:28（Asia/Shanghai）
- 直接前置：[T348](#t348)；12 号独立提交 `a19c14c`。
- 范围：固定正例 108 条不同文本，79 条正确快路径，29 条升级；仅对热态匹配正确的 79 条计算匹配时延。独立测 P50/P95 0.0238/0.0385 毫秒，集成复跑 0.0277/0.0509 毫秒。无真实录音、执行、云端、冷启动或扬声器端点；不填冻结值。
- 验证入口：系统禁网下执行 `.venv/bin/python -B tools/measure_fast_intent.py`，应见 108 条、79/29 分流，耗时随负载浮动。证据见[纯文本匹配报告](../reports/fast-intent-local-ebe7b90.md)。未改产品代码。
- Tag：`task-t360-measure-local-fast-intent-matching`

<a id="t359"></a>

### T359 禁止 HUD 内嵌网页加载远端资源 · 修改时间 2026-12-10 19:21:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-07（内嵌网页网络边界的自动分项）。
- 完成时间：2026-12-10 19:21:11（Asia/Shanghai）
- 直接前置：[T357](#t357)；11 号独立提交 `421d9ee`。
- 范围：资源默认禁止，关闭网络连接和外带表单，仅保留原有内嵌脚本、样式及本机临时音频。未启动真实 App、麦克风或网络；不把打包或静态检查当渲染验收或整机无出站。
- 验证入口：隔离目录运行 `./scripts/test_offline_background.sh`，内嵌资源策略先于脚本的断言应通过。独立定向 26 项，集成禁网 Python 972 项／1136 子用例，Swift 75 项通过。
- Tag：`task-t359-keep-embedded-hud-offline`

<a id="t358"></a>

### T358 核对终版剩余清单并移出已完成说明 · 修改时间 2026-12-10 19:10:22（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（剩余工作清单对账，不变更冻结 PRD 或验收结论）。
- 完成时间：2026-12-10 19:10:22（Asia/Shanghai）
- 范围：初版 317 行，清理前 323 行（均含文件末尾空行）；初版 T333「低置信度」独立条目已删，A3 六条独审待核对组已移出，离线候选证据表却留在清单，且夹具历史和已完成阶段仍在。移出重复与过时叙述，离线证据保留于 [证据报告](../reports/offline-capability-candidate-evidence.md)；只改写剩余差额，未摘除仍开放的正式需求。
- 验证入口：打开 `docs/终版剩余清单.md`，应见 306 行（含文件末尾空行）；文档状态、任务锚点与冻结参数引用检查、`git diff --check` 通过。未更改产品代码。
- Tag：`task-t358-prune-completed-release-checklist-notes`

<a id="t357"></a>

### T357 核对纯离线诊断与本机隐私统计不联网 · 修改时间 2026-12-10 19:08:03（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-07、FR-PRIV-04（本地设置读取、统计刷新及清空的自动分项）。
- 完成时间：2026-12-10 19:08:03（Asia/Shanghai）
- 直接前置：[T333](#t333)、[T345](#t345)。
- 范围：核对设置端经本地引擎获取 ASR 状态及统计，统计只读取本地计数及审计文件大小。默认纯离线的三条诊断／统计命令在封锁连接和 DNS 的测试里仍能返回。此证据不外推整机网络，也不影响用户明确发起的云端请求或网页操作。
- 验证入口：隔离目录运行 `.venv/bin/python -m pytest -q tests/test_app_engine.py -k offline_privacy_diagnostics`，应显示通过；禁网定向 90 项、后台白名单 971 项及 1136 子用例通过。只用临时文件和合成计数，不改产品代码。
- Tag：`task-t357-verify-offline-local-privacy-stats`

<a id="t356"></a>

### T356 高风险审计在写盘前清除有标记的凭据 · 修改时间 2026-12-10 19:05:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-08、AC-05（R2/R3 本地审计字段最小脱敏分项）。
- 完成时间：2026-12-10 19:05:27（Asia/Shanghai）
- 直接前置：[T93](#t93)、[T355](#t355)。
- 范围：转写、确认、参数及结果在写盘前剔除显式 API Key 和 Authorization Bearer 凭据，即使没有已识别厂商前缀。保留审计事件、决策与已支持脱敏类型；不读、重写历史日志或改变其他通路，不声称能识别任意无标记密钥。
- 验证入口：隔离目录运行 `.venv/bin/python -m pytest -q tests/test_risk_audit.py -k explicit_credentials`，六种合成样式均应通过。旧规则定向复现漏脱敏；修后定向 154 项、禁网白名单 971 项／1136 子用例通过。未读取任何真实凭据或日志。
- Tag：`task-t356-redact-labelled-risk-audit-credentials`

<a id="t338"></a>

### T338 真人通过 TextEdit 全屏的录音提示与暂停 · 修改时间 2026-12-10 19:01:09（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-06、FR-PRIV-06（本机 TextEdit 全屏分项，不等于正式条款整体通过）。
- 完成时间：2026-12-10 19:01:09（Asia/Shanghai）
- 范围：已有单屏 TextEdit 真全屏且主 HUD 隐藏的现场证据；本轮仅复测全屏菜单栏图标在实际采集时切换，及菜单暂停时结束采集。不涵盖真实屏幕共享、其他显示条件或权限变化。
- 验证：隔离验收包基于 `39230da`，严格验签通过；负责人确认「图标变了，一切正常」。同次验收包匿名状态日志记录两次采集开关成对，第二轮实际停录后进入暂停且未出现转写事件。图标实际可见性以真人观察为证，不从动画或状态日志推断。先前失败截图与修正见 [T339](#t339)，自动分项见 [T350](#t350)、[T351](#t351)。
- Tag：`task-t338-accept-fullscreen-recording-indicator`

<a id="t355"></a>

### T355 高风险动作结束审计写入失败不重试 · 修改时间 2026-12-10 18:56:51（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-08、AC-05（R2／R3 动作结束记录失败分项）。
- 完成时间：2026-12-10 18:56:51（Asia/Shanghai）
- 直接前置：[T93](#t93)、[T207](#t207)。
- 范围：R2／R3 动作已分派，结束审计失败则提示动作可能已执行、停止编排且不重试；不改变动作前审计门禁、确认或执行。旧版在可重试配置下会进入通用重试路径。
- 验证入口：隔离目录运行 `.venv/bin/python -m pytest -q tests/test_app_engine.py -k risk_finish_audit_failure`，动作已返回与动作抛异常两项均应只分派一次、余步不执行。禁网定向 144 项、白名单 965 项／1136 子用例、Swift 75 项通过；没有真实系统动作。
- Tag：`task-t355-no-retry-on-risk-finish-audit-failure`

<a id="t354"></a>

### T354 验证快捷指令确认取消或超时后不执行后续步骤 · 修改时间 2026-12-10 18:55:39（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-04（取消和过期确认的自动分项）；冻结版 §2.2 S6／AC-S6。
- 完成时间：2026-12-10 18:55:39（Asia/Shanghai）
- 直接前置：[T353](#t353)。
- 范围：三步编排中第一个既有只读动作完成后等待快捷指令确认；主动取消或超时才点确认，快捷指令和后续只读步骤均不分派，不改产品代码或既有权限。
- 验证入口：隔离目录执行 `.venv/bin/python -m pytest -q tests/test_orchestration.py -k cancel_or_expire_shortcut`，应见 1 项、2 子用例通过。禁网白名单本次 963 项／1136 子用例通过，无真实快捷指令、录音或前台操作。
- Tag：`task-t354-verify-shortcut-cancel-stops-plan`

<a id="t353"></a>

### T353 指名运行快捷指令时拒绝同名歧义 · 修改时间 2026-12-10 18:54:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（冻结版 §2.2 S6／AC-S6 场景的指名运行拒执行分项）。
- 完成时间：2026-12-10 18:54:46（Asia/Shanghai）
- 直接前置：[T48](#t48)。
- 范围：普通指名运行逐字匹配，系统目录若返回多个同名项则拒绝，不回退到更短的另一个候选；编排既有确认门槛不改，适配器如实报告失败。不扩大到内建快捷指令映射或真实目录兼容性。
- 验证入口：隔离目录运行 `.venv/bin/python -m pytest -q tests/test_fastpath.py tests/test_orchestration.py`，应无失败。旧代码同名会进入系统执行接口；修后定向 152 项／90 子用例、禁网白名单 962 项／1134 子用例通过。都只用替身，未运行真实快捷指令。
- Tag：`task-t353-reject-duplicate-shortcut-names`

<a id="t352"></a>

### T352 验证语音回合结束后不残留临时录音 · 修改时间 2026-12-10 18:53:57（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-01（仅临时文件自动清理分项）。
- 完成时间：2026-12-10 18:53:57（Asia/Shanghai）
- 直接前置：[T351](#t351)。
- 范围：用合成帧走正式引擎采集与临时 WAV 路径。正常报时、转写异常、取消、停录时暂停均不残留临时文件；正常回合在给出答复前已清理。未测进程被强杀、失电、真实设备或 F-25 正式阈值，不改产品代码。
- 验证入口：在无 `.env` 的隔离目录运行 `./scripts/test_offline_background.sh`，应包含四种清理场景。本次定向 15 项、禁网白名单 960 项及 1134 子用例通过；未启用麦克风或云端。
- Tag：`task-t352-verify-temporary-audio-cleanup`

<a id="t351"></a>

### T351 暂停麦克风时关闭采集并丢弃旧片段 · 修改时间 2026-12-10 18:27:22（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-06、FR-UI-06（暂停及图标自动回归；真人现场仍归 T338）。
- 完成时间：2026-12-10 18:27:22（Asia/Shanghai）
- 直接前置：[T350](#t350)。
- 范围：暂停打断正在采集的音频；停录与暂停同时发生，即使立即恢复，旧片段也不交给转写。界面等实际音频流退出才消除录音指示。
- 验证：隔离提交 `4e96877`、`3175fd4` 覆盖开流时暂停、关闭时暂停和立即恢复；禁网运行 `./scripts/test_offline_background.sh`，956 项和 1134 子用例通过；禁网完整 Swift 75 项通过。未用真实麦克风；原生窗口路径未改动，不重复此前 27 项前台回归。
- Tag：`task-t351-stop-capture-on-microphone-pause`

<a id="t350"></a>

### T350 录音指示只随真实音频流开启与结束 · 修改时间 2026-12-10 18:24:03（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-06、FR-PRIV-06（异常分项的自动回归，现场仍归 T338）。
- 完成时间：2026-12-10 18:24:03（Asia/Shanghai）
- 直接前置：[T339](#t339)；10 号隔离提交 `df85ae6`。
- 范围：开流失败不应发录音开始；已开启的流退出后成对发结束（取消、确认、锁屏保护、异常均在范围内）。引擎确认停止时清除旧界面状态；不把与录音无关的任意错误当停录。暂停正在录的流另行验证。
- 验证入口：禁网下定向 Python 99 项、后台白名单 952 项／1134 子用例、完整 Swift 73 项。既有原生窗口测试依赖未变，不重抢前台。全用音频流/事件替身，不使用实际麦克风。
- Tag：`task-t350-sync-recording-indicator-with-stream`

<a id="t349"></a>

### T349 验证云端不可用后本地语音命令仍走本地 · 修改时间 2026-12-10 18:20:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-02、S9（替身语音链路回归，不关闭发布场景）。
- 完成时间：2026-12-10 18:20:27（Asia/Shanghai）
- 直接前置：[T333](#t333)、[T346](#t346)、[T348](#t348)。
- 范围：同会话中首次云端问答的替身传输失败，随后外观指令仍走本地；Automation 拒绝、仅识别和没听懂分别清楚反馈，后续均不转网页或发起下一次云请求。新增用例进入后台白名单，不重验 Wi-Fi 真人结果。
- 验证：隔离目录使用生产 Info.plist（与已签的验收变体区分），`./scripts/test_offline_background.sh` 禁网回归 897 项／1134 子用例通过；不启动 App、不操作真实设置或录音。F-03、S9 末轮现场及正式口径仍待闭合。
- Tag：`task-t349-verify-offline-voice-routing`

<a id="t348"></a>

### T348 核对离线发布候选动作及可复用证据 · 修改时间 2026-12-10 18:18:25（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：OBJ-03、AC-02、S9（证据盘点子项，不关闭冻结项）。
- 完成时间：2026-12-10 18:18:25（Asia/Shanghai）
- 范围：按当前实现、禁网自动回归和已有现场记录预填候选清单。区分本地只读／本地受权限执行／仅能识别；排除未承诺写入、自由离线问答及本批未纳入的 R3。F-03 不填数；S9 不用一条通过代表全集。
- 验证：9 号隔离禁网复跑 50 项、27 子用例；不启动 App、不录音、不改真实设置。对照见 [终版剩余清单 A1](终版剩余清单.md)；静音报时与 Wi-Fi 只读的既有合格回执不重做。
- Tag：`task-t348-inventory-offline-capability-evidence`

<a id="t345"></a>

### T345 隐私页计入已发起的云端音频请求 · 修改时间 2026-12-10 18:16:28（Asia/Shanghai）

- 状态：PASSED
- 完成时间：2026-12-10 18:16:28（Asia/Shanghai）
- PRD 需求：FR-PRIV-04、FR-PRIV-07（现有隐私页透明度与最小本地统计；不增加遥测）。
- 直接前置：独审第 3 项；与 T333 的网关、设置及引擎交叉，需串行集成。
- 检查点：8 号独立提交 `0b4d195`、`2dd8cbc`。合成样句和主动录音分别计入；只记录发起时间及类别，失败发起计一次，授权/文件校验未通过、目录 GET 不计；同进程写入和清空串行以免丢计数。
- 验证：在隔离组合目录解决与 T333 的导入重叠，系统禁网下定向 Python 180 项；更广非桌面 Python 944 项、4 跳过、1136 子用例、Swift 72 项通过。源码仍未合入，未上传录音、未执行前台原生窗口组。
- 验收：合入内容逐文件与已验候选一致；禁网组合 Python 944 项、原生 27 项、Swift 72 项通过。仅本地计数，未发送真实音频、未扩大启用范围，不作为 T217 真人通过。
- Tag：`task-t345-count-initiated-cloud-audio`

<a id="t344"></a>

### T344 废纸篓原始路径与已解析边界联合检查 · 修改时间 2026-12-10 18:16:10（Asia/Shanghai）

- 状态：PASSED
- 完成时间：2026-12-10 18:16:10（Asia/Shanghai）
- PRD 需求：FR-RISK-07（草案映射；冻结版红线范围不改）。
- 直接前置：[T134](#t134) 与独审第 4 项。
- 检查点：独立提交 `b089920`；定向 22 项／13 子用例通过，另见 T333 组合检查点。只用临时数据与替身，不移动真实文件，不声称检查和操作原子化。
- 验收：合入内容与已验候选一致；组合 Python 944 项、原生 27 项、Swift 72 项通过。防护回归用临时样本和替身，不移动真实文件；既有确认、受保护目录和审计要求不变。
- Tag：`task-t344-reject-linked-trash-paths`

<a id="t343"></a>

### T343 收紧云端问答鉴权目的地及响应体读取 · 修改时间 2026-12-10 18:15:59（Asia/Shanghai）

- 状态：PASSED
- 完成时间：2026-12-10 18:15:59（Asia/Shanghai）
- PRD 需求：FR-PRIV-04（冻结版授权边界补强）。
- 直接前置：独审第 1/5 项；与 [T333](#t333) 共用 main.py，串行集成。
- 检查点：独立分支 `20975ee`、`36fd3ee` 已接普通问答、上下文问答、模型列表。定向和拒绝网络的隔离组合回归通过，见 T333。一次旧替身未拦住示例域的纯假测试数据，已中止并报告；后续须先用系统断网策略或可证实的全局拦截。
- 验收：合入内容逐文件与已验候选一致；安全传输分别校验 HTTPS 目的地、停止自动跳转和限长。系统禁网候选定向 295 项、非桌面 Python 944、原生 27、Swift 72 项通过。未测试真实供应商，T111 不关闭。
- Tag：`task-t343-guard-cloud-llm-transport`

<a id="t333"></a>

### T333 实现本地优先的一次语音复识与安全收尾 · 修改时间 2026-12-10 18:15:41（Asia/Shanghai）

- 状态：PASSED
- 完成时间：2026-12-10 18:15:41（Asia/Shanghai）
- PRD 需求：FR-NLU-03、FR-PRIV-04。
- 直接前置：[T332](#t332)；不依赖真实供应商账号即可用模拟接口完成代码回归。
- 范围与验收：[ASR 网关的已确认变更](ASR-GATEWAY.md#local-first-repair)，先修路由与用户提示，再收敛设置与授权迁移。不请求真实供应商、启用录音上传或变更已安装 App 的设置。
- 写入范围：转写网关、原生 App 引擎与设置、相应协议／路由回归；如果触达公共语音执行入口，保护已有文本注入与快捷指令流程。
- 验证入口：`./.venv/bin/python -m pytest -q tests/test_models_gateway.py tests/test_wifi_status_routing.py`，另补 App 路由／设置回归并运行完整 `make test`。
- 集成检查点：1 号源码已在工作区；旧 Top 50 网页正例已对齐明确搜索规则。Python 非前台回归 895 项／1130 子用例、Swift 63 项全部通过；明确排除了会争用桌面的 `tests/test_native_text_edit.py`，不是完整 `make test`，不把已有四宫格断言红记绿。不上传录音、未改当前运行 App。
- 后续组合：T333 与废纸篓防护、问答安全传输在独立目录用系统级断网回归，Python 926 项／1136 子用例通过、4 项跳过，排除前台原生窗口组；定向 295 项／61 子用例也通过。A3 源码仍在独立分支，不计正式完成。
- 验收：同一隔离候选在系统禁网下通过非桌面 Python 944 项（4 跳过、1136 子用例）、Swift 72 项；获授权后串行原生窗口 Python 27 项／4 子用例全部通过，覆盖原四宫格断言。记录为分批组合回归，不宣称跑了单条 make test；原生结果 `native-window-run.jZ38Wa/pytest.log`（T347 组合目录）。
- 正式边界：真实语音云端对照及账户证据仍归 T217，不重新启用云端上传。
- Tag：`task-t333-local-first-one-shot-asr-repair`

<a id="t347"></a>

### T347 构建隔离组合验收包并做本地启动检查 · 修改时间 2026-12-10 18:09:55（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（未发布组合的开发验收准备）。
- 完成时间：2026-12-10 18:09:55（Asia/Shanghai）
- 直接前置：[T346](#t346)；组合仅含 T333/T343/T344/T345 的隔离候选，不表明这些代码已合入。
- 验证：系统禁网构建，`codesign --verify --deep --strict` 通过。仅运行打包引擎，临时数据目录默认离线；文字注入报时得到本地回复，未打开麦克风、未实际朗读、未启动或替换当前 App。 同包 Whisper 用本机合成「现在几点」在系统禁网下 3/3 命中，转写中位 904.25ms；未控系统缓存，不代表冷启动、真实语音或正式时延达标。
- 验证入口：需要前台测试时才运行 `bash .build/combined-check.eoUHnE/launch-combined.sh`；先退出旧验收 App。该包不是正式分发包，不替代原生窗口组、隐私现场或真人验证。
- Tag：`task-t347-build-offline-combined-candidate`

<a id="t346"></a>

### T346 固定系统禁网的后台回归入口 · 修改时间 2026-12-10 18:08:37（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（防止开发测试触达真实网络或前台的验证工具）。
- 完成时间：2026-12-10 18:08:37（Asia/Shanghai）
- 范围：测试文件白名单、系统拒绝网络/桌面夹具执行；拒绝不受保护的运行方式和含真实 `.env` 的目录，数据/审计/计数走临时目录。不替代 `make test`、Swift 全量或真人验收。
- 验证入口：在 macOS 主目录下无 `.env`、有复制的项目 `.venv` 的隔离工作目录运行 `./scripts/test_offline_background.sh`。合并候选复跑 896 项、1134 子用例通过；独立验证子进程网络由系统拒绝，不启动 App 或麦克风。
- Tag：`task-t346-offline-background-regression-entry`

<a id="t342"></a>

### T342 应用空闲及唤醒后按设置清理到期历史 · 修改时间 2026-12-10 18:01:06（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03（到期清理分项）。
- 完成时间：2026-12-10 17:54:28（Asia/Shanghai）
- 直接前置：[T341](#t341)、独立审查第 6 项。
- 范围：按最早到期点设置一次性计时；系统唤醒后补查。到期先写盘再刷新历史，写入失败保留原记录并提示、等下次相关事件重试。保持原默认值和各保留期限，无固定轮询。
- 验证入口：`swift test --package-path macos/DaShengApp --filter 'HistoryExpiryTests|HistoryDeletionTests|testHistoryStore|testHistoryRowsExposeAccessibilityActions'` 定向 18 项通过；可控时钟与临时目录，合入后完整 Swift 71 项通过。无真实历史或前台操作。
- Tag：`task-t342-expire-local-history-while-idle`

<a id="t341"></a>

### T341 历史删除成功以本机文件结果为准 · 修改时间 2026-12-10 18:01:06（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03（删除/清空失败分项）。
- 完成时间：2026-12-10 17:51:21（Asia/Shanghai）
- 直接前置：独立审查第 2 项及当前基线复核。
- 范围：单删和清空成功后才更新历史列表及占用量；文件故障时保留原记录并提示重试。历史不存在时清空仍可成功；拒绝把旧历史文件位置的目录递归清除。不涉及到期调度，也未使用真实历史。
- 验证入口：`swift test --package-path macos/DaShengApp --filter 'HistoryDeletionTests|testHistoryStore|testHistoryRowsExposeAccessibilityActions'` 13 项通过；临时文件故障先红后绿，合入后完整 Swift 66 项通过。
- Tag：`task-t341-report-history-delete-failures`

<a id="t340"></a>

### T340 分离四宫格定位与缩高的自动回归 · 修改时间 2026-12-10 17:50:50（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-01（无窗口自动验证分项）。
- 完成时间：2026-12-10 17:50:50（Asia/Shanghai）
- 直接前置：[T160](#t160)、[T237](#t237)。
- 范围：旧测试要求占格高 80%，与允许格内留白的契约不同。保留原窗可容纳尺寸、四边、22 点顶部留白和读回校验；内存夹具通过编译期接缝测试生产布局分支，不改变生产 AX 读写顺序、产品门槛或默认入口。
- 验证：`./.venv/bin/python -m pytest -q tests/test_native_text_edit.py -k grid_readback` 通过（1 项含 7 个几何用例）；默认生产入口隔离编译通过。原生桌面组需独占前台串行运行，不重启验收 App，不重开 T160 真人验证。
- Tag：`task-t340-check-grid-geometry-without-desktop`

<a id="t339"></a>

### T339 让大圣菜单栏图标订阅实际录音状态 · 修改时间 2026-12-10 17:44:43（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-06、FR-PRIV-06（源码及自动回归分项，现场归 T338）。
- 完成时间：2026-12-10 17:44:43（Asia/Shanghai）
- 直接前置：[T338](#t338)。
- 现场证据：全屏菜单栏截图，系统麦克风提示为活动而大圣仍是波形；本机状态日志同时确认实际在录音。撤回复合推断「全屏没有大圣图标」。
- 范围：原菜单栏标签只从 AppDelegate 间接读取状态，没有独立订阅引擎。改为直接观察引擎的菜单栏标签；开始录音改麦克风及无障碍文字，停录恢复波形。不新增 HUD、权限或录音行为。
- 验证入口：`swift test --package-path macos/DaShengApp --filter RecordingMenuBarLabelTests` 验证事件与符号/文字映射，完整 Swift 63 项通过；系统菜单栏真人刷新仍待复测，不标 FR 整体通过。
- Tag：`task-t339-refresh-recording-menu-bar-label`

<a id="t337"></a>

### T337 确认静音报时真人通过并补建验收日志 · 修改时间 2026-12-10 17:23:04（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-08（本机报时分项，正式 F-15 范围另验）。
- 完成时间：2026-12-10 17:23:04（Asia/Shanghai）
- 直接前置：[T336](#t336)。
- 现场：严格验签的隔离包 `6dd5b18`，负责人确认静音后 HUD 显示时间且未朗读；本机动作记录 17:20:39／17:20:50 的 `sys.status.query` 完成。红字是验收脚本漏预建事件日志，不是报时执行失败。
- 修正：修复验收启动器并为当前运行目录补建 0600 事件文件；不清除历史、不重启 App、不改产品代码。不掩盖任一真实操作审计错误。
- 验证入口：`bash -n .build/speech-mute-dev.0SrwYG/launch-mute.sh` 语法通过；以预建 0600 文件调用事件写入，成功写入状态且不保存正文。无需重复本机静音报时。
- Tag：`task-t337-accept-muted-time-reply`

<a id="t336"></a>

### T336 分离系统静音与大圣朗读状态 · 修改时间 2026-12-10 17:16:50（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-08（源码修正与模拟回归，非 FR 整体验收）。
- 完成时间：2026-12-10 17:16:50（Asia/Shanghai）
- 现场：负责人在既有 Wi-Fi 验收包中观察到 HUD 显示时间、实际播报，菜单为「恢复朗读」。本机日志有本地转写和 speaking 状态，但不记录 mute 命令，不能证明现场唯一根因。
- 范围：修正确认可复现的状态混用：系统输出静音事件不再覆盖 App 朗读选项；引擎就绪同步 App 选项。不重启或替换当前 App。
- 验证：`swift test --package-path macos/DaShengApp --filter SpeechMuteTests` 原断言红；修改后完整 Swift 62 项通过。新候选包的真人复测未完成，FR-UI-08 不移出剩余清单。
- Tag：`task-t336-separate-system-and-speech-mute`

<a id="t335"></a>

### T335 明确前台协作与后台并行的派工边界 · 修改时间 2026-12-10 17:00:09（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（项目派工及验收流程）。
- 完成时间：2026-12-10 17:00:09（Asia/Shanghai）
- 范围：按负责人要求更新项目规则和终版剩余清单；不改验收状态、冻结版或运行代码。
- 验证入口：查看 `AGENTS.md` 的「操作等待」及 `docs/终版剩余清单.md` 的「怎么排、怎么派」，预期两处均说明后台可独立验收、前台真人协作及逐项报告。
- Tag：`task-t335-separate-foreground-and-background-validation`

<a id="t334"></a>

### T334 确立本地优先为项目第一原则 · 修改时间 2026-12-10 16:43:33（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（适用于全项目的产品原则）。
- 完成时间：2026-12-10 16:43:33（Asia/Shanghai）
- 范围：将产品负责人明确的本地优先原则写入项目规则；转写、意图、执行和答复分别判断，云端仅作为获授权的补充。不改当前 App 设置、运行代码、冻结版与用户副本。
- 验证入口：打开 `AGENTS.md`，预期首段为「第一原则：本地优先」；文档一致性与补丁检查通过。
- Tag：`task-t334-record-local-first-principle`


<a id="t332"></a>

### T332 记录本地优先与复识失败的产品规则 · 修改时间 2026-12-10 15:08:25（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-PRIV-08（工程增量设计，不更改冻结版）。
- 完成时间：2026-12-10 15:08:25（Asia/Shanghai）
- 直接前置：[T330](#t330) 的同音误路由证据；产品负责人同意本地优先的设计及复识仍不明时的提示原话。
- 范围：记录规则、明确原授权不可自动扩大、给出 T333 实施顺序和回归条件；不修改运行代码。
- 验证入口：打开 [ASR-GATEWAY.md](ASR-GATEWAY.md) 的「已确认变更」，应能看到提示原话及旧授权不自动升级；运行 `python3 tools/check_release_gap_references.py`，预期引用检查通过。
- Tag：`task-t332-define-local-first-asr-repair`

<a id="t331"></a>

### T331 对齐发布自检提示与现有 T92 证据 · 修改时间 2026-12-10 14:59:40（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06（验收提示溯源，不改变门槛）。
- 完成时间：2026-12-10 14:59:40（Asia/Shanghai）
- 直接前置：[T92](#t92) 的已记录分项证据、[T318](#t318)、[T321](#t321)；不以 T92 整体通过为前置。
- 范围：S10 自检不再误称真实安全输入与暂停分项缺证；分项证据以任务台账为准，正式整体验收仍红。干净 Mac 清单指向现有包任务入口，不再要求重复纠正 T84。未修改冻结版、验收判定、产品行为或门禁。
- 验证：`./.venv/bin/python -m pytest -q tests/test_frozen_prd_check.py tests/test_waiting_user_inventory.py` 得到 3 项通过；自检 `python3 scripts/check_frozen_prd.py` 仍返回 1、显示 T92=BLOCKED，且结论为「未通过」。
- Tag：`task-t331-align-release-check-evidence`

<a id="t330"></a>

### T330 修正「查询无线网络状态」的离线同音误路由 · 修改时间 2026-12-10 14:58:56（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-04（只读）、FR-NLU-03、NFR-03（分段诊断，不是发布门槛）。
- 完成时间：2026-12-10 14:58:56（Asia/Shanghai）
- 直接前置：[T327](#t327)、[T329](#t329)。
- 范围：固定语音复测中，Whisper 将「查询无线网络状态」识为「查询无限网络状态」，原匹配会打开网页。仅匹配该完整同音句并转入本地只读查询，保留明确的网页/教程请求。不切换模型或影响离线预热默认值。
- 验证：两项故障回归先失败后通过；定向 105 项及 887 子用例；完整 Python 882 项／1132 子用例，Swift 61 项。固定合成音样路由由 9/12 到 12/12，没有开麦或联网；不是新的真人验收。
- 验证入口：`./.venv/bin/python -m pytest -q tests/test_wifi_status_routing.py`，预期 20 项通过；[实测与复现](../reports/offline-status-route-samples.md)。批次内不替换当前运行 App 或历史分发包。
- Tag：`task-t330-fix-wireless-status-homophone`

<a id="t329"></a>

### T329 试验纯离线空闲预热，不阻塞前台 · 修改时间 2026-12-10 14:54:48（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-03、NFR-11（T61 的离线启动性能试验，不代替冷启动发布门槛）。
- 完成时间：2026-12-10 14:54:48（Asia/Shanghai）
- 直接前置：[T328](#t328)；负责人同意继续试验空闲预热。
- 范围：仅验收启动器显式启用；引擎就绪后空闲 2 秒且处于纯离线、安全会话，低优先级 Whisper 仅处理一次本机生成的静音 WAV，使用与真实识别相同的参数。录音、操作、安全暂停、模式变动或退出发信号取消，不阻塞前台；15 秒上限，临时文件自动移除。不使用麦克风、朗读或联网，原始启动入口默认不启用。
- 验证：5 条专门回归；相关 ASR 与引擎回归通过；完整 Python 878 项／1132 子用例、Swift 61 项，候选严格验签。静音样本真机确认做了编码；打包引擎基准就绪 422ms、实验 384ms（单次，不作性能承诺）；后台预热约 3.92 秒。开始预热后注入本地文本，46ms 内取消，约 95ms 出本地回复；未打开录音。
- 边界：本轮没有复现 GPU 编译造成的真正冷态，无法量化冷首句收益，暂不作为默认设置。不要求专门重启或重测已有真人场景。
- 验收入口：`bash .build/asr-prewarm-dev.RGdJr2/launch-prewarm.sh`；原验收版不替换。
- Tag：`task-t329-opt-in-offline-asr-prewarm`

<a id="t328"></a>

### T328 定位本地首句转写慢并提供脱敏分段测量 · 修改时间 2026-12-10 14:48:56（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-03、NFR-11（T61 性能诊断，不是正式发布验收）。
- 完成时间：2026-12-10 14:48:56（Asia/Shanghai）
- 直接前置：[T247](#t247)、[T324](#t324)、[T327](#t327)。
- 现场归因：两次约 9.55 秒的转写中，`whisper-cli` 系统日志均有 37 条 Metal 编译事件，首末相隔 5.29／6.52 秒；约 1 秒的紧随样本没有该批事件。支持 Metal 内核首次编译/缓存未命中为主要嫌疑，不把这段间隔当成精确 CPU 耗时，也不声称每次开 App 都会复现或其余延迟已定位。
- 定向数据：同一候选的 5 次合成样句各启动独立子进程，系统缓存未清空；端到端中位 985ms（971–1072ms），模型加载 204–230ms，编码 415–425ms，5/5 命中。CPU 诊断对照退出 SIGSEGV，未用于结果，默认 GPU 路线不变；未重启系统、调用麦克风或云服务。
- 验证入口：`./.venv/bin/python -m tools.profile_local_asr <候选 App>/Contents/Resources`，预期 JSON 有 5 轮及模型加载/编码耗时；不输出录音和转写。两条定向用例通过。测量摘要见 [首句延迟诊断](../reports/asr-first-turn-profile.md)。
- Tag：`task-t328-profile-local-first-turn-latency`

<a id="t327"></a>

### T327 Wi-Fi 本地状态查询真人验收 · 修改时间 2026-12-10 14:44:33（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-04（只读）、FR-NLU-03。
- 完成时间：2026-12-10 14:44:33（Asia/Shanghai）
- 直接前置：[T326](#t326)。
- 现场：当前候选 b4272a2。负责人真人说「查询 Wi-Fi 状态」，HUD 显示「Wi-Fi 已连接，但无法读取网络名称」。纯离线日志路由为本机，转写耗时 1.385 秒；14:43:41 动作审计确认 `sys.status.query` 完成，未走浏览器。
- 证据：`.build/wifi-status-dev.Vs7aGr/wifi-status.X0CkrU/events.jsonl`、隔离动作审计及负责人截图。本项不需要再验；未增加网络控制、位置权限或云端调用。
- Tag：`task-t327-accept-spoken-wifi-status-offline`

<a id="t326"></a>

### T326 修复 Wi-Fi 状态口令误走网页搜索 · 修改时间 2026-12-10 14:42:43（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-04（仅现有只读部分）、FR-NLU-03。
- 完成时间：2026-12-10 14:42:43（Asia/Shanghai）
- 直接前置：[T325](#t325)；[T105](#t105) 的 Wi-Fi 开关及重启仍永久排除。
- 修复：精确的 Wi-Fi 状态口令与两条实录转写歧义先匹配只读 `sys.status.query`，不误拆多步、不抢占明示网页搜索。若旧系统调用读不到 Wi-Fi 名称，使用链路和默认路由作本机复核，不凭一条残缺响应报告断网，也不读取网络凭据。
- 验证：16 项专门回归，邻近定向 352 项／1017 子用例；全量 Python 871 项／1132 子用例、Swift 61 项。签名独立 App 中复放三条原转写都走本机状态查询，实机复核显示 Wi-Fi 链路和默认路由有效，未打开浏览器、切换网络或启用云端。
- 验收入口：`bash .build/wifi-status-dev.Vs7aGr/launch-wifi.sh`；继续使用纯离线，说「查询 Wi-Fi 状态」应报本机连接情况，不打开网页。无需重测云端转写。
- Tag：`task-t326-route-wifi-status-to-local-readonly`

<a id="t325"></a>

### T325 千问真人转写路线与 Wi-Fi 误路由核验 · 修改时间 2026-12-10 14:35:41（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-NLU-04（首轮真人转写证据，不代替正式准确率）。
- 完成时间：2026-12-10 14:35:41（Asia/Shanghai）
- 直接前置：[T324](#t324)。
- 实测：14:34 四次均由 `qwen-audio-3.1-asr-flash` 云端转写成功，未回退本地；转写耗时 1.010／0.732／2.233／0.824 秒。报时完成，打开文本编辑命中；两次 Wi-Fi 均误走浏览器，即使第二次已转写为「查询wifi状态。」。
- 独立复现：无需录音或联网，`match_intent("查询wifi状态。")` 返回 `browser.search`，而目标是只读系统状态。本轮只核对日志，未改路由。
- 证据：`.build/asr-live-dev.QkQ2R7/asr-live.Inkf63/events.jsonl` 与隔离目录动作审计。小样本不作整体准确率或速度结论，云端对照不需重录。T217 正式范围和账号协议核对仍开放。
- Tag：`task-t325-verify-live-qwen-asr-and-detect-wifi-routing`

<a id="t324"></a>

### T324 T217 本地 ASR 基线与目录限流核查 · 修改时间 2026-12-10 14:32:13（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-NLU-04（离线基线，不代替云端验证）。
- 完成时间：2026-12-10 14:32:13（Asia/Shanghai）
- 直接前置：[T323](#t323)。
- 实测：4 次均为纯离线，本机转写分别 9.553／1.048／1.175／1.203 秒；首轮偏慢，其余 1.05–1.20 秒。报时成功；Wi-Fi 口令发生误识别并走网页搜索；两次文本编辑器口令均命中打开应用。
- 证据：本机隔离候选 `.build/asr-live-dev.QkQ2R7/asr-live.Inkf63/events.jsonl` 与对应 ASR 观察/动作审计。截图仍显示当前纯离线、模型未选；当前代码仅把 HTTP 429 映射为该提示。没有已经启用的云端模式或云端真人样本证据；未记录供应商子错误，不能推断具体额度或频率原因。
- 后续：[T217](#t217) 保持 WAITING_USER；按量账户与三句上传已由负责人确认，仅限约定样本。目录可经理性间隔后重试一次，不重复本地组，不在失败时录真人云端组。
- Tag：`task-t324-record-offline-asr-baseline-and-rate-limit`

<a id="t323"></a>

### T323 真人 ASR 对照验收日志与独立候选 · 修改时间 2026-12-10 14:25:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-NLU-04（验收支持）。
- 完成时间：2026-12-10 14:25:16（Asia/Shanghai）
- 直接前置：[T315](#t315)、[T321](#t321)。
- 范围：现有验收日志新增固定枚举区分本地、云端、本地回退和失败。路由逻辑、授权和付费行为不变；日志无音频、转写、Key、连接地址或供应商正文。独立候选从纯离线开始，不更改之前的 ASR 测试配置。
- 验证：路由及脱敏 6 项（旧版 5 项缺日志，修复后通过），相关定向 121 项；全量 Python 855 项／1132 子用例、Swift 61 项；候选严格验签。未发送真人录音，待 [T217](#t217)。
- 验收入口：`bash .build/asr-live-dev.QkQ2R7/launch-asr-test.sh`；[T217-ASR.md](acceptance-prompts/T217-ASR.md)。
- Tag：`task-t323-log-asr-route-for-live-comparison`

<a id="t217"></a>

### T217 云端高精度 ASR 评估与接入 · 修改时间 2026-12-10 14:25:16（Asia/Shanghai）

- 状态：WAITING_USER
- PRD 需求：FR-NLU-03、FR-NLU-04（ASR 识别率）；受 FR-PRIV 同意门禁约束。
- 直接前置：[T315](#t315)、[T323](#t323)。
- 已有证据：千问列出模型且合成样句通过；不重复这些。带口音英文／中英混说的真人转写、延迟与误触发未验证。
- 当前等待：须本人确认账号适用的按量计费和语音处理条款，并主动选择是否发送三句不含私人信息的短口令；未同意只测离线，不启用云端问答或额外 API。精确费率与隐私链接见 [T217-ASR.md](acceptance-prompts/T217-ASR.md)。

<a id="t321"></a>

### T321 锁屏继续任务、解锁复核现场验收 · 修改时间 2026-12-10 14:20:28（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06。
- 完成时间：2026-12-10 14:20:28（Asia/Shanghai）
- 直接前置：[T320](#t320)、[T322](#t322)。
- 范围：真实 macOS 系统菜单锁屏和本人解锁；隔离进程调用开发分支执行、暂停、确认及续做链路。背景用合成测试文件和测试状态查询，桌面动作由测试替身代替，未打开实际 App；未用云服务或录音。
- 现场证据：14:19:40 锁屏期间先读完第 1 步，随后启动并完成第 2 个本地步骤；第 3 步没有执行。14:19:42 解锁后保持两步已完成的进度，复核并接受新的测试确认后才执行最后一步替身，顺序为 1、2、3（各一次），最终记录 `checkpoint_flow_passed`。
- 现场日志：`.build/t92-readonly-pgvtj6fv/events.jsonl`，包含真实锁定提示和分阶段事件；自动模拟与现有回归见 [T320](#t320)。不用重复此次本机锁屏。
- 边界：本项证明当前机器上的锁屏队列和续做流程，不是所有桌面动作或兼容会话的发布签核。已运行的 App 不自动更新。
- Tag：`task-t321-accept-real-lock-plan-checkpoint`

<a id="t322"></a>

### T322 续做验收窗口调整为本人可启动 · 修改时间 2026-12-10 14:18:55（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（现场验收工具，不改产品行为）。
- 直接前置：[T321](#t321)。
- 边界：第三阶段续做测试于 14:17:40 超时；现运行的旧候选在 14:18:01 捕获到真实锁屏，晚约 21 秒，不能替代新版续做证据。
- 修正：隔离夹具默认每阶段等 600 秒、可设置等待时间，从本人运行才开始计时；超时单独注明。生产任务时限和签名构建不变。
- 验证：新旧两种模拟入口通过，越界秒数被拒绝，`git diff --check` 通过。
- Tag：`task-t322-make-lock-resume-field-check-self-paced`

<a id="t320"></a>

### T320 锁屏保留计划、后台继续与解锁后复核 · 修改时间 2026-12-10 14:14:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06。
- 完成时间：2026-12-10 14:14:26（Asia/Shanghai）
- 直接前置：[T319](#t319)；产品负责人确认折中方案：不放行锁屏桌面操作，但保留已接单的结构化计划。
- 范围：明确锁定且未进入安全输入时，继续计划里顺序相邻的本地查找文件／只读状态查询。不跨过被阻止的步骤，不上云，不恢复原始语音/按键队列，也不重跑已完成步骤。睡眠、未知会话、未完成的安全校验不能当放行信号。
- 复核：解锁后说「继续任务」，需要桌面操作则重新发 HUD 确认，旧 token 作废；明确打开目标 App 必须唯一精确匹配，不用同音回退。原前台目标不能重新验证时保留并提示，不执行；可以说「取消暂停任务」。仅 App 内存中的结构化进度，未新增跨重启队列。
- 验证：锁屏协调新增七项定向回归，含命名目标、未知会话、新旧确认、原语音入口与不重放；`spikes/t92_readonly_acceptance.py --simulate --checkpoint` 通过。全量 Python 849 项／1132 子用例、Swift 61 项；候选严格验签。现场复核另见 [T321](#t321)。
- 验收包：`bash .build/t92-plan-dev.E9M1hg/launch-t92.sh`。
- Tag：`task-t320-preserve-plan-across-screen-lock`

<a id="t319"></a>

### T319 锁屏期间只读任务继续、旧指令不重放现场验收 · 修改时间 2026-12-10 14:02:50（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06。
- 完成时间：2026-12-10 14:02:50（Asia/Shanghai）
- 直接前置：[T316](#t316)、[T318](#t318)。
- 范围：真实 macOS 系统菜单锁屏及本人解锁；独立测试进程调用当前开发分支的编排、安全门禁和队列，任务只读取合成的小文件。不开启麦克风、不使用账户，不发桌面操作，不改运行中的 App。
- 现场证据（Asia/Shanghai）：14:01:09 已开始读；14:02:01 确认锁定后读完并校验内容，下一步在安全门禁被挡住；14:02:02 清除旧队列、拒绝锁屏期间的新指令；14:02:03 解锁后同一测试进程只接收新的测试指令。临时证据保存在 `.build/t92-readonly-xdci5c6m/events.jsonl` 与 `fixture-actions.jsonl`。
- 验证：现场测试退出码 0；`./.venv/bin/python spikes/t92_readonly_acceptance.py --simulate` 通过；原有锁屏、恢复及丢弃队列相关定向测试 6 项通过。第一轮测试自身超时、不计产品失败。
- 边界：本机开发验收的两个子项通过，不把合成工作当作全量 App 工作负载，也不把私有提示或本机兼容判定当作任意机器的已解锁证明。发布闸另签。
- Tag：`task-t319-accept-readonly-lock-and-no-replay`

<a id="t318"></a>

### T318 自动锁屏解锁后首次热键真人验收 · 修改时间 2026-12-10 13:57:09（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06。
- 完成时间：2026-12-10 13:57:09（Asia/Shanghai）
- 直接前置：[T317](#t317)。
- 验证：候选 `cb421fc`，产品负责人确认解锁后不用点「恢复麦克风」，直接按热键激活。脱敏事件 13:55:46 系统暂停；13:56:05.507 恢复，13:56:05.597 进入聆听；13:56:17.458 状态查询成功且播报后回到空闲。复查当前 App 与子引擎的进程启动时间均早于此次暂停，未重启。
- 证据：本机验收包的 `voice-resume.wqWoVM/events.jsonl` 与本地动作审计；不读取真实 Key 或复用原始语音。
- 边界：此项无需重测；已开始的只读任务在锁屏期间完成、旧指令不重放仍需独立现场核验。不替代 T217 的 ASR 线路和隐私验收。
- Tag：`task-t318-accept-first-hotkey-after-auto-unlock`

<a id="t317"></a>

### T317 解锁后首次语音快捷键直接恢复 · 修改时间 2026-12-10 13:43:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06。
- 完成时间：2026-12-10 13:43:26（Asia/Shanghai）
- 直接前置：[T303](#t303)、[T316](#t316)。
- 真机旧版证据：系统自动锁屏，269 个样本 App 和引擎均未重启，5 个锁定提示；解锁回到桌面后第一次热键无效，用户点「恢复麦克风」后原引擎报时成功，本地审计 13:40:08 佐证。原始脱敏采样：候选目录 `live-auto.daZHi6/samples.jsonl`。
- 修复：锁屏或睡眠不启动麦克风；本人回来后首次按 Option + 空格或手动发起新录音，重新运行现有安全检查，通过后由同一引擎录音。锁定、未知会话、安全输入仍拒绝；旧指令不重放，手动暂停不被热键取消。提示文案改为按键继续。
- 验证：两类暂停状态的回归修复前失败，修复后通过；定向 Python 115 项，全量 Python 842 项／1132 子用例、Swift 61 项，候选严格验签。新候选真人热键恢复尚待验证。
- 验收入口：`bash .build/t92-resume-dev.XSNzZm/launch-t92.sh`；自动锁屏再解锁，不选恢复麦克风，首次按热键应进入聆听。
- Tag：`task-t317-resume-voice-on-fresh-hotkey-after-unlock`

<a id="t316"></a>

### T316 App 主动锁屏、同进程连续性及真人恢复验收 · 修改时间 2026-12-10 13:32:54（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06。
- 完成时间：2026-12-10 13:32:54（Asia/Shanghai）
- 直接前置：[T305](#t305)、[T308](#t308)、[T315](#t315)。
- 验证：当前开发候选 d3bb0f8 真人说指令、通过 GUI 确认；风险审计记录 R3 第二步成功。79 个样本 App 和引擎未换进程，5 个锁定提示，解锁后 7 个连续桌面恢复样本。现场截图显示成功 2/2，红字是主动锁屏后的麦克风暂停提示；本人从菜单点恢复后，第二次语音报时成功。
- 边界：不把红字视作引擎异常；没有自动恢复麦克风，也没有单独证明语音实际走了云端。此场景不再重复；自动锁屏的同进程恢复等 T92 剩余场景仍开放。
- 证据：[脱敏现场摘要](../reports/t92-real-own-lock-20261210.md)。
- Tag：`task-t316-accept-own-lock-and-voice-resume`

<a id="t315"></a>

### T315 修复安全输入误拦云端模型目录 · 修改时间 2026-12-10 13:22:30（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-PRIV-04。
- 完成时间：2026-12-10 13:22:30（Asia/Shanghai）
- 直接前置：[T314](#t314)。
- 根因证据：当前候选 App 与引擎路径均为 T314。使用 macOS 原生探针实测 unlocked + secure_input；旧打包引擎返回目录 `unavailable`，未到达本机 HTTPS 供应商。旧设置页把此代码显示为通用失败。
- 修复：点击目录按钮退出密钥框焦点；用户手动发起的目录查询不再使用录音的安全输入门禁，但锁屏、未知会话及显式暂停仍阻断。实际录音策略不变，仍阻断安全输入下的合成样句上传；区分具体会话原因。
- 验证：全量 Python 839 项／1132 子用例、Swift 61 项；定向 ASR 52 项；独立候选严格验签。包内引擎在真实 `secure_input=true` 时经本机 HTTPS 拉到文本、视觉和语音三项，未发音频；安全输入结束后才通过模拟供应商合成样句测试。未读取真实 Key、查询真实账户目录或发外部音频。
- 验收入口：`bash .build/asr-catalog-iso.HeE1R0/launch-asr.sh`。在设置里沿用供应商地址和 Key，点击「获取模型列表」应弹窗选模型；若接口拒绝，按具体提示诊断。真实账号仍归 [T217](#t217)。
- Tag：`task-t315-fix-asr-catalog-secure-input`

<a id="t314"></a>

### T314 查询模型后弹窗单选确认 · 修改时间 2026-12-10 13:16:05（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-PRIV-04。
- 完成时间：2026-12-10 13:16:05（Asia/Shanghai）
- 直接前置：[T313](#t313)。负责人要求地址和密钥填完后查全部目录，弹窗选择一个，取消手填。
- 核查：截图对应旧版本地通用校验提示，并非账户回执。该千问 URL 与简单测试 Key 可通过旧校验，但粘贴 `Bearer` 格式会被拒；未读取用户输入，不能判定其实际 Key 格式。无凭据探测千问同域原生目录返回 401／InvalidApiKey，不代表账户验证。
- 修复：区分地址和 Key 格式，兼容粘贴 Bearer 前缀，千问中国按量直接查询同域原生目录；其它供应商沿用输入地址。目录成功后弹出可搜索列表并单选，确定后用合成音频验证，成功才应用；取消或查询失败不启用，移除手填路径。
- 验证：全量 Python 833 项／1132 子用例、Swift 61 项；严格验签。包内引擎对本机 HTTPS 模拟服务实测列出三种模态且查询不上传，确认后只发合成样句并启用选中模型。无真实 Key、外部目录认证、录音或付费请求。
- 验收入口：`bash .build/asr-picker-dev.FjvxBD/launch-asr.sh`。获取列表后应弹出选择窗，选中一项再点「确定」；T217 真实账号仍待验证。
- Tag：`task-t314-asr-catalog-picker`

<a id="t313"></a>

### T313 对所有供应商开放模型目录及手动 ASR 选择 · 修改时间 2026-12-10 13:09:51（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-PRIV-01、FR-PRIV-04。
- 完成时间：2026-12-10 13:09:51（Asia/Shanghai）
- 直接前置：[T312](#t312)。负责人批准按输入的供应商地址读取完整模型列表、由使用者自行选择语音模型。
- 范围：从用户明确提供的 HTTPS Base URL 请求 `/models`，显示 OpenAI 或原生目录返回的所有模型，不按供应商、名称或模态过滤。千问兼容接口不支持目录时只尝试同域原生目录，不再用固定候选冒充查询结果。无目录可手填 ID；通用转写走 `/audio/transcriptions`，保留千问原生 ASR。键不跨域转发，不把测试结果当作动作，未通过样句转写的模型不能启用。
- 验证：混合模态目录、原生分页、通用 multipart、无目录手动配置、文本模型测试不启用、非法地址拒绝均通过。全量回归 830 项 Python／1132 子用例、61 项 Swift；候选 App 严格验签，打包离线预检通过。未接入真实账户或上传音频。
- 验收入口：`bash .build/asr-generic-dev.3QZfdo/launch-asr.sh`。在「设置 → 语音识别」填供应商地址和密钥并获取模型；无目录时选择「手动输入模型 ID」。
- Tag：`task-t313-generic-model-catalog-and-asr`

<a id="t312"></a>

### T312 适配千问 AI 平台按量兼容地址 · 修改时间 2026-12-10 12:56:52（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-PRIV-04。
- 完成时间：2026-12-10 12:56:52（Asia/Shanghai）
- 直接前置：[T311](#t311)。
- 原因：用户截图地址是千问 AI 平台官方按量的 `/compatible-mode/v1`。旧版只允许百炼工作空间的原生地址，在发送请求前已拒绝；没有验证账户密钥。
- 修复：只允许该精确官方域名及已支持的工作空间。千问的兼容地址改用同域原生 `/api/v1` 查目录及转写；若原生目录返回 404／405，则标注官方候选而不是账户列表；鉴权错误照实显示。仍不接受 Token Plan、自定义中转及重定向。
- 验证：回归覆盖截图中的地址、同域原生路径、伪造域名拒绝、目录候选与鉴权区分；全量 Python 824 项／1132 子用例、Swift 60 项通过。隔离候选严格验签且通过离线预检。未发送用户密钥、未联网试连账户、未上传音频。
- 验收入口：`bash .build/asr-qianwen-dev.8b6oaK/launch-asr.sh`；在「设置 → 语音识别」重试截图中的地址，预期不再因地址格式被本地拒绝。真实账户验收仍在 [T217](#t217)。
- Tag：`task-t312-qianwen-asr-compatible-url`

<a id="t311"></a>

### T311 在设置内配置 ASR 连接并查询模型目录 · 修改时间 2026-12-10 12:49:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-PRIV-04。
- 完成时间：2026-12-10 12:49:47（Asia/Shanghai）
- 直接前置：[T309](#t309)、[T310](#t310)。本轮负责人批准使用设置填写连接和主动查询模型，不再要求编辑 `.env`。
- 范围：云端模型初始未选择。Base URL 与遮蔽密钥录入后只查询阿里云目录，不上传音频；只展示现有适配器可用的同步 ASR 型号。选中后由本人测试启用。密钥由 App 写本机钥匙串，配置只保存钥匙串条目 ID；测试失败保留有效旧连接。
- 验证：模拟模型列表、地址限制、未选模型不启用、证据不含密钥、存储只含条目 ID；全量通过 Python 817 项／1132 子用例、Swift 60 项。隔离候选 App 严格验签，打包预检验证默认离线、模型空白、非法地址拒绝。未查询真实账户或上传音频，实机钥匙串授权与模型返回归 T217。
- 验收入口：`bash .build/asr-catalog-dev.Yr9cHb/launch-asr.sh`，在「设置 → 语音识别」看到 Base URL、API Key、「获取模型列表」与「未选择」；旧开发候选要先退出。
- Tag：`task-t311-asr-keychain-model-discovery`

<a id="t310"></a>

### T310 补齐云端 ASR 配置示例 · 修改时间 2026-12-10 12:36:59（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04（配置与启用说明）。
- 完成时间：2026-12-10 12:36:59（Asia/Shanghai）
- 直接前置：[T309](#t309)。
- 范围：在 `.env.example` 增加两项占位符、区域、路径与启用步骤；不动实际 `.env`，不上传、不访问 API。
- 验证入口：`grep '^DASHENG_ASR_' .env.example` 应只显示地址和密钥占位符；`./.venv/bin/python -m pytest -q tests/test_models_gateway.py` 应通过。
- Tag：`task-t310-document-asr-env-template`

<a id="t309"></a>

### T309 开发版可选 ASR 模型网关与设置 · 修改时间 2026-12-10 12:29:00（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-03、FR-NLU-04、FR-PRIV-01、FR-PRIV-02、FR-PRIV-04、FR-PRIV-08（仅实现与模拟验证，不代替供应商审查）。
- 完成时间：2026-12-10 12:29:00（Asia/Shanghai）
- 直接前置：[T308](#t308) 的本地命令路由；产品负责人本轮批准实现 [语音识别网关](ASR-GATEWAY.md)。
- 范围：纯离线默认；设置内可选本地优先或云端优先，目录仅含阿里云两款同步 ASR，一次只启用一个；选择新模型先发送固定合成样句，成功才应用。额度耗尽切回本地；意图、策略、确认、执行和受保护录音留在本机。设置落到本机数据目录，不改签名包，不读写密钥到日志。
- 验证：模拟路由、额度、超时、保护态、撤销及试用提交通过；全量回归 Python 813 项／1132 子用例、Swift 59 项通过。候选 App 严格验签；打包引擎验证默认离线、缺配置不上传、设置写入 App 数据目录而非包内。未录音、未发送合成样句至外部、未调用付费 API。
- 运行：`bash .build/asr-gateway-dev.oVzUTE/launch-asr.sh`，看到「设置 → 语音识别」及「当前方式：纯离线」。真实账户、隐私／费用与口令时延验收仍属 [T217](#t217)，不标通过。
- Tag：`task-t309-asr-model-gateway-settings`

<a id="t308"></a>

### T308 以命令结构修复查时间后锁屏的同音误转写 · 修改时间 2026-12-10 11:58:37（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-07、FR-RISK-05、FR-RISK-06
- 完成时间：2026-12-10 11:58:37（Asia/Shanghai）
- 直接前置：[T307](#t307)。
- 原因：新现场截图「现在极点,然后锁屏」不匹配时间查询，旧的整句错词表只覆盖「人后」。编排要求每一步合法，命令因此被当作普通问答。
- 修复：只在完整「现在＋两字时间疑问＋明确分隔＋锁屏」结构内校验无声调拼音，兼容已经观察到的连接词偏差；不做全局同音替换、不补动作、不把疑问、否定、非同音、其他电源动作或追加步骤变成锁屏计划。末步仍需 R3 确认，单说「锁屏」策略不变。
- 验证：旧版预览和 App 入口失败，修复后定向 104 项通过；全量 Python 787 项／1132 子用例、Swift 58 项通过。验签的新候选包分别注入两次原转写和两个错词叠加的转写，都进入本地第 2 步确认，确认前没有锁屏动作。尚未以真人语音真正锁屏。
- 验收入口：`./.venv/bin/python .build/t92-candidate-phonetic.hu4Nr8/watch-own.py`；完整说「现在几点，然后锁屏」后须出现锁屏确认卡。
- Tag：`task-t308-match-lock-plan-by-phonetic-structure`

<a id="t307"></a>

### T307 将锁屏现场误转写留在本地确认流程 · 修改时间 2026-12-10 11:52:54（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-07、FR-RISK-05、FR-RISK-06
- 完成时间：2026-12-10 11:52:54（Asia/Shanghai）
- 直接前置：[T306](#t306)。
- 现场复现：截图把「现在几点，然后锁屏」转成「现在几点,人后锁屏」，进入云端问答；旧预览返回 `not_a_plan`，App 回归确认其进入通用问答调用路径。
- 修复：仅对该整句及无逗号形式纠正连接词，不替换普通文本片段，不跨否定／提问边界，不补出缺少的动作；沿用本地两步计划，末步 R3 必须确认。
- 验证：定向 95 项通过；全量 Python 778 项／1132 子用例、Swift 58 项通过。对重新验签的候选包注入截图中的原样转写，明确进入第 2 步 R3 确认，未发出锁屏执行；另有回归禁止云端调用。未录音、未真正锁屏。
- 验收入口：`./.venv/bin/python .build/t92-candidate-asr.ufaVIM/watch-own.py`。候选 App 应显示锁屏确认卡；本人确认并自行解锁后核对引擎 PID 和主动保护。现场主动锁屏仍待验收。
- Tag：`task-t307-correct-lock-asr-connector`

<a id="t306"></a>

### T306 修复开发版锁屏计划不能进入确认 · 修改时间 2026-12-10 11:48:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-07、FR-RISK-05、FR-RISK-06
- 完成时间：2026-12-10 11:48:46（Asia/Shanghai）
- 直接前置：[T305](#t305)。
- 原因：截图对应开发版实际识别为单句「锁屏」，走只识别分支。打包引擎复查还发现完整两步指令报 `_existing_action_executor() got an unexpected keyword argument 'check_safety'`，无法进入确认；续跑直接套用适配后会叠两层审计包装。
- 修复：单句只提示「未锁屏」及可用的完整说法；执行器接收并转交安全检查，续跑仅包装一次。保持锁屏须为计划末步且经过 R3 确认；不开放单步、睡眠或关显示器，不修改授权。
- 验证：三类回归分别红转绿；定向 22 项、20 子用例通过。隔离 helper 完整回归 770 项 Python、1132 个子用例和 58 项 Swift 通过。开发候选包严格验签；运行业务引擎验证单句只给提示，完整两步出现第 2 步 R3 卡，确认前无锁屏执行。未录音或真正锁屏。
- 验收入口：`./.venv/bin/python .build/t92-candidate-lock-ux.ZBYv55/watch-own.py`；在候选 App 一次说全「现在几点，然后锁屏」，应出现锁屏确认卡。确认并自行解锁后观察同一引擎及主动保护日志。真人主动锁屏仍待验收。
- Tag：`task-t306-fix-app-lock-plan-confirmation`

<a id="t305"></a>

### T305 排除自用版与候选版并行造成的锁屏归因混淆 · 修改时间 2026-12-10 11:40:53（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06
- 完成时间：2026-12-10 11:40:53（Asia/Shanghai）
- 直接前置：[T304](#t304)。
- 验证：负责人确认现场看到确认卡并说了「确认执行」。在同一时间段，自用版审计记载 11:37:40 出卡、11:37:48 通过界面确认通道收到确认并执行锁屏成功；隔离候选版只在同一时刻进入外部锁屏保护。自用版审计来源字段为 `gui`，不等于否认负责人说过确认；不能用它证明候选版实时语音放行。
- 处理：本机验收脚本增加并行实例前置检查。自用版运行时执行 `./.venv/bin/python .build/t92-candidate-e11ad67.lm9mus/watch-own.py`，已验证退出码 1、提示「验收版未启动」，不自动退出任何 App。候选版的主动锁屏仍待单实例实测；不改产品代码、授权或自用版。
- Tag：`task-t305-isolate-own-lock-validation`

<a id="t304"></a>

### T304 核对候选 App 锁屏来源和进程采样 · 修改时间 2026-12-10 11:38:58（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06
- 完成时间：2026-12-10 11:38:58（Asia/Shanghai）
- 直接前置：[T303](#t303)；本项通过的是证据复核，非主动锁屏验收。
- 验证：11:36:14–11:37:56（Asia/Shanghai）95 次采样中，App PID 312 和引擎 PID 321 均未变；1 次锁定提示后连续 6 次回到 `console_compatibility`。引擎仅记录普通锁屏拒绝 `screen_locked` 和 `paused`；没有录音、确认卡、动作事件、主动锁屏暂停或 `safety_resumed`。不能归因于候选 App 自己锁屏，且探针恢复不等于引擎已恢复交互，不补盖 T303 的特定自动锁屏恢复场景。
- 证据：本机 `.build/t92-candidate-e11ad67.lm9mus/own-_5wtnl_n/samples.jsonl` 和同目录脱敏 `events.jsonl`。运行 `wc -l .build/t92-candidate-e11ad67.lm9mus/own-_5wtnl_n/samples.jsonl` 应显示 95，SHA-256 为 `dd77ff74d08653d18064b6bc41e92aa9a228386c0eb2a370b12faafb82b98942`。未读录音、未更改权限或产品代码；继续等待主动锁屏证据。
- Tag：`task-t304-audit-candidate-lock-attribution`

<a id="t303"></a>

### T303 候选 App 自动锁屏连续性验收 · 修改时间 2026-12-10 11:34:12（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06
- 完成时间：2026-12-10 11:34:12（Asia/Shanghai）
- 直接前置：[T302](#t302) 的隔离候选 App。
- 验收：产品负责人回传自动锁屏结果。11:28:30–11:30:59（Asia/Shanghai）138 次采样中 App PID 96985 和引擎 PID 96991 始终不变；11:29:40 起连续 73 次命中 `lock_hint`。同期引擎事件为 `safety_blocked / system_session_suspended`、`state / paused`。只通过自动锁屏检出、交互进入保护暂停和进程连续性。
- 未覆盖：窗口结束仍报告锁屏，未捕获到同一进程解锁后的恢复，不能判断是解锁晚于采样窗口还是锁态未复位。之后在桌面同一个原生探针返回 `console_compatibility`，不是原进程恢复证据。通用真人语音恢复沿用 [T301](#t301)，不复测已通过项，本轮不是全部 [T92](#t92) 验收。
- 本机脱敏采样：`.build/t92-candidate-e11ad67.lm9mus/auto-t7bnvkx_/samples.jsonl`；SHA-256 `7c4f916feb32c5babe0628d9a73537e7c01d270bf8959f91673c63c0d1932a1b`。运行 `wc -l .build/t92-candidate-e11ad67.lm9mus/auto-t7bnvkx_/samples.jsonl` 应显示 138；同目录 `events.jsonl` 应有 `system_session_suspended` 和 `paused`。不改产品代码、不替换自用版、不发布。
- Tag：`task-t303-accept-idle-lock-liveness`

<a id="t302"></a>

### T302 候选 App 系统菜单锁屏连续性验收 · 修改时间 2026-12-10 11:25:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-06
- 完成时间：2026-12-10 11:25:45（Asia/Shanghai）
- 直接前置：[T300](#t300)；[T301](#t301) 的语音恢复不重复验收。
- 验收：产品负责人通过  → 锁定屏幕并自行解锁，回传「原引擎持续运行=是；观察到锁定提示=是」。以 `e11ad67` 源码独立构建并验签，仅隔离测试标识、历史目录和包装入口。11:24:11–11:24:55（Asia/Shanghai）共 42 次采样，App PID 95163 和引擎 PID 95170 全程不变；其中 6 次命中 `lock_hint`。首尾为 `console_compatibility`，不是公开的未锁证明。
- 本机脱敏采样：`.build/t92-candidate-e11ad67.lm9mus/menu-mkoc3_qp/samples.jsonl`；SHA-256 `dad40a9febe00817635c3f93ec83af406eb90195677851d3f8187185a65ba9a5`。运行 `wc -l .build/t92-candidate-e11ad67.lm9mus/menu-mkoc3_qp/samples.jsonl` 应显示 42；运行 `shasum -a 256 .build/t92-candidate-e11ad67.lm9mus/menu-mkoc3_qp/samples.jsonl` 应得到上述校验值。
- 范围：仅通过这次系统菜单锁屏的进程连续性；未录音，没验证前台拒执、已开始的本地任务或旧指令重放，也不推广到主动／自动锁屏。未替换自用版，不发布。
- Tag：`task-t302-accept-system-menu-lock-liveness`

<a id="t301"></a>

### T301 终版 App 解锁后真人语音验收 · 修改时间 2026-12-10 11:19:48（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-06
- 完成时间：2026-12-10 11:19:48（Asia/Shanghai）（验收确认记录时间）
- 直接前置：[T300](#t300)。
- 验收：产品负责人在本对话明确确认「终版app解锁后的真人语音我已经验收了,正常.」。记录为本人实测通过，无须重复；本次未提供具体构建号、锁屏触发方式或日志，不推断这些内容。
- 范围：只关闭终版 App 解锁后语音恢复这一子项；不同锁屏入口的进程连续性、前台保护、已开始的本地只读任务与旧指令不重放仍按 [T92](#t92) 的发布门槛处理。不改产品代码、不发布。
- 记录核对：运行 `git show task-t301-accept-post-unlock-voice:docs/TASKS.md | grep -A 9 '### T301 '`，应看到 `PASSED` 及本人验收结论。
- Tag：`task-t301-accept-post-unlock-voice`

<a id="t300"></a>

### T300 按产品裁决沿用本机锁屏兼容判定 · 修改时间 2026-12-10 09:56:42（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-07、FR-RISK-05、FR-RISK-06、FR-TXT-06
- 完成时间：2026-12-10 09:56:42（Asia/Shanghai）
- 直接前置：T299，负责人明确选择「终版沿用旧判定，接受取舍」。
- 范围：未观察到锁定提示，仅在会话可读、属于当前用户、为本机控制台且登录完成时沿用自用版允许交互；已报告锁定仍拒绝，无效会话、切出、密码框安全输入保留门禁。公开探针保持 unknown；兼容允许不作为已解锁证明、锁屏检测完备性或发布通过。引擎留在后台，不恢复旧队列，不改 R3、唤醒和云端授权。
- 验证：同一 Mac 的隔离 helper 返回 `console_compatibility`；在真实桌面向引擎注入宿主暂停（不是实际锁屏），显式恢复成功，原进程回答新指令「现在几点」，旧输入未重放、未录音。原生判定用例先红后绿；独立 helper 的完整回归 Python 766 项／1130 子用例、Swift 58 项通过。未换自用 App、共用 helper、自用包，不推送或发布。
- 验证入口：`DASHENG_T92_TEST_HELPER="$PWD/.build/t92-compat.853jMx/resources/helpers/dasheng-permissions" ./.venv/bin/python -m pytest -q tests/test_t92_session_probe.py`，预期 `4 passed`；不触发锁屏。终版 App 的真人语音验收见 [T301](#t301)；其余锁屏场景见 [T92](#t92)。
- Tag：`task-t300-restore-console-lock-compatibility`

<a id="t299"></a>

### T299 记录自用版解锁后语音通过并对比锁态判定 · 修改时间 2026-12-10 09:53:38（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06
- 完成时间：2026-12-10 09:53:38（Asia/Shanghai）
- 直接前置：T298。本项是自用版证据和兼容性对照，不是终版 T92 通过。
- 本人实测：负责人报告自用版锁屏再解锁后语音可以继续使用，并要求 T92 沿用该行为；不要求重测自用版。
- 同机对照：从结案 ZIP 只读提取 helper 运行 `runtime-safety`，自用版为 `screen_locked:false`，隔离严格 helper 为 `null`，两者公开探针均为 `unknown`。自用版源 `ed50dda` 在未公开字段缺失或不可读时默认 false；当前严格实现不放行。自用版恢复体验可作目标，旧默认逻辑不证明锁屏期间仍能可靠阻止录音或桌面动作。
- 未移植旧默认逻辑、未切换版本、未重新打包。正式交互安全门槛保持，只有明确裁决兼容范围和代价后才考虑修改正式行为。
- Tag：`task-t299-record-self-use-unlock-voice-pass`

<a id="t298"></a>

### T298 记录暂缓 T92 的产品决定 · 修改时间 2026-12-10 09:46:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-07、FR-RISK-06
- 完成时间：2026-12-10 09:46:45（Asia/Shanghai）
- 直接前置：T297。负责人明确选择保留现状、暂缓 T92；不开展系统本人认证恢复原型，不重复已有实测。保留锁屏继续运行、安全输入暂停和锁态未知不放行。T92 仍为正式发布门槛，未标整体通过，不改变已安装自用版。
- 验证：文档状态与等待清单一致；无产品代码或权限变化。
- Tag：`task-t298-defer-t92-recovery`

<a id="t297"></a>

### T297 核验解锁恢复安全方案 · 修改时间 2026-12-10 09:44:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-RISK-06
- 完成时间：2026-12-10 09:44:46（Asia/Shanghai）
- 直接前置：T296；通过的是方案预检，不是恢复功能或发布验收。
- 核对：[Apple AppKit 技术支持答复](https://developer.apple.com/forums/thread/850327)明确受保护数据可用与图形锁屏并非同一状态，且不保证所有图形锁屏场景下数据都会不可用，不作为正向放行。[系统本机认证](https://developer.apple.com/documentation/localauthentication/lapolicy/deviceownerauthentication)确认用户身份，不证明图形会话持续解锁。[Endpoint Security 专项授权](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.endpoint-security.client)仍需向 Apple 申请，本轮未联系、未申请。
- 真机预检：macOS 26.5.1 本机官方 SDK 编译只读探针；`canEvaluatePolicy(.deviceOwnerAuthentication)` 为 true，未进行认证、未弹系统提示；AppKit 受保护数据可用为 true，但严格图形锁态依旧 null。未改动麦克风、钥匙串、权限和已安装版本。
- 历史候选方案（未采用，见 [T298](#t298)）：本人进入前台并主动申请，由 macOS 重新认证，再验证能否仅授权一轮本地语音。不能把认证当解锁、不能恢复旧任务、不能作为桌面或云端授权。须验证被锁、重新锁定、切换会话和安全输入的取消边界，未达到不开放。现行门禁保持不变。
- Tag：`task-t297-qualify-lock-recovery-options`

<a id="t296"></a>

### T296 核对主动锁屏与语音恢复的真机前置 · 修改时间 2026-12-10 09:42:53（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-07、FR-RISK-06
- 完成时间：2026-12-10 09:42:53（Asia/Shanghai）
- 直接前置：T294、T295。通过的是前置核验，不是 T92 整体验收。
- 验证：MacBook Air 已在桌面，隔离严格 helper 实测 `screen_locked:null, secure_input:false`，公开探针为 `unknown`。向隔离启动的新引擎发送恢复麦克风请求和只读文字“现在几点”：收到 `screen_lock_unknown`，新指令未获准，无录音、转写或动作事件，引擎仍在。没有发送锁屏请求、实际系统动作或更改自用版。本机主动锁屏完整链路和解锁恢复均因缺乏可信的可交互状态而无法进入验收。
- 回归：运行 `./.venv/bin/python -m pytest -q tests/test_app_engine.py tests/test_pipeline.py -k 'own_lock or system_suspend or waits_for_unlock or lock_state_changes or r3_lock_voice_confirmation'`，预期 9 项通过（2 个子用例）；Swift 安全提示和主动锁屏现有 HUD 回归 11 项通过，不代替真机动作。
- Tag：`task-t296-check-live-lock-recovery-prerequisites`

<a id="t295"></a>

### T295 真机快捷键锁屏持续运行验证 · 修改时间 2026-12-10 09:40:41（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-07、FR-RISK-06
- 完成时间：2026-12-10 09:40:41（Asia/Shanghai）
- 直接前置：T294。
- 范围：本人在 MacBook Air 上按快捷键锁屏并自行解锁；测试为 `a65f3d5` 的源码引擎和隔离编译的严格 helper，关闭语音输出且没有启动录音。仅验进程在真锁屏前后不退出。
- 验证：09:39:19–09:40:04 采样 45 次，进程号始终为 79191 且存活，采样期间未发出停止事件。中途 5 次取到私有锁定提示；结合本人操作佐证锁屏，不用提示证明解锁。末次锁态仍未知，未验证麦克风恢复、原生 App 工作流或大圣主动锁屏；T92 整体不通过。
- 证据：[进程与锁态验证摘要](../reports/t92-real-shortcut-liveness-20261210.md)；原始取样仅保存在本机 `evidence/T92/20261210-093919/engine-liveness.jsonl`，SHA-256 `cb541d3aeccb612433e00cae7a267ac0bad5a7077a924e9f739754e564affe50`；无录音、转写或密码。验证：`wc -l evidence/T92/20261210-093919/engine-liveness.jsonl` 应显示 45；首尾行应显示同一个 PID。
- Tag：`task-t295-verify-session-lock-engine-liveness`

<a id="t294"></a>

### T294 锁屏不退出引擎 · 修改时间 2026-12-10 09:32:07（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-07、FR-RISK-05、FR-RISK-06、FR-TXT-06
- 完成时间：2026-12-10 09:32:07（Asia/Shanghai）
- 直接前置：T92 现有安全机制；本任务仅验收代码修订。
- 范围：主动锁屏请求结束后引擎留在当前进程，CLI 不退出；结果不播报、不发后续桌面动作、不保留旧指令、确认或撤销。已开始的本地只读步骤可返回；不扩展锁屏录音、唤醒、对话或云权限。菜单可请求恢复麦克风，只有明确安全状态才成功。
- 验证：自动回归覆盖主动锁屏成功与报告异常、未知与安全输入拒绝恢复、同一引擎内显式恢复、外部暂停时已开始的本地查找可返回而下一步不启动、CLI 续存、Swift HUD 仍显示引擎可用且清除旧撤销。完整回归见 [TEST-REPORT.md](TEST-REPORT.md)。未代锁真机、未更换现有 App 或自用包。
- 验证入口：`./.venv/bin/python -m pytest -q tests/test_app_engine.py -k 'keeps_engine_running or allows_started_read_only'`，预期 `3 passed`，不触发真实锁屏。
- Tag：`task-t294-keep-engine-running-on-lock`

<a id="t92"></a>

### T92 锁屏持续运行与交互保护 · 修改时间 2026-12-10 09:32:07（Asia/Shanghai）

- 状态：BLOCKED
- PRD 需求：FR-RISK-05、FR-RISK-06、FR-TXT-06
- 当前范围：锁屏不终止引擎或已开始的本地只读工作。检测到锁屏、安全输入、非当前用户或无效会话时阻断前台操作。产品负责人接受仅对当前用户本机登录会话沿用自用版兼容判定，未观察到锁定提示可继续，但不等于证明已解锁；不重放旧指令。见 [T300](#t300)。保留现场验收门槛，旧决定及证据如下。
- 明确不做：不读取安全输入框内容、不自动猜测锁屏密码、不修改 TCC、不使用 AppleScript/System Events 替代 Computer Use。
- 直接前置：无；复用现有 helper 权限模型。
- 写入路径：`native/permission_helper.swift`、`permissions.py`、`main.py`、`app_engine.py`、`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、`Models.swift`、相关测试、`docs/ARCHITECTURE.md`、`docs/UX.md`、`docs/TASKS.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`。
- 验证入口：`.build/dasheng-permissions runtime-safety`、定向 Python/Swift 测试、`make test`。
- 验证进展：`IsSecureEventInputEnabled()` 是可用的公开安全输入探针；探针回归与真实密码框/恢复仍待现场确认。旧 `runtime-safety` 的 `screen_locked` 源于 Apple 未列入标准会话属性的字符串键 `CGSSessionScreenIsLocked`，旧输出 `false` 不能作为“未锁屏”证明。新增只读公开探针将锁屏状态记为 `unknown`；锁屏拒执现场验收必须等到有可接受的公开信号/安全方案，当前不执行锁屏态录音试验。
- 实现提交：`23533a9`
- 历史验证结果（非锁屏证据）：`.build/dasheng-permissions runtime-safety` 曾返回 `screen_locked:false`，该值来自未文档化键缺省为 false；不能证明当时屏幕未锁定。安全输入状态仍按独立 `IsSecureEventInputEnabled()` 检查。
- 现场验收进展（2026-12-07 18:35–19:10，Asia/Shanghai）：第一轮在真实 macOS“触控 ID 与密码 > 更改密码”旧密码框观察到公开探针 `secure_input=true`、HUD 暂停、麦克风未占用；负责人报告输入旧密码但未提交，表单取消后探针 false。第二轮先由 Computer Use 启动真实麦克风录音，再打开同一系统安全输入框（未输入任何密码）；HUD 从“正在聆听/麦克风开启”转为空闲并提示安全输入暂停，19:07:16 探针为 `secure_input=true`、麦克风未占用。取消空白表单后探针 false，负责人从菜单栏显式恢复；Computer Use 复核 HUD 空闲、暂停提示清除，19:09:57 探针 false、麦克风未占用。两轮均未截取含密码内容的表单。证据与截图引用见 `evidence/T92/20261207-183317/record.json`、`evidence/T92/20261207-190308/record.json`。
- 历史阻塞：安全输入识别、活动录音中断、取消后的状态复位和显式恢复已获现场证据。产品负责人于 2026-12-07 19:15:40 选择保持锁屏分支 blocked，等待已确认的公开锁屏信号或新的安全方案；未授权本轮锁屏尝试。`screen_lock_status=unknown` 仍不能写成 false/pass。决定证据：`evidence/T92/20261207-191333/record.json`。
- 验收工具 fail-closed（2026-12-07 22:59）：T92 pass 封存现在要求探针给出可验收的 `locked` 状态；公开信号 `unknown` 或无探针时直接拒绝 pass，结论只能为“无法判定/blocked”。失败回归 `test_finish_pass_rejects_t92_when_screen_lock_signal_is_unknown`，未改生产 R2/R3 判定；真机锁屏检出仍待现场验收。
- 终版启动：负责人确认自用版结案，先处理 T92。本机只读复现公开接口为 unknown、生产接口以未文档化键缺失默认 false；二者不得混用。当前签名无 Endpoint Security 授权，AppKit 受保护数据状态只可作保守暂停信号。定向回归 7 项通过，未操作真实锁屏、未动运行时。候选与放行条件见 [锁屏信号核对](../reports/t92-lock-boundary-review.md)。
- 终版裁决：保留原冻结要求，优先验证 Apple Endpoint Security 授权路线；本轮不申请、不安装。SDK 链接成功；普通用户临时探针调用 `es_new_client` 返回 `ERR_NOT_PRIVILEGED (5)`，没有订阅；现有 App 签名无专项 entitlement。开发与 Developer ID 分发授权须分别核验；仍无启动锁状态、图形会话绑定及通知失联证据。
- 主动锁屏子项（原 T239，现已合并）：沿用 T90 已验收的触发与确认。发出锁屏前关闭指令通道、清除排队命令/确认、停止语音引擎；系统调用不确定也不续跑，自己解锁后可重新启动。Python/Swift 回归与 App 重建验签通过；未在新版本上代锁屏。代码 `df0eef2`；历史子项 tag `task-t239-quiesce-before-own-lock` 原样保留，不是 T92 整体验收。
- 外部锁屏门禁加固：运行时明确区分 locked、unlocked、unknown；锁住或未知时清除未执行指令及待确认、停止播报，拒绝音量和清理统计等原先未检查的设置写入。已注入锁定/未知回归，当前系统探针仍未换成可信来源；旧生产 helper 历史兼容布尔值不是验收证据。
- 系统信号核对：本机 Apple `eslogger --list-events` 列出 `lw_session_lock` / `lw_session_unlock`。系统手册说明它要求 root 和完全磁盘访问，且不是应用 API；仅列举事件，未订阅、提权或授权。支持的生产实现仍缺 Apple 专项权限、实时状态/图形会话绑定与失联后初始态证据。
- 状态验证补充：本机正常桌面有控制台会话且主显示器 awake，但私有锁屏字段缺失。新增只读 `spikes/t92_session_probe.swift`，观测锁态提示、显示器睡眠和系统/会话事件；私有字段不作放行，4 秒采样仅用于诊断，未接入生产。单次输出与 60 秒观察窗口通过；未联系 Apple。
- 本人真实快捷键锁屏取样：22:53:59 → 22:54:11 → 22:54:15，私有提示 unknown → locked → unknown；主屏 awake、控制台 yes、公开锁态 unknown 始终不变。确认私有字段在这次锁定中可给出线索，但解锁不产生明确 unlocked，不作为放行或自动恢复；没有可计算的实际检测延迟。未接入生产，不复测同一轮，不计 T92 通过。
- 原生边界收严：未公开键仅在 true 时作为锁定拒执线索；false、会话不可读或缺字段都输出 null，后续接口保留 false 给将来的可信未锁来源。本机正常桌面旧 helper 输出 false，隔离编译的新 helper 输出 null；回归先红后绿。定向 111 项通过；全量 Python 670 项（1067 子用例）、Swift 46 项通过，使用隔离编译的严格 helper 运行该原生回归。未替换现有 App、共用 helper 或自用 ZIP；严口径下本机正常桌面也将暂停，不能视为终版可用或 T92 整体验收。
- 执行中复核：CLI 与 App 多步计划在每一步及重试前重新读安全状态；即使录音结束时是安全的，一旦已锁、未知、安全输入或探针错误，后续步骤不发送、不重试、不播报失败反馈。App 清队列、旧确认/撤销入口。回归以第一步执行后状态转为锁定或未知复现旧流程误跑第二步，修复后通过。未声称能撤销已派发效果或原子覆盖探针与系统动作之间的间隙；也未新增生产锁态来源。
- 公开暂停事件：App 监听 NSWorkspace 的系统即将睡眠、显示器休眠、用户会话切出三种已文档化信号，通知引擎丢弃排队命令、旧确认/撤销并停止播报；不订阅唤醒作放行。App 恢复需要新显式命令及可信安全状态，unknown 不允许恢复。该通道仅适用于菜单栏 App；不是所有来源的锁屏通知，不能将显示器休眠当锁屏或唤醒当解锁。Python/Swift 回归先红后绿；未操作真实休眠/切换会话、未覆盖已发到系统的动作或云请求中途撤回。
- 统一系统状态：菜单栏引擎使用一个 `SystemStateManager` 汇合系统暂停、主动锁屏请求与原生探针；暂停发生在探针返回前时丢弃旧读数。主动锁屏在调用系统前即阻断共用探针的放行和新的播报，不能在原引擎中恢复。两项回归先红后绿；定向 222 项（19 子用例）通过，隔离 helper 的完整回归 Python 675 项（1069 子用例）、Swift 48 项通过。本机未锁时隔离 helper 仍报 null；不表示外部锁屏及解锁已可验收。
- 源码与本机再核对：核对同版本 Apple XNU、Electron 与 Codex CLI。IORegistry 在本机正常桌面确有显式 `IOConsoleLocked=false`，但它是全局的控制台/电源派生值，不能证明当前图形会话未锁；Electron 分布式广播也不能授权解锁。扩展只读观察入口用于比对这些状态，不接入生产；新回归先红后绿，隔离 helper 定向 8 项通过，仍给出 `screen_locked=null`。证据见 [公开源码复核](../reports/t92-lock-boundary-review.md#公开源码复核ioregistryelectron-和-codex)。无新的生产来源，不重复要求本人做旧取样。
- 当前发布门槛：本机开发验证见系统菜单 [T302](#t302)、快捷键 [T295](#t295)、主动锁屏 [T316](#t316)、自动锁屏后首次热键 [T318](#t318)、只读收尾及旧指令 [T319](#t319)。兼容判定不能证明任意锁屏均已检测，不代替正式验收；现有现场不重复。
- Tag：不创建，保持 `BLOCKED`。
- 证据：安全输入代码与自动回归见 `native/permission_helper.swift`、`permissions.py`、`app_engine.py`、`main.py`、`tests/test_permissions.py`、`tests/test_pipeline.py`、`tests/test_app_engine.py`、Swift `ProtocolTests`、`make test`；两次安全输入现场记录与锁屏证据裁决分别见 `evidence/T92/20261207-183317/record.json`、`evidence/T92/20261207-190308/record.json`、`evidence/T92/20261207-191333/record.json`。

<a id="t293"></a>

### T293 依序处理冻结自检第 3–27 项 · 修改时间 2026-12-10 09:22:05（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（发布自检、证据整理及可核对字段回填，不代表 PRD 冻结通过）
- 完成时间：2026-12-10 09:22:05（Asia/Shanghai）
- 直接前置：T292。
- 范围：核验第 3–27 项；关闭具备证据的第 4、6、9 条；补两项已有删减决定；为 33 条正文 FR 给出候选验收和机制索引，整理 8 份 ADR 的待评审结论和锁屏 ECR 草案。其余依旧未通过；工作单明确证据缺口及责任界面。
- 验证：隔离 helper 完整回归 Python 763 项／1130 子用例、Swift 58 项通过；只读发布自检 3/27 通过、24 项未满足、338 个占位，仍退出 1；本次不申请新权限，不启动真正发布、不替任何角色签字，不使用合成音频冒充正式延迟实测。
- 证据：[发布证据工作单](RELEASE-BACKFILL.md)、[候选 FR 验收索引](FR-AC-CANDIDATES.csv)。
- Tag：`task-t293-advance-release-checklist-03-27`

<a id="t292"></a>

### T292 回填可证实的冻结字段并补齐 §13 溯源登记 · 修改时间 2026-12-10 09:18:17（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（冻结版自检第 1、2 项的现有证据回填子项）
- 完成时间：2026-12-10 09:18:17（Asia/Shanghai）
- 直接前置：T291。
- 范围：补 F-36 与 37 项现有来源/缺证说明，回填已证实的文档状态和范围排除；不足或缺失的实测、ADR、正式裁决和签字仍待补。两条正式自检均不标为通过。
- 验证：只读自检仍拒绝冻结；§13 精确 37 行和 F-36 已存在；原门槛与签字不更改；文档一致性和定向回归通过。
- Tag：`task-t292-backfill-traceable-frozen-parameters`

<a id="t291"></a>

### T291 复核终版剩余工作及正式发布门槛 · 修改时间 2026-12-10 02:14:54（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（跨需求发布范围与验收证据核对）
- 完成时间：2026-12-10 02:14:54（Asia/Shanghai）
- 直接前置：T290。
- 结论：当前这轮已授权且具备前置条件的任务已收口，不将阶段任务 T57–T62 的旧总项标为通过。T57 仍暂不启动，T35 和 T92 保持阻塞，T217 仍待供应商、隐私和费用授权；T111、干净 Mac、承诺 App 与外接设备矩阵、冻结实测和签字按既有安排在发布前处理。系统控制排除项和公证范围差异保留，不以自动回归替代验收。
- 验证：只读运行冻结版自检，27 项未满足、372 个冻结占位、F-36 缺行；脚本退出码 1，发布门槛未通过。任务台账、现有等待清单与文档校验对齐。
- 明确不做：不改产品代码、权限、冻结 PRD、用户未提交文档或自用包，不推送、不发布、不重新要求已过测试。
- Tag：`task-t291-reconcile-final-release-gates`

<a id="t290"></a>

### T290 进入系统全屏后不把未读回的切换报成成功 · 修改时间 2026-12-10 02:14:08（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-02（已有窗口全屏）
- 完成时间：2026-12-10 02:14:08（Asia/Shanghai）
- 直接前置：T289。
- 范围：原生等待目标窗口明确进入全屏后才报成功；Python 再核验回执，遇到 false、缺字段或错误类型时不把请求接受当作执行成功。
- 验证：先复现三种未确认回执均误报成功，修复后须为布尔真才通过；没有在真实窗口切换全屏；隔离 helper 全量回归 Python 755 项／1130 子用例、Swift 58 项通过。
- 明确不做：不改目标范围、不更改最小化与恢复、不增加权限。
- Tag：`task-t290-require-readback-for-fullscreen-success`

<a id="t289"></a>

### T289 恢复窗口时核对确实退出最小化或全屏状态 · 修改时间 2026-12-10 02:12:51（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-02（已有窗口恢复）
- 完成时间：2026-12-10 02:12:51（Asia/Shanghai）
- 直接前置：T288。
- 范围：恢复只针对确认为最小化或全屏的主窗口／唯一候选；同一个窗口退出原状态后才报成功，没有候选或无法确认时明确提示。
- 验证：原生夹具复现旧逻辑选择普通辅助窗口，修复后实际恢复主窗口，并在没有待恢复窗口时拒绝；本轮未人工进入 macOS 全屏；隔离 helper 全量回归 Python 754 项／1126 子用例、Swift 58 项通过。
- 明确不做：只操作项目测试夹具，不改全屏进入流程、系统权限或真实用户窗口。
- Tag：`task-t289-restore-only-confirmed-window-state`

<a id="t288"></a>

### T288 最小化时不要误选列表里排在第一位的辅助窗口 · 修改时间 2026-12-10 02:11:30（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-02（已有窗口最小化）
- 完成时间：2026-12-10 02:11:30（Asia/Shanghai）
- 直接前置：T287。
- 范围：最小化优先选已确认、可最小化的主窗口；没有合格主窗口时仅允许唯一合格项，并在原对象上读回最小化状态。
- 验证：真实原生测试夹具复现旧路径操作排首位的辅助窗口；新路径仅最小化主窗口，辅助窗口保持不变；隔离 helper 全量回归 Python 753 项／1126 子用例、Swift 58 项通过。
- 明确不做：只使用项目测试窗口，不改变全屏、恢复策略和权限。
- Tag：`task-t288-minimize-confirmed-main-window`

<a id="t287"></a>

### T287 最大化窗口后复核实际边界 · 修改时间 2026-12-10 02:10:12（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-02（已有窗口最大化）
- 完成时间：2026-12-10 02:10:12（Asia/Shanghai）
- 直接前置：T286。
- 范围：最大化复用实际窗口边界校验和失败回退；允许原有正常标题栏留白，不把明显偏移和越出可用区算作成功。
- 验证：原生受限夹具复现超出边界仍报成功；校验后大留白被拒并复原，正常标题栏留白仍能放大。开发中曾过严要求填满，调整后定向两项与全量通过；隔离 helper 全量回归 Python 752 项／1126 子用例、Swift 58 项通过。
- 明确不做：不改变全屏或最小化行为，不操作用户实际窗口，不更改权限。
- Tag：`task-t287-verify-maximized-window-bounds`

<a id="t286"></a>

### T286 窗口撤销结果不明时不自动重复移动 · 修改时间 2026-12-10 01:59:25（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-03、FR-AGENT-02（现有撤销）
- 完成时间：2026-12-10 01:59:25（Asia/Shanghai）
- 直接前置：T285。
- 范围：窗口恢复无论是回执中断还是读回不符，都不会自动发送第二次窗口移动；保留已完成部分，提示检查目标，再由用户主动决定是否续撤销。音量、外观重试策略不变。
- 验证：两类替身验证窗口只写一次，已恢复的音量不重做；首轮全量一条旧断言仍预期自动重试，改为明确验证第二次用户指令只做未完成项后全量通过；隔离 helper 全量回归 Python 750 项／1126 子用例、Swift 58 项通过。
- 明确不做：无真实窗口写入，不改操作权限、T92 或用户设置。
- Tag：`task-t286-do-not-repeat-unconfirmed-window-undo`

<a id="t285"></a>

### T285 窗口撤销目标尺寸不可达时保留撤销前的布局 · 修改时间 2026-12-10 01:57:32（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-03、FR-APP-03（现有窗口撤销）
- 完成时间：2026-12-10 01:57:32（Asia/Shanghai）
- 直接前置：T284。
- 范围：仅有原窗口身份的撤销路径要求恢复结果精确读回，并在目标位置或大小不可达时尽量回到撤销前的窗口几何，实际读回区分已恢复与无法确认。
- 验证：项目原生夹具复现尺寸低于最小值时原路径仍报成功，修复后拒绝并保留撤销前坐标尺寸，正确目标仍可还原；隔离 helper 全量回归 Python 749 项／1124 子用例、Swift 58 项通过。
- 明确不做：不动用户真实应用、不改通用布局和四宫格、不更改权限。
- Tag：`task-t285-keep-current-frame-on-failed-window-undo`

<a id="t284"></a>

### T284 核对半屏或居中调整失败后是否留下半完成窗口 · 修改时间 2026-12-10 01:55:32（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-02（现有窗口布局）
- 完成时间：2026-12-10 01:55:32（Asia/Shanghai）
- 直接前置：T283。
- 范围：普通分屏、三栏和居中复用既有实际窗口范围的复核及回退。窗口无法放入时不报成功，消息明确区分已恢复与未能确认恢复；四宫格容差保持不变。
- 验证：真实测试窗口最小宽度超过半屏，旧代码仍成功；修复后拒绝并读回原坐标尺寸。用户提示两类回退结果的定向回归通过；隔离 helper 全量回归 Python 748 项／1124 子用例、Swift 58 项通过。
- 明确不做：只动项目 AX 测试窗口，不更改既有四宫格容差、系统权限或用户真实桌面。
- Tag：`task-t284-verify-non-grid-window-placement`

<a id="t283"></a>

### T283 核对窗口撤销是否会把还原动作交给同 App 的另一个窗口 · 修改时间 2026-12-10 01:53:43（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-03、FR-APP-03（现有可逆窗口动作）
- 完成时间：2026-12-10 01:53:43（Asia/Shanghai）
- 直接前置：T282。
- 范围：由实际调整窗口的同一次原生调用记录变更前位置及唯一窗口编号；撤销时无法验证原窗口就不移动，恢复结果直接复核同一窗口。最小化等没有可靠几何逆操作的步骤不伪造撤销记录。
- 验证：复现缺编号仍写入；通过带辅助窗的原生夹具验证记录主窗口、错编号不改动、正确编号可还原。首轮全量夹具就绪有竞态，修正等待后定向连续六次和全量通过；隔离 helper 全量回归 Python 746 项／1122 子用例、Swift 58 项通过。
- 明确不做：只操作项目 AX 测试窗口，不写用户应用，不请求权限、不更改 T92。
- Tag：`task-t283-bind-window-undo-to-original-window`

<a id="t282"></a>

### T282 截图保存时不覆盖刚出现的同名文件 · 修改时间 2026-12-10 01:46:52（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-06（现有截图保存能力）；数据完整性
- 完成时间：2026-12-10 01:46:52（Asia/Shanghai）
- 直接前置：T281。
- 范围：保存以不覆盖的原子操作发布完整图片；同名目标刚出现时保留它，改用后续编号。
- 验证：定向回归模拟在发布瞬间创建同名文件，原实现把它覆盖，修复后原始字节保留并生成 -2 文件；隔离 helper 全量回归 Python 743 项／1120 子用例、Swift 58 项通过。
- 明确不做：只写测试临时目录；不变更保存权限或目录，不增加跨卷存储能力。
- Tag：`task-t282-save-screenshot-without-clobbering`

<a id="t281"></a>

### T281 跨 App 读取完成后复核，避免把不安全的来源记为完成 · 修改时间 2026-12-10 01:45:52（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-02、FR-RISK-05（现有跨 App 流程）
- 完成时间：2026-12-10 01:45:52（Asia/Shanghai）
- 直接前置：T280。
- 范围：跨 App 读取选区或 OCR 后，在记录、暂存或显示来源前复核会话；安全状态已变化时丢弃结果并沿用静默暂停。
- 验证：复现两个业务路径会把选区标为已读或显示窗口标题；修复后计划不记录来源，也不传递正文、未调用云端；隔离 helper 全量回归 Python 742 项／1120 子用例、Swift 58 项通过。
- 明确不做：使用合成测试数据，不读真实选区或屏幕，不更改锁态检测。
- Tag：`task-t281-discard-unsafe-cross-app-source`

<a id="t280"></a>

### T280 窗口已切换时在原生捕获前停止 · 修改时间 2026-12-10 01:44:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-CTX-02、FR-CTX-05（现有当前窗口能力）
- 完成时间：2026-12-10 01:44:45（Asia/Shanghai）
- 直接前置：T279。
- 范围：窗口截图和 OCR 携带提示时的进程及窗口编号；原生端在捕获之前验证仍是这个前台窗口，旧 helper 不认识新命令时也不会回退抓图。保留返回后窗口匹配保护。
- 验证：测试窗口实测旧代码忽略身份；新入口在身份不一致时两条路径均未生成图片，身份一致时成功。首轮定向有旧夹具缺身份，补齐后定向与全量通过；隔离 helper 全量回归 Python 741 项／1118 子用例、Swift 58 项通过。
- 明确不做：只捕获项目测试窗口，不读真实用户窗口、不申请新权限、不调整范围。
- Tag：`task-t280-bind-native-capture-to-announced-window`

<a id="t279"></a>

### T279 核对窗口截图或 OCR 的实际来源是否与提示一致 · 修改时间 2026-12-10 01:39:29（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-CTX-02、FR-CTX-05（现有当前窗口能力）
- 完成时间：2026-12-10 01:39:29（Asia/Shanghai）
- 直接前置：T278。
- 范围：复制、保存窗口截图或交出 OCR 文本前，对比先前告知窗口与实际捕获窗口的进程和窗口 ID；不一致或缺身份就清除临时结果、提示回目标窗口。
- 验证：复现不同进程、不同窗口及缺少 ID 的六个替身用例仍发布；修复后均拦截。首轮全量有一条空 OCR 模拟缺身份，补成真实协议后全量通过；隔离 helper 全量回归 Python 739 项／1114 子用例、Swift 58 项通过。
- 明确不做：不截图真实用户窗口，不宣称阻止了不一致窗口的本地临时捕获，不调整截图授权。
- Tag：`task-t279-verify-announced-screen-capture-identity`

<a id="t278"></a>

### T278 屏幕文字提取完成后先复核再呈现 · 修改时间 2026-12-10 01:37:36（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-CTX-05、FR-RISK-05（现有 OCR 文字提取能力）
- 完成时间：2026-12-10 01:37:36（Asia/Shanghai）
- 直接前置：T277。
- 范围：单步和计划均在 OCR 完成后复核安全；会话变为不安全时，屏幕文字不进入回复、播报或步骤结果，后续计划不运行。
- 验证：先复现 OCR 原文经两条路由出现在输出；修复后屏幕原文不出现在输出或上一条回复并且不播报，后续状态动作未执行；隔离 helper 全量回归 Python 738 项／1108 子用例、Swift 58 项通过。
- 明确不做：使用合成屏幕文字，不读真实窗口、不联网、不修改 T92。
- Tag：`task-t278-guard-ocr-result-before-presentation`

<a id="t277"></a>

### T277 截图完成后先复核会话，再复制或保存 · 修改时间 2026-12-10 01:36:39（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-06、FR-RISK-05（现有截图能力）
- 完成时间：2026-12-10 01:36:39（Asia/Shanghai）
- 直接前置：T276。
- 范围：单步与计划共用截图结果发布前的安全复核；发现会话不安全时丢弃临时图，不复制、不另存、不播报，计划不继续。
- 验证：真实业务路由分别复现直接截图复制、计划内截图保存仍执行；修复后目的地不变、后续计划未执行、临时文件清除；隔离 helper 全量回归 Python 737 项／1106 子用例、Swift 58 项通过。
- 明确不做：使用临时测试图，不截真实页面、不改剪贴板或用户文件，不改变 T92 信号。
- Tag：`task-t277-recheck-safety-before-screenshot-publication`

<a id="t276"></a>

### T276 跨 App 读不到选区时先复核，再决定是否读取窗口 · 修改时间 2026-12-10 01:35:21（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-AGENT-02（现有跨 App 流程）
- 完成时间：2026-12-10 01:35:21（Asia/Shanghai）
- 直接前置：T275。
- 范围：跨 App 读取空选区后，尝试从当前窗口 OCR 之前复核已有会话状态；锁屏、锁态不明或安全输入都直接暂停，不读取窗口、不上云、不播报。
- 验证：三种状态的业务路由回归先复现仍调用 OCR；修复后零调用，正常空选区回退和搬运定向用例仍通过；隔离 helper 全量回归 Python 736 项／1104 子用例、Swift 58 项通过。
- 明确不做：不做真实 OCR、语音、联网或锁屏，不改回退策略和 T92 来源。
- Tag：`task-t276-recheck-safety-before-cross-app-ocr`

<a id="t275"></a>

### T275 在选中文本交给改写服务前复核会话状态 · 修改时间 2026-12-10 01:34:19（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03、FR-RISK-05（现有改写授权范围）
- 完成时间：2026-12-10 01:34:19（Asia/Shanghai）
- 直接前置：T274。
- 范围：改写读取选区后先核对既有会话安全，锁屏、锁态未知或安全输入时不构造待上云的选区、不发送、不改原文且不播报。
- 验证：真实路由的本地替身复现三种变更仍调用云端入口，修复后调用数为零，原有改写返回后的安全回归仍通过；隔离 helper 全量回归 Python 735 项／1101 子用例、Swift 58 项通过。
- 明确不做：不读取真实选区、不发送网络、不改 T92 信号。
- Tag：`task-t275-recheck-session-before-rewrite-dispatch`

<a id="t274"></a>

### T274 缩短云端问答同意复核与实际发送之间的间隔 · 修改时间 2026-12-10 01:33:18（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03（草案上云同意）／FR-PRIV-04（冻结版上云同意）
- 完成时间：2026-12-10 01:33:18（Asia/Shanghai）
- 直接前置：T273。
- 范围：脱敏、编码和请求准备后、交给网络前再次核对云端同意；本地统计仅在尝试网络请求后记账。
- 验证：复现准备中撤回仍进入网络替身；修复后不调用网络、不记上云，普通请求的统计回归通过；隔离 helper 全量回归 Python 734 项／1098 子用例、Swift 58 项通过。
- 明确不做：不使用真实请求、不改真实用户设置，不承诺撤回已发请求。
- Tag：`task-t274-recheck-consent-before-dispatch`

<a id="t273"></a>

### T273 关闭云端问答时不把本地拒绝记为供应商故障 · 修改时间 2026-12-10 01:25:58（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03（草案上云同意）／FR-PRIV-04（冻结版上云同意）
- 完成时间：2026-12-10 01:25:58（Asia/Shanghai）
- 直接前置：T272。
- 范围：普通问答和携带上下文的请求继续受本机同意控制；没获同意时仍拒绝联网，但不把本机拒绝计为服务故障。真实请求失败的临时熔断保留。
- 验证：两条路由均复现未同意后短时间不能恢复；修复后未同意不开网络，重新同意后仿真请求立即可发，真实网络故障分支仍熔断；隔离 helper 完整回归 Python 733 项／1098 子用例、Swift 58 项通过。
- 明确不做：使用模拟请求，不改变现有或默认同意状态，不接入供应商。
- Tag：`task-t273-consent-denial-does-not-trip-circuit`

<a id="t272"></a>

### T272 防止跨 App 写入时沿用已失效的前台焦点 · 修改时间 2026-12-10 01:25:04（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-02、FR-TXT-07（既有授权范围）
- 完成时间：2026-12-10 01:25:04（Asia/Shanghai）
- 直接前置：T271。
- 范围：原生插入前重新确认目标仍在前台、控件未换且仍是同一空光标，变化时提示未写入。
- 验证：在两个本地 AX 测试控件中先复现旧目标退至后台仍能写入，修复后拒绝且原文完整；隔离 helper 三个插入回归全部通过；隔离 helper 完整回归 Python 732 项／1096 子用例、Swift 58 项通过。
- 明确不做：不写真实用户数据、不改变系统权限或确认；不声称跨进程写入原子化。
- Tag：`task-t272-recheck-native-target-before-insertion`

<a id="t271"></a>

### T271 跨 App 搬运仅在确认目标已到前台时写入 · 修改时间 2026-12-10 01:23:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-02、FR-TXT-07（既有授权范围）
- 完成时间：2026-12-10 01:23:46（Asia/Shanghai）
- 直接前置：T270。
- 范围：跨 App 激活必须明确返回 active=true；仅有 PID、返回 false 或状态类型错误时，不尝试写入，也不把激活当作成功。
- 验证：回归先复现 false、缺失、非布尔状态仍触发写入；修复后三种写入次数均为零；隔离 helper 完整回归 Python 731 项／1096 子用例、Swift 58 项通过。
- 明确不做：不涉及真实用户 App 切换或权限变化。
- Tag：`task-t271-require-cross-app-frontmost-confirmation`

<a id="t270"></a>

### T270 防止跨 App 原文已含相同内容时误报写入成功 · 修改时间 2026-12-10 01:22:55（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-02、FR-TXT-07（既有授权范围）
- 完成时间：2026-12-10 01:22:55（Asia/Shanghai）
- 直接前置：T269。
- 范围：由原生 helper 用写入前同一控件的完整文本和光标构造预期结果，写后精确匹配才确认成功。验证信号缺失或失败时不重写。
- 验证：确定性回归先复现已有相同文字仍误报成功；隔离 AX 控件验证两次插入相同文本都真实产生新增，并确认结果不完整时失败；隔离 helper 完整回归 Python 730 项／1093 子用例、Swift 58 项通过。
- 明确不做：不写真实用户文档，不新增 App，不重建已归档自用包。
- Tag：`task-t270-verify-exact-cross-app-insertion`

<a id="t269"></a>

### T269 防止跨 App 插入悄悄替换目标中已选的原文 · 修改时间 2026-12-10 01:21:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TXT-07、FR-AGENT-02（既有授权范围）
- 完成时间：2026-12-10 01:21:47（Asia/Shanghai）
- 直接前置：T268。
- 范围：跨 App 搬运使用仅插入写法；macOS 辅助程序只有在确认目标有可验证的空选区时才写入，已有选区时保留原文并提示先放好光标。旧 helper 不认识独立插入命令，不会退回覆写。
- 验证：用隔离原生 AX 测试控件验证：选区非空时拒绝且原文未变，只有光标时成功插入并保留原文；跨 App 定向测试通过；隔离 helper 完整回归 Python 730 项／1093 子用例、Swift 58 项通过。
- 明确不做：仅使用测试控件，不操作真实用户文档、不替换自用包。
- Tag：`task-t269-insert-only-cross-app-text`

<a id="t268"></a>

### T268 核对跨 App 激活结束到文本写入之间的安全门禁 · 修改时间 2026-12-10 01:20:02（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-05、FR-AGENT-02（既有授权范围）
- 完成时间：2026-12-10 01:20:02（Asia/Shanghai）
- 直接前置：T267。
- 范围：目标 App 激活后、向它写入前复核会话状态；锁屏、锁态不明或安全输入时以已有的安全暂停结果终止已确认的搬运，不读回、不播报。
- 验证：真实业务路由的确定性回归先复现三种状态仍发起写入；修复后写入与回读次数为零；隔离 helper 完整回归 Python 728 项／1093 子用例、Swift 58 项通过。
- 明确不做：不进行真实 App 写入，不修改 T92 信号或现行确认权限。
- Tag：`task-t268-recheck-safety-after-app-activation`

<a id="t267"></a>

### T267 防止跨 App 搬运写入后因校验失败而重复写入 · 修改时间 2026-12-10 01:19:04（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-02、FR-TXT-07（既有授权范围）
- 完成时间：2026-12-10 01:19:04（Asia/Shanghai）
- 直接前置：T266。
- 范围：开始写入后即使回执异常、回读异常或不符也不重复写；提示检查目标 App。写入前激活失败仍按原规则区分可恢复错误。
- 验证：计划级回归复现三类失败均调用写入两次，修复后只尝试一次并保留已完成步骤；隔离 helper 完整回归 Python 727 项／1090 子用例、Swift 58 项通过。
- 明确不做：不用真实 App、帐号或云端测试，不改变外发权限。
- Tag：`task-t267-no-repeat-uncertain-app-write`

<a id="t266"></a>

### T266 核对选中文本改写完成后写回前的既有安全门禁 · 修改时间 2026-12-10 01:17:57（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TXT-07、FR-RISK-05（既有授权范围）
- 完成时间：2026-12-10 01:17:57（Asia/Shanghai）
- 直接前置：T265。
- 范围：选中文本改写结果返回后，复查会话安全再重新读取目标控件；锁屏、锁态不明或安全输入时不再读取、不写回、不播报，不覆盖此前的撤销记录。
- 验证：复现改写期间状态变动仍发起写入；修复后三种状态均未二次读取或写入；隔离 helper 完整回归 Python 726 项／1087 子用例、Swift 58 项通过。
- 明确不做：不使用真实文本控件、云请求或系统锁屏；不更改 T92 信号。
- Tag：`task-t266-recheck-safety-after-rewrite`

<a id="t265"></a>

### T265 核对屏幕读取完成后的既有安全与上云门禁 · 修改时间 2026-12-10 01:16:44（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04、FR-RISK-05（既有授权范围）
- 完成时间：2026-12-10 01:16:44（Asia/Shanghai）
- 直接前置：T264。
- 范围：OCR 完成后、构造云端上下文前复查已有安全状态；锁屏、安全输入或未知时丢弃 OCR 结果，不发请求、不朗读。云端同意仍由既有请求入口核验。
- 验证：先复现三种状态变更仍调用上云入口；修复后均未调用，并验证 OCR 中撤回同意不会打开网络连接。隔离 helper 完整回归 Python 725 项／1084 子用例、Swift 58 项通过。
- 明确不做：未读取真实屏幕、发送真实云请求、改权限或更换 T92 锁态信号。
- Tag：`task-t265-recheck-safety-after-ocr`

<a id="t264"></a>

### T264 多步骤撤销期间继续执行原有安全检查 · 修改时间 2026-12-10 01:01:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-03、FR-RISK-05
- 完成时间：2026-12-10 01:01:26（Asia/Shanghai）
- 直接前置：T258、T263。
- 范围：每个撤销步骤和重试前读取已有安全状态。锁定、安全输入或未知时停止，不播报或暴露撤销按钮，已确认恢复的快照不会重做。
- 验证：第一步成功后注入锁态未知，第二步未执行、不播报且只留下未恢复快照；隔离 helper 完整回归 Python 723 项／1081 子用例、Swift 58 项通过。
- 明确不做：不改变 T92 锁态检测和恢复，不真的锁屏或写系统。
- Tag：`task-t264-recheck-safety-before-undo`

<a id="t263"></a>

### T263 锁屏不在末步时整条计划不执行 · 修改时间 2026-12-10 00:59:57（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-02、FR-RISK-02
- 完成时间：2026-12-10 00:59:57（Asia/Shanghai）
- 直接前置：T262。
- 范围：预览和实际启动共用锁屏末步校验，启动前归一风险；锁屏夹在中间时不执行任何步。未改变锁屏状态来源、解锁或确认规则。
- 验证：复现原实现先执行第一步的回归，修复后调用数为零；完整回归 Python 722 项／1081 子用例、Swift 58 项通过。
- Tag：`task-t263-preflight-lock-last-rule`

<a id="t262"></a>

### T262 核对已识别但未接入的步骤是否在开跑前被拦截 · 修改时间 2026-12-10 00:58:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-02、FR-RISK-07
- 完成时间：2026-12-10 00:58:47（Asia/Shanghai）
- 直接前置：T261。
- 范围：普通多步计划借助实际执行器注册能力预检；已识别但未支持的步骤会在任何动作发出前提示。预览、终端和菜单栏共用判定，不添加未授权执行。
- 验证：模拟「静音，退出备忘录」的预览和两种执行入口均阻断前序动作；完整回归 Python 721 项／1081 子用例、Swift 58 项通过。
- Tag：`task-t262-preflight-supported-plan-actions`

<a id="t261"></a>

### T261 不再静默跳过多步计划中未识别的步骤 · 修改时间 2026-12-10 00:57:07（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-01、FR-AGENT-02
- 完成时间：2026-12-10 00:57:07（Asia/Shanghai）
- 直接前置：T260。
- 范围：对于已有多步候选的指令，任何未识别段落都阻止启动计划，提示该段编号并请重说；明确完整的命令顺序不变。
- 验证：预览和主链路均复现并修复静默漏步；完整回归 Python 719 项／1079 子用例、Swift 58 项通过。
- Tag：`task-t261-guard-unrecognized-plan-parts`

<a id="t260"></a>

### T260 拒绝未指定目标的多步数值调节 · 修改时间 2026-12-10 00:55:52（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-01、FR-AGENT-02
- 完成时间：2026-12-10 00:55:52（Asia/Shanghai）
- 直接前置：T254、T259。
- 范围：「调大 5%」等数值表达未指明音量时，拒绝整条多步计划并提示段落，不执行其它步骤；明确指定音量的多步计划仍保持原顺序。
- 验证：计划预览与主链路两条回归先红后绿；整条不进执行器、不进入云端。完整回归 Python 717 项／1079 子用例、Swift 58 项通过。
- Tag：`task-t260-reject-ambiguous-volume-plans`

<a id="t259"></a>

### T259 执行单独说出的明确相对音量步长 · 修改时间 2026-12-10 00:54:44（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-01
- 完成时间：2026-12-10 00:54:44（Asia/Shanghai）
- 直接前置：T254、T258。
- 范围：直接使用已识别的明确方向和步长，执行「音量调小 5%」等单步请求；未指明音量的短句只提示，不执行；默认步长和锁屏门禁未改。
- 验证：真实路由加替身覆盖明确减量、上限、模糊请求不写；完整回归 Python 715 项／1079 子用例、Swift 58 项通过。未读写真实音量。
- Tag：`task-t259-execute-explicit-relative-volume`

<a id="t258"></a>

### T258 部分撤销失败后只重试剩余动作 · 修改时间 2026-12-10 00:53:12（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-03
- 完成时间：2026-12-10 00:53:12（Asia/Shanghai）
- 直接前置：T257。
- 范围：逆序撤销若前几步已确认恢复、后续失败，显式再发起撤销时只保留剩余快照；保留原重试上限，不自动重放。
- 验证：三步计划模拟中途失败，回归证实第二次不再恢复已成功的音量步骤；完整回归 Python 713 项／1077 子用例、Swift 58 项通过。
- Tag：`task-t258-resume-only-unrestored-undo`

<a id="t257"></a>

### T257 不允许新编排撤销上一个计划的动作 · 修改时间 2026-12-10 00:52:06（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-03
- 完成时间：2026-12-10 00:52:06（Asia/Shanghai）
- 直接前置：T256。
- 范围：当前编排没有本次的可撤销快照时清除上一计划的记录，同时关闭 HUD 的旧撤销按钮；当前已验证的可逆步骤仍保留。
- 验证：引擎和 Swift 各一条专项红转绿；完整回归 Python 712 项／1077 子用例、Swift 58 项通过；未执行真实系统写入。
- Tag：`task-t257-scope-undo-to-current-plan`

<a id="t256"></a>

### T256 补齐外观步骤的可验证撤销 · 修改时间 2026-12-10 00:50:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-03、FR-SYS-08
- 完成时间：2026-12-10 00:50:47（Asia/Shanghai）
- 直接前置：T255。
- 范围：只有实际改变且读回一致的编排外观步骤才保存同一次操作读取的原模式。撤销复用现有外观权限和读回，与其他快照逆序执行；未验证结果不能回滚。
- 验证：覆盖保存原值、未修改/读回失败不保存、逆序撤销、失败停止；隔离 helper 完整回归 Python 711 项／1077 子用例、Swift 57 项通过。未改变真实外观或权限。
- Tag：`task-t256-undo-verified-appearance`

<a id="t255"></a>

### T255 让编排复用已有深浅外观执行器 · 修改时间 2026-12-10 00:42:44（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-08、FR-AGENT-02
- 完成时间：2026-12-10 00:42:44（Asia/Shanghai）
- 直接前置：T254。
- 范围：多步计划中的深色、浅色和切换外观复用现有单步调用及读回；权限错误或读回不符不报告成功。撤销留 T256。
- 验证：模拟外观读回一致／不一致的回归先红后绿；完整回归 Python 708 项／1074 子用例、Swift 57 项通过。未真的改变外观或权限。
- Tag：`task-t255-orchestrate-system-appearance`

<a id="t254"></a>

### T254 执行并验证编排的相对音量步骤 · 修改时间 2026-12-10 00:41:35（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-01、FR-AGENT-02
- 完成时间：2026-12-10 00:41:35（Asia/Shanghai）
- 直接前置：T253。
- 范围：从当前音量和已解析步长计算目标，复用已授权设定入口并读回校验；边界上不重复写，读回不符不继续编排。
- 验证：覆盖减 5、接近 100 上限、读回不符、到达边界不写；完整回归 Python 707 项／1072 子用例、Swift 57 项通过。未改变真实音量。
- Tag：`task-t254-apply-relative-volume-steps`

<a id="t253"></a>

### T253 核对 S1 一句话多动作可重复覆盖 · 修改时间 2026-12-10 00:40:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-01、FR-AGENT-02（S1 可自动验证部分）
- 完成时间：2026-12-10 00:40:16（Asia/Shanghai）
- 直接前置：T252、T241、T250。
- 范围：复现绝对音量步骤仅凭写入回执即继续静音；编排的绝对音量与静音现在要求读回匹配，不能确认就停止后续步骤并报告。
- 验证：模拟三步中的中间步骤读回仍为原值，修复后没有执行第三步且不进云；隔离 helper 完整回归 Python 705 项／1069 子用例、Swift 57 项通过。
- 明确不做：不操作实际麦克风或系统音量；不填 F-08，不据此认定真人 S1。
- Tag：`task-t253-verify-orchestrated-audio-state`

<a id="t252"></a>

### T252 为终版残余清单增加可重复的引用检查 · 修改时间 2026-12-10 00:38:36（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（终版推进文档检查）
- 完成时间：2026-12-10 00:38:36（Asia/Shanghai）
- 直接前置：T251。
- 范围：校验残余清单中的任务链接和冻结编号，明确报告缺失引用，既可单独运行也进入自动回归。
- 明确不做：不把关键词或链接正确性等同于真实验收，不改冻结基线或权限。
- 验证：坏链接与坏编号的确定性样例、当前清单的实际检查均通过；完整回归 Python 704 项／1069 子用例、Swift 57 项通过。
- Tag：`task-t252-check-release-gap-references`

<a id="t251"></a>

### T251 校正终版缺口清单的验收漂移 · 修改时间 2026-12-10 00:37:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（终版推进清单核对）
- 完成时间：2026-12-10 00:37:16（Asia/Shanghai）
- 直接前置：T250。
- 范围：校正 S2 双 App 布局和 S9 离线回退的缺口；移除已现场通过的隐私仪表盘残余条目；让 ASR 和快路径数据指回统一证据。T92 仍暂缓、仍是发布门槛。
- 验证：任务链接在台账中可定位，已过时条目消除；USS 文档、等待清单与 Git diff 检查通过。本轮仅改文档，无需重跑完整程序回归。
- Tag：`task-t251-refresh-final-release-gaps`

<a id="t250"></a>

### T250 明确标记编排终止后的剩余步骤 · 修改时间 2026-12-10 00:36:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-03、FR-UI-04
- 完成时间：2026-12-10 00:36:27（Asia/Shanghai）
- 直接前置：T249；不依赖 T92。
- 范围：编排普通取消、失败或明确超时时，通知 HUD 标记未开始的动作；保留已有执行结果和撤销入口。忽略与当前确认令牌不符的过期停止通知。
- 明确不做：不改锁屏、编排执行、超时阈值或授权策略。
- 验证：Python 和 Swift 红转绿；隔离严格 helper 完整回归 Python 702 项／1069 子用例、Swift 57 项通过。
- Tag：`task-t250-mark-stopped-plan-actions`

<a id="t249"></a>

### T249 使用引擎会话信息保持继续确认时的 HUD 历史 · 修改时间 2026-12-10 00:34:50（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-03、FR-UI-04
- 完成时间：2026-12-10 00:34:50（Asia/Shanghai）
- 直接前置：T246；不依赖 T92。
- 范围：引擎的 `continues_plan` 区分新回合与正在继续的计划，录音开始和选择澄清项时保留当前计划的已完成步骤；缺字段保留旧协议规则。
- 明确不做：不改变确认、权限、安全判定；不调用真人麦克风、系统或云端。
- 验证：Swift 和 Python 两个新增回归先红后绿；隔离严格 helper 完整回归 Python 701 项／1069 子用例、Swift 56 项通过。
- Tag：`task-t249-preserve-active-plan-context`

<a id="t248"></a>

### T248 汇总本地回合阶段耗时 · 修改时间 2026-12-10 00:26:49（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T61 可观测子项）
- 完成时间：2026-12-10 00:26:49（Asia/Shanghai）
- 直接前置：T247。
- 范围：只读显式提供的本地验收 NDJSON，按阶段报告样本数、缺失数、P50 和 P95，无样本为 null，不回显正文。
- 验证：三项命令行回归覆盖聚合、缺失值、无样本、非法数值和不回显；完整回归 Python 700 项／1069 子用例、Swift 55 项通过。
- Tag：`task-t248-summarize-local-turn-timing`

<a id="t247"></a>

### T247 提供无正文的本地回合阶段耗时测量 · 修改时间 2026-12-10 00:25:37（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T61 可观测子项）
- 完成时间：2026-12-10 00:25:37（Asia/Shanghai）
- 直接前置：T246。
- 范围：本地回合事件区分录音时长、真实转写耗时及最终转写至首次回复就绪；无数据时是 null，不虚填文本注入阶段。已有验收日志可记录这些数字，不新增持久化开关。
- 验证：实测路径经确定性时钟检验，ASR 250ms、回复就绪 500ms；文本注入缺失录音和转写；本地验收 NDJSON 不含正文。完整回归 Python 697 项／1069 子用例、Swift 55 项通过。
- Tag：`task-t247-private-turn-stage-timing`

<a id="t246"></a>

### T246 分离新计划与旧计划的 HUD 结果 · 修改时间 2026-12-10 00:25:37（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-03、FR-AGENT-01
- 完成时间：2026-12-10 00:25:37（Asia/Shanghai）
- 直接前置：T245。
- 范围：收到相同文字的新最终指令时清理上一轮计划和确认定时器；片段转写和已知的继续确认短语保留当前计划结果。
- 验证：同一命令串结果与 partial 清空各一条回归先红后绿；批次回归 Python 697 项／1069 子用例、Swift 55 项通过；无实际操作。
- Tag：`task-t246-separate-repeated-hud-plans`

<a id="t245"></a>

### T245 区分任务停止后的已完成与未执行步骤 · 修改时间 2026-12-10 00:21:06（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-03、FR-UI-04
- 完成时间：2026-12-10 00:21:06（Asia/Shanghai）
- 直接前置：T243；不依赖 T92 的系统检测。
- 范围：宿主明确取消队列后，HUD 将待执行和待确认标为“已取消，未执行”，保留已完成和已派发步骤的真实状态。
- 明确不做：不修改门禁或系统动作，不声称能撤回已派发操作。
- 验证：合成暂停事件复现旧 HUD 留下待确认状态，修复后待执行标为取消且保留成功和运行中步骤。完整回归 Python 695 项／1069 子用例、Swift 53 项通过。
- Tag：`task-t245-mark-unstarted-hud-actions-cancelled`

<a id="t244"></a>

### T244 终端无效参数不得误开启录音 · 修改时间 2026-12-10 00:19:55（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T61 的终端测试入口防误用；不改变语音权限）
- 完成时间：2026-12-10 00:19:55（Asia/Shanghai）
- 直接前置：T241。
- 范围：操作前校验单一 CLI 模式；拼错、缺值、空值或组合模式立即报错。只有无参数进入录音；新增只读帮助。
- 验证：7 种错误参数下均未启动实际入口，帮助与既有分类输出通过；批次完整回归 Python 695 项／1069 子用例、Swift 52 项通过。
- Tag：`task-t244-validate-cli-mode-before-action`

<a id="t243"></a>

### T243 拒绝过期通知污染新确认卡片 · 修改时间 2026-12-10 00:19:55（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-04、FR-RISK-03
- 完成时间：2026-12-10 00:19:55（Asia/Shanghai）
- 直接前置：T91、T242；不依赖 T92。
- 范围：旧确认的取消或超时到达时，不能按重复步号更新新的确认卡片或错误栏；与确认相关的取消动作结果随协议携带原一次性令牌，不写入验收日志。
- 验证：旧令牌复现红转绿、新令牌仍能正常取消；Python 验证超时及其动作结果使用同一令牌。批次完整回归 Python 695 项／1069 子用例、Swift 52 项通过。
- Tag：`task-t243-ignore-stale-confirmation-results`

<a id="t242"></a>

### T242 补齐运行时安全与麦克风提示双语显示 · 修改时间 2026-12-10 00:12:08（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-10、NFR-14（T61 / T72 的界面文案子项）
- 完成时间：2026-12-10 00:12:08（Asia/Shanghai）
- 直接前置：T72；依赖已有协议结构，不依赖 T92 解锁信号。
- 范围：HUD 和菜单栏按当前界面语言显示安全暂停、主动锁屏后重启、麦克风占用提示；锁态未知和确实锁屏分开表述。未知事件保留原消息。
- 明确不做：不改变安全、授权或录音策略；不改变 ASR/TTS 语言，不作为 T92 或真实双语布局现场证据。
- 验证：`swift test --package-path macos/DaShengApp --filter EngineSafetyNoticeTests` 覆盖 3 条自动用例，包括切换显示语言、锁态区分、旧提示清除；完整回归 Python 686 项／1069 子用例、Swift 51 项通过。未运行真人锁屏、未替换旧构建。
- Tag：`task-t242-localize-safety-notices`

<a id="t241"></a>

### T241 增加结构化多步计划只读预览 · 修改时间 2026-12-10 00:07:00（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-01（本地诊断入口，不替代 HUD 和现场验收）
- 完成时间：2026-12-10 00:07:00（Asia/Shanghai）
- 直接前置：T43、T55；不依赖 T92。
- 范围：`--preview-plan` 复用多动作和跨 App 计划生成器，显示步骤顺序、参数、风险与确认点；锁屏非末步时返回无效。
- 明确不做：不创建执行会话或确认令牌，不探测系统、不接麦克风、不调用云、不变更现有执行或授权规则。
- 验证：定向 172 项／50 子用例通过；真实终端输入「音量调到30%，锁屏」输出两步、锁屏 R3 待确认且 `executed:false`。隔离 helper 完整回归 Python 686 项／1069 子用例、Swift 48 项通过。
- Tag：`task-t241-read-only-plan-preview`

<a id="t240"></a>

### T240 加入本地 ASR 标注音频评测 · 修改时间 2026-12-10 00:01:40（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-03、NFR-04、NFR-05、NFR-06（冻结版评测工具，不代替现场验收）
- 完成时间：2026-12-10 00:01:40（Asia/Shanghai）
- 直接前置：T55；属于 T61 的离线质量测量子项，不依赖 T92。
- 范围：读取显式标注的 16 kHz 单声道 Int16 WAV，用现有 Whisper small 转写；按环境输出加权字词错误率，不输出音频、原文、转写或文件名。失败组不报分。
- 明确不做：不启用麦克风、不新增语音后端、不上云、不回填 F-20。真实安静、55 dB、65 dB、中英混说的冻结指标仍待验证。
- 验证：`tests/test_local_asr_evaluation.py` 4 项通过；实际本地 Whisper 合成 WAV 冒烟 1 条、4 字、0 错、0 失败（仅工具证据）；隔离 helper 的完整回归 Python 680 项／1069 子用例、Swift 48 项。
- 用法：`./.venv/bin/python -m tools.evaluate_local_asr /路径/cases.json`；清单格式见 README。
- Tag：`task-t240-local-asr-evaluation`

<a id="t238"></a>

### T238 刷新四宫格验收后的本机自用 ZIP · 修改时间 2026-12-09 21:51:04（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（方案 B 自用分发收口）。
- 直接前置：T237、T160；打包前 HEAD `3e3fc58`，产品代码基线 `b944004`。
- 范围：从当前代码重建、验签并刷新本机 ZIP；不替换已安装的 App，不接入云端 ASR，不公证、不公开发布。旧包保留本机备份。
- 验证：重跑完整 `make test`：Python 662 项、1065 个子用例、Swift 45 项。App 验证含 PortAudio 和本地合成语音；ZIP 完整性、SHA-256、解包 App 严格签名通过，解包内容、链接及执行位与已验签输入相同（160 个文件、4 个符号链接）。安装说明一致，ZIP 未包含本机环境配置、个人历史/审计或录音。
- 产物：`.build/local-dist/DaSheng-local.zip`，大小 `464,171,574` 字节，SHA-256 `27d5b26f32194c7e2d1778869ac79bf9b8fc736b4a1bc0c4f82b39df74487767`；App 内容清单 SHA-256 `8f90a9e12e18b0d14d0f9a024d2f0529419f8df934a948c2f9ad97fba560da2b`。不代表干净 Mac 或正式版验证。
- 如何验证：`shasum -a 256 -c .build/local-dist/DaSheng-local.zip.sha256` 应返回 OK；安装见 [分发报告](../reports/distribution.md)。
- Tag：`task-t238-refresh-four-grid-local-package`。
- 完成时间：2026-12-09 21:51:04（Asia/Shanghai）。

<a id="t160"></a>

### T160 四个 App 的 2×2 现场布局验收 · 修改时间 2026-12-09 21:46:14（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-01。
- 直接前置：T159。
- 范围：现场验证四个明确、唯一 App 的直接四宫格（含未运行时自动打开）和多步“打开四个 App 后四宫格平铺”。
- 明确不做：不新增坐标点击、快捷键注入、未命名窗口支持或超过五步计划；不把自动 frame 顺序冒充真实桌面视觉通过。
- 产品裁决：沿用明确 App + 安全 AX frame 方案；现场视觉与 Automation 授权由产品负责人验收。带口音英文在早期轮次受本地 ASR 识别率阻塞；负责人后来改用全中文口令完成本机两条现场路线，不因此授权 T217。
- 本轮裁决：负责人要求现在开始验收，先以禁用云端问答的终端版和四个中文 App 名做直接语音布局。不改变 T217 授权，也不把历史阻塞记录或合成语音预检当真人通过。
- 写入路径：`docs/acceptance-prompts/T160-four-app-grid.md`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/TEST-REPORT.md`。
- 验证入口：四个 App 窗口分别落在左上、右上、左下、右下；失败停止、无密码提示和 Automation 授权结果写回本任务。
- 本轮现场：用户报告「Terminal 已放到左上格；Music 当前未运行，请先打开」。已命中本地直接布局；这是部分完成，不算四窗通过。按其要求由 T233 加上自动打开，待真人重验。
- 本轮真实桌面：T233 后口令命中，应用自动打开与回复已到执行层，但四格未对齐。只读测得主屏可用 1625×1020 点，终端和音乐 y=540（错在下排），备忘录 y=30（错在上排）；音乐 980×600 点、备忘录 868×510 点均超过当时单格宽度。Finder 只读时的窗口也非左下目标。T234 修正 AX 坐标及虚假成功，整组不得记通过。
- 本轮现场：App 名后带 ASR 顿号的口令被误拆成四个只操作前台窗口的步骤，现场摆放与「4/4」回报不符。T235 已用该原始转写修正并回归；此次不得算通过。
- 再次复测：21:22:44–21:23:47 四次均命中四宫格并记录失败。前三次依次出现 Sufferly、文本、放达，皆在整组解析时遇到不存在的目标；末次四个目标身份正确，随后实测音乐窗口仍为 980×600 点，单格约 812×510 点，访达未到目标格。T236 收窄修正有证据的名称变体，真人仍待验。
- 21:29 路由与四个 App 已识别正确；真实回复显示 Terminal 左上成功、TextEdit 右上实际位置未确认，未能确认还原，Safari／Finder 未执行。只读核对发现 TextEdit 左边已在右列，但顶部下偏、底边超出单格；T237 自动验证了相似的窗口几何约束，实际四窗仍待现场。
- 21:38 真人直接布局通过：本地 Whisper 命中 Notes 左上、TextEdit 右上、Finder 左下、Terminal 右下；21:38:49 审计为 `window.layout_multi / succeeded`。只读 AX 回读（x、y、宽、高，点）：Notes 0/30/812/510，TextEdit 812/52/586/488，Finder 0/540/812/510，Terminal 812/540/811/505。右上格边界 y=30–540，TextEdit 顶部留 22 点且底边 540，四个窗均在格内、无重叠。负责人确认偏差属正常则验收通过。
- 21:44 五步真人布局通过：本地 Whisper 识别「打开备忘录、文本编辑、访达和终端，四宫格平铺」；21:44:50–21:44:51 依次四次 `app.open` 和一次 `window.layout_multi` 始终为成功。负责人确认「通过」；只读 AX 回读（x、y、宽、高，点）：Notes 0/30/812/510、TextEdit 812/30/586/488、Finder 0/540/812/510、Terminal 812/540/811/505。四窗分别落在目标格且无重叠。只确认现有授权环境和当前四 App 组合，不外推全新授权、所有 App 或全冷启动。
- 封存阻塞记录（历史）：结果=blocked；结束时间=2026-12-09T10:56:41+08:00；证据：[record.json](../evidence/T160/20261209-103958/record.json)。
- Tag：`task-t160-four-app-grid-field-acceptance`。
- 完成时间：2026-12-09 21:46:14（Asia/Shanghai）。

<a id="t237"></a>

### T237 四宫格兼容窗口顶部留白而不允许跨格 · 修改时间 2026-12-09 21:36:35（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03。
- 直接前置：T234、T236、T160 终端失败详情。
- 根因证据：旧校验要求顶部贴格且底边不跨格；真实 TextEdit 结果提示无法验证位置。只读 AX 与 WindowServer 一致：TextEdit 在右列、距右上格顶 44 点，底边超出 22 点，这包含失败后尝试恢复的影响；不假定其首次写入的精确偏差。原生夹具复现窗口保留顶部 22 点时的同一错误。
- 修复：仅四宫格对可测量的小幅向下留白做最多一次自适应缩高，回读确认四边落在格内；大幅偏位、最小尺寸过大、跨格等仍不报成功。恢复阶段仍独立回读。
- 验证：原生夹具先红后绿，覆盖小幅顶部留白、大幅拒绝及还原、最小宽度超过格。以末次转写驱动四个独立原生测试窗口，逐一读回均在对应四格。87 项定向、8 子用例；完整 `make test` 通过 Python 662 项、1065 子用例、Swift 45 项，App 重建并验签。未由开发者移动用户实际窗口；T160 真人仍未通过。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_native_text_edit.py -k 'top_inset or wide_for_grid'` 应通过；真人见 [四宫格语音验收](acceptance-prompts/T160-four-app-grid.md)。
- Tag：`task-t237-fit-grid-window-with-top-inset`。
- 完成时间：2026-12-09 21:36:35（Asia/Shanghai）。

<a id="t236"></a>

### T236 四角口令补真实 ASR 名称变体 · 修改时间 2026-12-09 21:27:50（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03。
- 直接前置：T235、T160 复测日志。
- 修复：仅「App 放某角」布局词槽接受 `Sufferly`／「苹果浏览器」为 Safari、「放达」为访达；不把含糊的「文本」自动解释成文本编辑，不改变明确的「音乐」，不扩大其他命令的别名。
- 验证：实际转写回归先红后绿；离线合成「终端放左上角，文本编辑放右上角，苹果浏览器放左下角，访达放右下角」经本地 Whisper small 原样识别，四个 App 路径唯一。完整 `make test` 通过 Python 660 项、1065 子用例、Swift 45 项；App 重建并通过验签。未启动麦克风、未移动真实桌面窗口；T160 仍待验。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_intent_matcher.py -k named_grid_repairs` 应通过；真人见 [四宫格语音验收](acceptance-prompts/T160-four-app-grid.md)。
- Tag：`task-t236-local-grid-app-name-variants`。
- 完成时间：2026-12-09 21:27:50（Asia/Shanghai）。

<a id="t235"></a>

### T235 修复 App 名在四角口令中被多步编排丢弃 · 修改时间 2026-12-09 21:21:18（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-01。
- 直接前置：T234、T160 真人反馈。
- 根因：通用多步编排把 ASR 在 App 名后插入的顿号当成步骤分隔，忽略单独的 App 名，产生四条只操作前台窗的 `window.tile`，故逐步成功不代表四窗布局成功。
- 修复：将完整的点名四角口令交给同一条四宫格布局；按角而非说话顺序绑定 App。缺角、重复角或重复 App 提示窗口布局参数无效，不执行前台移动。仍遵守原有窗口尺寸、读回、失败停止与按需打开规则。
- 验证：原始转写和乱序口令、缺角及重复对象先红后绿；语音管线回归确认尺寸拒绝不报「4/4」。216 项定向、865 子用例通过；`make test` 通过 Python 659 项、1062 个子用例及 Swift 45 项；App 重建验签通过。未代用户移动个人窗口，T160 仍待真人视觉验收。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_intent_matcher.py tests/test_pipeline.py -k 'named_corner_assignments or asr_named_grid'` 应通过；真机步骤见 [四宫格语音验收](acceptance-prompts/T160-four-app-grid.md)。
- Tag：`task-t235-preserve-named-grid-targets`。
- 完成时间：2026-12-09 21:21:18（Asia/Shanghai）。

<a id="t234"></a>

### T234 修复布局上下颠倒及窗口超格误报 · 修改时间 2026-12-09 21:13:06（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-APP-02。
- 直接前置：T233、T160 真实布局反馈。
- 根因：AX 坐标原点在左上，但上下分屏和四宫格把较大的 y 当成上方；App 也可能接受尺寸写入却限制窗口最小尺寸，旧实现未检查读回就报已摆放。
- 修复：统一向下递增的 y；四宫格先缩放并复核单格容量，随后移动并检查实际 frame，允许终端格内小幅取整但不允许明显越界。尺寸不符或位置未确认时尝试恢复该窗口并回读，不报成功、不继续盲移；补明确的「文本编辑」本地名称。
- 验证：原生夹具修复前复现上下对调、宽窗假成功；修复后四格坐标与轴向断言通过，最小窗口超格拒绝并恢复。120 项定向、814 子用例通过；完整 `make test` 通过 Python 656 项、1057 个子用例、Swift 45 项。App 重建、严格验签通过。只读现场确认后未由开发者移动用户真实窗口；T160 需用可容纳的窗口重试。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_native_text_edit.py tests/test_window_layout.py` 应通过；真人见 [四宫格验收](acceptance-prompts/T160-four-app-grid.md)。
- Tag：`task-t234-grid-geometry-readback`。
- 完成时间：2026-12-09 21:13:06（Asia/Shanghai）。

<a id="t233"></a>

### T233 四宫格自动打开口令中未运行的 App · 修改时间 2026-12-09 21:04:50（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-01。
- 直接前置：T159、T232、T160 真人反馈及明确授权。
- 修复：四宫格先确认四个名称各自解析到不同 App；遇未运行或无可用窗口时，用现有打开路径调用一次，限时等待 App 与窗口，再用已绑定 PID 放到相应格位。权限拒绝／实际写入失败不重试、不误报为未运行；保留已摆放结果。两／三 App 的既有规则不变，不启用云端。
- 验证：修复前复现未运行分支终止；回归覆盖冷启动成功、窗口延迟、有进程但无窗口、超时、重复／缺失、权限拒绝及两窗不自动打开。178 项定向测试与 54 子用例通过；完整 `make test` 通过 Python 653 项、1057 个子用例，Swift 45 项。新版 App 已重建并通过严格验签；真实四窗仍待 T160 复验，未代用户启动音乐。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_window_layout.py` 应无失败；[本机语音复测步骤](acceptance-prompts/T160-four-app-grid.md)。
- Tag：`task-t233-grid-launch-closed-apps`。
- 完成时间：2026-12-09 21:04:50（Asia/Shanghai）。

<a id="t232"></a>

### T232 修复四宫格口令的顿号停顿 · 修改时间 2026-12-09 20:58:15（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-NLU-04。
- 直接前置：T159、T160 本轮语音预检。
- 根因：实际本地 Whisper small 会把合成中文四分句的停顿转成「、」，而 A030 直接布局只接受逗号，口令漏出四宫格。
- 修复：仅在 A030 的三个位置分隔符接受顿号，不改变顺序、名称解析、重复／问句拒绝、布局权限或五步计划。
- 验证：新增红绿回归，100 项定向测试、845 个子用例通过；本地合成语音实转写成「左上放命令行、右上放音乐、左下放访达、右下放备忘录」时，正确得到 Terminal／Music／Finder／Notes 的 `grid_2x2`，四个 App 路径均唯一。完整 `make test` 通过 Python 648 项、1055 个子用例、Swift 45 项；App 已重建验签。未移动真实窗口、未开启麦克风、未上传语音；真人直接与多步仍归 T160。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_intent_matcher.py -k local_asr_enumeration` 应通过，真人流程见 [四宫格验收](acceptance-prompts/T160-four-app-grid.md)。
- Tag：`task-t232-grid-spoken-separators`。
- 完成时间：2026-12-09 20:58:15（Asia/Shanghai）。

<a id="t231"></a>

### T231 刷新 T230 后的本机自用包 · 修改时间 2026-12-09 20:53:52（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（方案 B 当前本机自用交付包收口）。
- 直接前置：T230、T157；代码基线为 `c0e9f4d`，其后只有文档范围调整。
- 范围：把已从最新产品代码构建和验签的 App 打包，核验 ZIP、解包 App 和安装说明；不重新安装、不发布、不公证、不启用云端 ASR。
- 验证入口：`make test`、`make package-local`、`unzip -tq .build/local-dist/DaSheng-local.zip`、`shasum -a 256 -c .build/local-dist/DaSheng-local.zip.sha256`，以及对解包 App 运行 `scripts/verify_macos_app.sh`。
- 验证结果：Python 647 项、1055 个子用例、Swift 45 项通过；ZIP 完整性、SHA 清单、解包 App 严格签名、资源、PortAudio 版本及合成语音转写通过。ZIP 内外 160 个文件、4 个符号链接的内容、链接目标和执行位一致；安装说明与仓库一致，未包含配置文件或录音。
- 此轮历史产物：`.build/local-dist/DaSheng-local.zip`，大小 `464,168,057` 字节，SHA-256 `f0e17c6fa5a06bab0d0e7fcfbd4bfd20227221e1ccc79ac3c681288574df266e`；内容清单 SHA-256 `9f6c6ac57cb65ea288745d90a7afa03b3efa60bbbe810acb23eb69478a77a5cd`。仅本机自用，不等同于正式发布或干净 Mac 验收。
- Tag：`task-t231-refresh-local-package`。
- 完成时间：2026-12-09 20:53:52（Asia/Shanghai）。

<a id="t157"></a>

### T157 输入法、夜览与键盘背光现场验收 · 修改时间 2026-12-09 20:49:03（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-09。
- 直接前置：T156。
- 范围：按负责人收窄后的范围，验证中文／英文输入法及夜览开关。键盘背光排除，不计为通过。
- 明确不做：不自动创建或修改 Shortcut，不调用私有 API，不把适配器自动回归冒充真实现场状态。
- 产品裁决：键盘背光永久不开发，不列当前或正式版待开发、待验收项；历史实验适配器不是支持承诺，本次仅更新范围，不改产品代码。
- 写入路径：`docs/acceptance-prompts/T157-system-shortcuts.md`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：从实际语音入口确认输入法切换与夜览状态；失败项回写本任务。
- 夜览现场子项：T229 后，负责人按终端版语音步骤复测「打开屏幕护眼／关闭屏幕护眼」，反馈正常。此处记录真人现场反馈；不把菜单栏常驻配置记为已验。
- 输入法现场子项：负责人确认菜单栏 App 按语音切换正常。2026-12-09 20:39–20:40（Asia/Shanghai）本机历史有两次切到英文、两次切到中文，均明确来自系统原生路径，和四条本地动作记录对应；未记录文稿内容。不把拼音、五笔、无目标循环或常驻配置记作真人实测。
- 范围差异：原冻结版 FR-SYS-09 的背光子项仍未实现为受支持能力，不篡改冻结基线；见 [发布门槛](RELEASE-GATE.md)。
- Tag：`task-t157-extended-system-field-acceptance`（仅收窄后范围）。
- 完成时间：2026-12-09 20:49:03（Asia/Shanghai）。

<a id="t230"></a>

### T230 接入可选的公开原生输入法 · 修改时间 2026-12-09 20:37:21（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-09（输入法子项）。
- 直接前置：T156、T157、[公开接口探针](../reports/t157-input-source-probe.md)及负责人授权。
- 范围：显式开启 `DASHENG_NATIVE_INPUT_SOURCE=1` 且没有配置输入法快捷指令时，接受中文／英文／拼音／五笔的明确目标；只选择已启用、可选、唯一匹配的源。已有快捷指令仍优先；没有目标的循环切换保持快捷指令路径。
- 防护：使用公开 TIS 接口，不模拟按键、不写入或读取正文、无自动提权。验证前台和普通文本框焦点，拒绝安全输入；执行前复核焦点和原源，执行后读取当前源，未确认不报成功。缺失或多匹配不执行，已在目标为 no-op。
- 验证：通过 Computer Use 打开空白文稿，独立原型实切并恢复。编译后的实际 helper 再次实切，观察到目标源，重复请求为 no-op，最后恢复原源；任意目标被拒绝。完整 `make test` 通过 Python 647 项、1055 个子用例、Swift 45 项；App 已重建并通过严格验签。未代用户录音，菜单栏真人语音仍属 T157。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_system_shortcuts.py tests/test_permissions.py` 应无失败；真人按 [输入法现场步骤](acceptance-prompts/T157-system-shortcuts.md)。
- Tag：`task-t230-native-input-source`。
- 完成时间：2026-12-09 20:37:21（Asia/Shanghai）。

<a id="t229"></a>

### T229 夜览词表提示与更易辨认的中文口令 · 修改时间 2026-12-09 20:26:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-09（夜览）、FR-NLU-04（命令识别）。
- 直接前置：T228、T157 现场复验。
- 根因：T228 的已知「打开夜缆」正确命中夜览，但实际转写还有七种新误听，未覆盖则仍落到打开／退出 App。未有证据表明所有真人开关通过。
- 修复：把「打开夜览／关闭夜览」和较长的「打开屏幕护眼／关闭屏幕护眼」加入本地 Whisper 初始词表；这两条较长口令和七条现场新误听只按整句归一。保留问句、否定、口述及组合命令边界；不模糊识别、不换模型、不新增云端请求。
- 验证：新增九条路由与词表共十个修复前失败断言；修复后定向 136 项、107 个子用例通过。四条标准／较长口令经合成普通话 → 实际本地 Whisper small → 夜览开关路由，四条方向均正确。完整 `make test` 通过 Python 644 项、1055 个子用例、Swift 45 项；App 重建并通过严格验签。未用真人录音、未运行实际夜览开关；T157 仍待本人复测。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_asr_normalize.py tests/test_system_shortcuts.py tests/test_pipeline.py` 应无失败；真人步骤见 [T157](acceptance-prompts/T157-system-shortcuts.md)。
- Tag：`task-t229-night-shift-whisper-hints`。
- 完成时间：2026-12-09 20:26:47（Asia/Shanghai）。

<a id="t228"></a>

### T228 修复夜览口令误走 App 路由 · 修改时间 2026-12-09 20:21:31（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-09（夜览）、FR-NLU-04（命令识别）。
- 直接前置：T156、T157 现场报告。
- 根因：真实本地 Whisper small 将「打开夜览」听成「打开夜烂／夜缆／热烂」，触发 App 打开；「关闭夜览」听成「关闭一览」，触发退出 App 意图但未执行。
- 修复：语音命令归一化仅识别上述四条完整误听，分别转为明确开、关。保留问句、否定、口述和附带上下文的边界；不改通用 App 匹配，不模糊替换普通文本，不换模型或上云。
- 验证：新增四种错误转写的主链失败回归，修复后都只调用对应快捷指令一次，不调用 App 打开或云端；62 项定向测试、891 个子用例通过。完整 `make test` 通过 Python 643 项、1046 个子用例，Swift 45 项；App 重建和严格验签通过。未代用户录音、未运行真实夜览操作；现场复验仍属 T157。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_asr_normalize.py tests/test_system_shortcuts.py` 应无失败；真人按 [T157 夜览步骤](acceptance-prompts/T157-system-shortcuts.md)。
- Tag：`task-t228-night-shift-asr-routing`。
- 完成时间：2026-12-09 20:21:31（Asia/Shanghai）。

<a id="t154"></a>

### T154 专注模式 Shortcut 现场验收 · 修改时间 2026-12-09 20:15:20（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-05
- 直接前置：T153。
- 范围：由产品负责人提供并现场验证开启、关闭两个明确命名的 Shortcut；核对开启时分钟数作为文本输入、关闭时不传输入，以及系统专注模式视觉状态。
- 明确不做：产品运行时不自动创建或修改 Shortcut，不提供私有 Focus API，不把适配器自动回归冒充真实模式变化。
- 产品裁决：按推荐方案保留显式 Shortcut 适配器；真实设备和视觉状态由产品负责人验收。
- 写入路径：`docs/acceptance-prompts/T154-focus-shortcut.md`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：运行真实开启/关闭 Shortcut，确认菜单栏专注图标和目标模式状态变化；失败项回写本任务，不以模拟结果放行。
- 现场证据：已用 Computer Use 配置「定时开启勿扰」（分钟输入绑定到结束时间）和「关闭勿扰」（不传输入）；两条指令已在本机列表核对。产品负责人按 [终端语音步骤](acceptance-prompts/T154-focus-shortcut.md) 确认实际开启与关闭都成功。提前关闭不证明自动到期；未把结束时间、无时长开启、其他专注模式或菜单栏持久配置记作通过。
- 收口核验：专注适配器和等待清单 7 项测试、文档一致性和 Git 差异检查通过。
- Tag：`task-t154-focus-field-acceptance`。
- 完成时间：2026-12-09 20:15:20（Asia/Shanghai）。

<a id="t148"></a>

### T148 屏幕亮度公开 API 可行性核对 · 修改时间 2026-12-09 20:00:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-02
- 直接前置：无。
- 范围：核对 macOS 26.5.1 上是否有不引入私有 API 的公开亮度读写入口，并保存编译失败和工具可用性证据。
- 明确不做：不启用 DisplayServices/其他私有 API，不用 System Events 快捷键模拟冒充精确 0–100 设置，不增加未配置时的自动回退，也不把通过范围扩展到外接显示器。
- 验证结果：`CGDisplayIOServicePort` 在当前 macOS SDK 被标记为不可用；系统没有 `brightness` CLI；只有 `/usr/bin/shortcuts` 和 `/usr/bin/osascript` 可用。
- 当前结论：公开 IOKit 路径不可行；通过 Computer Use 配置 macOS 快捷指令「设置屏幕亮度」。T151 的实际适配器传入文本 `60` 成功，系统设置内建屏亮度滑块有变化，随后恢复原值；自动亮度未改。滑块位置不用于证明百分比校准。产品负责人随后按终端版步骤，以语音完成内建屏亮度调节并反馈正常。真人结果来自本人反馈；不把其他显示器、菜单栏 App 的持久配置或百分比校准记为已验。
- 证据：[公开 API 可行性记录](../evidence/T148/public-brightness-api.md)。
- 验证入口：[本机语音验证步骤](acceptance-prompts/T148-brightness-shortcut.md)；6 项定向检查、文档一致性与 Git 差异检查通过。
- Tag：`task-t148-brightness-shortcut-field-acceptance`。
- 完成时间：2026-12-09 20:00:46（Asia/Shanghai）。

<a id="t144"></a>

### T144 精确选择输入设备并安全回退到默认设备 · 修改时间 2026-12-09 19:45:44（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AUD-04
- 直接前置：T115。
- 范围：增加输入设备解析，支持 `DASHENG_INPUT_DEVICE` 精确名称选择；未配置时使用系统默认输入；名称不存在或匹配多个时明确失败，不猜测设备。终端和 App 录音路径复用同一选择函数。
- 明确不做：不热切换正在使用的录音流、不读取设备私有信息、不枚举或终止占用进程、不改变麦克风忙碌检查和安全输入暂停。
- 产品裁决：不适用；设备名配置是安全的机制子集；负责人确认目前没有外接麦克风，将剩余真人验证移到正式版发布前。
- 写入路径：`audio_input.py`、`main.py`、`app_engine.py`、`tests/test_audio_input.py`、`tests/test_long_dictation.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/WAITING_USER.md`。
- 验证入口：精确名称、默认设备、无匹配/多匹配拒绝、终端与 App InputStream 参数回归、完整 `make test`。
- 验证结果：未配置时走系统默认输入；`DASHENG_INPUT_DEVICE` 精确名称唯一匹配后把设备索引传给终端和 App 的 `InputStream`；无匹配或多匹配明确失败，不自动猜测。
- 自动回归：定向 `6 passed, 2 subtests passed`；完整 `make test` 通过 Python 539 项、973 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T144/acceptance-summary.md)。
- 现场子项：2026-12-09 19:41（Asia/Shanghai）本轮产品负责人按精确名称选中 MacBook Air 内置麦克风并在终端版完成「现在几点」语音试录，反馈正常。此结果是本人终端现场反馈，不以 App 日志替代，也不等同于外接设备或热拔插通过。
- 正式版发布前待验：外接/蓝牙麦克风的精确选择与录音、切换及录音中断开设备的失败边界。移出本轮自用验收，不视为已通过；发布检查入口见 [RELEASE-GATE.md](RELEASE-GATE.md)。
- Tag：`task-t144-input-device-selection`。
- 完成时间：2026-12-09 00:43:00（Asia/Shanghai）。

<a id="t165"></a>

### T165 真实 App 标签页序号/标题验收 · 修改时间 2026-12-09 19:39:48（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04。
- 直接前置：T164。
- 范围：按 FR-APP-04 与后续 T221，在 Safari/Chrome 验收序号、唯一标题、已选中目标、无标签组和多标签；非浏览器在前台时，验证已运行的默认浏览器激活后再选择。
- 明确不做：不读取、保存或记录网页正文；不为兼容非标准 App 引入坐标点击、快捷键注入或模糊猜测。
- 产品裁决：沿用标准 `AXTabGroup` + 唯一匹配方案；真实 App 行为由产品负责人验收。
- 写入路径：`docs/acceptance-prompts/T165-tab-index-title.md`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：逐 App 读取标签数量/选中态，按序号和唯一标题切换；失败项写回本任务。
- 现场缺陷与修复：首轮真实转写正确但 `tab.navigate` 未命中，已由 T218 修复；后续短录音已正确命中意图，但 macOS 返回 `Safari浏览器` 被安全子集误拒绝，已由 T219 修复；之后 helper 误选网页内 `AXTabGroup`、只读到 1 个空标题标签，已由 T220 修复；2026-12-09 首轮计算器前台真人测试确认默认 Chrome 首次激活未到前台，T222 增加一次有界重试。之后真人序号切换复验通过。T223 停录死锁真人复验已通过；2026-12-09 17:31 的已选目标 no-op 测试中，ASR“切换到Apple标签页”未命中本地标题规则并进入云端不可用回退，失败证据：[record.json](../evidence/T165/20261209-172135/record.json)。T224 已补充该 ASR 标题说法并通过自动回归、完整 App 重建和验签；后续现场见下。Safari 网页正文未用于检查或证据。
- 2026-12-09 18:15:34、18:15:47（Asia/Shanghai）：标题与序号两条真人口令均命中本地 `tab.navigate`，但因标签组不明确被拒绝；根因、证据及修复见 T225。修复后现场复测见下。
- 2026-12-09 18:22:07–18:23:01（Asia/Shanghai），产品负责人在 T225 版复测并确认正常。本机动作审计记录 5 次 `tab.navigate` 均为 `succeeded / ok`，与 App 历史对应：已选 Apple 保持第 2 个标签（无切换）、3 次按序号跳转、1 次按唯一标题切换。此处只记证据摘要，不复制日志或无关标签标题。
- 2026-12-09 18:31:35（Asia/Shanghai），本人在临时标签窗口复测同名指令。本机 ASR 命中本地 `tab.navigate`，历史显示“找到多个同名标签页，未执行”，动作审计无成功切换。本轮同名拒绝通过。
- 本次只读复核：真实 Safari 进程无窗口时，原生 helper 返回 `TAB_GROUP_NOT_FOUND`；向同一本地路径注入测试指令，确认拒绝并且未调用实际标签点击。仅覆盖无组安全分支，不作为真人语音、完整跨 App 验收。
- 2026-12-09 19:28:11（Asia/Shanghai）：负责人确认 Safari 无窗口时的真人语音复测正常。ASR 命中本地快速路径，动作审计为 `tab.navigate / failed`（符合安全拒绝预期），历史记录显示「当前 App 的标签页结构不明确，未执行切换」。未记录页面内容或录音。
- 2026-12-09 19:34:51（Asia/Shanghai）计算器到 Chrome 的标题测试：本人反馈正常，但该轮 ASR 将「独立验收」转写为「独立艳术」，动作审计失败且历史记录为「没有找到匹配的标签页」。这轮不能证明实际选中；按精确标题安全拒绝属预期，不放宽匹配。
- 2026-12-09 19:37:47（Asia/Shanghai）：负责人确认从计算器发出 Apple 标题口令后 Chrome 回到前台且选中目标。动作审计 `tab.navigate / succeeded / ok`，App 历史显示选中 Apple，与现场反馈一致；计算器转 Chrome 的按标题路径通过。
- 范围核对：T221 已明确序号/标题在非浏览器前台转到默认浏览器，因此旧范围的 Terminal 内直切不适用于本项，也未实测；T133 的终端菜单式操作独立保留。未运行和激活/复核失败分支由自动测试覆盖，未退出日常浏览器做现场破坏性准备。
- 上次由验收工具封存的现场记录：结果=fail；结束时间=2026-12-09T17:33:52+08:00；证据：[record.json](../evidence/T165/20261209-172135/record.json)。
- 收口核验：标签、权限和等待清单 84 项定向测试及 22 个子用例通过；文档一致性与 Git 差异检查通过。
- Tag：`task-t165-tab-index-title-field-acceptance`。
- 完成时间：2026-12-09 19:39:48（Asia/Shanghai）。

<a id="t227"></a>

### T227 HUD 确认按钮及确认、取消即时停播 · 修改时间 2026-12-09 19:25:18（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-01、FR-APP-04。
- 直接前置：T174 真人报告。
- 发现：HUD 确认控件在非激活窗口难以点击；确认和取消曾排在同步播报之后。旧取消按钮经过普通文本通道，审计来源不能区分实际按钮。
- 修复：改为明显、带独立无障碍标识的原生点击控件，不依赖窗口默认快捷动作。两个出口均携带本张卡片的令牌和步骤，过期、错误或已消费的卡片不接受。有效点击通知当前 `say` 停止，取消不再念新的结果；确认后的新结果播报保持原有政策。不改变 R2/R3 审批或已绑定的窗口身份。
- 验证：修复前新增 3 例失败；定向 52 项通过。完整 `make test` 通过 Python 637 项、1042 个子用例，Swift 45 项。真实隔离子进程模拟在约 34 毫秒内终止旧播放进程（不播放声音、不用麦克风）；新版 App 重建、严格验签及合成转写通过，Computer Use 重开后空闲。独立 HUD 夹具构建成功，但 Computer Use 启动夹具超时，没有把实际点击标为通过。
- 如何验证：`.venv/bin/python -m pytest -q tests/test_app_engine.py tests/test_barge_in.py tests/test_speech.py` 应显示 `52 passed`；`./scripts/verify_macos_app.sh` 应显示 `Verified`。真实按钮与停播按[取消停播复测步骤](acceptance-prompts/T174-T227-HUD-controls.md)，不关闭任何日常标签。
- 现场补证：19:11:02 的真实确认按钮已执行，负责人确认旧提示随即停止；19:12:01 审计证实 GUI 取消且未执行任何关闭。负责人随后明确反馈已测试取消停播且正常；即时听感来自本人验证，审计不独立测量停播时延。确认后按热键的自占用误报由 T216 处理，不重复验已通过的按钮确认。
- Tag：`task-t227-hud-confirmation-stop-speech`。
- 完成时间：2026-12-09 19:25:18（Asia/Shanghai）。

<a id="t216"></a>

### T216 麦克风自占用误报导致 App 录音被拦 · 修改时间 2026-12-09 19:21:39（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-04（麦克风占用与让出）。
- 直接前置：T227 确认停播、T174 真实确认关闭后按热键报告占用。
- 现象与定位：曾观察运行中空闲探针偶发 busy，退出后释放；本轮审计确认 GUI 已执行，系统权限日志同批记录 DaSheng 自有关键词监听向 Core Audio 请求输入。代码重放证明，旧代码在播报监听仍持有输入时先跑同步麦克风门禁，会把自身计为占用。未把历史日志解读为旧 `say` 进程仍在，也未从全局 busy 字段直接认定具体进程。
- 修复：播放时快捷键先停当前播报，录音请求排到同一 worker 等待监听退出；之后仍走实际占用门禁，交接时最多短时复核。等待自有监听退出，撤销启动凭据防止旧监听晚启动。不放宽外部 App 占用或麦克风权限。
- 验证：修复前 3 项新回归失败；新增覆盖自占用交接、Core Audio 短暂延迟、外部占用拒绝、启动未 ready 的监听回收。全量 `make test`：Python 641 项、1042 个子用例，Swift 45 项。真实本地无音频子进程已确认回收，撤销凭据后原生 helper 不进入权限/录音流程；App 重建、严格验签、合成转写通过，重启后显示空闲、只读占用探针 busy=false。未代开麦克风，实际快捷键交接待本人一次复验。
- 如何验证：`make test` 应显示 `641 passed, 1042 subtests passed` 和 Swift 45 项无失败；真人按 [T216 热键交接](acceptance-prompts/T216-hotkey-audio-handoff.md)。
- 真人验收：负责人在新版热键交接验证后明确反馈“正常了”。本机历史可独立核对新版后续会话，当前只读占用为 busy=false；历史没有完整的热键时序，不以它单独证明播报中交接，也不声称额外做过外部 App 的真人占用测试。
- Tag：`task-t216-release-own-microphone-before-recording`。
- 完成时间：2026-12-09 19:21:39（Asia/Shanghai）。

<a id="t174"></a>

### T174 关闭其他标签页 R2 现场验收 · 修改时间 2026-12-09 19:16:56（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04、FR-RISK-01。
- 直接前置：T173。
- 范围：由产品负责人在真实 Safari、Chrome 或 Terminal 多标签环境中验证确认前不关闭、确认后只关闭其他标签、取消/超时保持原状。
- 明确不做：不由开发者代点真实 R2 卡片、不保存网页正文、不为非标准菜单引入坐标或快捷键兜底。
- 产品裁决：沿用唯一菜单项和 R2 确认；真实控件行为由产品负责人验收。
- 写入路径：`docs/acceptance-prompts/T174-close-other-tabs.md`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：确认前标签数量不变；确认后只关闭其他标签；取消/超时和缺失/歧义菜单不执行。
- 本批预检：只读列举真实菜单，Safari 和 Chrome 各找到 1 个精确匹配，当前 Terminal 未找到匹配项；未触发菜单。标签、设备枚举、Top 20 探针、快捷指令及四宫格等相关自动回归共 63 项、32 个子用例通过。[临时标签窗口验收步骤](acceptance-prompts/T165-T174-disposable-tabs.md)。
- 2026-12-09 18:31–18:34（Asia/Shanghai）真人记录：4 次触发均进入 R2 等待。前两轮为无效语音答复，均安全停止、未进入动作；日志不能把它们记为点取消或卡片超时。后两轮收到有效语音“确认执行”，分别于 18:33:57、18:34:31 进入执行后失败，均返回“当前 App 暂不支持标签页操作”，未见成功关闭。重复的执行事件按同一确认轮次计数。证据来自本机 App 历史、ASR 观察与风险审计，只保存摘要。
- 诊断边界：该提示来自标签管理的前台 App 白名单检查，日志未记录失败时具体前台 App/窗口；不把“HUD 抢焦点”等可能原因当作已证实。需先定位确认前后的目标身份差异，再复测 HUD 取消、超时和确认；不放宽 R2 或自动切换到未确认目标。
- 排查：以真实编排入口和模拟前台/菜单重放，发出确认前无菜单调用；确认时前台为不受支持 App，复现同一提示且菜单不读取不执行；前台换成另一受支持浏览器，旧逻辑则会向新目标发出模拟调用。由此确认缺少请求时的目标绑定，但不能从历史记录确定当时具体哪个 App。只读系统日志未提供足够的焦点证据。定向编排与标签测试 17 项、13 个子用例通过，未调用实际关闭。后续见 T226。
- T226 后真人复测：2026-12-09 18:49:04（Asia/Shanghai）发出 R2 确认，目标为 Safari 发起时的窗口；18:49:17 收到本人语音确认，风险审计记录执行成功“已关闭其他标签页”、确认已接受；负责人报告现场成功。重复的动作事件按同一轮计算。该轮仅证明语音确认后的真实关闭路径，不记为 HUD 点击确认、取消或超时。未复制原始日志。
- 2026-12-09 18:54–18:56（Asia/Shanghai），负责人报告真人验证成功。18:54:34 审计收到“取消任务”并结束，未启动动作（HUD 取消按钮经文本命令入口，审计来源字段为 terminal）；18:55:21 记录 expired、未执行；18:56:08 记录成功关闭，来源字段仍为 voice。取消和超时已记录通过；最后一轮是否实际点击 HUD 确认尚需核对，不能把 voice 记录改写成 gui。未复制原始日志。
- 剩余现场：只核对 HUD 点击确认路径；取消、超时和语音确认不重复。
- 最新反馈：负责人明确上一轮是语音确认；另一次发现 HUD「确认执行」无法点击，点「取消任务」后旧提示继续播完。修复见 T227，两个按钮与停播合并复验：[两轮操作步骤](acceptance-prompts/T174-T227-HUD-controls.md)。
- 真实验收：19:11:02（Asia/Shanghai）审计记录真实 HUD 点击确认（`gui`），目标 Safari 原窗口，执行成功并被接受；负责人确认实际关闭生效。19:12:01 的 GUI 取消未执行任何关闭。此前的真实超时和语音确认仍有效。确认后重新录音的麦克风异常分出 T216，不把它记作通过。
- Tag：`task-t174-close-other-tabs-field-acceptance`。
- 完成时间：2026-12-09 19:16:56（Asia/Shanghai）。

<a id="t226"></a>

### T226 关闭其他标签页确认目标绑定与复核 · 修改时间 2026-12-09 18:47:09（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04、FR-RISK-01。
- 直接前置：T174 真人失败取证。
- 范围：为“关闭其他标签页”在确认前绑定并展示受支持 App 的原窗口目标，执行前后使用可核实的窗口身份。目标不可唯一确认、已消失、焦点转移或窗口切换时安全取消，要求重新从正确窗口发起。先验证公开系统窗口身份在 Safari 和 Chrome 上的可用性；不能以标题、窗口列表顺序、近似几何或默认浏览器猜测目标。原型只读探针曾在 Chrome 取得唯一窗口编号，Safari 当时无焦点窗口，不作为已通过依据。
- 明确不做：不自动切换至其他浏览器或后台窗口、不放宽 R2、不增加权限、不记录网页内容或窗口标题、不在真实日常窗口执行关闭。
- 验证入口：先补先红后绿的编排回归，覆盖同一窗口、换到另一浏览器、同浏览器换窗口、取消、超时与无法确认窗口。用隔离测试窗口复查真实系统状态，T174 的关闭动作本人验收。
- 实现：确认卡显示 App 和原窗口；内部保存 PID 与原生窗口编号，确认后校验同一目标。原生 helper 在菜单查询前和 AXPress 前复核，通过唯一且精确的 AX 与 Window Server 对应取编号；没有唯一结果即拒绝。旧的无绑定菜单调用同样被原生 helper 拦截。
- 验证结果：先红 8 项，保留无目标、跨 App、同 App 换窗口、取消、过期、正常确认及损坏参数回归。完整 `make test`：Python 634 项、1042 个子用例，Swift 45 项。真实窗口只读对照：Safari 两个窗口、Chrome 一个窗口各取得唯一系统编号；未在 Safari 前台完成真人确认链路。App 重建、严格签名、合成转写及包内 helper 拒绝无绑定调用验证通过，Computer Use 重开后显示空闲。未代开麦克风、未按确认、未调用真实关闭。
- 如何验证：`make test` 应显示 `634 passed, 1042 subtests passed` 和 Swift `45 tests` 无失败；`./scripts/verify_macos_app.sh` 应显示 `Verified`。实际关闭由 T174 在临时测试窗口本人复验。
- Tag：`task-t226-bind-tab-close-window`。
- 完成时间：2026-12-09 18:47:09（Asia/Shanghai）。

<a id="t225"></a>

### T225 排除 Safari 网页内部标签组 · 修改时间 2026-12-09 18:19:58（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04。
- 直接前置：T165 真人复测、T224。
- 现场证据：18:15:34、18:15:47 两轮本机 ASR 观察和动作审计均为本地 `tab.navigate`，动作失败；App 对话历史及 Computer Use 界面确认“当前 App 的标签页结构不明确，未执行切换”。未复制私有历史或录音。
- 根因：Safari 单窗口内 `AXWebArea` 下的 `AXTabGroup` 声明了 9 个网页控件，误与 4 个原生标签组成两个候选集合；修复前只读探针返回 `TAB_GROUP_AMBIGUOUS`。
- 范围：枚举标签组或递归补找标签按钮时跳过 `AXWebArea`，保留浏览器原生标签、多个真实集合时拒绝和原有选择规则。不读取网页正文，不修改语音、权限或云端策略。
- 验证结果：原生夹具的网页区域假标签复现 `1 failed`，修复后定向套件 `81 passed, 15 subtests passed`；Safari 只读探针恢复 4 个原生标签，唯一 Apple 为已选中的第 2 个；Chrome 只读探针仍返回 8 个原生标签。注入原 ASR 文本、以真实 Safari 只读标签集合执行，返回“已在第 2 个标签页：Apple”，未调用点击。完整 `make test` 通过 Python 630 项、1033 个子用例与 Swift 45 项；App 重建、严格验签与合成转写通过，Computer Use 确认重开后空闲。未代开麦克风或改动真实标签。T165 真人复测仍待完成。
- 如何验证：在项目目录运行 `make build-permissions && .venv/bin/python -m pytest -q tests/test_native_tabs.py tests/test_tab_control.py tests/test_permissions.py`，应显示 `81 passed, 15 subtests passed`；真人复测按 [WAITING_USER.md](WAITING_USER.md)。
- Tag：`task-t225-ignore-web-tab-groups`。
- 完成时间：2026-12-09 18:19:58（Asia/Shanghai）。

<a id="t224"></a>

### T224 修复 ASR 标题说法“切换到 Apple 标签页”漏出本地路由 · 修改时间 2026-12-09 18:12:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04。
- 直接前置：T165 现场失败记录 `evidence/T165/20261209-172135/record.json`。
- 发现依据：真实 ASR 将“请跳到 Apple 标签页”识别为“切换到Apple标签页”；Safari 的 Apple 第 2 个标签已选中时，命令没有得到本地 no-op 结果，而落入云端不可用回退。
- 根因：`tab.navigate` 标题分支只接收“跳到”，未接收真实 ASR 使用的“切换到”；未匹配后主流程按普通对话进入 LLM。
- 范围：仅为标签标题匹配补充“切换到”前缀，新增精确 ASR 匹配回归和主流程本地路由回归；不改变浏览器激活、标签选择、安全边界或网页内容处理。
- 验证入口：`.venv/bin/python -m pytest tests/test_intent_matcher.py -k tab_navigate_covers_real_spoken_variants -q`；`.venv/bin/python -m pytest tests/test_pipeline.py -k asr_title_switch_variant_uses_local_tab_route_not_llm -q`；`make test`；`./scripts/build_macos_app.sh`；`./scripts/verify_macos_app.sh`；`python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs`；`git diff --check`。
- 验证结果：新匹配回归在修复前按真实识别文本复现 `1 failed`；修复后匹配回归与本地路由回归分别 `1 passed`。完整 `make test` 通过 Python 630 项、1033 个子用例和 Swift 45 项；App 重建、严格签名、固定 PortAudio、资源与合成转写核验通过。完整回归和 App 核验未开启麦克风；真实 no-op 复测仍由 T165 `WAITING_USER` 记录。
- 如何验证：在项目目录运行上述两条定向 pytest 命令，应各显示 `1 passed`；运行 `make test` 应显示 `630 passed, 1033 subtests passed` 和 Swift `45 tests, 0 failures`；运行 `./scripts/verify_macos_app.sh` 应显示 `Verified`。
- 本次收口复核：标签路由、主流程和标签控制共 154 项、832 个子用例通过；App 严格验签与合成转写通过，并确认 App 内置引擎含本次 ASR 标题规则。未开启真实麦克风。
- Tag：`task-t224-tab-title-asr-routing`。
- 完成时间：2026-12-09 18:12:45（Asia/Shanghai）。

<a id="t223"></a>

### T223 修复 macOS 录音停止时 PortAudio/CoreAudio 死锁 · 修改时间 2026-12-09 17:42:08（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AUD-01。
- 发现依据：T165 真人语音结束后，App 仍显示“正在聆听”；热键与点击均未停止。线程采样显示停录线程卡在 `Pa_StopStream → AudioOutputUnitStop → HALC_ProxyIOContext::StopIOProc`，另一音频线程卡在 `startStopCallback → AudioUnitGetProperty`。项目 `.venv` 的 `sounddevice 0.5.6` 当前加载 PortAudio `V19.7.0-devel`。
- 根因：该线程栈与 PortAudio 上游 macOS CoreAudio 停止死锁 #1174 完全吻合；修复已在 PR #1175 合并到上游，最终修复 commit 为 `1240f06f0227ae3d0b4967f41012221c3d7cb6cf`，但当前 `sounddevice` 稳定发行包仍携带 19.7.0。
- 范围：取得负责人授权后，固定采用该 PortAudio 修复 commit，更新项目虚拟环境与 App 构建环境中 `sounddevice` 使用的 `libportaudio.dylib`，保留现有 Python `sounddevice` API、16 kHz 单声道录音和语音交互；补充可重复构建/版本核验并重建 App。
- 明确不做：不迁移到 AVAudioEngine，不改变语音交互或自动开启麦克风，不安装系统级音频服务。
- 产品负责人决定：2026-12-09 16:57:36（Asia/Shanghai）通过 T223 阻塞弹窗授权固定更新 PortAudio 到 `1240f06f0227ae3d0b4967f41012221c3d7cb6cf`；证据见 `evidence/T223/20261209-165544/prompt-20261209-165736-portaudio-update-approval.json`。保留 `sounddevice` API，不安装系统级音频服务。
- 自动验证：`make test` 通过（Python 629 项、1033 个子用例；Swift 45 项）；`./scripts/build_macos_app.sh` 与 `./scripts/verify_macos_app.sh` 通过。项目和 App 构建环境运行版本均显示 `revision 1240f06`，最终 App 包内 PortAudio 哈希与架构标记已核对。详细结果见 [本轮自动验证](../evidence/T223/20261209-171813/build-verification.md)。
- 现场验收：产品负责人手动开启并结束真实语音；停录后 Computer Use 截图显示 DaSheng 回到空闲。T165 的已选目标 no-op 未通过，作为独立失败记录继续处理，不影响本任务停录验收。记录：[record.json](../evidence/T223/20261209-171813/record.json)。
- 当前验收记录：[record.json](../evidence/T223/20261209-171813/record.json)。
- 如何验证：在项目目录运行 `make test`、`./scripts/build_macos_app.sh`、`./scripts/verify_macos_app.sh`；应看到 Python/Swift 回归通过、签名/资源核验通过和固定 PortAudio commit 标记。真实语音由负责人手动开始/结束；预期停录后 DaSheng 回到“空闲”。
- 最新现场记录：结果=pass；结束时间=2026-12-09T17:31:20+08:00；证据：[record.json](../evidence/T223/20261209-171813/record.json)。
- Tag：`task-t223-portaudio-stop-deadlock`。
- 完成时间：2026-12-09 17:31:20（Asia/Shanghai）。

<a id="t222"></a>

### T222 默认浏览器激活未立即前台时重试一次 · 修改时间 2026-12-09 13:33:08（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04。
- 直接前置：T221。
- 范围：系统默认浏览器已运行且首个激活事件返回 `active=false` 时，仅重试一次激活；随后仍须重新确认默认浏览器处于前台，才能读取或选择标签。第二次未激活则停止，不读取、不选择标签。
- 发现依据：T165 真人语音正确命中标签页安全子集，但默认 Chrome 的一次激活返回未前台，实际第4标签保持选中；证据：[T165 现场记录](../evidence/T165/20261209-125047/record.json)。
- 验证入口：`.venv/bin/python -m pytest tests/test_tab_control.py -k "default_browser or index_selection" -q`、`make test`、`python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs`、`git diff --check`。
- 状态边界：不更换 AppleEvents/AppKit 激活方案，不启动未运行浏览器，不绕过 Automation 权限，不以标签切换代替前台确认。
- 验证结果：新增回归修复前复现失败；修复后定向 `5 passed, 10 deselected`。完整 `make test` 通过：Python 628 项、1033 个子用例，Swift 45 项；文档一致性和差异检查通过。T165 总任务仍为 WAITING_USER，首轮失败与随后序号切换通过记录均保留，唯一标题、已选目标和歧义场景未冒充通过。
- Tag：`task-t222-default-browser-activation-retry`。
- 完成时间：2026-12-09 13:15:20（Asia/Shanghai）。

<a id="t221"></a>

### T221 标签序号/标题切换前激活默认浏览器 · 修改时间 2026-12-09 12:40:25（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04（默认浏览器目标沿用 FR-APP-01 的“浏览器”别名）。
- 直接前置：T164、T165；产品负责人明确要求浏览器不在前台时先切到浏览器再跳转标签。
- 范围：序号/标题标签切换在 Safari/Chrome 不在前台时，通过 AppKit 解析系统 HTTPS 默认应用；只对已运行的 Safari/Google Chrome 发送既有 AppleEvents 激活；重新读取并确认浏览器已经成为前台后才枚举和选择标签。运行中 Safari/Chrome 前台时直接切换。
- 明确不做：不启动未运行应用；不扩大浏览器白名单到 Arc/Firefox；激活失败、目标不支持或前台复核失败时不读取/选择标签；不改变菜单式新建/关闭/恢复及前后切换路径，不读取网页正文、不模糊猜测标签。
- 产品裁决：用户明确要求“浏览器不在当前时先切换到当前，再跳转标签”；按 FR-APP-01 的既有默认浏览器语义确定目标。
- 写入路径：`native/permission_helper.swift`、`permissions.py`、`tab_control.py`、`tests/test_permissions.py`、`tests/test_tab_control.py`、`docs/macOS 语音智能体 PRD.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/acceptance-prompts/T165-tab-index-title.md`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`./.venv/bin/python -m pytest tests/test_tab_control.py tests/test_permissions.py -k 'default_browser or index_selection' -q`、`make build-permissions`、`make test`、`git diff --check`。
- 验证结果：定向回归 `4 passed, 71 deselected`；`make build-permissions` 通过；完整 `make test` 通过 Python 626 项、1033 个子用例及 Swift 45 项；差异空白检查通过。回归覆盖“先激活→复核前台→读取/选择”和激活/前台复核失败时不选择。
- 现场验收：T165 仍为 `WAITING_USER`；本次未用真实麦克风或真实浏览器验证新增激活顺序。
- Tag：`task-t221-default-browser-tab-activation`。
- 完成时间：2026-12-09 12:40:25（Asia/Shanghai）。

<a id="t220"></a>

### T220 Safari 实际标签栏 AX 选择修复 · 修改时间 2026-12-09 11:42:43（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04。
- 直接前置：T165（真实 AX 结构失败证据）。
- 范围：`tabElements()` 不再只取窗口内第一个 `AXTabGroup`；遍历 `AXTabGroup` 与 Safari 实际使用的 `AXOpaqueProviderGroup`，只接受含 `AXTabButton` 的真实标签集合；限定读取主窗口，多个互不相同的集合安全拒绝；标签选中态同时兼容 `AXSelected` 与 `AXValue=0/1`；`permissions.py` 为 `TAB_GROUP_AMBIGUOUS`、`TAB_PRESS_FAILED` 补充明确降级文案。
- 明确不做：不按屏幕位置或标题猜标签栏，不放宽 App 白名单，不读取网页正文，不改变 T165 现场通过判定。
- 失败证据：T165 现场 helper `ax-tabs --pid 28389` 只返回 1 个空标题标签；只读诊断显示网页内 `AXTabGroup` 只有普通 `AXGroup` 子项，Safari 真实标签栏为 `AXOpaqueProviderGroup`/`AXOpaqueProviderList` 下 4 个 `AXRadioButton`（子角色 `AXTabButton`），标题正确，选中态在 `AXValue`。
- 验证入口：`./.venv/bin/python -m pytest -q tests/test_native_tabs.py tests/test_tab_control.py`；`make build-permissions` 后对真实 Safari 运行 `ax-tabs`、`ax-select-tab`。
- 验证结果：新增 fixture 同时构造网页式 `AXTabGroup` 干扰项与 `AXOpaqueProviderGroup/List` 标签栏，4 项集成回归通过；真实 Safari `ax-tabs` 返回 4 个非空标题且第 4 项 `selected=true`，`--index 4` 返回 `already_selected=true`，`--index 3` 切换后选中态正确，`--index 9` 返回 `TAB_INDEX_OUT_OF_RANGE`；完整 `make test` 通过 Python 622 项、1033 子用例，Swift 45 项。
- Tag：`task-t220-safari-opaque-tab-bar`。
- 完成时间：2026-12-09 11:42:43（Asia/Shanghai）。

<a id="t219"></a>

### T219 标签页安全子集兼容 macOS 本地化 App 名 · 修改时间 2026-12-09 11:32:59（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04。
- 直接前置：T165（真实前台证据）。
- 范围：macOS 前台 App 返回本地化名称 `Safari浏览器`、`终端` 时仍进入既有标签页安全子集；保留英文名称兼容，不改变菜单唯一匹配、标题唯一匹配、已选中判断和风险边界。
- 明确不做：不按模糊 App 名匹配，不通过进程名猜测目标，不放宽不支持 App，不改变 T165 现场验收判定。
- 产品裁决：现场发现本地化名称缺陷，按“先建真实失败回归再修”处理。
- 写入路径：`tab_control.py`、`tests/test_tab_control.py`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`。
- 失败证据：真实前台探针返回 `{"app":"Safari浏览器","bundle_id":"com.apple.Safari"}`；修复前回归与现场均报“当前 App 暂不支持标签页操作”。
- 验证入口：`./.venv/bin/python -m pytest tests/test_tab_control.py -k localized_supported_app_names -q`；相关标签回归；完整 `make test`。
- 验证结果：真实失败回归修复后 `1 passed`；标签/菜单相关回归 `11 passed, 13 subtests passed`；完整 `make test` 通过 Python 617 项、1033 子用例，Swift 45 项。
- Tag：`task-t219-localized-tab-app-names`。
- 完成时间：2026-12-09 11:32:59（Asia/Shanghai）。

<a id="t218"></a>

### T218 标签页切换意图覆盖真实口语变体 · 修改时间 2026-12-09 11:18:48（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-04（领域词/命令识别率）、FR-APP-04。
- 直接前置：T165（现场失败证据）。
- 范围：把 T165 现场真实转写“跳转到第三个标签页”“跳到Apple标签页”纳入 `tab.navigate` 规则：允许“跳转到”等前缀、中文数字经既有归一化转阿拉伯数字、标题匹配的“那个”改为可选。
- 明确不做：不放宽标签标题的模糊匹配、不改变关闭/管理标签规则、不读取网页正文。
- 产品裁决：验收中发现意图缺口，按“先建真实失败回归再修”处理。
- 写入路径：`intent_matcher.py`、`tests/test_intent_matcher.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`。
- 验证入口：`./.venv/bin/python -m pytest tests/test_intent_matcher.py -k "tab_navigate or multi_action" -q`。
- 验证结果：真实转写“跳转到第三个标签页”→ `tab.navigate index=3`；“跳到Apple标签页”→ `tab.navigate title=apple`；定向 `6 passed`；完整 `make test` 通过 Python 616 项、1033 子用例，Swift 45 项。
- Tag：`task-t218-tab-nav-spoken-variants`。
- 完成时间：2026-12-09 11:18:48（Asia/Shanghai）。

<a id="t215"></a>

### T215 四宫格口令英文/中文误识别别名补充 · 修改时间 2026-12-09 10:51:15（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-04（领域词/应用名识别率）。
- 直接前置：T214。
- 范围：第二轮 T160 现场证据中同一口令被听成“打开终端、safely、放你的和备忘录，四宫格平铺”；在 `INTENT_APP_ALIASES` 补充 `safely`→Safari、`放你的`→Finder，使五步计划恢复可执行。
- 明确不做：不更换 ASR 模型、不放宽应用解析、不处理与口令无关的幻听。
- 产品裁决：产品负责人于 2026-12-09 选择方案 3（先修 ASR 鲁棒性再验收），本任务为 T214 的同类延续。
- 写入路径：`intent_matcher.py`、`tests/test_intent_matcher.py`、`docs/TASKS.md`、`docs/LESSONS.md`。
- 验证入口：`./.venv/bin/python -m pytest tests/test_intent_matcher.py -k multi_action -q`。
- 验证结果：真实失败转写“打开终端、safely、放你的和备忘录，四宫格平铺”恢复出五步计划与四个正确应用名；定向 `5 passed`；完整 `make test` 通过 Python 615 项、1033 子用例，Swift 45 项。
- Tag：`task-t215-grid-app-name-variants`。
- 完成时间：2026-12-09 10:51:15（Asia/Shanghai）。

### T214 ASR 误识别短语归一化与四宫格口令回归 · 修改时间 2026-12-09 10:34:44（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-04（领域词/应用名识别率）；同时改善 FR-VOICE-01 中英混说。
- 直接前置：T160（现场失败证据）。
- 范围：把现场真实误识短语（试功格评铺/四功格等）归一为“四宫格平铺”，并在应用名别名中补充 Safari/Finder 的英文误识（safety/fine/safri/findder），使多步四宫格口令恢复可执行。
- 明确不做：不更换 ASR 模型、不改快/慢路径阈值、不放宽红线、不修复与口令无关的幻听（如“截取选择”）。
- 产品裁决：产品负责人于 2026-12-09 选择方案 3（先修 ASR 鲁棒性再验收）。
- 写入路径：`asr_normalize.py`、`intent_matcher.py`、`tests/test_intent_matcher.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/LESSONS.md`。
- 验证入口：`./.venv/bin/python -m pytest tests/test_intent_matcher.py -k multi_action -q`。
- 验证结果：新增真实失败证据回归“打开终端、safety、fine和备忘录、试功格评铺”，修复后命中 `agent.multi_action`，五步计划与四 App 的 `grid_2x2` 布局正确；定向 `5 passed`；完整 `make test` 通过 Python 615 项、1033 子用例，Swift 45 项。
- Tag：`task-t214-asr-mishearing-normalization`。
- 完成时间：2026-12-09 10:34:44（Asia/Shanghai）。

<a id="t183"></a>

### T183 本地隐私仪表盘现场验收 · 修改时间 2026-12-09 10:05:13（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-07。
- 直接前置：T182。
- 范围：由产品负责人在 App 设置页确认隐私区文字完整、近 7 天上云计数和数据类型显示正确、本地历史与审计占用可见，以及清理确认只删除历史转写与上云统计并保留动作/风险审计。
- 明确不做：不要求查看或提供任何问答正文；不把 Computer Use 超时、自动测试或构建成功当作现场通过；不改动其他设置或风险审计。
- 产品裁决：按默认规则采用推荐验收步骤；只有本人可见的 App 视觉和真实清理结果需要确认。负责人于 2026-12-09 10:00:15 在弹窗中授权由 Computer Use 代其操作并要求失败重试，本轮据此执行。
- 写入路径：`docs/acceptance-prompts/T183-privacy-dashboard.md`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`audit/STATE.md`。
- 验证入口：打开设置，观察隐私区；点“刷新统计”；点“清空本机隐私数据”，先在确认框取消一次，再确认一次并观察历史与上云统计归零，动作/风险审计文件仍存在。
- 验证结果：现场五项全部通过。隐私区三项（0 次 / 近 7 天无上传 / 46 KB）完整可读无截断；刷新后数值不变；确认框取消后数据保留；确认后显示 0 次 / 近 7 天无上传 / 27 KB，磁盘历史与 `privacy/usage.json` 已删除，`audit/action-events.jsonl`、`audit/risk-events.jsonl` 保留；未向外部发送统计。
- 最新现场记录：结果=pass；结束时间=2026-12-09T10:04:29+08:00；证据：[record.json](../evidence/T183/20261209-094046/record.json)。
- Tag：`task-t183-privacy-dashboard-field-acceptance`。
- 完成时间：2026-12-09 10:04:29（Asia/Shanghai）。

<a id="t213"></a>

### T213 AX 主窗口选择修复与 T135 现场复核 · 修改时间 2026-12-09 09:24:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03
- 直接前置：T135、T212。
- 范围：修复 `ax-arrange-window`、`ax-set-frame`、最大化/全屏和 `ax-capabilities` 对 AX 窗口的选择；优先当前主窗口，主窗口无效时回退到首个未最小化、frame 可写且不小于 `100×100` 的普通窗口；在夹具中前置 `66×20` 辅助窗口，覆盖三栏与尺寸操作。
- 明确不做：不改变三栏/2×2 布局算法、Automation 授权、R1/R2/R3、命令词或窗口恢复策略；不把旧 ZIP 冒充修复后产物。
- 产品裁决：产品负责人于 `2026-12-09T08:47:25+08:00` 在现场弹窗选择 `C`：先修复窗口选择，再重新执行 T135 现场验收；记录见 [T135 失败轮次](../evidence/T135/20261209-084155/record.json)。
- 写入路径：`native/permission_helper.swift`、`native/accessibility_fixture.swift`、`tests/test_native_text_edit.py`、`docs/acceptance-prompts/T135-*.md`、`docs/LESSONS.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`audit/STATE.md`、`evidence/T213/acceptance-summary.md`。
- 验证入口：AX 窗口选择定向回归、完整 `make test`、`make build-app`、`make verify-app`、USS 状态检查、等待清单回归、PRD 编号覆盖和 `git diff --check`。
- 修复结果：布局和尺寸命令不再取 AX 窗口列表首项；辅助窗口保持原 frame，主窗口按目标移动，`ax-capabilities` 不再把辅助窗口误报为 frame 不可写。
- 自动回归：修复前夹具稳定复现辅助窗口被选中；修复后 `tests/test_native_text_edit.py` 为 `6 passed`；完整 `make test` 通过 Python `614 passed, 1033 subtests passed`，Swift `45 tests, 0 failures`。证据：[T213 验收摘要](../evidence/T213/acceptance-summary.md)。
- 现场复核：产品负责人于 `2026-12-09T08:58:30+08:00` 确认 Finder、Terminal、TextEdit 三栏分布；位置为 `(0,30)/(540,30)/(1080,30)`，宽度约 `540/538/540`，TextEdit 高度经明确补到 `1015`；三个窗口最终均恢复原 frame，`restored=True`。证据：[T135 通过轮次](../evidence/T135/20261209-085409/record.json)。
- 构建核验：`.build/macos-app/DaSheng.app` 已从当前工作树重建并通过 `scripts/verify_macos_app.sh`；App 主程序 SHA-256 `32bc8735297a1f9724c771b65aa93191b444ce1dabda7fa3db77a3bc50403acb`，helper SHA-256 `b9e31e21f784f5b6c792141072e196f31cc31edcf79e0d8ddf958becf7f7c914`。本机 ZIP 仍是 T211 产物，未在 T213 重建，不得作为当前代码交付证据。
- 未完成边界：本机 ZIP 待后续批次收口从 T213 或更新代码重建；其余 `WAITING_USER` 现场项不变。
- Tag：`task-t213-ax-layout-main-window`。
- 完成时间：2026-12-09 09:24:47（Asia/Shanghai）。

<a id="t212"></a>

### T212 会话控制 no-op 复核收口 · 修改时间 2026-12-09 03:51:17（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集复核）。
- 直接前置：T211、T210。
- 范围：逐分支核对退出、静音开/关、真实重播和无历史重播，确认只有真实状态变化或重播写会话审计。
- 明确不做：不改变产品代码、命令词、静音行为、退出行为、审计 schema、本机 ZIP 或风险判定。
- 产品裁决：采用推荐项；无历史重播保持 no-op，不写成功。
- 写入路径：`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`audit/STATE.md`、`evidence/T212/acceptance-summary.md`。
- 验证入口：T210 定向回归、等待清单、USS 状态检查、`git diff --check`。
- 验证结果：退出、静音开/关和真实重播均有真实副作用并写 `session.control`；无历史重播只返回提示且不写成功。未发现其他执行态会话 no-op 被误记成功。
- 定向检查：会话边界 `5 passed`；等待清单与冻结 PRD `2 passed`；USS `check-state.py docs` 与 `git diff --check` 通过。证据：[验收摘要](../evidence/T212/acceptance-summary.md)。
- 未完成边界：冻结红线集、GUI/CLI 管理流程及 AC-05 全量 100% 审计仍未完成；当前授权内不再有可自动推进的产品开发项。
- Tag：`task-t212-session-noop-review`。
- 完成时间：2026-12-09 03:51:17（Asia/Shanghai）。

<a id="t211"></a>

### T211 刷新 T210 后的本机自用 ZIP · 修改时间 2026-12-09 03:50:22（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T210 会话 no-op 审计修正后的本机分发产物刷新）。
- 直接前置：T210、T209。
- 范围：从 T210 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、会话行为、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T210 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,136,596` 字节，ZIP SHA-256 `35e7226be175f2b11f2335a188f722a5cd62b7d0bd3e003408889bc07a64a643`；App 内容清单 SHA-256 `fe54d21725de66ac0f4ad805d7dc107cdf0838a1ccb11b2e2c43a620ad03cf89`；执行文件 SHA-256 `b3f88146b69fa4ebdd99152e54bbff3c3c90da9fef04e374956aa742a3968556`。
- Tag：`task-t211-refresh-t210-package`。
- 完成时间：2026-12-09 03:50:22（Asia/Shanghai）。

<a id="t210"></a>

### T210 会话重复 no-op 审计语义 · 修改时间 2026-12-09 03:48:33（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T209、T205、T203。
- 范围：没有上一条回复时说“再说一遍”只返回提示，不写 `session.control/succeeded`；实际重播、静音切换和退出继续写审计。
- 明确不做：不改变会话命令词、静音行为、退出行为、重播内容或审计正文隔离。
- 产品裁决：采用推荐项；会话控制只在真实改变状态或重播内容后记成功。
- 写入路径：`main.py`、`tests/test_pipeline.py`、`docs/LESSONS.md`、`reports/action-audit-coverage.md`、`docs/PRD-TRACEABILITY.md`、`docs/prd_v1.0.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`audit/STATE.md`、`evidence/T210/acceptance-summary.md`。
- 验证入口：无历史重复不写；真实重复写；静音切换、退出与完整回归不退化；正文隔离。
- 验证结果：无上一条回复时说“再说一遍”只显示“还没有可重复的回复”，不写会话成功审计；有历史重播、静音切换和退出继续写 `session.control`，回复正文不进入审计。
- 自动回归：无历史重复修复前 `1 failed`；修复后重复/静音/退出边界 `5 passed`；完整 `make test` 通过 Python 613 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T210/acceptance-summary.md)。
- 构建核验：`make build-app` 与 `make verify-app` 通过，`.build/macos-app/DaSheng.app` 已按 T210 代码重建。
- 未完成边界：冻结红线集、GUI/CLI 管理流程及 AC-05 全量 100% 审计仍未完成。
- Tag：`task-t210-session-noop-audit`。
- 完成时间：2026-12-09 03:48:33（Asia/Shanghai）。

<a id="t209"></a>

### T209 刷新 T208 后的本机自用 ZIP · 修改时间 2026-12-09 03:46:08（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T208 朗读审计修正后的本机分发产物刷新）。
- 直接前置：T208、T206。
- 范围：从 T208 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、朗读行为、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T208 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,134,866` 字节，ZIP SHA-256 `e0b50317f722d9924ffb2b7b50a844d5874278cd626fb67f73ef5328f63bbaaf`；App 内容清单 SHA-256 `90ec61f7b08a2c6821fa77aac70bef165bc2c0ccabf93250d56ccbf27fa6fd72`；执行文件 SHA-256 `71ae5950acf5a2ff317c1c62e7e5f4e4fd62e387ad6ab4df475bcefc30fd45e5`。
- Tag：`task-t209-refresh-t208-package`。
- 完成时间：2026-12-09 03:46:08（Asia/Shanghai）。

<a id="t208"></a>

### T208 朗读 no-op 与失败审计语义 · 修改时间 2026-12-09 03:44:10（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T207、T203。
- 范围：只有真正开始朗读上一条回复、短剪贴板或确认后的长剪贴板时才写成功审计；无历史、空剪贴板、读取失败、静音拒绝、长文本询问和取消朗读不写成功。
- 明确不做：不记录朗读正文、剪贴板内容、提示文本或取消目标；不改变朗读触发词、长文本阈值、静音规则、会话状态或 TTS 行为。
- 产品裁决：采用推荐项；审计描述实际执行的朗读，不把请求命中或提示回复当成朗读成功。
- 写入路径：`main.py`、`tests/test_pipeline.py`、`docs/LESSONS.md`、`reports/action-audit-coverage.md`、`docs/PRD-TRACEABILITY.md`、`docs/prd_v1.0.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`audit/STATE.md`、`evidence/T208/acceptance-summary.md`。
- 验证入口：真实朗读成功写一条；六类 no-op/失败路径不写；正文隔离；完整回归与 App 构建。
- 验证结果：上一条回复、短剪贴板和确认后的长剪贴板在真正朗读后写一条 `text.read_aloud/succeeded`；无历史、空剪贴板、读取失败、静音拒绝、长文本询问和取消朗读均不写成功。朗读正文、剪贴板正文和提示文案不进入审计。
- 自动回归：六类错误成功路径修复前 `6 failed`；修复后成功/失败边界 `8 passed`；完整 `make test` 通过 Python 612 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T208/acceptance-summary.md)。
- 构建核验：`make build-app` 与 `make verify-app` 通过，`.build/macos-app/DaSheng.app` 已按 T208 代码重建。
- 未完成边界：冻结红线集、GUI/CLI 管理流程及 AC-05 全量 100% 审计仍未完成。
- Tag：`task-t208-read-aloud-audit-semantics`。
- 完成时间：2026-12-09 03:44:10（Asia/Shanghai）。

<a id="t207"></a>

### T207 AC-05 已实现执行动作审计覆盖清单 · 修改时间 2026-12-09 03:40:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集与覆盖边界）。
- 直接前置：T206、T205、T203、T201、T199、T197、T195、T190、T93。
- 范围：盘点当前 GOAL 内已实现的语音与编排执行路径，逐类映射低风险动作审计、R2/R3 强审计和无执行拒绝路径。
- 明确不做：不把识别、校验失败、阻止执行或未实现功能写成已执行；不宣称冻结红线集 `⟨F-26⟩` 或 AC-05 全量 100% 通过；不改变业务逻辑、风险等级或确认路径。
- 产品裁决：采用推荐项；覆盖清单只证明当前授权范围内的执行路径，不扩大产品范围。
- 写入路径：`.gitignore`、`reports/action-audit-coverage.md`、`docs/PRD-TRACEABILITY.md`、`docs/prd_v1.0.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`audit/STATE.md`、`evidence/T207/acceptance-summary.md`。
- 验证入口：清单中的 `文件:行`、测试名和任务证据可检索；等待清单与 PRD 编号检查通过；`git diff --check`。
- 验证结果：覆盖清单逐项列出多步 R0/R1、单步快速路径、结构化结果、纯字符串结果、朗读/会话/停止、R2/R3 强审计以及无执行拒绝路径；结论只覆盖当前 GOAL 内已实现语音与编排动作，不宣称冻结红线集或 AC-05 全量 100% 通过。
- 定向检查：等待清单与冻结 PRD 检查 `2 passed`；USS `check-state.py docs` 与 `git diff --check` 通过。证据：[覆盖报告](../reports/action-audit-coverage.md)、[验收摘要](../evidence/T207/acceptance-summary.md)。
- 未完成边界：`⟨F-26⟩` 红线集、未授权实现功能和 GUI/CLI 管理流程仍未纳入 AC-05 全量范围；需要产品负责人提供正式来源或明确扩大范围。
- Tag：`task-t207-action-audit-coverage`。
- 完成时间：2026-12-09 03:40:16（Asia/Shanghai）。

<a id="t206"></a>

### T206 刷新 T205 后的本机自用 ZIP · 修改时间 2026-12-09 03:38:32（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T205 审计语义修正后的本机分发产物刷新）。
- 直接前置：T205、T204。
- 范围：从 T205 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、停止/退出行为、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T205 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,137,076` 字节，ZIP SHA-256 `7f856aebeec309f272b0702c89153c0d1c033ff1ec883dff744afdbfff0d476a`；App 内容清单 SHA-256 `0fd172ef684ee242aa5218a8d3e4a4eb1c88da4213b9fc7e710f9c1b0309762d`；执行文件 SHA-256 `3feefba3f4f52ab3583c6b46b3bce7ac26f86ccba63ff65e8b868d4024ab9215`。
- Tag：`task-t206-refresh-t205-package`。
- 完成时间：2026-12-09 03:38:32（Asia/Shanghai）。

<a id="t205"></a>

### T205 停止与退出审计语义修正 · 修改时间 2026-12-09 03:37:00（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T204、T203。
- 范围：无待执行任务时说“停”不再写成功取消审计；退出连续会话时若审计写入失败，显示并朗读失败警告后再结束。
- 明确不做：不改变有待确认任务时的停止行为、推出码、会话文案、风险判定、15 秒确认窗口或 R2/R3 确认路径。
- 产品裁决：采用推荐项；只有实际取消待执行任务才记取消成功，审计失败不得静默。
- 写入路径：`main.py`、`tests/test_pipeline.py`、`docs/LESSONS.md`、`docs/PRD-TRACEABILITY.md`、`docs/prd_v1.0.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`audit/STATE.md`、`evidence/T205/acceptance-summary.md`。
- 验证入口：无任务停止不写成功记录；退出审计失败可见；原有取消成功、会话控制与完整回归。
- 验证结果：无待执行任务时说“停”只提示未执行并停止，不写成功取消审计；有待确认任务时仍在原子清空后写 `agent.stop/succeeded`。退出会话审计失败会在结束前显示并朗读警告，静音模式只显示。
- 自动回归：修复前两条新增回归均失败；修复后停止/退出四条定向 `4 passed`；完整 `make test` 通过 Python 612 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T205/acceptance-summary.md)。
- 构建核验：`make build-app` 与 `make verify-app` 通过，`.build/macos-app/DaSheng.app` 已按 T205 代码重建。
- 未完成边界：冻结红线集及 AC-05 全动作 100% 审计仍未覆盖；AC-05 仍为部分实现。
- Tag：`task-t205-stop-exit-audit-semantics`。
- 完成时间：2026-12-09 03:37:00（Asia/Shanghai）。

<a id="t204"></a>

### T204 刷新 T203 后的本机自用 ZIP · 修改时间 2026-12-09 03:34:04（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T203 审计改动后的本机分发产物刷新）。
- 直接前置：T203、T202。
- 范围：从 T203 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、朗读/会话/停止行为、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T203 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,136,821` 字节，ZIP SHA-256 `ef91d9994c056d6ed692076dc68511c50c57a285893dad8628a43f6d8cfa9e00`；App 内容清单 SHA-256 `57455fe5e73058f4dd214f70c7d69a249e29480ea3aa2630e204eb5f6a03ef13`；执行文件 SHA-256 `746398849d32f6d4b1ea8117edf417c1fa3b67ac11682e6ef993b6988ec7b06f`。
- Tag：`task-t204-refresh-t203-package`。
- 完成时间：2026-12-09 03:34:04（Asia/Shanghai）。

<a id="t203"></a>

### T203 朗读、会话控制与撤销动作审计 · 修改时间 2026-12-09 03:32:12（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T202、T201、T197。
- 范围：上一条/剪贴板朗读、会话控制、最近动作撤销、停止待执行任务和口述模式切换在已处理后写最小审计。
- 明确不做：不记录朗读内容、剪贴板正文、会话提示或撤销目标；不改变任何状态和行为。
- 产品裁决：采用推荐项；无结构化成功字段的动作记录 `completed/returned`。
- 写入路径：`main.py`、`tests/test_pipeline.py`、README.md、`docs/ARCHITECTURE.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T203/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：各动作命中完成态、正文隔离、未命中不写、完整回归与 App 构建。
- 验证结果：上一条/剪贴板朗读、会话控制、口述模式切换、最近动作撤销和停止均写最小完成态审计；朗读正文、剪贴板内容、会话提示和撤销目标不进入审计。
- 自动回归：剪贴板朗读、撤销与待确认停止定向测试 `3 passed`；完整 `make test` 通过 Python 610 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T203/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T203 代码重建。
- 未完成边界：冻结红线集及 AC-05 全动作 100% 审计仍未覆盖；AC-05 仍为部分实现。
- Tag：`task-t203-session-undo-audit`。
- 完成时间：2026-12-09 03:32:12（Asia/Shanghai）。

<a id="t202"></a>

### T202 刷新 T201 后的本机自用 ZIP · 修改时间 2026-12-09 03:26:38（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T201 文本改写审计后的本机分发产物刷新）。
- 直接前置：T201、T200。
- 范围：从 T201 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、文本写回行为、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T201 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,135,375` 字节，ZIP SHA-256 `d06d09c7d153c752fb408b341ce5013b3155c434a1d9514ecad4a820dccbdc87`；App Bundle SHA-256 `bf9cc5f72d6fe28494abd2ea916b0b7013ce0b4fda9b6294b0d82600eded6590`；执行文件 SHA-256 `3d791be00379d7ffc5ef34368c774f7d99156a10245b523db26217deaca5905b`。
- Tag：`task-t202-refresh-t201-package`。
- 完成时间：2026-12-09 03:26:38（Asia/Shanghai）。

<a id="t201"></a>

### T201 文本改写与撤销动作审计 · 修改时间 2026-12-09 03:24:34（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T200、T197、T126。
- 范围：文本改写和“撤销改写”在得到结果后写成功/失败审计；普通文本编辑继续沿用 AX 结构化结果审计。
- 明确不做：不记录原文、改写结果、选中文本或上下文；不改变云端同意、上下文校验、写回、撤销或风险判定。
- 产品裁决：采用推荐项；改写结果用 `succeeded/failed` 映射，不记录正文。
- 写入路径：`main.py`、`tests/test_pipeline.py`、README.md、`docs/ARCHITECTURE.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T201/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：改写成功/失败、撤销成功/失败、正文隔离、审计失败不重跑、完整回归与 App 构建。
- 验证结果：文本改写和撤销在得到结果后写 `succeeded/ok` 或 `failed/failed`；审计失败会把用户可见结果改为“动作可能已执行”且不重跑。原文、改写结果和上下文不进入审计。
- 自动回归：改写/撤销集成定向 `2 passed`；完整 `make test` 通过 Python 610 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T201/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T201 代码重建。
- 未完成边界：只读朗读、会话控制和其他非成功/失败结果仍未覆盖；AC-05 仍为部分实现。
- Tag：完成后创建 `task-t201-text-rewrite-audit`。
- 完成时间：2026-12-09 03:24:34（Asia/Shanghai）。

<a id="t200"></a>

### T200 刷新 T199 后的本机自用 ZIP · 修改时间 2026-12-09 03:19:32（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T199 纯字符串系统动作审计后的本机分发产物刷新）。
- 直接前置：T199、T198。
- 范围：从 T199 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、动作行为、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T199 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,136,203` 字节，ZIP SHA-256 `632072a8b3c90520b989c2b1daf15ad12ed43fd5db9436d200108da789d2e0dc`；App Bundle SHA-256 `3f0196defeef9ab46847c7d4ec40279e68d9da934abe4c7ccd98315fc24beefb`；执行文件 SHA-256 `b1bf7b9b1da02df394d1c2015258c50d44b7e68ca29db99afabf44cad1cbc51d`。
- Tag：`task-t200-refresh-t199-package`。
- 完成时间：2026-12-09 03:19:32（Asia/Shanghai）。

<a id="t199"></a>

### T199 纯字符串系统动作审计 · 修改时间 2026-12-09 03:17:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T198、T195。
- 范围：外观切换、亮度、专注模式、输入法/夜览/键盘背光和媒体控制的已处理返回接入完成态审计。
- 明确不做：不把返回文案推断为成功或失败；不记录文案、参数或正文；不改变动作结果或重试语义。
- 产品裁决：采用推荐项；纯字符串结果只记录 `completed/returned`。
- 写入路径：`main.py`、`tests/test_pipeline.py`、README.md、`docs/ARCHITECTURE.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T199/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：各处理器未命中不写、命中写一条完成态、正文隔离、审计失败不重跑、完整回归与 App 构建。
- 验证结果：外观、亮度、专注、输入法/夜览/键盘背光和媒体控制在已处理时写一条 `action_finished`，状态 `completed`、结果码 `returned`；未命中不写，返回文案不入审计。外观处理器原有异常转文案行为保持不变。
- 自动回归：外观/媒体集成定向 `2 passed`；完整 `make test` 通过 Python 610 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T199/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T199 代码重建。
- 未完成边界：文本写入/改写、只读朗读和冻结红线集仍未全部覆盖；AC-05 仍为部分实现。
- Tag：最终 `task-t199-string-system-action-audit-final`（指向 `3c7945e`）；历史 `task-t199-string-system-action-audit` 保留不动。
- 完成时间：2026-12-09 03:17:27（Asia/Shanghai）。

<a id="t198"></a>

### T198 刷新 T197 后的本机自用 ZIP · 修改时间 2026-12-09 03:15:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T197 结构化单步审计后的本机分发产物刷新）。
- 直接前置：T197、T196。
- 范围：从 T197 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、动作行为、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T197 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,135,061` 字节，ZIP SHA-256 `acc6ab96b9b07f1e32203ee84ca679b7d5d518df44ef9011f8da7922a815ffb8`；App Bundle SHA-256 `7bcbb997111b064e089372df8d04c4a72dcadf23373a1f15abb1133e2b936e52`；执行文件 SHA-256 `bd0d9d42ddeec18d7c93bfc05e5968972a0501aed87ad4aa1302f052ae9fa61d`。
- Tag：`task-t198-refresh-t197-package`。
- 完成时间：2026-12-09 03:15:11（Asia/Shanghai）。

<a id="t197"></a>

### T197 结构化单步动作审计 · 修改时间 2026-12-09 03:13:03（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T196、T195、T190。
- 范围：对已有结构化结果的窗口布局、标签页、AX、自动化、截图、Vision 和屏幕理解动作，在完成后写一条成功/失败最小审计。
- 明确不做：不记录正文、参数、窗口/控件内容；不改变动作本身、权限判定、风险等级或确认来源；审计失败不重跑动作，只把用户可见结果改为“动作可能已执行”的失败提示。
- 产品裁决：采用推荐项；结构化结果只映射为 `succeeded/failed` 与 `ok/failed` 结果码。
- 写入路径：`main.py`、`tests/test_action_audit.py`、`tests/test_pipeline.py`、`README.md`、`docs/ARCHITECTURE.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T197/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：成功/失败状态映射、审计失败结果降级、正文隔离、主链路由集成、完整回归与 App 构建。
- 验证结果：窗口布局、标签页、AX、自动化、截图、Vision 和屏幕理解在已处理后写一条完成态审计；成功映射 `succeeded/ok`，失败映射 `failed/failed`。审计写失败时用户结果改为“动作可能已执行”，动作不重跑。
- 自动回归：定向 `12 passed`；完整 `make test` 通过 Python 610 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T197/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T197 代码重建。
- 未完成边界：纯字符串快速路径、文本写入和冻结红线集仍未全部审计；AC-05 仍为部分实现。
- Tag：完成后创建 `task-t197-structured-single-step-audit`。
- 完成时间：2026-12-09 03:13:03（Asia/Shanghai）。

<a id="t196"></a>

### T196 刷新 T195 后的本机自用 ZIP · 修改时间 2026-12-09 03:10:31（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T195 单步快速路径审计后的本机分发产物刷新）。
- 直接前置：T195、T193。
- 范围：从 T195 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、动作行为、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T195 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,134,687` 字节，ZIP SHA-256 `17da032b005ca8a6dc30b6a3b9c7651cc46242fc996bcb678b1ea25aab3f8162`；App Bundle SHA-256 `2389936c38705131e7dad68ece8ca4c39c825e0c0d378908094f3ff9912574cc`；执行文件 SHA-256 `0505dc0ddecbba591875ab431f2f5c41d97f23be29a3acad1ffb0909b736f17f`。
- Tag：`task-t196-refresh-t195-package`。
- 完成时间：2026-12-09 03:10:31（Asia/Shanghai）。

<a id="t195"></a>

### T195 单步快速路径 R0/R1 动作审计 · 修改时间 2026-12-09 03:08:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T194、T190。
- 范围：单步快速路径中明确返回已处理的 R0/R1 动作，在完成后写一条最小结果审计，覆盖浏览器搜索、文件打开/查找、应用打开、音量、状态查询和快捷指令列表。
- 明确不做：不伪造实际开始时间或成功语义；不记录转写、参数、描述或结果正文；不覆盖多步编排、AX 文本写入、计划确认或其他单步处理器，不改变动作结果。
- 产品裁决：采用推荐项；单步快速路径仅记录 `action_finished` 元数据，审计失败时提示动作可能已执行且不重跑。
- 写入路径：`action_audit.py`、`main.py`、`tests/test_action_audit.py`、`tests/test_pipeline.py`、`README.md`、`docs/ARCHITECTURE.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T195/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：成功/未命中/写失败路径、正文与参数隔离、动作不重复执行、完整回归与 App 构建。
- 验证结果：已处理的浏览器搜索、文件打开、应用打开、音量、状态查询、文件查找和快捷指令列表各写一条 `action_finished`，状态 `completed`、结果码 `returned`。未命中不写记录；审计失败返回“动作可能已执行”警告且动作仅执行一次；文件不含转写或返回正文。
- 自动回归：单步审计与音量/应用打开集成定向 `11 passed`；完整 `make test` 通过 Python 608 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T195/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T195 代码重建。
- 未完成边界：AX、自动化、屏幕捕获/Vision、文本编辑、计划确认和其他单步处理器尚未接入该快速路径完成态审计；AC-05 仍为部分实现。
- Tag：完成后创建 `task-t195-single-step-fastpath-audit`。
- 完成时间：2026-12-09 03:08:16（Asia/Shanghai）。

<a id="t194"></a>

### T194 对齐 T183 隐私审计验收提示 · 修改时间 2026-12-09 03:03:36（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T192 后的现场验收提示与唯一台账一致性）。
- 直接前置：T193、T192、T183。
- 范围：把 T183 提示中的旧“本地历史与统计占用”更新为“本地历史与审计占用”，并明确动作/风险审计只展示大小、清空不删除。
- 明确不做：不改变 T183 待验收状态、不改变产品代码或清理范围。
- 产品裁决：沿用 T192 推荐边界；审计作为合规记录仅展示。
- 写入路径：`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/acceptance-prompts/T183-privacy-dashboard.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`audit/STATE.md`。
- 验证入口：等待清单/冻结版/验收证据测试、USS `check-state.py docs`、`git diff --check`。
- 验证结果：T183 提示和等待表已统一使用“本地历史与审计占用”，明确总占用包含历史、上云统计、动作审计和风险审计，确认清理后审计文件保留。
- 文档检查：等待清单/冻结版/验收证据定向 `25 passed`；USS `check-state.py docs` 与 `git diff --check` 通过。
- Tag：完成后创建 `task-t194-align-t183-audit-prompt`。
- 完成时间：2026-12-09 03:03:36（Asia/Shanghai）。

<a id="t193"></a>

### T193 刷新 T192 后的本机自用 ZIP · 修改时间 2026-12-09 03:02:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T192 审计存储展示后的本机分发产物刷新）。
- 直接前置：T192、T191。
- 范围：从 T192 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、审计 schema、隐私清理范围、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T192 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,132,427` 字节，ZIP SHA-256 `63e38358ff98a30e0e0d2ad6b1cbb1c785a36c397f391bf6cf182c3ec041ebf7`；App Bundle SHA-256 `156ca26b819383baae37ab36764988d094f0aa6ec0be3e1200a74732ab3f9f0b`；执行文件 SHA-256 `aba71b956905e6ff5b1a020f4be4116ae8c2d1ec446ce7cafb5a4d51bcdd9cbb`。
- Tag：`task-t193-refresh-t192-package`。
- 完成时间：2026-12-09 03:02:11（Asia/Shanghai）。

<a id="t192"></a>

### T192 隐私仪表盘纳入审计存储占用 · 修改时间 2026-12-09 03:00:49（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-07。
- 直接前置：T191、T182、T190、T93。
- 范围：只读统计动作审计与风险审计文件大小，并入隐私仪表盘“本地历史与统计占用”；不读取审计内容，不改变清理范围。
- 明确不做：不删除、截断、脱敏或上传审计记录；不把动作/风险审计计入“清空本机隐私数据”，不改审计 schema。
- 产品裁决：采用推荐项；审计文件作为合规记录只展示占用，不提供一键删除。
- 写入路径：`action_audit.py`、`risk_audit.py`、`privacy_usage.py`、`app_engine.py`、`macos/DaShengApp/Sources/DaShengApp/Models.swift`、`EngineClient.swift`、`SettingsView.swift`、Python/Swift 测试、`README.md`、`docs/UX.md`、`docs/ARCHITECTURE.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T192/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：审计大小路径/事件字段/Swift 解码/UI 总占用展示、清理不删除审计、完整回归与 App 构建。
- 验证结果：`privacy_stats` 增加动作审计与风险审计文件字节数，Swift 解码并计入“本地历史与审计占用”；统计仅调用文件大小，不读取审计内容。“清空本机隐私数据”继续只删除历史与上云统计，动作/风险审计文件保留。
- 自动回归：Python 定向 `8 passed`；Swift 隐私统计解码通过；完整 `make test` 通过 Python 605 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T192/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T192 代码重建。
- Tag：完成后创建 `task-t192-privacy-audit-storage`。
- 完成时间：2026-12-09 03:00:49（Asia/Shanghai）。

<a id="t191"></a>

### T191 刷新 T190 后的本机自用 ZIP · 修改时间 2026-12-09 02:57:58（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T190 动作审计实现后的本机分发产物刷新）。
- 直接前置：T190、T188。
- 范围：从 T190 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、动作审计 schema、隐私边界、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T190 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,131,772` 字节，ZIP SHA-256 `a35de8403dfb8da36b8c14f80768ae5f890ad6e82dc73c2549759c8c76fd436e`；App Bundle SHA-256 `ede834240b7bec09ce7e2fd443fdd880563d2a943037941237bd6772bcbf1e19`；执行文件 SHA-256 `678b8f37367edf9c3721fdfee7ecce7b3fc0536b90d6b35e3479ebc9e3889a44`。
- Tag：`task-t191-refresh-t190-package`。
- 完成时间：2026-12-09 02:57:58（Asia/Shanghai）。

<a id="t190"></a>

### T190 多步编排 R0/R1 动作审计 · 修改时间 2026-12-09 02:56:24（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：AC-05（安全子集）。
- 直接前置：T189、T93、T94、T178。
- 范围：多步编排中的 R0/R1 动作在每次尝试前写入独立本地审计，完成后记录成功、失败或超时结果码；开始审计写入失败时阻止执行。
- 明确不做：不把转写、参数、正文、密钥或结果消息写入低风险动作审计；不替代 R2/R3 既有强审计，不改变风险判定、确认来源、重试或超时逻辑，不宣称 AC-05 全部完成。
- 产品裁决：按负责人默认采用推荐项；低风险审计只保存最小执行元数据，R2/R3 继续走 T93 的详细审计。
- 写入路径：`action_audit.py`、`orchestration.py`、`tests/conftest.py`、`tests/test_action_audit.py`、`README.md`、`docs/ARCHITECTURE.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T190/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：审计 schema/权限/正文隔离回归、开始写失败阻止执行、结束写失败不重跑动作、重试每轮独立记录、完整回归与 App 构建。
- 验证结果：多步编排中每个 R0/R1 尝试写入 `action_started` 与 `action_finished`，记录动作 ID、步骤、尝试次数、意图、风险、状态、结果码和来源，不包含转写、参数、描述、结果消息或正文。开始写失败时执行器调用次数为 0；结束写失败时报告动作可能已执行且不重跑；重试每次获得独立动作 ID。
- 自动回归：定向 `6 passed`，既有编排 `56 passed, 33 subtests passed`，App engine/风险审计 `38 passed`；完整 `make test` 通过 Python 603 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T190/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T190 代码重建。
- 未完成边界：本片只覆盖多步编排 R0/R1；单步 R0/R1、冻结红线集和 AC-05 全动作 100% 审计仍未完成，不标记 AC-05 全部通过。
- Tag：完成后创建 `task-t190-low-risk-orchestration-audit`。
- 完成时间：2026-12-09 02:56:24（Asia/Shanghai）。

<a id="t189"></a>

### T189 校正冻结版异常降级残余状态 · 修改时间 2026-12-09 02:50:41（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（冻结版残余清单与已通过异常降级机制的文档一致性）。
- 直接前置：T188、T168、T112。
- 范围：把 `prd_v1.0` 的网络断开条目改为当前事实：云端复杂问答失败时明确提示并保留本地命令，不提供全本地自由问答；同步追溯说明、Goal 和交接。
- 明确不做：不新增离线问答模型、不改变云端同意、失败引导、超时/熔断或任务执行逻辑。
- 产品裁决：沿用 T112 的“当前仅本地命令”决定。
- 写入路径：`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`audit/STATE.md`。
- 验证入口：定向等待清单/冻结版/验收证据测试、USS `check-state.py docs`、`git diff --check`。
- 验证结果：`prd_v1.0` 的“网络断开”已改为当前事实：T168 明确提示并保留本地命令，T112 决定不提供全本地自由问答；PRD 编号覆盖无缺口。
- 文档检查：USS `check-state.py docs`、等待清单/冻结版/验收证据定向 `25 passed`、`git diff --check` 均通过。
- Tag：完成后创建 `task-t189-exception-fallback-doc-alignment`。
- 完成时间：2026-12-09 02:50:41（Asia/Shanghai）。

<a id="t188"></a>

### T188 刷新 T187 后的本机自用 ZIP · 修改时间 2026-12-09 02:49:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T187 Esc 安全状态矩阵修复后的本机分发产物刷新）。
- 直接前置：T187、T186。
- 范围：从 T187 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、Esc 状态矩阵、确认/中止语义、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T187 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,128,831` 字节，ZIP SHA-256 `979ff07acfe074e9c23e20a85d772b524beb7296ff20c2a8a38d5ea219a2488d`；App Bundle SHA-256 `13ef8f5308a14846b79e448806b83e28f8936bac6c27601720e6dae05c0a7e12`；执行文件 SHA-256 `2b6e4d8c83b6b7d2bbb8d8e7e01c7e008e694762879b10cb24df3a1de815aae2`。
- Tag：`task-t188-refresh-t187-package`。
- 完成时间：2026-12-09 02:49:45（Asia/Shanghai）。

<a id="t187"></a>

### T187 错误态与权限态 Esc 返回空闲 · 修改时间 2026-12-09 02:47:42（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-STATE-02。
- 直接前置：T186、T113、T185。
- 范围：在 `error` 和 `permission_needed` 状态注册无修饰 Esc，发送现有中止命令并回到空闲；保留 `paused` 状态不捕获 Esc 的 fail-closed 例外。
- 明确不做：不让 Esc 解除锁屏/安全输入暂停，不改变活动态、待确认取消、风险确认、音频或超时语义，不补写 `F-13` 延迟值。
- 产品裁决：采用安全状态矩阵推荐项；`paused` 的安全例外优先于“任意状态”文字要求。
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/GlobalHotKeyMonitor.swift`、`macos/DaShengApp/Tests/DaShengAppTests/ProtocolTests.swift`、`evidence/T187/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`audit/STATE.md`。
- 验证入口：状态矩阵定向测试、完整 `make test`、App 构建与签名核验。
- 验证结果：`listening`、`thinking`、`speaking`、`error`、`permission_needed` 或任何待确认状态均注册 Esc；`idle` 与安全暂停 `paused` 不占用 Esc。Esc 继续复用现有 abort 命令，不新增绕过。
- 自动回归：`testGlobalEscapeUsesSafeStateMatrix` 先失败后通过；完整 `make test` 通过 Python 597 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T187/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T187 代码重建。
- 未改变边界：不解除锁屏/安全输入暂停，不修改 `F-13`、R2/R3 或待确认超时。
- Tag：完成后创建 `task-t187-escape-error-permission-states`。
- 完成时间：2026-12-09 02:47:42（Asia/Shanghai）。

<a id="t186"></a>

### T186 刷新 T185 后的本机自用 ZIP · 修改时间 2026-12-09 02:45:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T185 待确认取消修复后的本机分发产物刷新）。
- 直接前置：T185、T184。
- 范围：从 T185 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、确认/中止语义、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T185 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,128,514` 字节，ZIP SHA-256 `c470af6845fc12048e833883c72ae6eb684603e0bbfeb938a008859be7dd05f0`；App Bundle SHA-256 `a43c4451985dbd040a5f6e86068ad21dc1f135c6c404b4781b40fc602eca63e9`；执行文件 SHA-256 `42cc65a90d746ebb2ae60e04872fbd08c551684f435010429f493ae489a695df`。
- Tag：`task-t186-refresh-t185-package`。
- 完成时间：2026-12-09 02:45:27（Asia/Shanghai）。

<a id="t185"></a>

### T185 Esc 取消待确认动作与倒计时 · 修改时间 2026-12-09 02:44:07（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-STATE-02、FR-RISK-02。
- 直接前置：T184、T113、T91、T178。
- 范围：待确认卡片存在时发送中止，必须清除待确认编排、取消原计时器、将当前等待步骤标为已取消并发出可审计的 `confirmation_cancelled`，不得执行该动作。
- 明确不做：不改变风险等级、确认来源白名单、R2/R3 判定、确认超时配置或“停”只中断播报的语义；不新增文本/历史重跑确认旁路。
- 产品裁决：按负责人既有停止与安全确认规则执行，不新增产品选择。
- 写入路径：`app_engine.py`、`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、Python/Swift 测试、`evidence/T185/acceptance-summary.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：Python 回归证明 abort 发出 `confirmation_cancelled`/`action_finished` 且执行器调用次数为 0；Swift 回归证明确认卡片、计时任务和待执行状态被清除；完整回归与 App 构建。
- 验证结果：待确认时中止会发出 `confirmation_cancelled` 和 `action_finished(status=cancelled)`，R2/R3 写入 `confirmation_resolved(status=cancelled)` 审计，清除待确认会话且执行器未调用；Swift 中止立即清空确认卡片、取消原计时任务、把 pending/waiting 步骤标为 cancelled。
- 自动回归：Python 定向失败 `test_abort_pending_confirmation_cancels_without_execution` 后转绿，Swift 定向失败 `testAbortCancelsPendingConfirmationAndTimer` 后转绿；完整 `make test` 通过 Python 597 项、1033 个子用例，Swift 45 项。证据：[验收摘要](../evidence/T185/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T185 代码重建。
- 未改变边界：不改变 R2/R3 判定、确认来源、超时配置或“停”只中断播报语义。
- Tag：完成后创建 `task-t185-escape-cancel-confirmation`。
- 完成时间：2026-12-09 02:44:07（Asia/Shanghai）。

<a id="t184"></a>

### T184 刷新 T182 后的本机自用 ZIP · 修改时间 2026-12-09 02:41:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T182 隐私仪表盘实现后的本机分发产物刷新）。
- 直接前置：T182、T181。
- 范围：从 T182 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、隐私统计口径、签名路线或安装权限边界；T183 现场验收不阻塞本机包刷新。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T182 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,127,873` 字节，ZIP SHA-256 `799a05876743af9bf07f186611e1855cc39f9b0e805d9bfb91d42696e6618486`；App Bundle SHA-256 `fd34a04f72201b705c5d9863ca9e476bce5b71fa35140c0857d4845fea330702`；执行文件 SHA-256 `2286351d00814c721755cd896ca34c8969e59df9d673d07d4cf3c61f1f04673b`。
- Tag：`task-t184-refresh-t182-package`。
- 完成时间：2026-12-09 02:41:11（Asia/Shanghai）。

<a id="t182"></a>

### T182 本地隐私仪表盘与一键清理 · 修改时间 2026-12-09 02:39:09（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-07（冻结版“隐私仪表盘：上云次数、数据类型、本地存储占用、一键清除”）。
- 直接前置：T181、T104、T106、T112、T180。
- 范围：只在本地记录近 7 天上云请求的时间戳和数据类型；设置页显示请求次数、数据类型、历史文件占用，并提供确认后的“清空历史与上云统计”。
- 明确不做：不记录问答、屏幕、选中文本、跨 App 内容正文或摘要，不上传统计，不新增遥测；不把 7 天窗口写成 `F-25` 冻结值，不清除风险审计或用户设置。
- 产品裁决：采用推荐方案，以滚动 7 天为本机临时口径；一键清理只覆盖历史转写与上云统计。
- 写入路径：`privacy_usage.py`、`main.py`、`app_engine.py`、`macos/DaShengApp/Sources/DaShengApp/Models.swift`、`EngineClient.swift`、`SettingsView.swift`、`HistoryStore.swift`、Python/Swift 测试、`README.md`、`docs/UX.md`、`docs/ARCHITECTURE.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T182/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：统计文件权限/脱敏字段、7 天裁剪、类型计数、清空、主链路类别传递、engine 统计/清理命令、Swift 解码和设置页面构建。
- 验证结果：统计文件权限 `0600`，每条只有 `timestamp` 与固定 `category`；超过 7 天事件在记录和汇总时裁剪。普通问答、屏幕上下文、选中文本改写和跨 App 内容分别传入四类固定类别；engine 提供统计与清理命令，Swift 解码、历史文件占用和清理路径通过回归。
- 自动回归：Python 定向 `7 passed`，Swift 定向 `2 passed`；完整 `make test` 通过 Python 596 项、1033 个子用例，Swift 44 项。证据：[验收摘要](../evidence/T182/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T182 最终代码重建。
- 未冒充实测：Computer Use 连续两次在桌面初始化阶段超时，当时设置页视觉和真实清理按钮未由真人观察；现场验收由 T183 单独追踪。
- Tag：完成后创建 `task-t182-local-privacy-dashboard`。
- 完成时间：2026-12-09 02:39:09（Asia/Shanghai）。

<a id="t181"></a>

### T181 刷新 T180 后的本机自用 ZIP · 修改时间 2026-12-09 02:29:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T180 历史保留配置后的本机分发产物刷新）。
- 直接前置：T180、T179。
- 范围：从 T180 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件、HUD 资源和 App 内容清单。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、`plutil -lint`、执行文件/HUD/App 内容清单哈希。
- 验证结果：从 T180 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App 严格签名与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,108,486` 字节，ZIP SHA-256 `01da1dac00d1ddb60e124cc7a54af3e6a168b57d82a96c59648a2d972436db70`；App Bundle SHA-256 `3376cd71a4dc988f3757005e17a2bbd3ca4adf8ddd8f84865c5884925b67de32`；执行文件 SHA-256 `47dfb0a88032730e8bca1d7af11aaa4b5bfa06ae38e32776ed4352411b2b6018`。
- Tag：`task-t181-refresh-t180-package`。
- 完成时间：2026-12-09 02:29:26（Asia/Shanghai）。

<a id="t180"></a>

### T180 可配置转写历史保留天数 · 修改时间 2026-12-09 02:27:05（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03（冻结版“转写保存 ⟨F-25⟩ 天，可设为不保存”）。
- 直接前置：T99、T179。
- 范围：保留默认 7 天和“不保存转写”，增加 `1–365` 天的本机可配置保留期；启动、加载、新增和切换时按当前天数清理过期项；兼容旧值 `seven_days`。
- 明确不做：不回填 `F-25`，不实现任意负数/零天保留，不改变最近 100 条上限、不保存模式的现有隐私语义或历史文件权限。
- 产品裁决：按产品负责人默认采用推荐项；`1–365` 天是可配置机制的安全边界，默认 7 天仍为临时值。
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/HistoryStore.swift`、`Models.swift`、`SettingsView.swift`、`EngineClient.swift`、`macos/DaShengApp/Tests/DaShengAppTests/ProtocolTests.swift`、`README.md`、`docs/UX.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`evidence/T180/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：Swift 定向测试覆盖自定天数清理、持久化、范围限制、旧值迁移和不保存语义；App 构建与完整回归。
- 失败用例：`testHistoryStoreDropsEntriesOlderThanConfiguredDays`、`testHistoryStorePersistsConfiguredDays`、`testHistoryStoreClampsConfiguredDaysToSupportedRange`、`testHistoryStoreMigratesLegacySevenDayRetention`、`testEngineClientUpdatesConfiguredHistoryDays`；首次运行因缺少 `days`、`setRetentionDays` 和 `retentionDays` 而失败。
- 验证结果：历史保留支持 `1–365` 天，合法值持久化并用于加载、新增和切换时的过期清理；低于 1 或高于 365 的设置被夹到安全边界，损坏的持久值回退默认 7 天；旧 `seven_days` 自动迁移为 `.days`，默认“不保存转写”仍立即删文件且不写盘。
- 自动回归：定向 `9 passed`；完整 `make test` 通过 Python 589 项、1033 个子用例，Swift 42 项。证据：[验收摘要](../evidence/T180/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T180 代码重建。
- 未冒充冻结参数：默认 7 天和 `1–365` 天范围不等于 `F-25` 冻结值，正式期限与签字仍待发布阶段。
- Tag：完成后创建 `task-t180-configurable-history-retention`。
- 完成时间：2026-12-09 02:27:05（Asia/Shanghai）。

<a id="t179"></a>

### T179 刷新 T178 后的本机自用 ZIP · 修改时间 2026-12-09 02:23:38（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T178 orchestration 超时配置后的本机分发产物刷新）
- 直接前置：T178、T177。
- 范围：从 T178 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T178 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 与 `plutil -lint` 通过；ZIP 内外 App 内容清单、执行文件和仓库/包内 HUD 资源 SHA-256 一致。
- 当前产物：大小 `464,093,129` 字节，ZIP SHA-256 `54bc007a223f171a0fab02df21804828d959a38a1b097f39b5f237c4e208c046`；App Bundle SHA-256 `bb325590232e4afcdbca576b51d8454289457662a296065bfe35d35e148b4912`；执行文件 SHA-256 `248e438b96652bf19e082f42614f99b7d05b612aca8828ec8b6f37551d71f7df`。
- Tag：`task-t179-refresh-t178-package`。
- 完成时间：2026-12-09 02:23:38（Asia/Shanghai）。

<a id="t178"></a>

### T178 任务 deadline 与确认倒计时可配置 · 修改时间 2026-12-09 02:18:22（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接编号（冻结版 §7.2 确认超时与 §8 任务异常降级）。
- 直接前置：T177、T91、T94。
- 范围：新增 `DASHENG_TASK_TIMEOUT_SECONDS` 和 `DASHENG_CONFIRMATION_TIMEOUT_SECONDS`；有限正数覆盖，非法/非正数回退当前 30 秒。
- 明确不做：不回填 `F-24`、不改变确认来源/R2/R3、不跳过停止流程、不取消子命令剩余 deadline 压缩。
- 产品裁决：保留当前 30 秒临时值，只提供配置入口，不弹窗追加裁决。
- 写入路径：`orchestration.py`、`tests/test_orchestration.py`、`README.md`、`evidence/T178/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`audit/STATE.md`。
- 验证入口：默认值、合法覆盖、非法回退、确认 deadline、任务 deadline、剩余时间压缩、完整 `make test`。
- 验证结果：`DASHENG_TASK_TIMEOUT_SECONDS` 和 `DASHENG_CONFIRMATION_TIMEOUT_SECONDS` 接受有限正数并用于新建/续跑计划和确认 deadline；非法值回退 30 秒。任务超时消息使用当前配置值，子命令仍受剩余 deadline 压缩。
- 自动回归：定向 `3 passed, 6 subtests passed`；完整 `make test` 通过 Python 589 项、1033 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T178/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T178 代码重建。
- 未冒充冻结参数：默认 30 秒仍为临时值，不回填 `F-24` 或其他冻结字段。
- Tag：`task-t178-orchestration-timeouts-config`。
- 完成时间：2026-12-09 02:18:22（Asia/Shanghai）。
- Tag：完成后创建 `task-t178-orchestration-timeouts-config`。

<a id="t177"></a>

### T177 刷新 T176 后的本机自用 ZIP · 修改时间 2026-12-09 02:14:10（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T176 云端参数配置后的本机分发产物刷新）
- 直接前置：T176、T175。
- 范围：从 T176 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T176 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,095,346` 字节，ZIP SHA-256 `43d684620d7999f8a61bef5abe9e07e87a73c8f9490133c3391ffc7f6c512616`；App Bundle SHA-256 `7e2b8ff1393de8f91b75f742d8668655dbee0a50180437f09aef1b9e3a716c6a`；执行文件 SHA-256 `edb4b109c569bec8cdf68c5907b63f7ee9eb441a3d0bbd55860b0fcf961358c3`。
- Tag：`task-t177-refresh-t176-package`。
- 完成时间：2026-12-09 02:14:10（Asia/Shanghai）。

<a id="t176"></a>

### T176 云端请求超时与熔断时长可配置 · 修改时间 2026-12-09 02:11:52（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接编号（冻结版 §8 云端超时与服务熔断参数）。
- 直接前置：T175、T101、T168。
- 范围：新增 `DASHENG_LLM_TIMEOUT_SECONDS` 和 `DASHENG_LLM_CIRCUIT_SECONDS`；正数覆盖，非法/非正数回退默认 5 秒和 30 秒。
- 明确不做：不回填冻结参数、不改变默认行为、不自动重试付费请求、不改变云端同意、脱敏或本地快路径。
- 产品裁决：采用推荐方案，保留当前默认值为临时值，待冻结参数签字。
- 写入路径：`main.py`、`tests/test_llm.py`、`README.md`、`evidence/T176/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`audit/STATE.md`。
- 验证入口：默认值、合法覆盖、非法回退、超时实际传入、熔断到期时间、完整 `make test`。
- 验证结果：`DASHENG_LLM_TIMEOUT_SECONDS` 和 `DASHENG_LLM_CIRCUIT_SECONDS` 接受有限正数；空值、非数字、0、负数或非有限值回退 5 秒/30 秒。超时实际传入 `urlopen`，熔断到期时间按配置计算。
- 自动回归：定向 `2 passed, 6 subtests passed`；完整 `make test` 通过 Python 586 项、1027 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T176/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T176 代码重建。
- 未冒充冻结参数：默认 5 秒/30 秒仍为临时值，不回填 `F-19`、`F-27` 或相关冻结字段。
- Tag：`task-t176-cloud-timeout-circuit-config`。
- 完成时间：2026-12-09 02:11:52（Asia/Shanghai）。
- Tag：完成后创建 `task-t176-cloud-timeout-circuit-config`。

<a id="t175"></a>

### T175 刷新 T173 后的本机自用 ZIP · 修改时间 2026-12-09 02:08:23（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T173 R2 标签页确认路径后的本机分发产物刷新）
- 直接前置：T173、T172。
- 范围：从 T173 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T173 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,094,862` 字节，ZIP SHA-256 `341ec6b952c2e8e883c78712262d16ea9a973445f8d657083b4c42d369f6d002`；App Bundle SHA-256 `7fb92a03e5a8bdb6af45ce877a12be892e64418e1f4ea788ffc5da4732425895`；执行文件 SHA-256 `5de36830ec0f228296dd4155f5fa3f598bc2cd68162f89247299cb4f621a62cb`。
- Tag：`task-t175-refresh-t173-package`。
- 完成时间：2026-12-09 02:08:23（Asia/Shanghai）。

<a id="t173"></a>

### T173 关闭其他标签页的 R2 确认路径 · 修改时间 2026-12-09 02:05:49（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04、FR-RISK-01。
- 直接前置：T172、T164、T91、T93。
- 范围：将“关闭其他标签页”接入单步 R2 计划确认；确认后仅在 Safari、Chrome、Terminal 的菜单中找到唯一安全菜单项时执行，取消/超时/缺失/歧义均不执行。
- 明确不做：不按标题或序号批量关闭、不坐标点击、不快捷键注入、不绕过 R2 确认、不改变 R3/锁屏判定。
- 产品裁决：沿用既有标签页安全子集与 R2 确认来源，不弹窗追加裁决。
- 写入路径：`tab_control.py`、`main.py`、`orchestration_actions.py`、`tests/test_tab_control.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`README.md`、`evidence/T173/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`audit/STATE.md`。
- 验证入口：R2 计划、确认前不调用菜单、取消/超时、唯一菜单项执行、失败停止、完整 `make test`。
- 验证结果：“关闭其他标签页”先生成单步 R2 计划；确认前不读取或调用菜单。确认后仅调用当前 Safari/Chrome/Terminal 中唯一匹配的“Close Other Tabs / 关闭其他标签页”菜单项；取消、超时、缺失、歧义、未支持 App 或 AX 失败均不执行。
- 自动回归：相关定向 `163 passed, 53 subtests passed`；完整 `make test` 通过 Python 584 项、1021 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T173/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T173 代码重建。
- 未冒充实测：没有在真实 Safari/Chrome/Terminal 点击 R2 卡片并关闭标签页；现场行为由 T165/T173 后续验收覆盖。
- Tag：`task-t173-close-other-tabs`。
- 完成时间：2026-12-09 02:05:49（Asia/Shanghai）。
- Tag：完成后创建 `task-t173-close-other-tabs`。

<a id="t172"></a>

### T172 刷新 T171 后的本机自用 ZIP · 修改时间 2026-12-09 02:02:29（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T171 元数据修正后的本机分发产物刷新）
- 直接前置：T171、T169。
- 范围：从 T171 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T171 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,093,687` 字节，ZIP SHA-256 `e548b6d1a4acb66d7b98b612a012ddfc60a57ebbbff47c07f3e8979cee36e880`；App Bundle SHA-256 `fa1b006c36b6f5d8f6f464f3440fcfa477b54d0c70894ae2ba9328f4f6af3f1c`；执行文件 SHA-256 `0338b1d7eee08fed966a340eea501ed8454d5e1e9b67c3716f506b1494d57f1c`。
- Tag：`task-t172-refresh-t171-package`。
- 完成时间：2026-12-09 02:02:29（Asia/Shanghai）。

<a id="t171"></a>

### T171 修正意图执行状态元数据与覆盖报告 · 修改时间 2026-12-09 02:00:31（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（冻结版覆盖追溯与任务台账一致性）。
- 直接前置：T170。
- 范围：逐项核对当前主链路、权限适配器和编排执行器实际支持的意图，修正 `INTENT_CATALOG.execution_status` 并重新生成覆盖报告。
- 明确不做：不新增执行能力、不改变意图匹配/风险/路径、不把现场待验证项写成通过。
- 产品裁决：不适用。
- 写入路径：`intent_matcher.py`、`tests/test_intent_matcher.py`、`reports/coverage.md`、`evidence/T171/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`audit/STATE.md`。
- 验证入口：状态元数据定向测试、覆盖生成器、`make test`、`git diff --check`。
- 验证结果：亮度、专注、App 切换、窗口 tile/size、App 菜单、浏览器搜索、快捷指令运行、别名创建、屏幕解释/总结/提取/问答、跨 App 搬运、撤销/停止、文件打开改为已执行；电源、窗口多布局、多动作、标签页、文件废纸篓保持部分执行；屏幕翻译保持仅识别。覆盖报告按新状态重新生成。
- 自动回归：完整 `make test` 通过 Python 581 项、1021 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T171/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T171 代码重建。
- 未改变能力：只修元数据与报告，不改匹配、风险、路径、执行和现场验证状态。
- Tag：`task-t171-execution-status-metadata`。
- 完成时间：2026-12-09 02:00:31（Asia/Shanghai）。
- Tag：完成后创建 `task-t171-execution-status-metadata`。

<a id="t170"></a>

### T170 刷新快路径覆盖与意图数量基线 · 修改时间 2026-12-09 01:57:25（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-01、NFR-09、NFR-10（只刷新可复现测量，不宣称冻结阈值达标）。
- 直接前置：T169、T168、T164、T162、T159、T156、T153。
- 范围：重新生成 `reports/coverage.md`，纳入当前全部意图、正负例、fast/escalate 分布和官方文档示例命中。
- 明确不做：不新增运行时遥测、不修改规则/阈值/执行逻辑、不把均衡 fixture 冒充真实流量、不回填 `F-20`/`F-28`。
- 产品裁决：不适用；沿用以固定 fixture 和生成器建立测量基线的既有决定。
- 写入路径：`reports/coverage.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`。
- 验证入口：`tools/generate_intent_coverage.py`、覆盖计数测试、生成文件差异检查。
- 验证结果：覆盖报告刷新为 54 项意图，其中 Top 50 共 50 项、冻结版补充 4 项；fixture 108 正例、324 负例，fast 79、escalate 29，快路径占比 73.1%；官方文档 254/254 命中，fast 180、escalate 74，占比 70.9%；324 个负例中任何意图命中 0、fast 命中 0。
- 自动回归：`tests/test_intent_coverage_report.py tests/test_intent_matcher.py` 通过 `31 passed, 806 subtests passed`。
- 未冒充真实流量：报告明确 fixture 为均衡语料，0 次误触发不等于线上 0%；`F-20`、`F-28` 仍未冻结。
- Tag：`task-t170-refresh-fastpath-coverage`。
- 完成时间：2026-12-09 01:57:25（Asia/Shanghai）。
- Tag：完成后创建 `task-t170-refresh-fastpath-coverage`。

<a id="t169"></a>

### T169 刷新 T168 后的本机自用 ZIP · 修改时间 2026-12-09 01:55:40（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T168 连续失败引导后的本机分发产物刷新）
- 直接前置：T168、T166。
- 范围：从 T168 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`audit/STATE.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T168 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,094,149` 字节，ZIP SHA-256 `44eb2e24a41151e11dad721caf10d664344b735216d8bc811fd08d60b84ac1e0`；App Bundle SHA-256 `2db79e4c08d0276c244f16a47c4292635ed7b7784e7954a9a0bb0e3cd84124fe`；执行文件 SHA-256 `7795f298ecaf5a326937a4369ac57076fb284b78e79d2e2fba7aa892debe66cc`。
- Tag：`task-t169-refresh-t168-package`。
- 完成时间：2026-12-09 01:55:40（Asia/Shanghai）。

<a id="t168"></a>

### T168 连续云端问答失败引导与本地降级 · 修改时间 2026-12-09 01:53:36（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接编号（冻结版 §8 网络断开、云端服务与连续失败降级）。
- 直接前置：T167、T101、T112。
- 范围：普通云端问答连续失败时保留本地快路径，按可配置次数给出检查网络/云端接口或稍后重试的明确引导；成功回复清零。
- 明确不做：不引入本地自由问答模型、不自动重试付费请求、不改变 5 秒超时和 30 秒熔断逻辑、不把临时默认次数写成冻结参数。
- 产品裁决：采用推荐方案，以 `DASHENG_LLM_FAILURE_GUIDANCE_THRESHOLD` 可配置、默认 3 次并标记临时值，不弹窗追加裁决。
- 写入路径：`main.py`、`tests/test_pipeline.py`、`README.md`、`evidence/T168/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`audit/STATE.md`。
- 验证入口：连续失败不退出、阈值后显示引导、成功清零、本地快路径继续可用、完整 `make test`。
- 验证结果：普通云端问答 `RuntimeError` 在会话内转为降级提示；连续计数达到 `DASHENG_LLM_FAILURE_GUIDANCE_THRESHOLD` 后给出检查网络、云端设置或服务状态的引导。成功回复清零；本地系统状态快路径在失败计数存在时仍正常执行。
- 自动回归：`tests/test_pipeline.py` 通过 `101 passed, 13 subtests passed`；完整 `make test` 通过 Python 580 项、1021 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T168/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T168 代码重建。
- 未冒充冻结参数：默认 3 次是可配置临时值，不回填 `F-27`，不宣称冻结版连续失败门槛已确认。
- Tag：`task-t168-failure-guidance`。
- 完成时间：2026-12-09 01:53:36（Asia/Shanghai）。

<a id="t167"></a>

### T167 同步当前开发边界与审计状态 · 修改时间 2026-12-09 01:49:24（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（恢复入口与审计状态同步）。
- 直接前置：T166、T165、T164、T162、T159、T156、T153。
- 范围：把 T153–T166 的当前结果、最新测试/ZIP、开放等待、阻塞和下一步边界同步到 `audit/STATE.md`、GOAL 与 HANDOFF。
- 明确不做：不新增业务能力、不关闭等待项、不改冻结参数、不把未现场验证项写成通过。
- 产品裁决：不适用。
- 写入路径：`audit/STATE.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`。
- 验证入口：USS `check-state.py docs`、工作区差异检查和交付指针核对。
- Tag：`task-t167-audit-state-sync`。
- 完成时间：2026-12-09 01:49:24（Asia/Shanghai）。

<a id="t166"></a>

### T166 刷新 T164 后的本机自用 ZIP · 修改时间 2026-12-09 01:48:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T164 标签页 AX 能力后的本机分发产物刷新）
- 直接前置：T164、T163。
- 范围：从 T164 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T164 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,093,939` 字节，ZIP SHA-256 `11c9fb2266e8cf59bd1de52723f509c43498137497a7a7f2be0acd12baa87296`；App Bundle SHA-256 `529735cf8beb5130111e488dcdcfdf480dbca58080af28c896e77b627ece35e4`；执行文件 SHA-256 `97892a885c3a0572fafeee7052fa18ad742340c8b37d628731e05312c8238585`。
- Tag：`task-t166-refresh-t164-package`。
- 完成时间：2026-12-09 01:48:27（Asia/Shanghai）。

<a id="t164"></a>

### T164 按序号或标题切换 AX 标签页 · 修改时间 2026-12-09 01:45:56（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04。
- 直接前置：T163、T133。
- 范围：在 Safari、Google Chrome、Terminal 的标准 `AXTabGroup` 中读取标签序号、标题和选中状态；按 1-based 序号或唯一规范化标题执行 `AXPress`，已选中的目标不重复点击。
- 明确不做：不把网页标题写入日志或证据；不按模糊包含猜测、不点击坐标、不注入普通快捷键；找不到、多个匹配、无标准标签组或 AX 失败时停止。
- 产品裁决：按既有“标准 AX + 唯一匹配、失败不瞎点”策略采用推荐方案，不弹窗追加裁决。
- 写入路径：`native/permission_helper.swift`、`permissions.py`、`tab_control.py`、`tests/test_permissions.py`、`tests/test_tab_control.py`、`README.md`、`evidence/T164/acceptance-summary.md`、`docs/acceptance-prompts/T165-tab-index-title.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：AX 标签组读取、序号边界、标题唯一/歧义、已选目标、主链路不进入 LLM、Swift helper 构建、完整 `make test`。
- 验证结果：`ax-tabs` 从首个标准 `AXTabGroup` 返回 1-based 序号、标题和选中态；`ax-select-tab` 只按序号执行 `AXPress`。Python 先做越界、唯一标题和已选中判断；缺失、歧义、无标准标签组或 AX 失败均停止，不输出正文或执行模糊猜测。
- 自动回归：定向 `196 passed, 834 subtests passed`；完整 `make test` 通过 Python 577 项、1021 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T164/acceptance-summary.md)。
- 构建核验：`make build-permissions`、`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 全部通过；native helper 和 `.build/macos-app/DaSheng.app` 均按 T164 代码重建。
- 未冒充实测：没有在真实 Safari/Chrome/Terminal 多标签环境中调用；现场行为由 T165 保持 `WAITING_USER`。
- Tag：`task-t164-tab-index-title-switch`。
- 完成时间：2026-12-09 01:45:56（Asia/Shanghai）。
- Tag：完成后创建 `task-t164-tab-index-title-switch`。

<a id="t163"></a>

### T163 刷新 T162 后的本机自用 ZIP · 修改时间 2026-12-09 01:42:02（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T162 多说法别名后的本机分发产物刷新）
- 直接前置：T162、T161。
- 范围：从 T162 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T162 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,088,590` 字节，ZIP SHA-256 `3d6aa8fc6f04a46a7e78ffde489230b23c8903efae0652922d13de41d304e20d`；App Bundle SHA-256 `d6c403a20b177e033ddc41d52eb71d711beb3933dcaa8bc066dc1c4c63c9d86c`；执行文件 SHA-256 `0eaae4e3f21e3325ad0e4d8bb7557bbb5e02f131c8b596b9922d07112f51c2ff`。
- Tag：`task-t163-refresh-t162-package`。
- 完成时间：2026-12-09 01:42:02（Asia/Shanghai）。

<a id="t162"></a>

### T162 多说法语音别名绑定同一动作序列 · 修改时间 2026-12-09 01:39:44（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-EXT-03、FR-EXT-04。
- 直接前置：T161、T138、T137。
- 范围：支持“以后我说 A、B 或 C 就执行同一安全目标”的多别名创建；所有别名先完整校验，再以一次原子写入绑定到同一目标字符串，后续仍由既有别名解析和多步计划执行。
- 明确不做：不新增 YAML/动作 DSL、不执行 Shell、不允许部分别名落盘、不绕过 R2 确认，不改变目标动作风险与 R2/R3 判定。
- 产品裁决：按既有“别名只映射到已有安全命令、目标风险不降级”策略采用推荐方案，不弹窗追加裁决。
- 写入路径：`alias_store.py`、`intent_matcher.py`、`main.py`、`orchestration_actions.py`、`tests/test_alias_store.py`、`tests/test_intent_matcher.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`README.md`、`evidence/T162/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：多别名解析、保护词/重复别名原子拒绝、同目标绑定、R2 确认、别名触发后的多步计划、完整 `make test`。
- 验证结果：“以后我说 A、B 或 C 就…”解析为 `custom.alias.create` / R2；所有说法先通过长度、保护词和重复校验，再一次性原子写入同一目标。任一项无效时现有配置字节不变；触发别名仍复用既有 `agent.multi_action` 和目标动作确认。
- 自动回归：定向 `190 passed, 852 subtests passed`；完整 `make test` 通过 Python 574 项、1015 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T162/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T162 代码重建；分类入口返回 R082 和三个归一化说法。
- 未冒充实测：没有新增真实麦克风现场轮次；本任务只改变已有多说法解析、原子存储和既有计划复用，不把自动回归扩大为完整语音设备矩阵。
- Tag：`task-t162-multi-alias-action-sequence`。
- 完成时间：2026-12-09 01:39:44（Asia/Shanghai）。

<a id="t161"></a>

### T161 刷新 T159 后的本机自用 ZIP · 修改时间 2026-12-09 01:35:04（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T159 四 App 2×2 布局后的本机分发产物刷新）
- 直接前置：T159、T158。
- 范围：从 T159 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T159 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,085,868` 字节，ZIP SHA-256 `033476cd64c910e0f92a3b977ffb85927f02ab3616533a49f5d088ef0476261a`；App Bundle SHA-256 `b340925acdbc8b789fa44ea8ae56203243b0a5a8623673fcc30aa3dca84ad539`；执行文件 SHA-256 `ee0bf00d7092ce448885fceec2e27a667e3828294c2f40d3fcd11736a3d2ea50`。
- Tag：`task-t161-refresh-t159-package`。
- 完成时间：2026-12-09 01:35:04（Asia/Shanghai）。

<a id="t159"></a>

### T159 四个已运行 App 的 2×2 窗口布局 · 修改时间 2026-12-09 01:32:14（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-01。
- 直接前置：T158。
- 范围：新增四个明确命名 App 的 `grid_2x2` 直接布局和“打开四个 App 后 2×2 平铺”的五步计划；位置依次为左上、右上、左下、右下，复用既有 AX frame 回写和失败停止。
- 明确不做：不支持未命名/重复/未运行 App，不新增坐标点击、普通快捷键注入或超过五步的计划，不改变 R1/R2/R3 和确认来源。
- 产品裁决：按既有“明确 App + 安全 AX 布局”策略采用推荐 2×2 方案，不弹窗追加裁决。
- 写入路径：`window_layout.py`、`intent_matcher.py`、`tests/test_window_layout.py`、`tests/test_intent_matcher.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`README.md`、`evidence/T159/acceptance-summary.md`、`docs/acceptance-prompts/T160-four-app-grid.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：四 App 布局槽位、2×2 frame 顺序、重复/未运行拒绝、五步计划、主链路不进入 LLM、完整 `make test`。
- 验证结果：四个唯一命名 App 可生成 `grid_2x2`，依次使用 `tl/tr/bl/br`；重复、缺失、非运行和第四步失败均停止并保留已完成进度。多步句式生成四个 `app.open` 和一个 `window.layout_multi`，总步数为五。
- 自动回归：定向 `186 passed, 850 subtests passed`；完整 `make test` 通过 Python 569 项、1013 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T159/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T159 代码重建；源入口直接布局返回 `grid_2x2` / A030，多步入口返回四打开加一布局。
- 未冒充实测：没有准备四个真实 App 并观察桌面 frame；现场视觉和 Automation 授权由 T160 保持 `WAITING_USER`。
- Tag：`task-t159-four-app-grid-layout`。
- 完成时间：2026-12-09 01:32:14（Asia/Shanghai）。

<a id="t158"></a>

### T158 刷新 T156 后的本机自用 ZIP · 修改时间 2026-12-09 01:28:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T156 扩展系统控制适配器后的本机分发产物刷新）
- 直接前置：T156、T155。
- 范围：从 T156 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD/App 内容哈希。
- 验证结果：从 T156 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,085,895` 字节，ZIP SHA-256 `69c125f0de26c5f50efb4a7459ebef8e3adde31d56b2823f971d94d1e678477f`；App Bundle SHA-256 `b5d0b87a0574ed98c80e371b670c6239d379cc6d3ffa582354fb60796a3986cb`；执行文件 SHA-256 `84a7ae0d6f9085f43f1c8dfc89b7bca604bd923c2ad2dd57aeca5f989ffe9858`。
- Tag：`task-t158-refresh-t156-package`。
- 完成时间：2026-12-09 01:28:11（Asia/Shanghai）。

<a id="t156"></a>

### T156 输入法、夜览与键盘背光 Shortcut 适配器 · 修改时间 2026-12-09 01:26:35（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-09。
- 直接前置：T155。
- 范围：新增 `sys.inputmethod.switch`、`sys.nightshift.set`、`sys.keyboard_brightness.set` 三个快路径意图及显式 Shortcut 适配器；输入法可传可选目标名称，夜览分开启/关闭 Shortcut，键盘背光可传 0–100 或开、关、最大、最小、调亮、调暗动作。
- 明确不做：不调用私有 API、不伪造媒体键或普通快捷键、不自动创建或修改 Shortcut、不宣称真实现场状态已改变。
- 产品裁决：按既有“宿主能力优先、显式 Shortcut 适配器”策略采用推荐方案，不弹窗追加裁决。
- 写入路径：`intent_matcher.py`、`fastpath.py`、`main.py`、`tests/fixtures/intent_cases.json`、`tests/test_intent_matcher.py`、`tests/test_system_shortcuts.py`、`tests/test_intent_coverage_report.py`、`tests/test_pipeline.py`、`README.md`、`evidence/T156/acceptance-summary.md`、`docs/acceptance-prompts/T157-system-shortcuts.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/WAITING_USER.md`。
- 验证入口：三类意图正负例、可选输入、配置/名称/运行失败拒绝、主链路不进入 LLM、完整 `make test`。
- 验证结果：新增三个 R1 快路径意图；输入法可选目标文本、夜览开启/关闭独立 Shortcut、键盘背光 0–100 与动作输入均受配置和 Shortcut 名称校验。无效参数、未配置、名称不存在或运行失败均不执行且不进入 LLM。
- 自动回归：定向 `8 passed, 10 subtests passed`；意图/主链路联合回归 `132 passed, 829 subtests passed`；完整 `make test` 通过 Python 563 项、1013 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T156/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T156 代码重建；源入口 `--classify-text "打开夜览"` 返回 `sys.nightshift.set` / R061。
- 未冒充实测：没有运行真实输入法、夜览或键盘背光 Shortcut，也没有观察系统视觉变化；现场验收由 T157 保持 `WAITING_USER`。
- Tag：`task-t156-extended-system-shortcuts`。
- 完成时间：2026-12-09 01:26:35（Asia/Shanghai）。

<a id="t155"></a>

### T155 刷新 T153 后的本机自用 ZIP · 修改时间 2026-12-09 01:20:48（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T153 专注模式适配器后的本机分发产物刷新）
- 直接前置：T153、T152。
- 范围：从 T153 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变产品代码、签名路线或安装权限边界。
- 产品裁决：不适用；沿用方案 B 本机自用 ad-hoc 分发。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD 哈希。
- 验证结果：从 T153 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件、HUD 资源和 App 内容清单哈希一致。
- 当前产物：大小 `464,082,778` 字节，ZIP SHA-256 `13d81b18096064d1f39813690e5d0bb7354289bd30abc6d937e13b9aa3b80ebc`；App Bundle SHA-256 `f67f23d030d91ae9af3b831176d4b163db8ccc9ee558a0fc59c580980337c3a5`；执行文件 SHA-256 `2778de746a440e518625b225c8eff5ef3f0f886a69852fa8cd4fc5808974e9b2`。
- Tag：`task-t155-refresh-t153-package`。
- 完成时间：2026-12-09 01:20:48（Asia/Shanghai）。

<a id="t153"></a>

### T153 专注模式 Shortcut 适配器 · 修改时间 2026-12-09 01:18:32（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-05
- 直接前置：T151。
- 范围：新增 `DASHENG_FOCUS_ON_SHORTCUT` 和 `DASHENG_FOCUS_OFF_SHORTCUT`；开启时可把可选分钟数作为文本输入，关闭时不传输入；未配置或名称不存在时明确拒绝。
- 明确不做：不直接调用私有 Focus API、不自动创建 Shortcut、不宣称专注模式已开启；真实模式变化需要现场验证。
- 产品裁决：按推荐方案采用显式 Shortcut 适配器，不弹窗追加裁决。
- 写入路径：`fastpath.py`、`main.py`、`tests/test_focus_shortcut.py`、`tests/test_pipeline.py`、`README.md`、`evidence/T153/acceptance-summary.md`、`docs/acceptance-prompts/T154-focus-shortcut.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/WAITING_USER.md`。
- 验证入口：开启/关闭配置、可选时长输入、未配置/名称不存在拒绝、主链路不进入 LLM、完整 `make test`。
- 验证结果：`DASHENG_FOCUS_ON_SHORTCUT` 和 `DASHENG_FOCUS_OFF_SHORTCUT` 分离配置；开启时可选分钟数通过临时文本输入传入，关闭时不传输入；未配置、名称不存在和运行失败均明确拒绝且不进入 LLM。
- 自动回归：定向 `6 passed`；完整 `make test` 通过 Python 554 项、976 个子用例，Swift 37 项。首次完整回归发现 `WAITING_USER.md` 将已 PASSED 的 T151 放在等待表首列，改为只归属 T148 后复跑通过。证据：[验收摘要](../evidence/T153/acceptance-summary.md)。
- 构建核验：`scripts/build_macos_app.sh` 与 `scripts/verify_macos_app.sh` 通过，`.build/macos-app/DaSheng.app` 已按 T153 代码重建。
- 未冒充实测：没有运行真实开启/关闭专注模式 Shortcut，也没有观察系统专注状态变化；现场验收由 T154 保持 `WAITING_USER`。
- Tag：`task-t153-focus-shortcut`。
- 完成时间：2026-12-09 01:18:32（Asia/Shanghai）。

<a id="t152"></a>

### T152 刷新 T151 后的本机自用 ZIP · 修改时间 2026-12-09 01:13:04（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T151 亮度适配器后的本机分发产物刷新）
- 直接前置：T151、T150。
- 范围：从 T151 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变功能、不公证、不使用 T150 旧包。
- 产品裁决：不适用；沿用方案 B。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD 哈希。
- 验证结果：从 T151 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件和 HUD 资源哈希一致。
- 当前产物：大小 `464,082,259` 字节，ZIP SHA-256 `f94f52e09ff7a56c351eaca1de9b93573bd94f494ab3b690541060fd5d3a5e6f`；App Bundle SHA-256 `f82bedcf9ec14b44b906b5ae85bf48a5d8cdbdfbf3a27d6572174d51c2ff3aa9`；执行文件 SHA-256 `5f27504a550ca565343a1d32f3576d4e857e7c3b3fa5e2c8fb5c31dfc1039d8d`。
- Tag：`task-t152-refresh-t151-package`。
- 完成时间：2026-12-09 01:13:04（Asia/Shanghai）。

<a id="t151"></a>

### T151 屏幕亮度 Shortcut 适配器 · 修改时间 2026-12-09 01:10:30（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-02
- 直接前置：T148。
- 范围：新增 `DASHENG_BRIGHTNESS_SHORTCUT`；配置后把亮度 0–100 作为临时文本输入传给该 Shortcut，并由 Shortcut 自行控制显示器；未配置、名称不存在或运行失败时明确提示且不执行。
- 明确不做：不使用私有 API、不使用 System Events 快捷键伪造精确百分比、不自动创建或修改用户的 Shortcut。
- 产品裁决：按推荐方案采用显式 Shortcut 适配器，不弹窗追加裁决。
- 写入路径：`fastpath.py`、`main.py`、`tests/test_brightness_shortcut.py`、`tests/test_pipeline.py`、`README.md`、`evidence/T151/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/WAITING_USER.md`。
- 验证入口：Shortcut 未配置/不存在拒绝、0–100 输入映射、临时输入文件、主链路不进入 LLM、完整 `make test`。
- 验证结果：`DASHENG_BRIGHTNESS_SHORTCUT` 配置后，只有名称存在于 `shortcuts list` 才运行；0–100 整数通过临时文本文件传入 Shortcut。未配置、名称不存在、输入无效或运行失败均不进入 LLM、不宣称亮度成功。
- 自动回归：定向 `5 passed`，完整 `make test` 通过 Python 548 项、976 个子用例，Swift 37 项。首次完整回归发现旧的“未实现亮度意图”测试已过时，改用专注模式继续验证未接入降级，复跑通过。证据：[验收摘要](../evidence/T151/acceptance-summary.md)。
- 未冒充实测：未提供或运行真实亮度 Shortcut，也未观察显示器亮度变化；真实 Shortcut 输入格式和视觉验证留在 `WAITING_USER`。
- Tag：`task-t151-brightness-shortcut`。
- 完成时间：2026-12-09 01:10:30（Asia/Shanghai）。

<a id="t150"></a>

### T150 刷新 T149 后的本机自用 ZIP · 修改时间 2026-12-09 01:05:29（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T149 录音配置变更后的本机分发产物刷新）
- 直接前置：T149、T147。
- 范围：从 T149 当前 App 重建 ZIP，复核完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变功能、不公证、不使用 T147 旧包。
- 产品裁决：不适用；沿用方案 B。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD 哈希。
- 验证结果：从 T149 当前 App 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件和 HUD 资源哈希一致。
- 当前产物：大小 `464,081,668` 字节，ZIP SHA-256 `9484c1253fe31ca4c4eb4475b191168cd0ecde2cee4420125f83d86624bd99d9`；App Bundle SHA-256 `7e79a904eb29b790313f54d42ba09733830b822b9fd9d0034a0f5df5db361609`；执行文件 SHA-256 `2468d7bbe6a8273b2cba2854f7fe663371770bfc705998df0083bccada9b74aa`。
- Tag：`task-t150-refresh-t149-package`。
- 完成时间：2026-12-09 01:05:29（Asia/Shanghai）。

<a id="t149"></a>

### T149 输入设备索引配置与冲突拒绝 · 修改时间 2026-12-09 01:01:52（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AUD-04
- 直接前置：T144、T146。
- 范围：支持 `DASHENG_INPUT_DEVICE_INDEX` 选择 `--list-input-devices` 输出的输入设备索引；索引和名称同时配置时必须一致，否则拒绝；仅允许输入设备。
- 明确不做：不自动选择设备、不热切换流、不改变默认回退或真实录音矩阵。
- 产品裁决：不适用；只完善已批准的设备选择机制。
- 写入路径：`audio_input.py`、`tests/test_audio_input.py`、`README.md`、`evidence/T149/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/WAITING_USER.md`。
- 验证入口：索引选择、越界/输出设备拒绝、索引与名称冲突、默认回退、终端/App 录音参数、完整 `make test`。
- 验证结果：`DASHENG_INPUT_DEVICE_INDEX` 通过原始索引选择输入设备；索引越界、非整数、输出设备和名称冲突均明确拒绝，默认输入路径保持不变。
- 自动回归：定向 `10 passed, 5 subtests passed`；完整 `make test` 通过 Python 543 项、976 个子用例，Swift 37 项。首次完整回归发现并修复 `WAITING_USER.md` 缺少 T148 标识，复跑通过。证据：[验收摘要](../evidence/T149/acceptance-summary.md)。
- 未冒充实测：未切换真实设备，也未进行录音中拔插；继续保留在 `WAITING_USER`。
- Tag：`task-t149-input-device-index`。
- 完成时间：2026-12-09 01:01:52（Asia/Shanghai）。

### T147 刷新 T146 后的本机自用 ZIP · 修改时间 2026-12-09 00:55:34（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T146 CLI 变更后的本机分发产物刷新）
- 直接前置：T146、T145。
- 范围：从 T146 当前代码重建 App 和 ZIP，复核包完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变功能、不公证、不使用 T145 旧包。
- 产品裁决：不适用；沿用方案 B。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD 哈希。
- 验证结果：从 T146 当前代码重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件和 HUD 资源哈希一致。
- 当前产物：大小 `464,080,533` 字节，ZIP SHA-256 `c69ce680f1c5e196479a5aebaa9fd064b39c5662b64f27b27ed314cf7d602b42`；App Bundle SHA-256 `136c4902c5b1ba8f3ae5b964a986cda03b77f3c434239856ef57b9d7772afc5d`；执行文件 SHA-256 `c2ee670de3aeeb8b2e3ce75477c85313d66afa943b7bbc46867728bfbf9fa90a`。
- Tag：`task-t147-refresh-t146-package`。
- 完成时间：2026-12-09 00:55:34（Asia/Shanghai）。

<a id="t146"></a>

### T146 输入设备列表 CLI · 修改时间 2026-12-09 00:50:00（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AUD-04
- 直接前置：T144。
- 范围：增加 `--list-input-devices`，只列出可输入设备索引和名称，供用户准确设置 `DASHENG_INPUT_DEVICE`；不录音、不打开输入流。
- 明确不做：不自动选择设备、不掩盖同名歧义、不录音、不改变 T144 解析和执行路径。
- 产品裁决：不适用；只增加本地只读诊断入口。
- 写入路径：`audio_input.py`、`main.py`、`tests/test_audio_input.py`、`tests/test_cli_audio_devices.py`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：输入设备过滤、JSON 输出、CLI 不打开录音流、完整 `make test`。
- 验证结果：`--list-input-devices` 仅读取并过滤输入设备，输出 `index/name` JSON，不调用录音或会话入口；实际命令返回 2 个可输入设备，具体名称未写入证据。
- 自动回归：定向 `8 passed, 2 subtests passed`；完整 `make test` 通过 Python 541 项、973 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T146/acceptance-summary.md)。
- 构建验证：App 构建遇到两次 Apple timestamp 服务瞬时不可用，第三次重试成功；`scripts/verify_macos_app.sh` 通过。当前 T145 ZIP 早于 T146，下一收口任务刷新。
- Tag：`task-t146-input-device-list`。
- 完成时间：2026-12-09 00:50:00（Asia/Shanghai）。

<a id="t145"></a>

### T145 刷新 T144 后的本机自用 ZIP · 修改时间 2026-12-09 00:46:55（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T144 录音路径变更后的本机分发产物刷新）
- 直接前置：T144、T143。
- 范围：从 T144 当前代码重建 App 与 ZIP，复核包完整性、签名、SHA、执行文件和 HUD 资源。
- 明确不做：不改变功能、不公证、不使用 T143 旧 ZIP。
- 产品裁决：不适用；沿用方案 B。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD 哈希。
- 验证结果：从 T144 当前代码重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件和 HUD 资源哈希一致。
- 当前产物：大小 `464,080,555` 字节，ZIP SHA-256 `7d88d4abc0d044f5ad9515072ce6c4168debe19d472676283d2c4296e4c5aacc`；App Bundle SHA-256 `c26b3559f8bd078f89bf664f1ac84f1e5a9a40656539a7b471f1ae194b40ba73`；执行文件 SHA-256 `1707a00f5cc634f74373a64e4673a64cf4d980f6a15cd65a83635b34da3e2d61`。
- Tag：`task-t145-refresh-t144-package`。
- 完成时间：2026-12-09 00:46:55（Asia/Shanghai）。

<a id="t143"></a>

### T143 刷新 T142 后的本机自用 ZIP · 修改时间 2026-12-09 00:40:03（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T142 原生 helper 变更后的本机分发产物刷新）
- 直接前置：T142、T141。
- 范围：从 T142 当前代码重新构建 App 与 ZIP，复核 T141 相同的签名、压缩包、SHA、执行文件和 HUD 资源约束。
- 明确不做：不改变功能、不公证、不把 T141 旧包作为当前产物。
- 产品裁决：不适用；沿用方案 B。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App 严格签名、执行文件/HUD 哈希。
- 验证结果：从 T142 当前代码重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件和 HUD 资源哈希一致。
- 当前产物：大小 `464,077,564` 字节，ZIP SHA-256 `340c52f0babafa16be740de0a4b11f718389127c26eef615e544e81ab6078282`；App Bundle SHA-256 `af93546d488eb56a6a6ddfcb2f6f4c708069728bb2fc407e3be7837daba4d797`；执行文件 SHA-256 `3933eb161bafbe2dece7ca41e10a8a75382e2bf5b967a6211cfe99ce8230ebe5`。
- Tag：`task-t143-refresh-t142-package`。
- 完成时间：2026-12-09 00:40:03（Asia/Shanghai）。

<a id="t142"></a>

### T142 SP-08 AX 可写性只读探测 · 修改时间 2026-12-09 00:38:10（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-06
- 直接前置：T140、T141。
- 范围：为运行中 App 增加只读 AX 能力探测：first window 的 frame 是否 settable、当前焦点是否可读/可写选中文本、菜单栏与焦点是否可读；只返回布尔值、窗口数量和非敏感角色。
- 明确不做：不写 frame、不写文本、不点击菜单、不读取控件正文，不把 settable=true 当成已真实写回。
- 产品裁决：不适用；只完善诊断工具。
- 写入路径：`native/permission_helper.swift`、`permissions.py`、`scripts/probe_top20_accessibility.py`、`tests/test_top20_probe.py`、`docs/APP-ADAPTER-MATRIX.md`、`evidence/T142/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/WAITING_USER.md`。
- 验证入口：原生 helper 构建、固定 `ax-capabilities` 参数、可写性布尔校验、失败隔离、脱敏探测、完整回归、App 构建核验。
- 验证结果：新增 `ax-capabilities` 只读命令，返回 frame settable、选中文本可读/可写、菜单/焦点可读性和非敏感角色；不写窗口/文本、不点击菜单。实际运行 5 个 App：Chrome/Terminal/Finder/TextEdit 的 C2 settable 为 true，只有 TextEdit 的 C3/C4 为 true；Notes 当前无窗口。
- 自动回归：定向 `5 passed`；完整 `make test` 通过 Python 535 项、971 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T142/acceptance-summary.md)。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；真实 frame/文本写回和 C5 `AXPress` 仍未执行，继续保留 `WAITING_USER`。
- Tag：`task-t142-ax-capability-probe`。
- 完成时间：2026-12-09 00:38:10（Asia/Shanghai）。

<a id="t141"></a>

### T141 刷新 T127–T140 批次后的本机自用 ZIP · 修改时间 2026-12-09 00:34:33（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T127–T140 批次后的本机分发产物刷新）
- 直接前置：T127、T128、T129、T130、T131、T132、T133、T134、T135、T136、T137、T138、T139、T140。
- 范围：从当前代码重新构建 `.build/macos-app/DaSheng.app` 与本机 ZIP，验证 ZIP 完整性、SHA 清单、包内 App 签名、执行文件和 HUD 资源哈希，并刷新分发报告指针。
- 明确不做：不启用 Developer ID、不公证、不改变产品功能、不继续使用旧 ZIP 作为当前交付物。
- 产品裁决：不适用；沿用已批准的方案 B 本机自用路线。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`README.md`。
- 验证入口：`make test`、`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、`make package-local`、`unzip -t`、`shasum -a 256 -c`、解包 App `codesign --verify --deep --strict`、执行文件/HUD 资源哈希比对。
- 验证结果：`make package-local` 从当前 `.build/macos-app/DaSheng.app` 重建 ZIP；`unzip -t` 无错误；SHA 清单校验 OK；解包后的 App `codesign --verify --deep --strict` 通过；ZIP 内外执行文件 SHA-256 一致，HUD 配置 SHA-256 与仓库一致。
- 当前产物：`.build/local-dist/DaSheng-local.zip`，大小 `464,076,187` 字节，SHA-256 `888e3b4e3ec39e313f0f635ff5925d21bc5458171c1b066b74a8734060e05d5b`；App Bundle SHA-256 `5f6f871f8166addd5afbba99b2aaf621629d2ae95d93a007829146665905a890`；执行文件 SHA-256 `54024a5faf8810a231c803678b4d5e23954bfdc44bb8237095cafd4c71b6612a`。
- 完整回归：Python 534 项、971 个子用例，Swift 37 项通过。
- Tag：`task-t141-refresh-local-package`。
- 完成时间：2026-12-09 00:34:33（Asia/Shanghai）。

<a id="t140"></a>

### T140 SP-08 运行中 Top 20 App 只读探针 · 修改时间 2026-12-09 00:30:23（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-06
- 直接前置：T139。
- 范围：发现当前运行中的 Top 20 App，先做无弹窗 Accessibility 预检，再只读探测 C1 窗口存在与 frame、C5 菜单标题数量、C6 焦点角色；输出脱敏 JSON，不输出窗口标题、菜单标题或控件正文。
- 明确不做：不写窗口、不写文本、不点击菜单、不打开 App、不触发 Automation 授权；C2/C3/C4 和未运行/未安装 App 继续标为未测。
- 产品裁决：不适用；只新增诊断工具，不扩大产品执行能力。
- 写入路径：`scripts/probe_top20_accessibility.py`、`permissions.py`、`tests/test_top20_probe.py`、`docs/APP-ADAPTER-MATRIX.md`、`evidence/T140/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：Top 20 发现、无权限跳过、C1/C5/C6 成功与单 App 失败隔离、脱敏输出、定向回归、构建核验。
- 验证结果：工具先做无弹窗 Accessibility 预检；无权限直接跳过，任一 App 的 C1/C5/C6 失败只影响该 App。输出仅含 App、PID、窗口数量、菜单标题数量和焦点角色，不含窗口/菜单/控件正文。
- 实际探针：发现 5 个运行中的 Top 20 App；Google Chrome、Terminal、Finder、TextEdit 的 C1 成功，Notes 无窗口；5 个 App 的 C5 菜单遍历成功；Finder C6 为 `AXGroup`，TextEdit 为 `AXTextArea`，其余当前无焦点元素。
- 自动回归：定向 `4 passed`；完整 `make test` 通过 Python 534 项、971 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T140/acceptance-summary.md)。
- 边界：C2/C3/C4、真实 C5 `AXPress`、未运行/未安装 App 和 Automation 激活仍未验证，继续保留 `WAITING_USER`。
- Tag：`task-t140-sp08-readonly-probe`。
- 完成时间：2026-12-09 00:30:23（Asia/Shanghai）。

<a id="t139"></a>

### T139 Top 20 App × 动作/AX 选择器适配矩阵只读盘点 · 修改时间 2026-12-09 00:28:00（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-06
- 范围：按 M0 `SP-08` 的 Top 20 清单，整理每个 App 的已接入动作、通用 AX 选择器、当前安装/运行状态和已验证边界；只读盘点，不打开 App、不写入文本、不移动窗口。
- 明确不做：不声称完成 20×6 真实能力矩阵，不为未安装 App 补造结果，不扩大通用 AX 兜底，不改变任何运行时行为。
- 产品裁决：不适用；本任务只记录现有证据和缺口。
- 直接前置：T38、T131、T133、T135。
- 写入路径：`docs/APP-ADAPTER-MATRIX.md`、`README.md`、`reports/accessibility_spike.md`、`AGENTS.md`、`docs/WAITING_USER.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：矩阵 20 个 App 齐全、六个能力列齐全、安装/运行快照可复核、文档一致性检查、`git diff --check`。
- 验证结果：矩阵覆盖 M0 SP-08 的 20 个 App 和 C1–C6；当前机器 12 个已安装、5 个主进程运行。C1+C2 真实通过 3/20，C3+C4 真实通过 1/20，C5 按 App 真实通过 0/20，C6 真实通过 1/20；其余明确标为机制、未测或未安装，不宣称达到 G-04。
- 自动检查：矩阵结构检查输出 20 个 App、无缺失，能力列完整包含 C1–C6；USS `check-state.py docs` 和 `git diff --check` 通过。
- 等待项：Top 20 真实 20×6 验证已登记到 `WAITING_USER`；需要产品负责人有空时提供可用 App 环境并配合现场核对，不阻塞独立开发。
- Tag：`task-t139-top20-app-matrix`。
- 完成时间：2026-12-09 00:28:00（Asia/Shanghai）。

<a id="t138"></a>

### T138 修正别名创建短语被多动作规则抢占 · 修改时间 2026-12-09 00:24:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-EXT-03
- 范围：让“以后我说 X 就 A、B、C”和“记住，X 就是 A、B、C”优先命中 `custom.alias.create`，把 A、B、C 作为一条别名的目标字符串保存；目标随后由现有 `agent.multi_action` 计划执行。
- 明确不做：不新增动作 DSL、不绕过别名创建 R2 确认、不改变目标动作自身的 R1/R2/R3 风险、不允许文本或历史重跑替代确认。
- 直接前置：T137。
- 写入路径：`intent_matcher.py`、`tests/test_intent_matcher.py`、`tests/test_pipeline.py`、`evidence/T138/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：别名创建短语与普通多动作的优先级回归、别名目标保存回归、别名触发后的多步计划回归、完整 `make test`。
- 验证结果：以“以后我说”或“记住”开头的别名创建短语不再被 `agent.multi_action` 抢占；R067 保存原始大小写的目标字符串，后续触发仍由既有 `agent.multi_action` 计划执行，别名创建保持 R2 确认。
- 自动回归：定向 `172 passed, 819 subtests passed`；完整 `make test` 通过 Python 530 项、971 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T138/acceptance-summary.md)。
- 实际分类：CLI 现在输出 `custom.alias.create`、`R067`、`R2`，目标的 `Safari/Finder` 大小写保持不变。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- Tag：`task-t138-alias-creation-priority`。
- 完成时间：2026-12-09 00:24:26（Asia/Shanghai）。

<a id="t137"></a>

### T137 实现语音别名配置安全导入与导出 · 修改时间 2026-12-09 00:20:21（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-EXT-04
- 范围：对现有本地语音别名 JSON 提供 `--export-aliases PATH` 与 `--import-aliases PATH`；导入采用严格 schema/别名校验并与现有配置合并，沿用 `0700/0600` 权限和原子替换。
- 明确不做：不导入 Shell 动作、不新增自定义意图 DSL、不删除现有别名、不允许无效文件部分落盘、不把别名正文写入日志或证据。
- 产品裁决：按产品负责人 2026-12-09 的默认规则采用推荐项——先交付现有别名配置的安全导入/导出子集，不弹窗追加可选裁决。
- 直接前置：无。
- 写入路径：`alias_store.py`、`main.py`、`tests/test_alias_store.py`、`tests/test_cli_alias_config.py`、`README.md`、`evidence/T137/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：导入合并/覆盖计数、无效文件不覆盖、权限继承、CLI 导入导出、完整 `make test`。
- 验证结果：`--export-aliases` 写出严格配置、`0700/0600` 权限和原子文件；`--import-aliases` 严格校验版本/别名/目标后与现有配置合并，保留未提及别名并返回导入/覆盖数量。无效配置不会改变现有文件，终端不打印别名正文。
- 自动回归：定向 `10 passed, 4 subtests passed`；完整 `make test` 通过 Python 529 项、971 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T137/acceptance-summary.md)。
- CLI 实际验证：从当前配置导出 1 条别名，重新读取校验通过，文件权限 `600`，随后删除导出文件并确认无残留；输出未包含别名正文。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- Tag：`task-t137-alias-config-io`。
- 完成时间：2026-12-09 00:20:21（Asia/Shanghai）。

<a id="t136"></a>

### T136 接入三个 App 的打开与三栏布局多步计划 · 修改时间 2026-12-09 00:15:21（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-01
- 范围：把“打开 A、B 和 C，三栏平铺”解析为三个安全的 `app.open` 步骤和一个携带三个 App 名与 `three_columns` 方向的 `window.layout_multi` 步骤；总步骤不超过现有五步上限。
- 明确不做：不支持四个及以上 App、未命名窗口、重复 App、未指定打开动作或无法唯一识别的名称；布局步骤不重新启动或切换未知 App；不改变 R1/R2/R3、失败停止和现有两 App 多步路径。
- 产品裁决：按产品负责人 2026-12-09 00:12:47 的默认规则采用推荐项——接入三 App 多步计划，不弹窗追加可选裁决。
- 直接前置：T135。
- 写入路径：`intent_matcher.py`、`tests/test_intent_matcher.py`、`tests/test_orchestration.py`、`evidence/T136/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：三 App 打开槽位回归、四步计划生成、失败停止、完整 `make test`。
- 验证结果：“打开 A、B 和 C，三栏平铺”生成三个 `app.open` 和一个携带三个 App 名及 `three_columns` 的 `window.layout_multi`，总步数为 4；重复 App 被拒绝，现有两 App 多步路径保持通过。
- 自动回归：定向 `171 passed, 819 subtests passed`；完整 `make test` 通过 Python 524 项、971 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T136/acceptance-summary.md)。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- 未冒充实测：本轮没有新增真实 App 打开操作；底层三栏 frame 写回复用 T135 的真实 AX 证据，Automation 授权状态未改变。
- Tag：`task-t136-three-app-open-layout`。
- 完成时间：2026-12-09 00:15:21（Asia/Shanghai）。

<a id="t135"></a>

### T135 实现三个明确命名 App 的安全三栏布局 · 修改时间 2026-12-09 00:11:32（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03
- 范围：对三个明确命名、当前已运行且名称唯一的 App，按用户给出的从左到右顺序写入当前显示器可见区域的三等分栏；复用 T131/T132 的 Automation 激活、PID 绑定和 AX frame 写回。
- 明确不做：不枚举窗口、不猜测 App、不打开或重启目标 App；不支持四个及以上窗口、未命名窗口、当前未运行或重复 App；任一 App 激活或写回失败时立即停止并报告已移动数量；不改变 R1/R2/R3、确认来源和现有两 App 布局。
- 产品裁决：按产品负责人 2026-12-09 00:07:18 的默认规则采用推荐项——只实现三栏布局，不弹窗追加可选裁决。
- 直接前置：T131、T132。
- 写入路径：`window_layout.py`、`intent_matcher.py`、`native/permission_helper.swift`、`tests/test_window_layout.py`、`tests/test_intent_matcher.py`、`tests/test_pipeline.py`、`evidence/T135/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：三栏布局单元回归、三 App 语音槽位与主链路回归、`make test`、`scripts/verify_macos_app.sh`。
- 验证结果：三个明确命名且已运行的 App 按用户顺序放到当前显示器可见区域的左、中、右三等分栏；重复 App、未运行 App、失焦/激活失败和任一 AX 写回失败都会停止，并报告已移动的 App。两个 App 布局、R1 风险和现有主链路保持不变。
- 自动回归：定向 `127 passed, 796 subtests passed`；完整 `make test` 通过 Python 522 项、971 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T135/acceptance-summary.md)。
- 真实 AX：Finder、Terminal、TextEdit 三窗口分别落到 `x=0/661/1322`，宽度约三等分；原 frame 全部恢复，`restored=True`。
- 未冒充实测：完整激活链路本次遇到 macOS Automation 授权超时，未记作已授权现场通过；只验证了真实 AX frame 写回、失败停止和自动回归。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- Tag：`task-t135-three-app-layout`。
- 完成时间：2026-12-09 00:11:32（Asia/Shanghai）。

<a id="t134"></a>

### T134 实现单目标 R3 删除到废纸篓 · 修改时间 2026-12-09 00:05:28（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-07
- 范围：产品负责人批准后，对单个明确存在、位于当前用户主目录内且不在受保护目录根部的文件或文件夹移动到 macOS 废纸篓；使用现有 R3 卡片、倒计时、GUI-only 确认来源和审计门禁。
- 明确不做：不永久删除、不调用 `rm`、不清空废纸篓、不支持通配符/批量/系统目录/符号链接/根目录/主目录或常用顶层目录本身；语音、文本注入、历史重跑和脚本点击不能放行。
- 产品裁决：产品负责人于 2026-12-08T23:56:51+08:00 实际提交 `A`，批准上述单目标 R3 子集和项目专用临时文件真实验证；决定记录见 `evidence/T134/20261208-trash-scope/prompt-20261208-235651-trash-scope.json`。
- 直接前置：T91、T93。
- 写入路径：`file_trash.py`、`permissions.py`、`native/permission_helper.swift`、`orchestration_actions.py`、`main.py`、`intent_matcher.py`、`tests/test_file_trash.py`、`tests/test_permissions.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`reports/coverage.md`、`evidence/T134/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：路径拒绝与 R3 来源回归、项目临时文件真实废纸篓验证、`make test`、`scripts/verify_macos_app.sh`。
- 验证结果：`file.trash` 只接受单个明确路径；拒绝主目录、常用顶层目录、受保护系统目录、符号链接、通配符、上级目录跳转和主目录外目标。执行前创建 R3 计划并复用现有 HUD 一次性 GUI 令牌、15 秒倒计时和 T93 审计；语音、终端文本、历史重跑和脚本来源不能放行。
- 自动回归：定向 `8 passed, 7 subtests passed`；完整 `make test` 通过 Python 518 项、969 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T134/acceptance-summary.md)。
- 真实废纸篓：项目专用临时文件经生产路径移动到当前用户废纸篓，核验原路径消失、废纸篓副本存在；随后恢复到项目临时目录并清理，最终 `residue=False`。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过 Info.plist、严格签名和资源核验；本机 ZIP 仍待批次收口刷新。
- 未冒充实测：本轮未让产品负责人再次点击真实 HUD R3 按钮；GUI 来源令牌一次性消费、错误令牌/步骤拒绝和其他 R3 语音拒绝由现有编排回归覆盖。
- Tag：`task-t134-safe-trash`。
- 完成时间：2026-12-09 00:05:28（Asia/Shanghai）。

<a id="t133"></a>

### T133 实现 Safari/Chrome/Terminal 标签页安全子集 · 修改时间 2026-12-08 23:53:09（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-04
- 范围：当前前台为 Safari、Google Chrome 或 Terminal 时，读取真实 AX 菜单标题，只对唯一匹配的“新建/关闭/恢复标签页”和“下一个/上一个标签页”菜单项执行。
- 明确不做：不支持关闭其他标签页、按序号/标题跳转、其他浏览器或编辑器；菜单项缺失、匹配不唯一或 App 不在支持清单时明确提示；不猜测坐标、不注入快捷键、不改 R2/R3。
- 直接前置：T38。
- 写入路径：`tab_control.py`、`permissions.py`、`main.py`、`intent_matcher.py`、`tests/test_tab_control.py`、`tests/test_permissions.py`、`tests/test_pipeline.py`、`reports/coverage.md`、`evidence/T133/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：标签页菜单选择/失败停止回归、主链路路由、`make test`、`scripts/verify_macos_app.sh`。
- 验证结果：支持三个前台 App 的 new/close/reopen/next/prev 标签页动作；从真实 AX 菜单标题中只选择唯一匹配项。未适配 App、关闭其他标签、按序号/标题跳转、缺失或多候选菜单均不执行。
- 自动回归：定向 `7 passed, 7 subtests passed`；完整 `make test` 通过 Python 510 项、962 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T133/acceptance-summary.md)。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- 未冒充实测：本轮未新增真实标签页菜单操作；动态菜单选择和失败停止由自动回归覆盖，底层 AX 菜单遍历/调用复用 T38。
- Tag：`task-t133-safe-tab-control`。
- 完成时间：2026-12-08 23:53:09（Asia/Shanghai）。

<a id="t132"></a>

### T132 接入多步计划中的双 App 打开与布局 · 修改时间 2026-12-08 23:48:49（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03、FR-AGENT-01
- 范围：把“打开 A 和 B，左右分屏/上下分屏”解析为两个安全的 `app.open` 步骤和一个携带 App 名与布局方向的 `window.layout_multi` 步骤；编排执行器复用 T131 的安全双 App 布局。
- 明确不做：不支持未命名窗口或三个以上窗口；不在布局步骤重新启动/切换未知 App；不改变 R2/R3、确认来源、失败停止或单步布局路径。
- 直接前置：T131。
- 写入路径：`intent_matcher.py`、`orchestration_actions.py`、`tests/test_intent_matcher.py`、`tests/test_orchestration.py`、`evidence/T132/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：多步槽位、编排执行器、失败停止、主链路回归、`make test`、`scripts/verify_macos_app.sh`。
- 验证结果：“打开 A 和 B，左右分屏”生成两个 `app.open` 和一个携带 App 名/布局方向的 `window.layout_multi`；编排执行器复用 T131，成功返回布局结果，失败返回可定位错误并停止后续步骤。
- 自动回归：定向 `3 passed`；完整 `make test` 通过 Python 503 项、955 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T132/acceptance-summary.md)。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- Tag：`task-t132-multi-action-app-layout`。
- 完成时间：2026-12-08 23:48:49（Asia/Shanghai）。

<a id="t131"></a>

### T131 实现两个已运行 App 的安全窗口布局 · 修改时间 2026-12-08 23:44:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-03
- 范围：执行明确命名的两个已运行 App 的左右并排或上下布局；先通过现有 Accessibility AppleEvents 激活并取得 PID，再用带 PID 的 AX frame 写回移动各自第一个窗口。
- 明确不做：不枚举或猜测未命名窗口；不支持超过两个 App 的网格；目标 App 未运行、名称歧义、App 未安装、同一 App 重复或窗口写回失败时明确拒绝/停止；不改变 R2/R3、确认来源或现有单窗口操作。
- 直接前置：T38、T39。
- 写入路径：`window_layout.py`、`main.py`、`intent_matcher.py`、`tests/test_window_layout.py`、`tests/test_pipeline.py`、`tests/test_intent_matcher.py`、`reports/coverage.md`、`evidence/T131/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：布局执行器定向回归、意图槽位定向回归、主链路路由回归、`make test`、`scripts/verify_macos_app.sh`。
- 验证结果：明确命名的两个已运行 App 可执行左右或上下布局；执行器逐 App 复用 Automation 激活取得 PID，再用 AX frame 写回。未运行、未安装、歧义、重复、超两窗口网格和写回失败均停止；第二个 App 失败时会报告第一个 App 已移动的真实状态。
- 自动回归：定向 `121 passed, 794 subtests passed`；完整 `make test` 通过 Python 501 项、955 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T131/acceptance-summary.md)。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- 未冒充实测：本轮没有新增真实双 App 窗口移动；组合层行为由自动回归覆盖，底层 Automation 与 AX frame 写回复用 T39/T38 已验收能力。
- Tag：`task-t131-two-app-layout`。
- 完成时间：2026-12-08 23:44:47（Asia/Shanghai）。

<a id="t130"></a>

### T130 强化普通口述写入的 AX 上下文校验 · 修改时间 2026-12-08 23:38:03（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TXT-01、FR-TXT-02、FR-TXT-07
- 范围：非显式口述模式下的“帮我写/写/输入”、重复最近口述、删除和撤销，在标准 AX 可编辑控件中写前捕获当前上下文令牌；文本写入用原子替换保留周边原文，控件不支持标准文本上下文时保留现有 `AXSelectedText` 写入降级，不新增 CGEvent 或剪贴板注入。
- 明确不做：不扩大可写 App 清单；不改变安全输入、焦点变化、文本变化拒执；不改变 R2/R3、确认来源、口述模式、长口述分段或剪贴板行为。
- 直接前置：T123、T125、T126。
- 写入路径：`main.py`、`tests/test_pipeline.py`、`evidence/T130/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：非口述写入上下文回归、上下文变化拒执、受限控件降级、重复口述上下文回归、完整 `make test`、`scripts/verify_macos_app.sh`。
- 验证结果：普通“帮我写/写/输入”、模式外重复、删除和撤销都会先读取标准 AX 上下文令牌；普通写入走 `replace_text_value` 原子写回，受限控件读取上下文失败时继续使用既有 `AXSelectedText` 写入降级。新增失败回归覆盖普通口述、重复、删除、撤销和受限控件降级。
- 自动回归：定向 `183 passed, 25 subtests passed`；完整 `make test` 通过 Python 494 项、949 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T130/acceptance-summary.md)。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- Tag：`task-t130-safe-generic-dictation-context`。
- 完成时间：2026-12-08 23:38:03（Asia/Shanghai）。

<a id="t129"></a>

### T129 对齐冻结版缺口盘点与唯一任务台账 · 修改时间 2026-12-08 23:33:55（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（冻结版未实现清单与 `TASKS.md` 唯一状态源一致性修复）
- 范围：按当前 `TASKS.md` 的实际状态更新 `prd_v1.0.md` 中已通过、部分实现、仍等待和仍阻塞的条目；清除“任务已 PASSED 但缺口清单仍写未实现”的漂移，不改变代码、冻结参数或需求语义。
- 明确不做：不把机制验证写成冻结参数达标；不为空占位符补值；不把 T111、外部 Mac、NFR/S 或签字项改绿；不改变业务实现。
- 直接前置：T128；以 `TASKS.md` 为唯一任务状态源。
- 写入路径：`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`check-state.py docs`、等待清单双向集合回归、PRD 编号覆盖、人工逐条核对 `TASKS.md` 状态与缺口判定。
- 验证结果：`prd_v1.0.md` 改为只列残余缺口，已由 PASSED 任务完整关闭的 FR-AUD-07、FR-SYS-03、FR-SYS-06、FR-SYS-08、FR-RISK-01、FR-RISK-08、FR-PRIV-04 等完成行已删除；T90/T91/T93/T94/T98/T100/T101/T109/T113/T115 等机制与冻结参数、正式证据分开表述。T124 最终交付补挂 `task-t124-explicit-dictation-mode-final`，旧 tag 保留不动。
- 自动检查：`check-state.py docs`、`test_waiting_user_inventory.py`、PRD 编号覆盖均通过；`git diff --check` 无错误。
- Tag：`task-t129-frozen-gap-reconciliation`。
- 完成时间：2026-12-08 23:33:55（Asia/Shanghai）。

<a id="t124"></a>

### T124 实现显式口述模式与指令消歧 · 修改时间 2026-12-08 23:30:12（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-05、FR-VOICE-06
- 范围：通过明确的进入/退出口令维护会话级口述模式；模式内普通转写绕过 ASR 命令纠错、别名、详细追问、剪贴板朗读和普通会话分流，直接进入 T123 安全 AX 写入；标点、换行、删除、撤销、重做和重复口述仍作为控制命令执行。
- 明确不做：不实现 T57 的按住说话、唤醒词、VAD 或五态状态机；不改变 R2/R3、确认窗口、AX 安全门禁或剪贴板行为；不补写冻结参数 `F-16`。
- 直接前置：T123 安全文本编辑；T57 按产品决定保持 `PENDING`。
- 写入路径：`main.py`、`app_engine.py`、`intent_matcher.py`、`asr_normalize.py`、`tests/test_pipeline.py`、`tests/test_app_engine.py`、`tests/test_intent_matcher.py`、`tests/test_asr_normalize.py`、`docs/superpowers/specs/2026-12-08-explicit-dictation-mode-design.md`、`docs/superpowers/plans/2026-12-08-explicit-dictation-mode.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：口述模式定向 Python 回归、真实 TextEdit + Computer Use、App 内 ASR 文本注入回归、`make test`、`scripts/verify_macos_app.sh`。
- 自动回归：定向 `10 passed, 14 subtests passed`；最终完整 `make test` 通过 Python 454 项、930 个子用例，Swift 36 项。失败回归覆盖“口述模式被前缀规则吃掉”、`HeadlessEngine._match_intent` 上下文签名、模式内普通正文写入、标点 R038、控制词不变成正文和退出恢复普通命令。
- 现场验收：产品负责人真实语音说“口述模式”和正文，TextEdit 写入正文；随后真实语音说“逗号、句号、换行、删掉上一句、退出口述”，最终 TextEdit 恢复为“记录：第一句。第二句。”，HUD 显示已退出口述模式。ASR 对正文的实际措辞与脚本预期不同，但未触发 LLM 或系统命令。证据：[验收摘要](../evidence/T124/acceptance-summary.md)、[正文截图](../evidence/T124/textedit-dictation-body.png)、[最终状态截图](../evidence/T124/textedit-dictation-controls-final.png)、[弹窗记录](../evidence/T124/20261208-075552/prompt-20261208-075713-dictation-mode-controls.json)。
- 当前构建：`.build/macos-app/DaSheng.app` 已从本任务代码重建并通过 `scripts/verify_macos_app.sh`；本机 ZIP 仍待批次收口刷新。
- 审查结论：`task-t124-explicit-dictation-mode` 是审查前历史 tag，必须保留但不得作为最终交付证据；其审查发现由 T125 修复。
- 最终交付：T125 修复提交 `8c6108f` 同时作为 T124 的最终修正结果；旧 tag 保留，不移动或删除。
- Tag：`task-t124-explicit-dictation-mode-final`（指向 `8c6108f`）；历史 tag `task-t124-explicit-dictation-mode` 保留并标记为 `invalidated: 待复核`。
- 完成时间：2026-12-08 08:16:03（Asia/Shanghai）。

<a id="t128"></a>

### T128 完成本人真实语音长口述验收 · 修改时间 2026-12-08 23:26:21（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TXT-05
- 范围：按固定脚本由产品负责人本人使用真实麦克风、Whisper、App 和 TextEdit 完成长口述。初始现场门槛为 180 秒；实际录音约 105.058 秒后，产品负责人于 2026-12-08T23:25:55+08:00 明确裁定“105秒足够了.请标记为成功.”，该决定只作为当前本机自用验收。
- 明确不做：不使用合成语音、终端文本注入或自动测试代替本人真实语音；不保存或提交录音；不把 105 秒写成冻结值，不回填 `F-17`，不改写冻结版正式 3 分钟/来源/签字门槛。
- 直接前置：T127。
- 写入路径：`docs/acceptance-prompts/T128-live-long-dictation.md`、`docs/acceptance-prompts/T128-long-dictation-script.txt`、`evidence/T128/`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：产品负责人真实连续口述、App `recording_complete.duration` 日志、TextEdit 首尾与分段截图、现场弹窗记录。
- 验证结果：上一轮真实录音 engine log 记录 `23:22:33.227` 到 `23:24:18.285`，时长 `105.058 秒`。首轮因低于当时 180 秒门槛封存为 fail；产品负责人随后在当前聊天明确接受 105 秒并要求标记成功，因此按新裁决封存新的 pass 轮次。失败记录和成功记录均保留，不覆盖历史。
- 证据：[成功 record.json](../evidence/T128/20261208-232602/record.json)、[负责人裁决](../evidence/T128/20261208-232602/owner-decision.json)、[原始录音事件](../evidence/T128/20261208-232004/engine-events.jsonl)、[保留的 fail record.json](../evidence/T128/20261208-232004/record.json)。
- 当前构建：成功轮次记录 App bundle SHA-256 `2ff46fe21018caf67709834099d5a5f1cbbaf190e9c21c127ca19089a9a64aee`，source commit `3b9b3fc2ae5ea16dbf9e7aa221a24b0afc7086a3`。
- Tag：`task-t128-live-long-dictation`。
- 完成时间：2026-12-08 23:26:21（Asia/Shanghai）。

<a id="t127"></a>

### T127 实现长口述句末分段与 180 秒不截断 · 修改时间 2026-12-08 23:15:48（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TXT-05
- 范围：在显式口述模式中，对完整转写按句末标点自动插入段落分隔，保留原有字符、标点和尾部内容；临时阈值为每 3 句一段并保持可配置。终端与 App 录音链路必须证明至少 180 秒音频可完整写入 WAV，不因时长上限静默截断。
- 明确不做：不引入 VAD、AEC、唤醒词、PTT 或流式 ASR；不改变 HUD“点击开始/停止”录音方式；不使用固定字数硬切；不把 3 分钟、3 句阈值或草案语义回填为冻结参数。
- 产品裁决：产品负责人于 2026-12-08T23:10:09+08:00 实际选择 `A`，批准句末分段、保留全部字符、临时 3 句阈值和至少 180 秒不截断回归；真实本人连续 3 分钟语音仍是独立现场验收，不由自动测试代替。
- 直接前置：T125；T35 的流式改码仍 `BLOCKED`，T57 按产品决定保持 `PENDING`。
- 写入路径：`text_editing.py`、`main.py`、`tests/test_text_editing.py`、`tests/test_pipeline.py`、`tests/test_long_dictation.py`、`README.md`、`docs/acceptance-prompts/T127-long-dictation-basis.md`、`evidence/T127/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：句末分段与尾部保留回归、终端 180 秒 WAV 帧数回归、App headless 180 秒 WAV 帧数回归、`make test`、`scripts/verify_macos_app.sh`。
- 验证结果：显式口述模式在完整转写后按每 3 个句末标点插入 `\n\n`，默认阈值可通过 `DASHENG_DICTATION_PARAGRAPH_SENTENCES` 配置为 1–20；分段只插入分隔，不删除、替换或重排原字符，已有段落边界重置计数，小数点和句末引号处理有回归。
- 长录音验证：终端 `record_audio` 与 App `HeadlessEngine._record_audio` 均用 16 kHz 单声道 180 秒数据验证输出 WAV 为 `2,880,000` 帧，并校验首尾样本仍在；没有新增录音时长上限或尾部截断。
- 自动回归：定向 `145 passed, 13 subtests passed`；完整 `make test` 通过 Python 489 项、949 个子用例，Swift 37 项。证据：[验收摘要](../evidence/T127/acceptance-summary.md)。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- 未冒充实测：本轮没有本人连续 3 分钟语音。该现场验收独立登记为 T128，T127 只证明分段机制和 180 秒录音缓冲不截断。
- Tag：`task-t127-long-dictation-segmentation`。
- 完成时间：2026-12-08 23:15:48（Asia/Shanghai）。

<a id="t126"></a>

### T126 实现冻结版安全文本改写闭环 · 修改时间 2026-12-08 23:04:24（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TXT-04、FR-TXT-07
- 范围：仅对当前选中文本或最近一次成功口述执行“更正式、更口语、缩短一半、翻译成英文、改成要点列表”；复用 T123 的 AX 上下文令牌写回，改写前保留原文快照，失败或上下文变化不覆盖原文，后续说“撤销”可在文本未继续变化时恢复原文。
- 明确不做：不实现扩写、其他目标语言、表格、剪贴板改写或长口述分段；不改变 R2/R3、确认来源、15 秒窗口、云端同意默认值或历史重跑；不把草案语义写成冻结参数达标。
- 产品裁决：产品负责人于 2026-12-08T22:46:29+08:00 实际提交 `A`，批准把草案五种改写语义用于本片；决定记录见 `evidence/T126/20261208-text-rewrite-basis/prompt-20261208-224629-text-rewrite-basis.json`。冻结版 §5.3 的 `⟨F-17⟩` 和六方签字仍未完成，本任务只交付机制，不宣称冻结版整体达标。
- 直接前置：T123、T125；T111/FR-PRIV-08 继续保持 `WAITING_USER`，本片只复用现有云端显式同意门禁，不自行开启云端。
- 写入路径：`text_rewriting.py`、`text_editing.py`、`permissions.py`、`main.py`、`intent_matcher.py`、`tests/test_text_rewriting.py`、`tests/test_text_editing.py`、`tests/test_permissions.py`、`tests/test_pipeline.py`、`tests/test_intent_matcher.py`、`reports/coverage.md`、`docs/acceptance-prompts/T126-text-rewrite-basis.md`、`evidence/T126/acceptance-summary.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：改写定向回归、意图分类、`make test`、`scripts/verify_macos_app.sh`、TextEdit/Computer Use 与最终 App 现场闭环。
- 验证结果：五种获准改写均已接入独立执行路由；只处理当前非空选区或与完整文本、起止位置完全匹配的最近成功口述。云端调用前捕获 AX 上下文，返回后再次校验令牌；未同意云端、空结果、未产生变化、缩短后仍超过原文一半、上下文变化和写回异常均不覆盖原文。成功写回后保存本次原文与完整改写文本快照，用户随后说“撤销”可在文本未被继续修改时恢复。
- 自动回归：定向 `192 passed, 800 subtests passed`；完整 `make test` 通过 Python 479 项、949 个子用例，Swift 37 项。失败回归覆盖 `test_recognized_but_unapproved_variants_are_rejected_before_cloud_or_write`、`test_rewrite_prompt_treats_selected_text_as_untrusted_data`、`test_context_change_during_rewrite_never_calls_replace`、`test_shorten_that_is_not_shorter_keeps_original_text`、`test_undo_never_overwrites_text_changed_after_rewrite`、`test_dictation_captures_post_write_insertion_for_later_rewrite`、`test_direct_formal_and_casual_rewrite_phrases_match`、`test_text_rewrite_cloud_consent_failure_keeps_original`。
- 真实云端：使用本机现有配置和 GUI 已开启的云端同意状态执行一次无私有内容的正式化 smoke test，成功返回并通过约束校验；AX 替换回调调用 1 次，输入 21 字符、替换结果 18 字符。证据与结论不包含原文、模型输出或密钥：[验收摘要](../evidence/T126/acceptance-summary.md)。
- 密钥检查：以本机 Key 精确值执行文件名-only 扫描，当前跟踪文件命中 0、历史提交命中 0；`.env` 仍由 `.gitignore` 排除，未输出或记录 Key 值。
- 构建验证：`.build/macos-app/DaSheng.app` 已从当前工作树重建，`scripts/build_macos_app.sh` 和 `scripts/verify_macos_app.sh` 通过；本机 ZIP 仍待批次收口刷新。
- 现场说明：Computer Use 已建立 TextEdit 选区并启动最新 App，但合成语音回合被环境中的无关说话覆盖，未识别为目标命令，因此不作为通过证据，也未发生测试写回。真实 AX 写回复用 T123 已验证的 `replace_text_value` 路径，本任务新增调用与失败门禁由自动回归覆盖；不宣称本轮新增真实语音通过。
- Tag：`task-t126-safe-text-rewrite`
- 完成时间：2026-12-08 23:04:24（Asia/Shanghai）

<a id="t125"></a>

### T125 口述模式安全加固 · 修改时间 2026-12-08 08:16:03（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-05、FR-VOICE-06
- 范围：修复 T124 审查发现的历史泄露、问句/前缀错误分流、段落控制词、模式命令与待确认编排优先级，以及口述写入未绑定 AX 上下文的问题。
- 明确不做：不改变 R2/R3、删除算法、冻结参数或 T57 交互。
- 直接前置：T124；审查结论要求新增失败回归后才可继续。
- 写入路径：`main.py`、`app_engine.py`、`intent_matcher.py`、`permissions.py`、`orchestration_actions.py`、`text_editing.py`、`tests/test_pipeline.py`、`tests/test_app_engine.py`、`tests/test_intent_matcher.py`、`tests/test_permissions.py`、`tests/test_text_editing.py`、`macos/DaShengApp/Sources/DaShengApp/Models.swift`、`EngineClient.swift`、`Tests/DaShengAppTests/ProtocolTests.swift`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：审查问题对应失败回归、真实 TextEdit/Computer Use、`make test`、`swift test`、`scripts/verify_macos_app.sh`。
- 验证结果：口述正文在 `turn_completed` 中标记 `history_eligible=false`，Swift 历史存储不写入；模式分支先于问号/前缀，问句和“写一封信”均原样直写；控制词分类复用现有规则；口述/重复写入携带录音前捕获的 AX 上下文令牌，上下文变化无写回；模式命令优先于待确认编排。
- 自动回归：`make test` 通过 Python 464 项、937 个子用例，Swift 37 项；新增回归覆盖 `test_dictation_mode_text_bypasses_question_and_prefix_rules`、`test_dictation_mode_paragraph_controls_are_not_body_text`、`test_dictation_turn_is_not_history_eligible`、`testDictationTurnCompletedDoesNotPersistHistory`、`test_dictation_context_inserts_at_captured_cursor`、`test_stale_dictation_context_never_calls_replace`、`test_mode_command_precedes_pending_orchestration`。
- 现场复核：最终 App 真实语音进入口述模式并写入正文；此前的控制词序列也已验证标点、换行、删除和退出。当前 App 已验证未再出现 `_match_intent` 参数错误。证据：[安全修复后正文](../evidence/T124/textedit-safety-final.png)、[安全修复后 HUD](../evidence/T124/hud-safety-final.png)。
- Tag：`task-t125-dictation-safety-hardening`
- 完成时间：2026-12-08 08:16:03（Asia/Shanghai）

<a id="t123"></a>

### T123 实现冻结版安全文本编辑 · 修改时间 2026-12-08 01:18:09（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TXT-03
- 范围：在当前前台标准 AX 可编辑控件中执行删除上一句、删除上一段、删除最后 N 个字符、全部删除、撤销、重做和重复最近一次成功口述；不改剪贴板、不模拟退格、不注入坐标，不在日志、审计或历史中保存读取到的文本正文。
- 明确不做：不实现改写、翻译、长口述分段；不改变 R2/R3 判定、确认来源、30 秒确认窗口或 F-24 临时值；不把上下文变化、安全输入或无标准 AX 文本值降级为盲删。
- 直接前置：现有 Accessibility 文本读写与 R2/R3 编排基线。
- 写入路径：`text_editing.py`、`permissions.py`、`native/permission_helper.swift`、`native/accessibility_fixture.swift`、`main.py`、`intent_matcher.py`、`orchestration.py`、`orchestration_actions.py`、`tests/test_text_editing.py`、`tests/test_permissions.py`、`tests/test_pipeline.py`、`tests/test_intent_matcher.py`、`tests/test_orchestration.py`、`tests/test_native_text_edit.py`、`tests/test_intent_coverage_report.py`、`tests/fixtures/intent_cases.json`、`tools/generate_intent_coverage.py`、`reports/coverage.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`.venv/bin/python -m pytest -q tests/test_text_editing.py tests/test_permissions.py tests/test_pipeline.py tests/test_intent_matcher.py tests/test_orchestration.py`、`make test`、`scripts/verify_macos_app.sh`、Computer Use TextEdit 现场检查、产品负责人真实语音闭环。
- 验证结果：上下文令牌覆盖 PID、角色、文本摘要、选区和窗口/控件路径指纹；UTF-16 与 Python Unicode 标量双向转换保留组合字符和 ZWJ Emoji。写前重新校验，安全输入、相同文本框切换或上下文变化均无写回；删除全部在单步和多动作计划中仍为 R2，必须确认后才调用执行器。只有成功 `text.dictate` 更新 `last_inserted_text`，重复命令只再次写入该内容。撤销/重做主路径先验证安全输入和标准文本焦点。
- 自动回归：定向执行层回归 `204 passed, 805 subtests passed`；审查修复后的完整 `make test` 通过 Python 446 项、924 个子用例，Swift 36 项。负例覆盖 `test_delete_all_requires_r2_confirmation`、`test_text_edit_context_changed_keeps_original_text`、`test_unsafe_secure_field_never_calls_replace`、`test_repeat_inserts_last_successful_dictation_only`、`test_delete_all_remains_r2_inside_multi_action_plan`、`test_identical_text_fields_cannot_reuse_context_token_after_focus_change`、`test_text_history_rejects_non_text_focus`、`test_text_history_rejects_secure_field`。
- GUI 现场：Computer Use 在 TextEdit 固定文本上逐步观察到删除上一句、撤销、重做、删除上一段、删除最后三个字、首次口述写入和重复写入；固定文本仅删除目标边界，不触碰其他文本。证据：[验收摘要](../evidence/T123/acceptance-summary.md)、[删除句子](../evidence/T123/textedit-delete-sentence.png)、[撤销](../evidence/T123/textedit-undo.png)、[重做](../evidence/T123/textedit-redo.png)、[删除段落](../evidence/T123/textedit-delete-paragraph.png)、[删除三个字符](../evidence/T123/textedit-delete-3-chars.png)、[重复写入](../evidence/T123/textedit-repeat-dictation.png)。
- 真实语音：本机合成语音被 Whisper 误识别为“删掉上依据”，只记否定结果，不作通过证据。独立审查修复前，产品负责人本人真实语音已验证一次；修复 Unicode 和控件令牌后又重新构建 App 并复核，HUD 识别“删除上一句”，TextEdit 只删除末尾“第二段。”，负责人于 2026-12-08T01:17:34+08:00 实际提交“我已确认/继续”。证据：[修复后本人语音 HUD](../evidence/T123/app-review-fix-owner-voice.png)、[修复后 TextEdit](../evidence/T123/textedit-review-fix-owner-voice.png)、[弹窗记录](../evidence/T123/20261208-011411/prompt-20261208-011734-review-fix-voice.json)。
- 当前构建：`.build/macos-app/DaSheng.app` 已从审查修复后的任务代码重建，`scripts/verify_macos_app.sh` 通过；本机 ZIP 留到批次收口刷新，不把 T122 旧 ZIP 当作 T123 当前交付物。
- Tag：`task-t123-safe-text-editing`
- 完成时间：2026-12-08 01:18:09（Asia/Shanghai）

<a id="t122"></a>

### T122 刷新最新安全修复后的本机自用包 · 修改时间 2026-12-08 00:25:41（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T90/T91/T93/T105 完成后的本机构建产物刷新）
- 范围：从最新代码和已验收 App 重建本机自用 ZIP，严格验证 App 签名、ZIP 完整性、压缩包内 App 签名、执行文件/HUD 资源一致性和 SHA-256，并刷新分发报告。
- 明确不做：不启用 Developer ID、不公证、不改变产品功能、不把旧包继续当当前产物。
- 直接前置：T90、T91、T93、T105。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make test`、`scripts/verify_macos_app.sh`、`make package-local`、`unzip -t`、压缩包 App 的 `codesign --verify --deep --strict`、`shasum -a 256 -c`、ZIP 内执行文件与 HUD 资源哈希比对。
- 验证结果：完整 `make test` 通过 Python 410 项、910 个子用例，Swift 36 项。`make package-local` 成功；`unzip -t` 无错误；SHA 清单校验 OK；解包后的 App 严格签名验证通过；ZIP 内外可执行文件 SHA-256 均为 `bdfcd7589fb36495c75c24445f6585afdb43474986680fb4793feaaa9b6cba7e`；HUD 配置 SHA-256 均为 `b8b225b8aeee07be1e20d98dca8e1853ff58575fea77bf9e2f8bc516c05528ac`。
- 当前 ZIP：`.build/local-dist/DaSheng-local.zip`，大小 `464,030,077` 字节；SHA-256 `6d4fd9864081d2f21054d9f3818572e06611b989084a5e0f6e42697b00898076`。App Bundle SHA-256 `2fcb3c26a577ef3796dd55fcc8740c3daa26f856bf1d4c7f88129f5a37f9e047`。
- Tag：`task-t122-refresh-local-package`
- 完成时间：2026-12-08 00:25:41（Asia/Shanghai）

<a id="t105"></a>

### T105 Wi-Fi 开关与重启安全子集 · 修改时间 2026-12-08 00:12:34（Asia/Shanghai）

- 状态：EXCLUDED
- PRD 需求：FR-SYS-04
- 范围：产品负责人于 2026-12-07 17:00:29 明确回复“T105 永久搁置。不开发。”撤下 Wi-Fi 开关/重启执行；保留已授权的只读 Wi-Fi 状态查询与 R016 识别，识别后明确提示“仅完成识别，未执行网络切换”。
- 明确不做：不关闭、开启或重启 Wi-Fi；不迁移到 CoreWLAN；不实现蓝牙控制；不采集或保存网络凭据。
- 直接前置：无。
- 写入路径：`fastpath.py`、`orchestration_actions.py`、`main.py`、`intent_matcher.py`、`tests/test_fastpath.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`reports/coverage.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/PRD-TRACEABILITY.md`。
- 验证入口：R016 识别仍命中；单步语音明确提示仅识别且不生成 R2 确认；多步入口 fail-closed；只读 Wi-Fi 状态查询仍可用；`make test`。
- 验证进展：代码已撤下 Wi-Fi 写入命令和编排 handler；单步路径不再生成执行确认卡片，多步路径返回“仅完成识别”失败；覆盖报告已更新为仅识别。定向回归 `219 passed, 832 subtests passed`；本批完整回归通过 Python 389 项、900 个子用例和 Swift 35 项。
- 答复证据：`evidence/T105/20261207-165339/record.json`；弹窗按钮为“跳过并记录”，意见原文“T105 永久搁置。不开发。”；只读快照记录 `en0 on`、音量 30%，未切换网络。Computer Use 超时，未生成 GUI 截图。
- 最新现场记录：结果=pass；结束时间=2026-12-08T00:12:44+08:00；证据：[record.json](../evidence/T105/20261208-001146/record.json)。
- 最终措辞决定（2026-12-08 00:12:34）：产品负责人选择 A——T105 永久排除 Wi-Fi/蓝牙写入；当前自用交付不受阻；冻结版 `FR-SYS-04` 仍未实现，不能宣称完整符合 v1.0，Release Gate 保留范围例外。
- Tag：不创建，任务按产品负责人决定标为 `EXCLUDED`。

<a id="t91"></a>

### T91 实现确认超时、倒计时与自动取消 · 修改时间 2026-12-08 00:07:19（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-03、FR-UI-04、FR-VOICE-04
- 范围：高风险确认使用 30 秒临时窗口；Swift 显示剩余秒数并发送超时取消，Python 在继续编排时再次核对截止时间，超时后不执行待确认步骤。产品负责人于 2026-12-07 23:38:33 选择 B：临时改为 30 秒，`F-24` 仍未冻结签字。任何 TTS 被“停”打断后立即进入下一轮真实麦克风；若存在 R2/R3 待确认步骤，同时取消该动作和原倒计时。
- 明确不做：不把 30 秒写入冻结版 `⟨F-24⟩`；不自动确认、不把“停”当成确认、不保留被打断的待执行意图。
- 直接前置：T90。
- 写入路径：`orchestration.py`、`app_engine.py`、`main.py`、`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、`Models.swift`、`HUDView.swift`、相关测试、`docs/UX.md`、`docs/LESSONS.md`、`reports/streaming_stop.md`、`docs/TASKS.md`、`docs/TEST-REPORT.md`。
- 验证入口：可注入时钟的 Python 超时测试、Swift 倒计时状态测试、TTS 中断后接续录音的定向回归、HUD 显示与自动取消的现场检查、`make test`。
- 自动化进展（2026-12-07）：Python 29.9 秒仍等待、30 秒拒绝；Swift 默认倒计时从 30 秒开始，归零自动取消。朗读中断函数返回显式结果；普通回答和 R2/R3 播报被打断后均自动排入下一轮真实麦克风；待确认动作同时取消。当前代码完整 `make test` 通过 Python 410 项、910 个子用例，Swift 36 项。30 秒现场边界和真实锁屏仍待验收。
- 负责人现场反馈（2026-12-07 20:30:35）：意见为“保持15秒”，并询问朗读中能否打断；弹窗按钮为“我需要帮助”，故只记作体验偏好，不作 F-24 冻结签字。约2秒停播仍是 T51/T84 接受的真实测量。
- 根因与现场证据（2026-12-07）：T90 新卡片实际显示 R3/锁屏/前序音量30%及剩余8秒。负责人报告说“停”后 HUD 空闲，随后“确认执行”无效；本次未确认、未锁屏，事后探针显示麦克风未占用、音量30%、锁屏unknown。代码核对发现原实现没有自动开始下一轮录音。证据：[T90 记录](../evidence/T90/20261207-204520/record.json)、[T91 答复](../evidence/T91/20261207-205729/record.json)。
- 最终结果：最终 App 现场显示 30 秒 R3 卡片，观察剩余 26 秒并在到期后自动取消；普通回答被“停”打断后自动聆听并收到下一句。自动回归覆盖 29.9 秒接受、30.0 秒拒绝，以及待确认播报被“停”打断时动作和倒计时同时取消。30 秒仅为负责人选择的临时值；F-24 六个角色签字仍在发布门槛等待项中，不在本任务内代签。
- 预期证据：29.9 秒仍等待、30.0 秒取消；“停”取消待确认动作和倒计时；过期确认不能恢复旧会话；界面倒计时归零后卡片关闭。
- 最新现场记录：结果=pass；结束时间=2026-12-08T00:07:37+08:00；证据：[record.json](../evidence/T91/20261208-000719/record.json)、[30秒策略决定](../evidence/T91/20261207-233712/record.json)。
- Tag：`task-t91-confirmation-timeout`
- 完成时间：2026-12-08 00:07:19（Asia/Shanghai）



<a id="t93"></a>

### T93 实现 R2/R3 独立审计日志 · 修改时间 2026-12-08 00:05:00（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-08
- 范围：对每个 R2/R3 步骤记录时间、原始转写、规范化转写、意图、风险、关键参数、确认来源、执行状态和结果；使用本地仅当前用户可读写文件。
- 明确不做：不记录录音、剪贴板正文、密钥、未脱敏屏幕文本或其他无关会话；不提供可把敏感值写进日志的通用字段。
- 直接前置：T90。
- 写入路径：`risk_audit.py`、`app_engine.py`、`orchestration.py`、`permissions.py`、`tests/test_risk_audit.py`、`tests/test_app_engine.py`、`tests/test_permissions.py`、`docs/TASKS.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`。
- 验证入口：定向测试、日志权限和异常写失败测试、`make test`。
- 实现进展：使用私有目录 `Application Support/DaSheng/audit/` 和 `0600` JSONL；记录请求确认、确认来源与转写、动作前后及失败/超时；已知敏感值经共用脱敏；审计写入失败会阻止执行器进入高风险动作。中文相邻 API Key 的脱敏回归已修。
- 自动回归：当前代码完整 `make test` 于 2026-12-08 00:05 前后通过：Python 410 项、910 个子用例，Swift 36 项；包含权限、异常写失败、敏感值脱敏与真实来源字段回归。
- 链路核对：使用与实际 T90 相同的“音量30%→锁屏R3→实时语音确认”编排链，执行器替换为无副作用测试替身，未再次锁屏。生成 2 条 R3 审计：`action_started`/`action_finished` 具有同一 `audit_id`、`step_index=2`、`intent=sys.power`、`risk=R3`、关键参数、`confirmation_source=voice`、执行状态与结果；目录 `0700`、文件 `0600`。证据：[risk-events.jsonl](../evidence/T93/20261208-000500/risk-events.jsonl)、[核对输出](../evidence/T93/20261208-000500/t93-audit-check.txt)。
- Tag：`task-t93-risk-audit-log`
- 完成时间：2026-12-08 00:05:00（Asia/Shanghai）





<a id="t90"></a>

### T90 实现 R3 锁屏实时语音确认例外与关键参数复述 · 修改时间 2026-12-08 00:05:00（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-01、FR-RISK-02
- 范围：保留来源区分与 GUI 一次性 token；经产品负责人于 2026-12-07 明确授权，仅多步编排 `sys.power` 且 `action=lock` 的 R3 步骤接受实时麦克风明确说“确认执行”，并发送固定 Control-Command-Q 锁屏快捷键；不声称由未文档化属性自动证明系统锁定。确认卡片复述动作、风险、关键参数和影响范围。
- 明确不做：其他 R3 仍拒绝语音确认；终端文本、历史重跑和模糊确认词不能放行锁屏；不开放睡眠、关闭显示器或其他电源动作；锁屏必须是计划最后一步；锁屏尝试后跳过朗读并结束语音引擎，避免登录窗口前继续录音。
- 直接前置：T89。
- 验收可操作前置：T103（历史行辅助功能动作）。
- 写入路径：`orchestration.py`、`orchestration_actions.py`、`fastpath.py`、`main.py`、`macos/DaShengApp/Sources/DaShengApp/HUDView.swift`、相关 Python 测试、`docs/macOS 语音智能体 PRD.md`、`docs/PRD-TRACEABILITY.md`、`docs/ARCHITECTURE.md`、`docs/UX.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/GOAL.md`、`docs/WAITING_USER.md`、`docs/TASKS.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`docs/LESSONS.md`。
- 验证入口：编排来源与动作边界定向测试、完整 `make test`、`scripts/build_macos_app.sh`、Computer Use 查看卡片，产品负责人真实麦克风与重新登录验收。
- 验证进展：R3 锁屏仅接受实时 voice 来源或有效 GUI token；terminal、历史重跑和其他 R3 的 voice 仍被拒绝；锁屏执行限定 `action=lock`。确认摘要和 Swift HUD 事件现共同复述前序已执行音量；回归核对 R3、动作“锁屏”和 `30%` 上下文。锁屏尝试后的成功与失败路径均不朗读。
- 自动回归：定向 Python 203 项及 81 个子用例通过；本批完整 `make test` 通过 Python 389 项、900 个子用例和 Swift 35 项；本批最新 App 构建、签名、资源/转写与 ZIP 完整性核验通过。ZIP SHA-256：`a515c3af2fcda55fa34d76be5c47eaf99d6f64d317be3d79bbae9fee292dd83f`，大小 `464028501` 字节。
- 现场前授权链只读核对（2026-12-07 22:59）：最终判定在 `orchestration.py:726`，实时语音仅通过 `orchestration.py:769` 的 `_is_r3_lock` 放行；终端文本/历史重跑在 `app_engine.py:370`、`app_engine.py:379` 标记为 terminal，GUI 仅在 `app_engine.py:383` 携带当前 token，真实录音在 `app_engine.py:644` 标记为 voice。负例：`test_r3_lock_terminal_text_does_not_authorize_voice_confirmation`、`test_r3_lock_history_rerun_and_script_sources_do_not_authorize`、`test_other_r3_voice_confirmation_still_requires_gui`、`test_r3_gui_confirmation_requires_current_token_and_step`。未改 R2/R3 业务判定。
- 初版实现提交：`11dd956`
- 本次规则调整提交：`c79dd98`
- 现场验证：Computer Use 观察到启动后的 DaSheng HUD；随后 app 窗口截图接口返回 unavailable，尚未打开/定位会话历史卡片，也未进行确认或锁屏。已保存桌面与 AX 观察引用。公开状态探针于 2026-12-07 17:27 返回 `unknown`；生产运行时既有逻辑仍使用未列出的 `CGSSessionScreenIsLocked` 键，不能将其当作公开证据。
- 产品决定（2026-12-07 17:38:53）：弹窗按钮为“我已确认/继续”，原始意见 `a`（按唯一选项 A 解释）：保留当前仅自用的实时语音锁屏例外；冻结版 §7.1 GUI-only 基线不变；正式发布前用 ECR 记录差异。原始答复见 `evidence/T90/20261207-172116/prompt-20261207-173853-rules.json` 和同名 `.txt`。
- 产品决定（2026-12-07 17:45:39）：弹窗按钮为“我已确认/继续”，原始意见 `a`（按唯一选项 A 解释）：仅允许尝试用 Computer Use 实际看到的锁屏/登录画面作为 T90 视觉证据；若不可捕获则仍为 blocked。公开探针继续记为 `unknown`，T92 锁屏分支保持 blocked。原始答复见 `evidence/T90/20261207-172116/prompt-20261207-174539-lock-signal.json` 和同名 `.txt`。
- Computer Use 复试：2026-12-07 已再次遇到 DaSheng 窗口 screenshot unavailable、AX 仅有应用 About/Settings 菜单、SystemUIServer 两次 timeoutReached；没有打开历史、重跑、确认或锁屏。证据见 `evidence/T90/20261207-172116/record.json`。
- 本次现场进展（2026-12-07 18:14–18:26，Asia/Shanghai）：Computer Use 成功从“窗口 > 会话历史”打开历史；卡片显示 R3、动作=锁屏、前序音量=30%。重跑后 HUD 显示前序音量步骤成功、锁屏待确认。系统设置声音页读取输出音量 30%、未静音；18:32:12 `.venv` 只读探针显示安全输入=false、锁屏状态=unknown、控制台会话=true、麦克风未占用、Wi-Fi en0=on、输出音量30%且未静音。截图作为聊天附件引用，API 无本地导出能力。
- 本次实时现场结果：产品负责人在 `live-lock` 弹窗报告说“确认执行”未锁屏，随后单独说“锁屏”只得到识别提示；弹窗从 18:18:09 到 18:22:33 才提交，HUD 已显示确认超时自动取消。T91 当前 UX 草案窗口为 15 秒，故未证明语音是在有效多步卡片窗口内确认；没有真实锁屏，T90 仍未通过。单句锁屏仅识别符合当前授权边界，不据此新增单步执行能力。弹窗与步骤记录见 `evidence/T90/20261207-172116/record.json` 和 `prompt-20261207-182233-live-lock.json`。
- 本轮现场进展（2026-12-07 20:13–20:20，Asia/Shanghai）：20:13 探针为安全输入=false、锁屏 `unknown`、控制台会话=true、麦克风未占用、输出音量30%且未静音。Computer Use 启动已构建 App，打开会话历史并定位“音量调到30%，锁屏”计划，卡片第2步显示 R3/动作=锁屏；截图为聊天附件。产品负责人在 `live-lock-retry-2` 弹窗于20:17:06选择继续；之后新 HUD 显示音量30%成功，R3锁屏步骤待执行并自动超时取消。负责人报告体验约10秒、尚未读完提示；没有形成可证明的实时确认，也没有锁屏。20:20:22 探针仍为音量30%、麦克风未占用、安全输入=false、锁屏`unknown`。确认窗口代码常量 `orchestration.py:15` 为15秒，UX/F-24 草案也为15秒；本地引擎事件日志无记录，无法精确测出本次实际边界。此次未改阈值、未重试过期卡片。证据追加至 `evidence/T90/20261207-172116/record.json`。
- 本轮现场进展（2026-12-07 20:45–20:56，Asia/Shanghai）：20:45只读探针为安全输入=false、锁屏`unknown`、前台会话true、麦克风未占用、en0=on、音量30%未静音；目标 App 中麦克风与语音识别均显示已授权。Computer Use 从最新历史行重跑新计划，HUD显示音量30%成功及 R3 锁屏待确认；截图时剩余8秒。负责人现场报告说“停”后 HUD 显示空闲，随后说“确认执行”无效。本次没有有效确认或锁屏；20:56:18探针仍为安全输入=false、麦克风未占用、音量30%，锁屏`unknown`。引擎状态日志为空，不能证明停播至录音的精确时序。记录：[evidence/T90/20261207-204520/record.json](../evidence/T90/20261207-204520/record.json)，截图为当前聊天附件。
- 本轮新构建现场（2026-12-07 21:20–21:35，Asia/Shanghai）：负责人弹窗明确同意重建，旧 `.build/macos-app` 改名保留于 `.build/macos-app.previous-20261207-211908`。新 App 构建和 `verify_macos_app.sh` 均退出0；Bundle SHA-256 `e4a145d9c5807ec02176605d7ed05593e10f69bcc97c71b4b4c155c5f033a379`，设备 MacBookAir10,1 / arm64 / macOS 26.5.1。Computer Use 打开历史并重跑两步计划，HUD 显示音量30%成功、R3/锁屏待确认、剩余10秒；卡片随后消失，HUD 回到空闲并显示缺少 `LLM_API_KEY`。负责人本轮聊天报告仍无法打断正在播报的回答；未记录实时确认、锁屏或登录画面，不能判通过。完整记录：[evidence/T90/20261207-212228/record.json](../evidence/T90/20261207-212228/record.json)，构建核验：[build-verification.md](../evidence/T90/20261207-212228/build-verification.md)，授权答复：[重建授权记录](../evidence/T90/20261207-211908/prompt-20261207-212014-rebuild-app-approval.json)。
- 最终现场结果（2026-12-08 00:00–00:03，Asia/Shanghai）：项目根 `.env` 已以 `0600` 复制到 App 专用 `Application Support/DaSheng/.env`，密钥只验证可用性，未出现在仓库、日志或历史。最终 App 完成普通回答“停”后自动聆听和 30 秒 R3 卡片检查。终端真实麦克风识别为“确认执行”，两步计划 2/2 通过并触发真实 macOS 锁屏；负责人确认“已经锁屏了，我刚解锁了屏幕”。Computer Use 的 loginwindow 捕获返回 SCStreamError，无登录截图；负责人裁定本人确认优先且不得重复锁屏。旧 blocked 记录保留不改。
- 最新现场记录：结果=pass；结束时间=2026-12-08T00:03:40+08:00；证据：[负责人确认记录](../evidence/T90/20261208-000340/record.json)、[终端执行输出](../evidence/T90/20261208-000038/terminal-lock.txt)、[未截图 blocked 记录](../evidence/T90/20261208-000038/record.json)。
- Tag：`task-t90-r3-live-voice-lock`
- 完成时间：2026-12-08 00:05:00（Asia/Shanghai）
- 证据：`test_r3_lock_voice_confirmation_executes_pending_step`、`test_r3_lock_terminal_text_does_not_authorize_voice_confirmation`、`test_r3_lock_history_rerun_and_script_sources_do_not_authorize`、`test_r3_lock_approximate_confirmation_variants_do_not_authorize`、`test_other_r3_voice_confirmation_still_requires_gui`、真实终端输出、`make test`、`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`。

<a id="t121"></a>

### T121 实现现场验收弹窗与证据记录器 · 修改时间 2026-12-07 23:04:05（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（现场验收流程与证据记录工具）
- 范围：实现无自动关闭、四按钮、带“其他意见”输入框的原生确认弹窗；逐节点保存 JSON 与纯文本答复；建立验收 JSON、只读设备/麦克风/安全输入/Wi-Fi/音量探针和结果记录 CLI；按固定工作流逐个弹窗，在引导运行中拒绝写入非当前步骤；封存时把记录中的结果和证据链接回写 TASKS/仍开放的 WAITING_USER；允许引用 Computer Use 聊天截图附件。
- 明确不做：不代替 Computer Use 操作 GUI，不代替产品负责人实时确认，不输入密码、不切换网络、不读取密码；截图仅能作为 Computer Use 聊天附件，当前 API 无法导出到本地证据目录。
- 直接前置：T120。
- 写入路径：`scripts/owner_prompt.sh`、`scripts/owner_prompt.swift`、`scripts/acceptance_evidence.py`、`scripts/check_frozen_prd.py`、`scripts/render_frozen_parameter_prompt.py`、`tests/test_acceptance_evidence.py`、`tests/test_frozen_prd_check.py`、`tests/test_frozen_parameter_prompt.py`、`native/permission_helper.swift`、`app_engine.py`、`.gitignore`、`docs/FROZEN-PARAMETERS.csv`、`docs/RELEASE-GATE.md`、`docs/CLEAN-MAC-ACCEPTANCE.md`、`docs/ACCEPTANCE-RUNBOOK.md`、`docs/acceptance-prompts/`、`docs/acceptance-workflows/T90.json`、`docs/TASKS.md`。
- 验证入口：弹窗 Swift 类型检查、Shell 语法检查、证据记录器单元测试、`make test`、文档一致性检查。
- 验证结果：原生弹窗不设超时、回车默认“中止”、带其他意见栏；答复同步写 JSON/TXT 和 `acceptance-events.jsonl`。验收记录和提示文件使用 `0700/0600`。状态机只允许 `running` 的当前节点写步，越序与停止后会拒绝写步并记录；pass 封存重新核对固定工作流的全部必验节点、实际观察、截图或本地截图引用、统一审计日志、Asia/Shanghai 时间戳和操作人，帮助、跳过、失败或中止的轮次只能封存为 blocked/fail。封存后记录只读；回写失败进入 `pending_writeback`，`retry-writeback` 可幂等补写且不改结论。
- 复审证据：`audit/SEAM-AUDIT.md` 记录修复前 G1、D1、C1、C2；失败回归覆盖越序拒绝、停止后不可写、缺 schema 字段、提前/非 pass 工作流封存、缺操作人/证据、封存后只读和回写失败重试。修复前 3 个 pass 轮次经产品负责人 2026-12-07 22:54:53 选择 A，保留原文件并追加 `invalidated: 待复核` 与原因；裁决记录见 `evidence/T121/20261207-225127/record.json`。
- 自动回归：T121 定向 21 项通过；完整 `make test` 于 2026-12-07 22:57:21 通过：Python 405 项、900 个子用例，Swift 35 项。`py_compile`、`step --help`、`retry-writeback --help` 与 `git diff --check` 通过。
- 引导集成修复：首次真实启动 `guide` 时发现弹窗子进程收到绝对证据目录，而 `owner_prompt.sh` 只接受 `evidence/<task>/...` 相对路径，导致现场无法弹窗。新增失败回归 `test_collect_owner_prompt_passes_project_relative_evidence_directory`，改为传项目相对目录；重新跑 T121 定向 23 项通过，完整 `make test` 于 2026-12-07 23:03:56 通过：Python 408 项、902 个子用例，Swift 35 项。
- 剩余边界：Computer Use 当前聊天截图不能导出为本地图片，按负责人已确认的聊天附件引用留证。T90/T91 的真实麦克风、R3 确认与锁屏仍是独立现场等待项，不能由本任务通过替代。
- 最新现场记录：结果=pass；结束时间=2026-12-07T22:56:06+08:00；证据：[record.json](../evidence/T121/20261207-225127/record.json)。
- Tag：`task-t121-owner-acceptance-evidence`（初版）；`task-t121-acceptance-integrity-fix`（复审修复）；`task-t121-prompt-path-integration`（真实引导集成修复）
- 完成时间：2026-12-07 23:04:05（Asia/Shanghai）

<a id="t111"></a>

### T111 确认 LLM 供应商与模型的不训练策略 · 修改时间 2026-12-07 20:09:04（Asia/Shanghai）

- 状态：WAITING_USER
- PRD 需求：FR-PRIV-08
- 范围：确认当前 `maas.qianwenaiapi.com` 接口、账户和模型使用条款明确承诺不使用 API 输入输出训练模型，并保存可复核的供应商证据、账户套餐和查询日期。
- 明确不做：不根据同品牌页面猜测账户级策略，不擅自更换供应商，不把“未用于训练”写成没有证据的代码常量。
- 直接前置：T104。
- 写入路径：`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`reports/provider-privacy.md`；完成后按证据可能需要 `.env.example`、README 或云端门禁代码。
- 验证入口：供应商控制台或官方条款中的账户级“不用于训练”证据；接口域名、运营主体、账户套餐、模型、日期和适用区域一致。
- 验证进展（2026-12-07）：官方千问AI平台安全页现明确表示 API 输入/输出不用于模型训练；请求期间在内存处理、响应后不持久化，计费/限频元数据和安全审核另行处理。代码调用 Chat Completions；Responses API `store=true` 留存条款不套用到此路径。官方 API Key 文档将当前 `maas.../compatible-mode/v1` 映射到按量付费；负责人通过弹窗确认 DaSheng 使用 API Keys 页中描述为 `jarvis` 的按量付费 Key，另行显示的 Token Plan Essential 不是该 Key 的套餐。
- 产品决定：负责人 2026-12-07 19:31:06 选择 Qwen AI Platform 按量付费接口并提供候选 `qwen3.8-flash`；19:53:36 通过弹窗明确授权将本机 `.env` 的非密钥 `LLM_MODEL` 从 `qwen-flash` 改为 `qwen3.8-flash`。未读取或改动 API Key，未发起付费 API 请求。配置证据见 `evidence/T111/20261207-191909/model-config-nonsecret.txt`。
- Computer Use：负责人提供 API Keys 页 URL 后，复核截图显示按量付费与 Token Plan 分列；页面没有此 Chat Completions 调用的服务区域或账户合同字段。右侧 `qwen3.8-flash` 支持列表只适用于个人版 Token Plan，不能证明按量付费 Key 的账户级模型权限。
- 本轮结论：供应商平台级不训练承诺、Key 映射和模型配置已有证据；账户合同版本和具体服务区域仍未知。证据运行 `evidence/T111/20261207-191909/record.json` 已封存为 `blocked`；不把未知区域写成已知值，FR-PRIV-08 不通过；云端问答开关保持先前状态。Computer Use 截图为当前聊天附件，无法导出到项目本地。
- 当前等待：仅需官方材料明确覆盖按量付费 Chat Completions、当前模型、账户/Key 和服务区域的适用范围。负责人提供的 API Keys URL只能证明 Key 页面，页面不含这些区域/合同字段；无需提供密码或密钥。没有该证据时保持 `WAITING_USER`。
- 非程序员验证：运行 `.venv/bin/python -c 'import json; r=json.load(open("evidence/T111/20261207-191909/record.json")); print(r["outcome"], r["summary"])'` 应显示 `blocked` 及上述缺口；`cat evidence/T111/20261207-191909/model-config-nonsecret.txt` 只显示非密钥配置。
- Tag：不创建，保持 `WAITING_USER`。


<a id="t98"></a>

### T98 将语速设置应用到真实本地朗读 · 修改时间 2026-12-07 12:23:15（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-02
- 范围：把现有 0.8–1.6 语速偏好接入 `say -r` 实际朗读，并让主链路与 headless engine 使用同一换算；保留默认语速作为未设置值。
- 明确不做：不把 0.8–1.6 或基准词速写成冻结版 `⟨F-16⟩` 数值；不引入流式 TTS、不更换 Tingting 音色、不新增依赖。
- 直接前置：无。
- 写入路径：`main.py`、`app_engine.py`、`tests/test_speech.py`、`tests/test_app_engine.py`、`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/TEST-REPORT.md`。
- 验证入口：定向 pytest、真实 `say` 听感、`make test`。
- 验证进展：`speak_text` 增加有界 `rate` 参数，0.8–1.6 线性映射到固定基准 175 词/分钟；默认 1.0 不附加 `-r`；headless engine 将 UI 偏好传入 say，阻塞和可打断朗读共用同一命令构造。
- 实现提交：`c998942`
- 验证结果：定向 5 项通过；完整 `make test` 通过 Python 323 项及 875 个子用例、Swift 22 项测试；Swift 设置页文案已改为真实应用语速。
- 验收结果：产品负责人确认 T98 已验收通过，三档真实听感及 0.8–1.6x 设置范围均接受。
- Tag：`task-t98-real-speech-rate`
- 证据：`main.py`、`app_engine.py`、`tests/test_speech.py`、`tests/test_app_engine.py`、`tests/test_barge_in.py`、`make test`、产品负责人验收确认。
- 完成时间：2026-12-07 12:23:15（Asia/Shanghai）

<a id="t97"></a>

### T97 实现截图范围、保存位置与失败降级 · 修改时间 2026-12-07 11:37:05（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-06、FR-CTX-02
- 范围：补齐全屏、当前窗口和用户选区截图；默认当前窗口并复制到剪贴板；显式指定桌面、下载或文稿时保存为 PNG；选区取消和权限失败有明确降级。
- 明确不做：不后台录屏、不默认全屏捕获、不覆盖已有文件、不保存未脱敏窗口正文、不绕过屏幕录制权限。
- 直接前置：无；复用 T40 的 ScreenCaptureKit 权限和临时文件清理。
- 写入路径：`permissions.py`、`intent_matcher.py`、`asr_normalize.py`、`tests/test_permissions.py`、`tests/test_intent_matcher.py`、`tests/test_asr_normalize.py`、`tests/test_pipeline.py`、`tests/fixtures/intent_cases.json`、`reports/coverage.md`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/LESSONS.md`。
- 验证入口：定向 pytest、选区取消 fixture、保存目录临时 fixture、两次真实语音复测、权限撤销降级与恢复。
- 验证进展：默认当前窗口截图复制到剪贴板；全屏保存到桌面；选区保存到下载；选区取消不产生文件；权限缺失走中文设置提示。
- 真实转写失败与修复：观察到“截前屏保存到桌面”“截起选区,保存到下载”“截取显示保存到下载”“打开截齐、选齐、保存到下载”，此前会进入 LLM/App 打开。现仅在截图命令上下文纠正为正式口令，并把“截全屏保存到桌面”“截取选区保存到下载”加入 Whisper 提示词。
- 真实验收：当前窗口截图通过；桌面生成 `DaSheng Screenshot 2026-12-07 11-18-58.png`（5,589,930 字节、0600）；选区截图通过，下载生成 `DaSheng Screenshot 2026-12-07 11-31-08.png`（54,399 字节、0600）；再次选区按 Esc 取消，无新增文件。
- 权限降级：临时关闭 DaSheng 屏幕录制权限并重启 App 后，真实说“截个图”得到前往系统设置的明确提示；随后恢复权限并重启，DaSheng 设置显示“屏幕录制：已授权”。
- 定向回归：截图 ASR 变体测试 5 个子用例、提示词测试、主链路截图路由测试和 barge-in 回归通过；`scripts/verify_macos_app.sh` 通过。按批次规则暂未重跑完整 `make test` 和 final ZIP。
- 临时产物：桌面与下载各保留一张验收 PNG，未执行删除。
- Tag：`task-t97-screenshot-scope`
- 完成时间：2026-12-07 11:37:05（Asia/Shanghai）

<a id="t84"></a>

### T84 复测 T51 可靠流式监听 · 修改时间 2026-12-07 11:04:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-04、FR-AUD-06、FR-AGENT-06
- 范围：在现有 Apple Speech 与流式 ASR 接口上复测真实朗读中的“停/取消”检测，记录命中率、P50/P95 和误触发，并由产品负责人决定当前版本是否接受未达 200 ms 目标的降级。
- 明确不做：不伪造流式结果；不把一次命中当稳定验收；不宣称约 2 秒延迟达到 200 ms 冻结目标。
- 直接前置：T51、T82
- 写入路径：`streaming_asr.py`、`barge_in.py`、`native/barge_in_helper.swift`、相关测试、`reports/streaming_stop.md`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/prd_v1.0.md`。
- 验证入口：固定真实朗读脚本、Computer Use 检查停止状态、`make test`、产品负责人降级决定。
- 验证结果：最终 ad-hoc 构建在真实 TTS 朗读中连续 `4/4` 命中；“停”单字在安静环境和同时播放 TTS 时均可触发停止。最佳 `cue-to-exit=2007.3 ms`。
- 产品决定：当前自用版本接受约 2 秒停止延迟，不宣称达到 200 ms；AEC、独立麦克风或真正流式 ASR 作为后续版本核心改造，不在当前版本继续阻塞。
- 自动回归：`tests/test_barge_in.py` 定向 5 项及历史完整回归通过；本轮为产品接受决定，按批次规则未重跑完整套件。
- Tag：`task-t84-streaming-stop-accepted`
- 完成时间：2026-12-07 11:04:11（Asia/Shanghai）

<a id="t51"></a>

### T51 流式中止与朗读中打断 · 修改时间 2026-12-07 11:04:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-04、FR-AUD-06、FR-AGENT-06
- 范围：实现 Top 50 `45 agent.stop`；提供统一流式 ASR 接口、开发期 Whisper 分块后端、本地 Apple Speech 实时关键词监测，并在朗读中检测“停/停止/取消”后终止 `say`。
- 明确不做：不上传音频、不使用云端 ASR、不承诺无 AEC 条件下的零误触发；不把接受的约 2 秒延迟写成 200 ms 达标。
- 直接前置：T50；复用现有流式接口和本地 barge-in bundle。
- 写入路径：`streaming_asr.py`、`barge_in.py`、`main.py`、`native/barge_in_helper.swift`、`reports/streaming_stop.md`、测试、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/prd_v1.0.md`。
- 验证结果：真实短词命中 `4/4`，单说“停”可用；当前版本由产品负责人接受约 2 秒降级，核心低延迟改造进入后续版本。
- Tag：`task-t51-barge-in-accepted`
- 完成时间：2026-12-07 11:04:11（Asia/Shanghai）

<a id="t112"></a>

### T112 决定并实现全本地问答模式 · 修改时间 2026-12-07 10:54:53（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04
- 范围：决定当前版本是否引入本地自由问答模型。
- 产品决定：当前版本只提供本地命令、本地转写和规则路由，不引入全本地自由问答模型；复杂自由问答继续使用产品负责人已显式开启的云端接口。
- 明确不做：不新增模型下载、第三方依赖、内存门槛或完全断网自由问答承诺。
- 直接前置：T104。
- 写入路径：`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/prd_v1.0.md`、`README.md`。
- 验证入口：产品负责人明确选择“当前仅本地命令”。
- 验证结果：决定已记录；仓库没有新增本地模型依赖或下载文件。冻结版“全本地自由问答”能力仍不宣称已实现，但当前版本范围已明确。
- Tag：`task-t112-local-qa-scope`
- 完成时间：2026-12-07 10:54:53（Asia/Shanghai）

<a id="t99"></a>

### T99 增加转写历史保留期限与不保存模式 · 修改时间 2026-12-07 10:52:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-03（冻结版）；同时对应草案 FR-PRIV-01 的转写保存部分
- 范围：为本地会话历史增加“不保存”和 7 天保留模式；启动、切换策略和新增记录时清理过期文本；不保存模式下当前 HUD 仍可显示本轮，但不得写入历史文件。
- 明确不做：不补写冻结版 `⟨F-25⟩` 的最终期限；不保存音频、屏幕原文或剪贴板正文；不改变最近 100 条硬上限。
- 直接前置：无。
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/HistoryStore.swift`、`Models.swift`、`SettingsView.swift`、Swift 测试、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/prd_v1.0.md`、`README.md`。
- 验证入口：Swift 定向测试、真实设置切换和磁盘检查、重启持久化。
- 验证进展：保留策略切换会更新 UserDefaults；不保存模式立即清空内存并删除历史 JSON，后续新增不写盘；7 天模式在加载、新增和切换时删除过期项。
- 真实验收：先确认历史文件为 `0600` 并创建同目录备份 `history.json.pre-t99-20261207-104914`。切到“不保存转写”后历史文件被删除；完全重启后设置仍为“不保存”，文件未重建。随后切回“保留 7 天”，恢复备份并重跑一条已有安全历史动作，历史文件重新写入，当前 94 条、权限 `0600`，重启持久值为 `seven_days`。
- 安全说明：一次历史按钮操作意外触发了已有“音量调到30%，锁屏”计划的待确认状态，已立即用 Esc 取消，未确认、未执行。
- 自动回归：沿用现有历史保留定向测试；本轮纯验收按批次规则未重跑完整 `make test`。
- Tag：`task-t99-history-retention`
- 完成时间：2026-12-07 10:52:45（Asia/Shanghai）

<a id="t104"></a>

### T104 增加云端问答显式同意开关 · 修改时间 2026-12-07 10:47:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-04（冻结版）；对应草案 FR-PRIV-03 的首次上云同意
- 范围：App 设置增加“允许云端问答”，默认关闭并持久化；关闭时普通问答、上下文问答、屏幕问答、跨 App 变换和模型列表均不得发起 LLM 网络请求；本地快路径继续可用。
- 明确不做：不实现新的本地大模型、不补写 `⟨F-25⟩`、不记录同意以外的数据类别、不接入遥测。
- 直接前置：无。
- 写入路径：`main.py`、`app_engine.py`、`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、`Models.swift`、`SettingsView.swift`、Python/Swift 测试、`.env.example`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/prd_v1.0.md`。
- 验证入口：关闭时 mock `urlopen` 断言零调用；开启后再调用；Engine 命令切换；真实设置持久化；`make test`。
- 验证进展：App 新增“允许云端问答”持久化开关，默认关闭并在 `engine_ready` 后同步；Python 在 `request_json` 统一门禁，普通问答、屏幕上下文、跨 App 变换和模型列表均无法绕过。关闭时普通问答返回可执行设置提示，本地命令不受影响。终端模式使用 `.env` 的 `DASHENG_CLOUD_CONSENT=1` 显式开启。
- 产品决定：产品负责人明确选择允许本机云端问答，并知悉当前默认供应商的账户级不训练证据仍未确认；T111 继续独立等待。
- 真实验收：App 初始开关为关闭；手动开启后完全退出并重新启动，设置仍为开启。终端使用 `DASHENG_CLOUD_CONSENT=1 .venv/bin/python main.py --ask-text '只回复：2'` 得到“助手回复：2”，测试句不包含私人信息。
- 自动回归：关闭同意时 `urlopen` 零调用；协议切换与命令编码测试此前已通过；本轮纯验收按批次规则未重跑完整 `make test`。
- Tag：`task-t104-cloud-question-consent`
- 完成时间：2026-12-07 10:47:47（Asia/Shanghai）

<a id="t120"></a>

### T120 建立 WAITING_USER 批量验证流程 · 修改时间 2026-12-07 10:44:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（开发验证流程与批次交付治理）
- 范围：纯验收或文档任务只跑定向检查并立即 commit/tag；代码缺陷先过定向回归；完整 `make test`、final ZIP 和签名/压缩校验集中到 WAITING_USER 批次稳定点。
- 明确不做：不取消任务级 commit/tag，不取消失败回归，不允许核心共享或高风险改动跳过提交前完整回归，不把旧构建或旧测试结果冒充当前交付。
- 直接前置：无；产品负责人要求减少每项 WAITING_USER 重复全套测试和重建的时间与 token 消耗。
- 写入路径：`AGENTS.md`、`docs/DOCUMENTATION.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/LESSONS.md`。
- 验证入口：USS `check-state.py docs`、`git diff --check`、流程规则一致性检查。
- 验证结果：`AGENTS.md` 与 `DOCUMENTATION.md` 已同步区分纯验收、代码缺陷、高风险改动和 final 产物；USS `check-state.py docs`、`git diff --check` 与规则关键词检查通过。按新规则本任务未重跑 `make test`。
- Tag：`task-t120-batched-acceptance-validation`
- 完成时间：2026-12-07 10:44:26（Asia/Shanghai）

<a id="t119"></a>

### T119 稳定本地签名身份，避免重建后重复授权 · 修改时间 2026-12-07 10:34:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（本机自用构建签名与 TCC 权限稳定性）
- 范围：本地构建默认选择并持久化首个有效 Apple Development 身份；支持显式身份和 ad-hoc 回退；连续重建后 designated requirement 保持稳定，首次迁移后不再因 cdhash 变化重复授权。
- 明确不做：不申请 Developer ID、不公证、不公开发布、不修改 TCC 数据库、不绕过系统权限弹窗、不覆盖用户已有的安装文档改动。
- 直接前置：无；用户确认使用现有 Apple Development 证书解决 ad-hoc cdhash 每次变化导致的重复授权。
- 写入路径：`scripts/resolve_codesign_identity.sh`、`scripts/build_macos_app.sh`、`tests/test_distribution_scripts.py`、`tests/test_pipeline.py`、`.gitignore`、`README.md`、`docs/安装大圣（自用版）.md`、`docs/ARCHITECTURE.md`、`docs/LESSONS.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`reports/distribution.md`、`reports/app_bundle.md`、`reports/code_signing_stability.md`。
- 验证入口：身份解析回归、显式 ad-hoc 回退、两次连续构建的 designated requirement 对比、首次迁移后真实 TCC 授权、重建后免重复授权、`make test`、`scripts/verify_macos_app.sh`、`make package-local`。
- 根因：ad-hoc 签名的 designated requirement 直接绑定当前 cdhash；只要重建产物变化，TCC 就把新包视为不同 App。
- 身份修复：构建默认解析首个有效 Apple Development 身份并把 SHA-1 写入已被 Git 忽略的 `.signing/codesign-identity`（权限 `0600`）；后续构建复用该身份。`DASHENG_CODESIGN_IDENTITY=adhoc` 可显式回退。
- 身份验证：修复前 designated requirement 为 `cdhash H"d327c2e6..."`；改为 Apple Development 后为 `identifier "com.dasheng.voice-agent" and anchor apple generic and certificate leaf[subject.CN]=...`，不含 cdhash。主 App 和 `com.dasheng.voice-agent.barge-in` 均使用同一 Team ID `HFWNA4T469`。
- 连续构建：第一次稳定签名 cdhash 为 `0e1ed28a5e09c2a15426907c50ee3205bcb65e79`，第二次为 `6c327c44a9bac99483602d047b98094c3f51e9b9`；两次 designated requirement 完全一致。
- 真实 TCC 验收：产品负责人给稳定签名 App 授权麦克风后，设置显示“麦克风：已授权”；再次完整重建并重新启动，设置仍显示“已授权”，没有再次弹窗。辅助功能、屏幕录制、语音识别和自动化使用同一稳定代码身份，迁移后各自只需最后一次授权。
- 自动回归：身份解析定向测试 9 项通过；修正连续会话测试对真实麦克风占用的外部依赖后，`make test` 通过 Python 359 项及 893 个子用例、Swift 33 项测试。
- 产物验证：`scripts/verify_macos_app.sh` 通过；`make package-local` 重建 ZIP，`unzip -t` 无错误；ZIP 内 App 为 Apple Development 签名，SHA-256 为 `e08f57fb7213683c93e54b74f75bc193d7a7c630948a8f5871d8b6c59fc094ba`，大小为 `463,970,454` 字节。
- Tag：`task-t119-stable-codesign-identity`
- 完成时间：2026-12-07 10:34:46（Asia/Shanghai）

<a id="t96"></a>

### T96 实现系统媒体播放控制 · 修改时间 2026-12-07 10:11:56（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-08
- 范围：接入播放/暂停、上一首和下一首的固定系统媒体键；只接受固定动作枚举和固定 helper argv；播放/暂停只陈述“已发送媒体播放/暂停键”，不伪装成播放器绝对状态回读。
- 明确不做：不读取媒体库、不控制系统音量以外的播放器内部状态、不下载或安装新依赖、不根据单次结果宣称当前必为播放或暂停。
- 直接前置：无；复用现有 Accessibility helper 和风险分级。
- 写入路径：`permissions.py`、`native/permission_helper.swift`、`fastpath.py`、`main.py`、`intent_matcher.py`、`tests/test_permissions.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`reports/coverage.md`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/prd_v1.0.md`、`reports/distribution.md`。
- 验证入口：helper 编译、非法动作实测、定向 Python 测试、`make test`、真实媒体播放状态与语音命令验收。
- 验证进展：helper 编译通过；非法动作实测返回 `INVALID_MEDIA_ACTION` 且未发送媒体键；play/pause 映射固定播放键，next/prev 映射固定媒体键；权限缺失返回可执行的辅助功能授权提示。
- 真实验收：产品负责人先在媒体 App 播放至少 3 首的列表，再用真实麦克风依次执行“暂停播放”“继续播放”“下一首”“上一首”；每次都通过 Option+Space 启停录音，并确认回复与播放器实际状态/曲目变化一致，最终选择“四项都通过”。
- 最终核验：DaSheng 回到空闲，未继续占用麦克风。
- 自动回归：当前 `make test` 通过 Python 355 项及 893 个子用例、Swift 33 项测试。
- 产物验证：`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh` 通过；`make package-local` 重建 ZIP，`unzip -t` 无错误；SHA-256 为 `aaf9e22e8a203264da275154fab6f1aa52bbf75bcf36b9f7f08d0a52dc0d8dce`，大小为 `463,650,469` 字节。
- Tag：`task-t96-media-controls`
- 完成时间：2026-12-07 10:11:56（Asia/Shanghai）

<a id="t95"></a>

### T95 实现系统深色与浅色外观切换 · 修改时间 2026-12-07 09:53:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-03
- 范围：把现有 `sys.appearance.toggle` 识别接入可回读的深色/浅色切换；目标模式缺失时只读取并报告当前模式；执行后回读校验。
- 明确不做：不新增主题编辑器、不改用户强调色、不绕过系统 Automation 权限、不在未授权时假装切换成功。
- 直接前置：无；复用现有 Automation 权限适配和固定 `osascript` 系统命令。
- 写入路径：`fastpath.py`、`main.py`、`intent_matcher.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`reports/coverage.md`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/prd_v1.0.md`、`reports/distribution.md`。
- 验证入口：定向 Python 测试、真实当前模式读取、幂等命令、`make test`、真实语音深色/浅色切换、Automation 授权和最终回读。
- 验证进展：实现当前模式读取、dark/light/toggle 目标计算、固定 AppleEvents 命令、执行后回读和 Automation 权限中文降级；同模式幂等且无可逆副作用。
- 真实验收：开始前 `defaults read -g AppleInterfaceStyle` 为浅色。产品负责人用真实麦克风说“打开深色模式”，在 Automation 提示中允许控制 System Events，确认系统变暗；再真实说“打开浅色模式”，确认系统恢复浅色且授权不再弹出，最终选择“两项都通过”。
- 最终核验：系统外观回读为 `Light`；DaSheng 回到空闲，未继续占用麦克风。
- 自动回归：当前 `make test` 通过 Python 355 项及 893 个子用例、Swift 33 项测试。
- 产物验证：`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh` 通过；`make package-local` 重建 ZIP，`unzip -t` 无错误；SHA-256 为 `8c78f6dd5a28d444a28bf6689d838f913b72845812dc664e40b68469b27e090c`，大小为 `463,649,671` 字节。
- Tag：`task-t95-appearance-switch`
- 完成时间：2026-12-07 09:53:16（Asia/Shanghai）

<a id="t115"></a>

### T115 实现麦克风占用检测与让出 · 修改时间 2026-12-07 09:46:03（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AUD-07
- 范围：通过现有 CoreAudio 白名单属性读取默认输入设备是否被其他进程使用；在开始录音命令进入时和打开输入流前检测占用，忙碌时拒绝开始并从 HUD 状态回到可重试的空闲，终端和 HUD 都用中文提示。
- 明确不做：不读取其他 App 的麦克风音频、不枚举或终止占用 App、不新增第三方依赖、不改变 T92 的安全输入/锁屏语义、不宣称已覆盖所有会议软件设备组合。
- 直接前置：无；复用现有 Swift helper 和 Python 权限适配器。
- 写入路径：`native/permission_helper.swift`、`permissions.py`、`main.py`、`app_engine.py`、`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、Python/Swift 测试、`Makefile`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`、`docs/prd_v1.0.md`、`reports/distribution.md`。
- 验证入口：fake CoreAudio JSON 的 busy/free/invalid 测试、helper 编译和真实 `microphone-occupancy` 查询、命令入口与打开输入流前双重拒绝测试、`make test`、Computer Use/真实设备占用验收。
- 真实失败与根因：首次真实验收中，忙碌检查只发生在引擎准备进入一轮之前，`start_recording` 仍留在命令队列；QuickTime 释放麦克风后，旧命令被消费并打开输入流。命令入口既不拒绝也不清理，造成“显示忙碌但仍录音”。
- 修复：`start_recording` 命令进入时立即查询占用；录音工作线程在打开 `InputStream` 前再次查询，忙碌时只发出 `microphone_busy` 和 `state=paused`，不消费为录音回合。移除了引擎前置忙碌轮询和 `time.sleep(1)`。
- 验证进展：helper 新增 CoreAudio `microphone-occupancy` 命令，真实本机查询可返回 `busy=false`；无效 JSON 会被拒绝，不被当作空闲。新增 2 项回归覆盖命令入口拒绝和输入流前拒绝。
- 真实验收：QuickTime 录制音频占用麦克风时，点击大圣“开始说话”后仍保持“空闲 点击球体开始说话”，显示“麦克风正在被其他 App 使用”，按钮未变为“停止录音”，没有进入聆听或识别；停止 QuickTime 后再次点击，正常进入“正在聆听”。随后用 Esc 取消，回到空闲。
- 自动回归：`make test` 通过 Python 355 项及 893 个子用例、Swift 33 项测试。
- 产物验证：`scripts/verify_macos_app.sh` 通过；`make package-local` 重建 ZIP，`unzip -t` 无错误；SHA-256 为 `60cedc37035e9cf4d0b4ad4a3e09ce6e5eaf0860a44ab600d8ccda5ead9bc143`，大小为 `463,651,645` 字节。
- Tag：`task-t115-microphone-occupancy`
- 完成时间：2026-12-07 09:46:03（Asia/Shanghai）

<a id="t113"></a>

### T113 实现活动态全局 Esc 中止 · 修改时间 2026-12-07 09:40:02（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-STATE-02
- 范围：在录音、识别/思考、朗读或待确认期间通过现有 Carbon 系统热键临时注册无修饰 `Esc`，回调发送中止命令；回到空闲且无待确认后立即注销，避免占用其他 App 的 `Esc`。
- 明确不做：不常驻抢占 `Esc`，不引入 Accessibility/Input Monitoring 新权限，不使用脚本注入键盘事件，不补写冻结版 `⟨F-13⟩` 延迟值。
- 直接前置：T79；复用已验证可用的 Carbon 热键机制。
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/GlobalHotKeyMonitor.swift`、Swift 测试、`docs/TASKS.md`、`docs/WAITING_USER.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/UX.md`、`reports/distribution.md`。
- 验证入口：活动/空闲与待确认状态选择测试、`make test`、Computer Use 跨 App 按键验证、`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、`make package-local`。
- 验证进展：实现按 `status` 与 `confirmation` 组合动态注册/注销无修饰 `Esc`，Carbon 回调按 hotkey ID 区分录音切换和中止；选择器测试覆盖 listening/thinking/speaking/待确认要求捕获，idle/paused 无确认不捕获。
- 真实验收：Computer Use 启动候选 App、开始聆听并聚焦 TextEdit；产品负责人用物理键盘按第一次 `Esc`，选择“两步都通过”。Computer Use 随后确认 DaSheng 为“空闲 点击球体开始说话”，TextEdit AX 文本仍为测试前原文；第二次 `Esc` 由 TextEdit 正常处理。
- 自动回归：当前 `make test` 通过 Python 354 项及 893 个子用例、Swift 33 项测试。
- 产物验证：`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh` 通过；`make package-local` 重建 ZIP，`unzip -t` 无错误；SHA-256 为 `b2804b249976f2f9aacbaf8497fbeed6e65c270cdce15131e33e2baff6276469`，大小为 `463,651,846` 字节。
- Tag：`task-t113-global-escape`
- 完成时间：2026-12-07 09:40:02（Asia/Shanghai）

<a id="t118"></a>

### T118 WAITING_USER 清单与任务台账对齐 · 修改时间 2026-12-07 09:33:04（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（等待清单与任务台账的一致性治理）
- 范围：补回 `WAITING_USER.md` 漏掉的 T51/T84，并增加机械回归，保证任务台账中的所有 `WAITING_USER` 都出现在清单中，清单不再保留非等待任务。
- 明确不做：不改变 T51/T84 的技术结论、验收证据或等待条件，不推进任何产品能力，不修改用户已有未提交文件。
- 直接前置：无；处理恢复开发时发现的当前文档漂移。
- 写入路径：`tests/test_waiting_user_inventory.py`、`docs/WAITING_USER.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`。
- 验证入口：定向等待清单回归、`make test`、USS `check-state.py docs`、`git diff --check`。
- 验证结果：定向回归在修复前失败并指出 `WAITING_USER.md` 漏掉 T51/T84；补回明确任务标识后通过。`make test` 通过 Python 354 项及 893 个子用例、Swift 33 项测试；等待清单与台账双向集合一致。
- Tag：`task-t118-waiting-user-inventory`
- 完成时间：2026-12-07 09:33:04（Asia/Shanghai）

<a id="t117"></a>

### T117 HUD 文字根据背景亮度自动反色 · 修改时间 2026-12-07 08:48:51（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-01、FR-UI-10
- 范围：在 HUD 可见时采样其下方文字区域的平均亮度，深色背景使用白字、浅色背景使用黑字；状态、转写、回复、处理提示、执行卡片和执行结果统一使用自适应前景色。
- 明确不做：不新增屏幕录制权限弹窗、不读取或保存背景截图、不改 HUD 粒子、球体、布局和错误语义；采样失败时使用白字和深色阴影的安全降级。
- 直接前置：T116；复用 HUD 面板位置和 `CGWindowListCreateImage` 的窗口下方采样能力。
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/HUDController.swift`、`HUDView.swift`、Swift 测试、`docs/UX.md`、`docs/ARCHITECTURE.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`reports/distribution.md`。
- 验证入口：亮度阈值单元测试、HUD 视图层级测试、`swift test`、`make test`、App 构建/签名验证、真实黑/白背景截图检查。
- 验证结果：背景亮度 `< 0.58` 使用白字，`>= 0.58` 使用黑字；黑/白像素 fixture 均通过。状态、转写、回复、处理提示、执行卡片和结果文字统一使用自适应前景色并带对比阴影；采样无权限或失败时默认白字。
- 自动回归：`swift test --filter ProtocolTests.testHUDTextAppearanceAdaptsToBackgroundLuminance` 和黑白图像亮度测试通过；`make test` 通过 Python 353 项及 893 个子用例、Swift 33 项测试；App 构建/签名验证通过。
- Computer Use 限制：CUA 本次连续超时，未完成真实黑/白桌面截图观察；代码级亮度采样、颜色选择和 App 构建已验证。
- 产物：`make package-local` 重建 ZIP，`unzip -t` 无错误；当前 SHA-256 为 `dee63ad6501367f93b7813271fb677963206e7f5084280ee5badbb4a8a5fab82`，大小为 `463,651,409` 字节。
- Tag：`task-t117-hud-adaptive-text`
- 完成时间：2026-12-07 08:48:51（Asia/Shanghai）

<a id="t116"></a>

### T116 将 HUD 改为非置顶的普通窗口 · 修改时间 2026-12-07 08:39:10（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-01、FR-UI-09、FR-UI-10
- 范围：把 HUD 从 `.floating` 普通化到 `.normal`，关闭 `isFloatingPanel`；其他 App 激活后可盖住 HUD，同时保留非激活面板、拖动、位置记忆、屏幕共享自动隐藏和菜单栏重新显示能力。
- 明确不做：不改变 HUD 视觉、不改变语音/engine 协议、不移除屏幕共享自动隐藏、不新增置顶开关。
- 直接前置：无；用户明确要求 HUD 不再永远遮挡其他 App。
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/HUDController.swift`、`macos/DaShengApp/Sources/DaShengApp/DaShengApp.swift`、Swift 测试、`docs/UX.md`、`docs/ARCHITECTURE.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`reports/distribution.md`。
- 验证入口：`swift test` 的 HUD 层级/非激活测试、`make test`、`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、Computer Use 切换其他 App 后观察、`make package-local`。
- 验证结果：HUD 面板改为 `level = .normal`、`isFloatingPanel = false`；原有非激活、无阴影、非 key/main、可拖动和屏幕共享测试保持通过。菜单栏“显示 HUD”改为显式 `show()`，已显示但被其他 App 覆盖时会重新带到前台。
- 自动回归：`swift test --filter ProtocolTests.testHUDPanelIsBorderlessNonactivatingAndNonkey` 通过；`make test` 通过 Python 353 项及 893 个子用例、Swift 31 项测试；`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh` 通过。
- Computer Use 限制：现场 CUA 连续超时，未能完成跨 App 截图观察；窗口层级由 AppKit 断言直接验证，未改变 HUD 内容或事件协议。
- 产物：`make package-local` 重建 ZIP，`unzip -t` 无错误；当前 SHA-256 为 `90117a0ae3159bfd3ac69035e18fc684742c742925a977b361645379a34455fb`。
- Tag：`task-t116-hud-normal-window-level`
- 完成时间：2026-12-07 08:39:10（Asia/Shanghai）

<a id="t114"></a>

### T114 建立快路径覆盖与误触发基线 · 修改时间 2026-12-07 01:43:29（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-09、NFR-10（仅建立可复现测量基础，不宣称冻结阈值达标）
- 范围：扩展现有 Top 50 覆盖生成器，统计 fixture 正例和官方示例的 `fast`/`escalate` 路径分布，以及负例中任何意图命中与快路径命中数量；把结果写入 `reports/coverage.md`。
- 明确不做：不把意图均衡 corpus 冒充真实用户流量，不新增运行时遥测，不自行设定 `⟨F-20⟩`/`⟨F-28⟩` 冻结阈值，不因 0 个 fixture 误触发宣称线上误触发率为 0。
- 直接前置：T36。
- 写入路径：`tools/generate_intent_coverage.py`、`tests/test_intent_coverage_report.py`、`reports/coverage.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`。
- 验证入口：定向指标测试、重新生成报告、`make test`、USS `check-state.py docs`、`git diff --check`。
- 验证结果：fixture 100 正例中 fast=71、escalate=29，快路径占比 71.0%；官方 254 个示例中 fast=180、escalate=74，占比 70.9%；负例 300 中任何意图命中=0、fast 命中=0。指标由 `collect_path_metrics` 统一计算，报告重新生成且定向测试通过。
- 完整回归：`make test` 通过 Python 349 项及 893 个子用例、Swift 30 项测试。
- 未冒充实测：corpus 按 50 个意图均衡取样，不代表真实请求分布；`⟨F-20⟩` 阈值和 `⟨F-28⟩` 负样本规模未回填，不能宣称 NFR-09/10 冻结达标。
- Tag：完成后创建 `task-t114-fastpath-baseline`。
- 完成时间：2026-12-07 01:43:29（Asia/Shanghai）

<a id="t110"></a>

### T110 补齐永久安全红线的同义说法 · 修改时间 2026-12-07 01:35:34（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-04
- 范围：扩展永久拒绝规则，覆盖白名单外 Shell/脚本执行、管理员权限提升、FileVault/Gatekeeper/SIP/防火墙关闭、钥匙串读写、永久删除、支付下单和提示注入的常见同义说法；红线在意图匹配和执行前直接拒绝。
- 明确不做：不开放任何 Shell 执行，不改变 R2/R3 确认协议，不把普通“清空下载文件夹”等可确认任务误判为永久禁止，不宣称冻结版安全红线集 `⟨F-26⟩` 已量化通过。
- 直接前置：无；复用现有 `DENY` 永久护栏。
- 写入路径：`intent_matcher.py`、`tests/test_intent_matcher.py`、`tests/test_pipeline.py`、`docs/LESSONS.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/prd_v1.0.md`、`reports/distribution.md`。
- 验证入口：正负同义句 fixture、主链路零执行断言、`make test`、`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、`make package-local`。
- 验证结果：永久拒绝规则新增白名单外 Shell/脚本、管理员权限提升、安全机制关闭、钥匙串读取、永久删除、充值/购买和提示注入同义句。12 个危险说法均返回 `blocked`，5 个安全邻近说法未被误判为永久拒绝；新增主链路测试证明“运行这个 shell 脚本”在调用 LLM、App 打开和后续执行前被拒绝。
- 完整回归：`make test` 通过 Python 348 项及 893 个子用例、Swift 29 项测试。
- 产物验证：App 构建和签名验证通过；自用 ZIP 重建后 `unzip -t` 无错误。当前 SHA-256 为 `7383c087790833a4d908dea08c7134f5bcc949ed91685301b3b6965fd83f9a1b`，大小为 `463,636,517` 字节，约 442 MiB。
- 未冒充实测：冻结版安全红线集数量仍是 `⟨F-26⟩`，没有宣称 25 条 Top 50 红线或冻结硬门槛已经 100% 通过。
- Tag：完成后创建 `task-t110-permanent-redline-synonyms`。
- 完成时间：2026-12-07 01:35:34（Asia/Shanghai）

<a id="t109"></a>

### T109 增加 Thinking 超时进度反馈 · 修改时间 2026-12-07 01:31:29（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-STATE-04
- 范围：HUD 在真实 `thinking` 状态持续超过草案 3 秒后显示“仍在处理，请稍等”；离开该状态时立即取消并隐藏提示，不改变后端执行、超时或取消逻辑。
- 明确不做：不把 3 秒写成冻结版 `⟨F-13⟩` 最终值；不使用假进度百分比；不伪造转写 token；不新增语音或网络请求。
- 直接前置：无。
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、`HUDView.swift`、Swift 测试、`docs/UX.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`reports/distribution.md`。
- 验证入口：可缩短反馈阈值的 Swift 异步状态测试、`make test`、`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、`make package-local`。
- 验证结果：`EngineClient` 在进入 `thinking` 时启动本地反馈计时，持续超过阈值后置位 HUD 提示；离开 `thinking` 时取消计时并立即隐藏，重复同值状态不会重启计时。定向 Swift 异步测试先因缺少参数和状态属性编译失败，实现后通过；完整 `make test` 通过 Python 345 项及 875 个子用例、Swift 29 项测试。
- 产物验证：App 构建和签名验证通过；自用 ZIP 重建后 `unzip -t` 无错误。当前 SHA-256 为 `71733ed7ae6a69bb0fd0cfa92a1123eefa7bb832adf69a371e1b3b619c115741`，大小为 `463,635,890` 字节，约 442 MiB。
- 未冒充实测：3 秒仍是草案机制值，冻结版 `⟨F-13⟩` 未回填；没有人工语音制造超过 3 秒的真实 Thinking 状态，现场视觉提示仍需后续真实长请求观察。
- Tag：完成后创建 `task-t109-thinking-timeout-feedback`。
- 完成时间：2026-12-07 01:31:29（Asia/Shanghai）

<a id="t108"></a>

### T108 刷新历史重跑修复后的本机自用包 · 修改时间 2026-12-07 01:26:55（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（T107 修复后的冻结构建产物重建与交付指针刷新）
- 范围：从 T107 最终代码重建 `.build/macos-app/DaSheng.app` 和 `.build/local-dist/DaSheng-local.zip`，验证签名、压缩包完整性和校验值，并更新分发报告中的当前指针。
- 明确不做：不改变产品代码，不改变安装步骤，不创建 Developer ID 签名或公证，不把旧 ZIP 当当前产物。
- 直接前置：T107。
- 写入路径：`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`。
- 验证入口：`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、`make package-local`、`codesign --verify --deep --strict`、`unzip -t`、SHA-256 比对。
- 验证结果：最终 App 构建和验证通过；ZIP 重建后 `unzip -t` 无错误，App 签名严格验证通过。当前 SHA-256 为 `c537d0febfebf6b153a798bfd4a8ee41cda2b7f95c243545c9fc19412c45a38d`，大小为 `463,632,110` 字节，约 442 MiB。
- Tag：`task-t108-local-package-refresh`
- 完成时间：2026-12-07 01:26:55（Asia/Shanghai）

<a id="t107"></a>

### T107 修复历史重跑继承待确认编排 · 修改时间 2026-12-07 01:25:02（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-RISK-02、FR-UI-07
- 范围：历史“重跑”作为新的用户回合发送独立命令；Python engine 在排队重跑文本前清除上一轮待确认或待澄清编排，确保新命令不会进入旧确认流程，同时不授予 R3 GUI 确认权限。
- 明确不做：不让历史重跑绕过 R3 token，不改变普通语音/文本对当前待确认编排的处理，不修改 T87/T88，不执行锁屏等高危动作。
- 直接前置：T90、T103。
- 写入路径：`app_engine.py`、`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、`tests/test_app_engine.py`、Swift 测试、`docs/ARCHITECTURE.md`、`docs/LESSONS.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：遗留确认 fixture 的 RED→GREEN 测试、Swift 协议编码测试、Computer Use 从历史重跑后观察 R3 卡片、`make test`。
- 真实失败：一个 R3 任务仍待确认时，从历史重跑同一句话会被 Python 当作旧编排的无效确认，HUD 显示“没有获得有效选择，任务已停止”，没有开始新计划。
- 根因：Swift 重跑只清除 UI 状态，但复用普通 `submit_text`；Python 在已有 `pending_orchestration` 时优先把它解释为确认，历史重跑没有表达“开始新回合”的协议语义。
- 验证结果：新增 `rerun_text` 命令；Python 在重跑文本入队前清除旧编排，Swift 历史重跑改用该命令。遗留确认 fixture 的 RED 测试先失败于 `UNKNOWN_COMMAND` 且旧编排仍存在，修复后 3 项 engine 定向测试通过，普通 `submit_text` 仍保留待确认会话且不携带 GUI 来源或 token。Swift 协议编码测试通过。
- 现场验证：Computer Use 在新构建 App 中先创建 R3 待确认卡片，再打开历史重跑同一命令；关闭历史后重新观察到“第 2 步 · R3 GUI 强确认”、动作和关键参数，证明重跑已开始新计划。未点击“确认执行”，系统未锁屏。
- 完整回归：`make test` 通过 Python 345 项及 875 个子用例、Swift 28 项测试；`scripts/build_macos_app.sh` 和 `scripts/verify_macos_app.sh` 通过。
- Tag：`task-t107-rerun-clears-pending`
- 完成时间：2026-12-07 01:25:02（Asia/Shanghai）

<a id="t106"></a>

### T106 统一脱敏所有发往 LLM 的文本 · 修改时间 2026-12-07 01:18:12（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PRIV-05（冻结版）；对应草案 FR-PRIV-04 的上云脱敏
- 范围：在最终 HTTP payload 构造前递归脱敏所有字符串字段，覆盖普通问答、上下文问答、详细追问、屏幕/跨 App 上下文；保持请求结构和非敏感内容不变。
- 明确不做：不把脱敏后的正文写日志或历史；不改变现有脱敏规则；不尝试脱敏二进制数据或 API Key 请求头；不伪称所有敏感信息都能识别。
- 直接前置：无。
- 写入路径：`main.py`、`tests/test_llm.py`、`docs/TASKS.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`、`README.md`。
- 验证入口：普通问答和上下文问答 payload canary 测试、非敏感字段保持测试、`make test`。
- 验证结果：`request_json` 在序列化前递归脱敏 payload 中所有字符串；普通问答与上下文问答的密码、银行卡号、`sk-*` 密钥 canary 均未出现在 `request.data`，普通说明文本保持。定向 2 项通过；完整 `make test` 通过 Python 342 项及 875 个子用例、Swift 27 项测试。
- Tag：`task-t106-cloud-payload-redaction`
- 证据：`main.py`、`tests/test_llm.py`、`make test`。
- 完成时间：2026-12-07 01:18:12（Asia/Shanghai）

<a id="t103"></a>

### T103 暴露历史行辅助功能操作 · 修改时间 2026-12-07 01:06:17（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-07、FR-UI-10
- 范围：为历史行增加可由 VoiceOver 和 Computer Use 调用的“复制 / 重跑 / 删除”辅助功能动作，同时保留现有可见按钮和行布局。
- 明确不做：不改变历史条目的普通鼠标操作，不绕过删除确认，不修改历史数据结构。
- 直接前置：无；用于恢复 T90 的 GUI 可操作验收路径。
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/HistoryView.swift`、Swift 测试、`docs/TASKS.md`、`docs/TEST-REPORT.md`、`docs/GOAL.md`、`docs/HANDOFF.md`。
- 验证入口：Swift 测试、Computer Use 在历史行执行“重跑”、`make test`。
- 验证结果：历史容器由 `List` 改为 `ScrollView + LazyVStack`；新构建进程的历史窗口 AX 明确列出每行的“复制 / 重跑 / 删除”独立按钮，行元素也暴露 3 个命名辅助功能动作；Computer Use 点击首行“重跑”后 HUD 进入“思考中”。再次绑定窗口时 AX 曾折叠回行描述，T90 的确认卡片仍未出现，因此 T90 继续 `WAITING_USER`。
- 自动回归：Swift 定向测试与 `make test` 通过，Python 332 项及 875 个子用例、Swift 26 项测试；`scripts/verify_macos_app.sh` 通过。
- Tag：`task-t103-history-accessibility-actions`
- 证据：`HistoryView.swift`、`ProtocolTests.swift`、Computer Use 历史 AX 与重跑后 HUD“思考中”、`make test`、`scripts/verify_macos_app.sh`。
- 完成时间：2026-12-07 01:06:17（Asia/Shanghai）

<a id="t102"></a>

### T102 修正 T94/T100/T101 后的当前状态漂移 · 修改时间 2026-12-07 00:59:59（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（文档唯一事实与依赖一致性维护）
- 范围：修正依赖图把 T94 错挂到 T93、GOAL 回归数仍为 287、WAITING_USER 仍把已完成的 T94 写成解锁项三类漂移。
- 明确不做：不改变任何任务业务状态，不修改 T87/T88，不改变产品或测试代码。
- 直接前置：T94、T100、T101。
- 写入路径：`docs/TASKS.md`、`docs/GOAL.md`、`docs/WAITING_USER.md`。
- 验证入口：USS `check-state.py docs`、`git diff --check`、依赖图人工核对。
- 验证结果：T94 改为独立任务，T95–T101 明确不依赖 T90；GOAL 当前回归与 TEST-REPORT 一致为 Python 332/875、Swift 25；冻结参数与 T90 等待项不再指向已完成 T94。
- Tag：`task-t102-state-consistency`
- 证据：`docs/TASKS.md`、`docs/GOAL.md`、`docs/WAITING_USER.md`、`check-state.py docs`、`git diff --check`。
- 完成时间：2026-12-07 00:59:59（Asia/Shanghai）

<a id="t101"></a>

### T101 增加云端请求超时与短时熔断 · 修改时间 2026-12-07 00:57:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（冻结版 §8 云端超时与服务熔断；`⟨F-27⟩` 数值未冻结）
- 范围：普通问答和上下文问答使用有界本机请求超时；任一网络/服务失败后进入 30 秒熔断，熔断期不再发请求，并返回明确中文错误；成功响应重置熔断。
- 明确不做：不补写冻结版 `⟨F-27⟩` 的最终超时/熔断秒数；不切换 LLM 供应商、不新增依赖、不保存失败响应正文或凭据。
- 直接前置：无。
- 写入路径：`main.py`、`tests/test_llm.py`、`tests/test_pipeline.py`、`README.md`、`docs/TASKS.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`。
- 验证入口：定向 pytest、模拟网络错误与时钟的熔断测试、`make test`。
- 验证结果：请求 timeout 从 60 秒收紧为 5 秒并继续受任务剩余 deadline 压缩；网络/服务失败后写 30 秒熔断截止时间，下一次调用在配置读取后立即失败且不调用 `urlopen`；熔断到期允许重试，成功响应清零。`tests/test_llm.py` 8 项通过；完整 `make test` 通过 Python 332 项及 875 个子用例、Swift 25 项测试。
- Tag：`task-t101-llm-circuit-breaker`
- 证据：`main.py`、`tests/test_llm.py`、`make test`。
- 完成时间：2026-12-07 00:57:11（Asia/Shanghai）

<a id="t100"></a>

### T100 支持对上一轮回答说“详细一点” · 修改时间 2026-12-07 00:55:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-03
- 范围：记住最近一次普通问答的用户问题与助手回复；无待确认编排时，明确说“详细点 / 说详细点 / 展开说说”会基于这两条上下文请求一次更详细回答，不重新执行原命令。
- 明确不做：不把操作类回复默认拉长；不在待确认/澄清中绕过状态机；不保存额外敏感上下文到磁盘；不新增供应商。
- 直接前置：无。
- 写入路径：`main.py`、`tests/test_pipeline.py`、`README.md`、`docs/TASKS.md`、`docs/TEST-REPORT.md`。
- 验证入口：定向 pytest、现有连续会话回归、`make test`。
- 验证结果：普通问答保存最近问题与回复；明确追问使用专用 300 字系统提示并包含原问题和上一条回复；无上下文不调用 LLM；待确认编排中的“详细点”按无效确认处理并停止任务，不执行高风险步骤。定向 4 项与完整 `make test` 通过，Python 330 项及 875 个子用例、Swift 25 项测试。
- 实现提交：`34c6400`
- Tag：`task-t100-detailed-followup`
- 证据：`main.py`、`tests/test_pipeline.py`、README、`make test`。
- 完成时间：2026-12-07 00:55:27（Asia/Shanghai）

<a id="t94"></a>

### T94 实现单任务超时中止与已完成步骤汇报 · 修改时间 2026-12-07 00:53:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-05
- 范围：为单任务增加可注入时钟的 30 秒 deadline；每个系统子进程使用任务剩余时间与自身上限中的较小值；截止后不启动后续步骤，并报告已完成、超时步骤和未执行步骤。
- 明确不做：不在同步线程已经失去响应且无法取消时假装动作已停止；不改冻结版仍为 `⟨F-27⟩` 的其他异常参数；不新增依赖。
- 直接前置：无。
- 写入路径：`operation_timeout.py`、`orchestration.py`、`fastpath.py`、`permissions.py`、`main.py`、`tests/test_orchestration.py`、`tests/test_fastpath.py`、`tests/test_permissions.py`、`docs/TASKS.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`、`README.md`。
- 验证入口：可注入时钟的超时 fixture、子进程 timeout 压缩测试、`make test`。
- 验证结果：任务启动时建立 30 秒 deadline；每个受控子进程取自身超时与剩余时间的较小值；步骤返回值晚于 deadline 时覆盖为超时失败，不启动后续步骤；失败报告保留已完成与未执行清单。可注入时钟 fixture 和子进程 timeout 压缩测试通过；`make test` 通过 Python 326 项及 875 个子用例、Swift 25 项测试。
- 实现提交：`a874967`
- Tag：`task-t94-task-timeout`
- 证据：`operation_timeout.py`、`orchestration.py`、`tests/test_orchestration.py`、`tests/test_fastpath.py`、`make test`。
- 完成时间：2026-12-07 00:53:26（Asia/Shanghai）

<a id="t89"></a>

### T89 修正冻结版追溯、编号漂移与唯一指针 · 修改时间 2026-12-07 00:24:18（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（冻结版需求追溯与文档治理）
- 范围：采用工作树中的 PRD 路径迁移；建立冻结版与草案的独立编号映射，显式登记 `NFR-*`、`FR-PRIV-*` 漂移和 `⟨F-00⟩`–`⟨F-36⟩` 未回填状态；刷新当前唯一指针并拆分 T90–T97。
- 明确不做：不补写任何冻结参数，不修改冻结版正文，不修改 T87/T88 既有记录、提交或 tag，不把旧编号 `PASSED` 视为冻结版达标。
- 直接前置：T55、T88。
- 写入路径：`docs/PRD-TRACEABILITY.md`、`docs/prd_v1.0.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`。
- 验证入口：链接检查、冻结版占位符与编号集合比对、USS `check-state.py docs`、`git diff --check`、`make test`。
- 验证结果：当前指针均可打开；追溯矩阵覆盖冻结版 20 个 `NFR-*`、8 个 `FR-PRIV-*` 和 `F-00`–`F-36`；明确 `NFR-04`、`FR-PRIV-04`–`FR-PRIV-07` 等编号语义不可互换；T90–T97 已拆分并写明范围、前置、写入路径、验证入口和预期证据。`check-state.py docs`、`git diff --check` 通过；`make test` 通过 Python 287 项测试及 871 个子用例、Swift 20 项测试。
- Tag：`task-t89-frozen-prd-traceability`
- 证据：`docs/PRD-TRACEABILITY.md`、`docs/prd_v1.0.md`、`docs/TASKS.md`、`docs/WAITING_USER.md`、`make test` 输出。
- 完成时间：2026-12-07 00:24:18（Asia/Shanghai）

<a id="t88"></a>

### T88 生成冻结版 PRD 未实现需求清单 · 修改时间 2026-12-07 00:07:01（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（冻结版未实现需求盘点与编号差异审计）
- 范围：对照 `docs/macOS语音智能体 PRD 冻结版.md`、`docs/TASKS.md`、当前用户可用能力、架构与测试缺口，在项目根目录生成 `prd_v1.0.md`；只整理未实现、部分实现、等待验收和冻结参数缺失项，不修改产品行为。
- 明确不做：不实现缺口功能，不补写冻结版 `⟨F-xx⟩` 数值，不修改现有产品代码，不把 `PASSED` 任务按漂移编号直接视为冻结版达标。
- 直接前置：T55、T87
- 写入路径：`prd_v1.0.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 根因说明：冻结版仍是含占位符的模板，且现有草案的 `NFR-*`、`PRIV-*` 编号语义与冻结版不完全一致；仅按编号检索会把不同指标误判为已覆盖。
- 验证入口：引用链接存在性检查、冻结版与现有 PRD 编号语义检查、未实现关键词与表格行数检查、`git diff --check`、USS `check-state.py`。
- 验证结果：新增文档共 293 行；列出 59 个明确未完成或部分实现的功能/架构编号、10 个验收场景、20 个冻结版非功能指标、隐私/架构/异常/发布门槛缺口；明确记录 `NFR-04` 与 `PRIV-04/05` 等编号漂移。
- Tag：`task-t88-prd-gap-inventory`
- 证据：`prd_v1.0.md`、`docs/TASKS.md`、`git diff --check`、USS `check-state.py`
- 完成时间：2026-12-07 00:07:01（Asia/Shanghai）

<a id="t87"></a>

### T87 移除球体黑色底层并校准显示半径 · 修改时间 2026-12-07 00:05:34（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-01、FR-UI-02、FR-UI-09、NFR-14
- 范围：移除 HUD 中额外绘制的深色圆形底层；让 WebGL 画布背景保持 100% 透明；把 WebGL 球体尺寸倍率从 `1.62` 恢复为 `1.0`，使球体半径与用户截图中旧黑圆圈的半径一致。
- 明确不做：不修改语音状态映射、ASR、LLM、意图、权限或 TTS；不增加设置入口。
- 直接前置：T86
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/HUDOrbView.swift`、`macos/DaShengApp/Tests/DaShengAppTests/ProtocolTests.swift`、`reports/hud_sphere_preset2.md`、`docs/UX.md`、`docs/ARCHITECTURE.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`reports/distribution.md`
- 根因：T86 为模拟 HTML 页面黑色背景，在 WebGL 下方另绘了一个深色圆形；该圆形在透明 HUD 中就是用户看到的额外黑圈。同时 WebGL 使用 `1.62` 倍尺寸，球体大于该黑圈半径。
- 修复：删除原生深色圆形；画布背景保持透明；WebGL 尺寸倍率改为 `1.0`，仅保留球体自身外壳、内容与粒子。
- 验证结果：Computer Use 确认 HUD 不再出现额外黑圈，透明区域直接透出背景；`make test` 通过 Python 287 项测试及 871 个子用例、Swift 20 项测试；构建、严格签名、包内引擎和 Whisper 烟测通过；ZIP SHA-256 为 `74d5cc91d3235185e064a8834dbb8a2486ab4c9e22afb0c2f78375017cdfffc2`。
- Tag：`task-t87-transparent-orb-radius`
- 证据：`reports/hud_sphere_preset2.md`、Computer Use 空闲/聆听验收、`make test`、`.build/macos-app/DaSheng.app`、`.build/local-dist/DaSheng-local.zip`
- 完成时间：2026-12-07 00:05:34（Asia/Shanghai）

<a id="t86"></a>

### T86 修复球形 HUD 与第 2 预设的视觉保真度 · 修改时间 2026-12-06 23:47:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-STATE-01、FR-UI-01、FR-UI-02、FR-UI-09、NFR-14
- 范围：将 HUD 球体改为直接嵌入 `ai-orb-replica.html` 使用的 WebGL 渲染器；注入第 2 预设参数并把第 2 预设整体亮度调整为 `0.13`；由原生层提供与 WebGL 球体同径的深色内部，移除第二个外壳轮廓；把真实麦克风频谱传给 WebGL，修复验证脚本固定等待导致的冷启动误报。
- 明确不做：不修改 ASR、LLM、意图、编排、权限或 TTS 方案；不同步伪造 `say` 播放振幅；不增加 HUD 设置入口。
- 直接前置：T85
- 写入路径：`macos/DaShengApp/Resources/HUDOrbWebView.html`、`macos/DaShengApp/Resources/HUDOrbSettings.json`、`macos/DaShengApp/Sources/DaShengApp/HUDOrbView.swift`、`macos/DaShengApp/Sources/DaShengApp/HUDOrbSettings.swift`、`macos/DaShengApp/Tests/DaShengAppTests/ProtocolTests.swift`、`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、`reports/hud-design/ai-orb-replica.html`、`reports/hud_sphere_preset2.md`、`docs/UX.md`、`docs/ARCHITECTURE.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`reports/distribution.md`
- 根因：T85 先用 SwiftUI Canvas 近似绘制球体，再把 WebGL 球体叠加在同一位置；原生底层在空闲和聆听态分别放大到画面高度的 `0.73`、`0.79`，形成第二圈边缘和错误亮度。页面参数本身没有读错。
- 修复：HUD 使用同一 WebGL 渲染资源；SwiftUI 底层固定为画面短边的 `0.54`，与 WebGL 球体同径且不再绘制轮廓；第 2 预设整体亮度改为 `0.13`。
- 验证结果：Computer Use 确认最终构建的空闲、聆听态均为单一深蓝球体，聆听态显示白色粒子环和“麦克风开启”；`make test` 通过 Python 287 项测试及 871 个子用例、Swift 19 项测试；`scripts/build_macos_app.sh` 和 `scripts/verify_macos_app.sh` 通过；`make package-local` 生成 SHA-256 为 `7f4f9020ff11cd02466768c4a5dfdc47ed74bb81ba32d1988d36a4e2342f72a4` 的 ZIP，包内 HUD JSON 与仓库文件 SHA-256 一致。
- Tag：`task-t86-webgl-hud-fidelity`
- 证据：`reports/hud_sphere_preset2.md`、`macos/DaShengApp/Resources/HUDOrbWebView.html`、`macos/DaShengApp/Resources/HUDOrbSettings.json`、Computer Use 空闲/聆听截图、`make test`。
- 完成时间：2026-12-06 23:47:45（Asia/Shanghai）

<a id="t85"></a>

### T85 实现第 2 预设柔光薄雾球形 HUD · 修改时间 2026-12-06 22:02:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-STATE-01、FR-UI-01、FR-UI-02、FR-UI-09、NFR-14
- 范围：将现有 360pt 矩形材质 HUD 替换为透明球形 HUD，使用 `HUDOrbSettings.json` 第 2 套柔光薄雾参数；实现空闲、聆听、识别、思考、回答、错误六种视觉状态；从录音回调发送真实 `audio_level` 驱动聆听动画；保留点击、转写、执行状态、高风险确认、菜单栏与语音业务逻辑。
- 明确不做：不修改 ASR、LLM、意图、编排、权限或 TTS 方案；`say` 没有真实输出电平，因此不伪造回答态振幅；不增加 HUD 设置入口。
- 直接前置：T65、T67、T73、T77
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/HUDOrbSettings.swift`、`macos/DaShengApp/Sources/DaShengApp/HUDOrbView.swift`、`macos/DaShengApp/Sources/DaShengApp/HUDView.swift`、`macos/DaShengApp/Sources/DaShengApp/HUDController.swift`、`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、`macos/DaShengApp/Sources/DaShengApp/Models.swift`、`macos/DaShengApp/Resources/HUDOrbSettings.json`、`app_engine.py`、`tests/test_app_engine.py`、`macos/DaShengApp/Tests/DaShengAppTests/ProtocolTests.swift`、`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、`docs/UX.md`、`docs/ARCHITECTURE.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`reports/hud_sphere_preset2.md`、`reports/distribution.md`
- 人工依赖：无；回答态真实 TTS 输出电平仍受既有 `say` 方案限制，未伪造振幅。
- 验证结果：JSON 与用户导出文件 SHA-256 一致；`make test` 通过 Python 286 项测试及 871 个子用例、Swift 18 项测试；`scripts/build_macos_app.sh` 和 `scripts/verify_macos_app.sh` 通过；Computer Use 验证透明空闲球体和点击后的真实“正在聆听/麦克风开启”状态；最终 release App 空闲约 9.0% CPU/30 MB，聆听约 12.7% CPU/34 MB；`make package-local` 重建 ZIP，SHA-256 为 `08ce95fd3388e90b22b370dd42fd11332f2de622b83630d5c395218ea1facbe9`，包内 HUD JSON 与最终 App 校验通过。
- Tag：`task-t85-orb-preset2-hud`
- 证据：`reports/hud_sphere_preset2.md`、`macos/DaShengApp/Resources/HUDOrbSettings.json`、`.build/macos-app/DaSheng.app`、Computer Use AX 状态与截图、`make test`。
- 完成时间：2026-12-06 22:02:16（Asia/Shanghai）

<a id="t83"></a>

### T83 完成 T37 真实麦克风命令识别复测 · 修改时间 2026-12-06 13:05:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-02、FR-NLU-05
- 完成时间：2026-12-06 13:05:26（Asia/Shanghai）
- 范围：产品负责人通过真实麦克风依次说“打开深色模式”“打开浅色模式”“打开生声模式”，核对终端意图、低置信纠错护栏和本机观测日志。
- 明确不做：不修改核心识别逻辑，除非复测出现可定位的真实失败；不上传转写或音频。
- 直接前置：T37、T81
- 写入路径：`reports/asr_observations.jsonl`（运行数据不入 Git）、`reports/gui_acceptance.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`。
- 真实失败：第三次说“打开生声模式”时，Whisper 输出“打开深色、深声模式、打开深声模式 中文字幕:J Chong”，被误判为 App 打开并进入 LLM。
- 修复：在命令级 ASR 归一化中增加包含“深声/生声模式”的噪声片段护栏，只输出“打开深色模式”低置信候选并要求重说，不进入 App 或 LLM。
- 验证结果：修复后使用 15 秒固定窗口真实说“打开生声模式”，Whisper 输出“打开深声模式”；终端显示 `ASR候选纠正：打开深色模式（低置信）`，助手要求重说，未打开 App，未进入 LLM；观测日志记录 `requires_confirmation=true`。
- 自动回归：RED 测试先出现 2 项失败；修复后定向测试 17 项及 55 个子用例通过；`make test` 通过，Python 284 项及 871 个子用例、Swift 15 项测试通过。
- 交付：App 和自用 ZIP 已重建，SHA-256 为 `a1466f1f5ca9cd9a877abde43f3fb69985e7c82bb4f5a1e5bbf7a17d5c1bbb1a`。
- Tag：`task-t37-asr-command-correction`
- 证据：`asr_normalize.py`、`tests/test_asr_normalize.py`、`tests/test_pipeline.py`、`tests/fixtures/asr_variants.jsonl`、`reports/asr_observations.jsonl`、`docs/LESSONS.md`。

<a id="t37"></a>

### T37 改善 ASR 命令识别率与模式类路由 · 修改时间 2026-12-06 13:05:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-02、FR-NLU-05
- 范围：按产品负责人批准的推荐方案，增加本地隐私安全的 ASR 观测日志；扩充统一 Whisper 命令提示；对“打开/切换 + X模式”实现命令级拼音候选纠正；低置信候选只要求复述，不进入 App 打开或 LLM；不新增外观切换执行权限。
- 明确不做：不保存音频、不上传转写、不引入云端 ASR、不调整全局拼音阈值、不为单一变体硬编码 alias、不切换 ASR 模型。
- 产品决定：2026-12-05 产品负责人同意“日志基线 + 提示词 + 命令级候选纠正 + 路由护栏”推荐方案。
- 写入路径：`asr_normalize.py`、`main.py`、`tests/test_asr_normalize.py`、`tests/test_transcription.py`、`tests/test_pipeline.py`、`tests/fixtures/asr_variants.jsonl`、`.gitignore`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_asr_normalize.py tests/test_transcription.py tests/test_pipeline.py -q`、`.venv/bin/python -m pytest -q`、`.venv/bin/python main.py --classify-text "打开生声模式"`。
- 实现提交：`1210923`、`d3bf68b`、`8b2577f`、`02c5c15`。新增命令级外观候选纠正、低置信复述护栏、统一 ASR 提示词、本机 JSONL 观测和 `生声模式` 真实变体语料。
- 验证进展：定向测试通过；完整回归 143 项、838 个子用例通过；命令纠正 P50 0.226 ms、P95 0.233 ms。独立复审最终无 Critical、Important 或 Minor。
- 真实验收：前两轮“打开深色模式”“打开浅色模式”均精确命中；第三轮最初产生噪声转写并误入 LLM，T83 修复后真实说“打开生声模式”得到“打开深声模式”，显示低置信候选并要求重说，未执行 App 打开。
- Tag：`task-t37-asr-command-correction`

<a id="t82"></a>

### T82 完成语音识别与自动化权限首次使用和撤销恢复 · 修改时间 2026-12-06 12:42:59（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PERM-01、FR-PERM-02、FR-PERM-03
- 完成时间：2026-12-06 12:42:59（Asia/Shanghai）
- 范围：在最终自用 App 上验证语音识别首次授权、撤销、重新检测和恢复；验证自动化针对一个真实且安全的指定 App 首次授权、撤销和恢复深链。
- 明确不做：不在启动时批量申请；不修改 TCC 数据库；不给未接通的核心能力新增执行路径。
- 直接前置：T66、T81
- 写入路径：`reports/gui_acceptance.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`。
- 验证结果：系统语音识别页初始显示 `DaSheng.app` 与 `DaShengBargeIn.app` 均开启；关闭两项并重启 App 后 PermissionCenter 显示“已拒绝”；重新开启两项并重启后显示“已授权”。自动化页初始没有 DaSheng；通过 App 历史重跑“切换到访达”后新增 `DaSheng.app → 访达.app` 条目，打开 Finder 子开关后再次执行，前台 App 实际变为 Finder。
- 自动回归：`make test` 通过，Python 282 项及 870 个子用例、Swift 15 项测试通过；`make verify-app` 通过。
- Tag：`task-t82-speech-automation-permissions`
- 证据：`reports/gui_acceptance.md`、Computer Use 系统设置与 DaSheng 权限页截图、前台 App 读取结果、事件驱动确认回执。

<a id="t81"></a>

### T81 修复执行卡片状态覆盖并完成确认撤销验收 · 修改时间 2026-12-06 12:11:18（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-03、FR-UI-04、FR-AGENT-01、FR-AGENT-04
- 完成时间：2026-12-06 12:11:18（Asia/Shanghai）
- 真实失败：高风险确认卡片短暂出现后按钮消失；“设定音量”已经完成，但执行卡片仍显示“待执行”。
- 根因：Swift `turn_completed` 无条件清空 `confirmation`；重复 `plan` 事件又把所有 `actions` 重建为 pending；历史重跑还可能继承上一轮动作状态。
- 范围：只修 UI 事件状态机。回合结束保留待确认；重复计划按步骤索引保留成功/失败/消息；新命令和历史重跑先清空旧计划和确认状态。
- 明确不做：不改 Python 意图、编排、风险判定、确认协议或执行器。
- 直接前置：T67、T80
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/EngineClient.swift`、`macos/DaShengApp/Tests/DaShengAppTests/ProtocolTests.swift`、`reports/gui_acceptance.md`、`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/LESSONS.md`。
- 验证结果：历史重跑后确认卡片持续超过 3 秒；“设定音量”显示绿色“成功 / 音量 30%”；“电源与锁屏”显示“待确认”；点击“取消任务”后系统未锁屏；撤销入口正常出现，音量恢复到执行前状态；最终构建麦克风、辅助功能和屏幕录制均显示“已授权”。
- 自动回归：RED 测试先失败证明 confirmation 被清空、action 被重置；修复后定向测试通过；`make test` 通过，Python 282 项及 870 个子用例、Swift 15 项测试通过；`make verify-app` 通过；`make package-local` 生成 SHA-256 `0c12e9d7693478f02c6b97edbff08d452af28d7f909aea5daa0fc923c078182f` 的 ZIP。
- Tag：`task-t81-confirmation-action-state`
- 证据：`reports/gui_acceptance.md`、`reports/distribution.md`、Computer Use 确认卡片截图、定向 RED/GREEN 测试、`.build/local-dist/DaSheng-local.zip`。

<a id="t80"></a>

### T80 完成最终自用构建权限恢复 · 修改时间 2026-12-06 11:48:07（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PERM-01、FR-PERM-02、FR-PERM-03
- 完成时间：2026-12-06 11:48:07（Asia/Shanghai）
- 范围：在 T79 最终 ad-hoc 构建上恢复麦克风、辅助功能和屏幕录制权限；重新绑定旧 TCC 条目前先移除后重加辅助功能与屏幕录制记录，再重启验证。
- 明确不做：不改 App 代码、TCC 数据库或其他权限逻辑；语音识别和自动化的首次使用/撤销仍保持开放。
- 直接前置：T66、T79
- 写入路径：`reports/gui_acceptance.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`。
- 验证结果：最终构建设置页显示麦克风、辅助功能、屏幕录制三项“已授权”；麦克风实际进入“正在聆听/麦克风开启”并可 Esc 返回空闲；辅助功能与屏幕录制旧条目移除重加后，重启检测均恢复“已授权”。
- 自动回归：沿用最终同源 App 的 `make test`（Python 282 项及 870 个子用例、Swift 13 项）和 `make verify-app` 通过结果；本次仅改变 TCC 授权状态。
- Tag：`task-t80-final-permission-restore`
- 证据：`reports/gui_acceptance.md`、Computer Use AX 状态与截图、`.build/macos-app/DaSheng.app`。

<a id="t79"></a>

### T79 完成 SP-17、历史操作与 Carbon 全局热键验收 · 修改时间 2026-12-06 11:42:14（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TRG-04、FR-UI-01、FR-UI-02、FR-UI-07、FR-UI-09、NFR-14
- 完成时间：2026-12-06 11:42:14（Asia/Shanghai）
- 真实失败：产品负责人在其他 App 中真实按 `Option+Space`，HUD 无反应；应用内相同按键和 HUD 麦克风按钮正常。即使临时授权“输入监控”，`NSEvent.addGlobalMonitorForEvents` 仍未收到实体跨应用按键。
- 根因：原实现使用全局 `NSEvent` 按键监听，跨应用实体按键在当前 macOS/签名环境中没有触发；继续增加输入监控权限既无效，也扩大不必要权限面。
- 范围：改用 Carbon `RegisterEventHotKey` 注册系统级 `Option+Space`，本地监听仅保留 Esc；撤销未采用的输入监控权限项；完成 SP-17 多屏、屏幕共享、VoiceOver、Esc 延迟、历史复制/重跑/删除和真实跨应用快捷键验收。
- 明确不做：不改语音、意图、路由、权限判定、风险分级或工具执行核心；不把本机双屏和 FaceTime 结果冒充外部干净 Mac 验收。
- 直接前置：T65、T67、T72、T77、T78
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/GlobalHotKeyMonitor.swift`、`reports/gui_acceptance.md`、`reports/distribution.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/LESSONS.md`、`docs/安装大圣（自用版）.md`、`README.md`。
- 验证结果：HUD 可移到内建 Retina 屏并保持文字/按钮完整；FaceTime 运行触发 HUD 隐藏，关闭自动隐藏后恢复；旁白开关与字幕面板验证且产品负责人实际听到朗读；Esc 在 572 ms 内观察到 Idle；历史复制得到“现在几点了”，重跑生成“现在是 10:31”和新记录，删除后条目数从 3 降为 2；Carbon 热键由产品负责人在 TextEdit 中真实按下后成功转写“读一下上一条回复、全读”。
- 自动回归：`make test` 通过，Python 282 项测试及 870 个子用例、Swift 13 项测试通过；`make verify-app` 通过 Info.plist、签名严格验证和包内 Whisper 转写验证；`make package-local` 重建自用 ZIP，SHA-256 为 `6851e4872482dc6813cb7ef8644eb35cde383ab34a1d332b269698d257ccf8ed`。
- Tag：`task-t79-sp17-history-carbon-hotkey`
- 证据：`reports/gui_acceptance.md`、`reports/distribution.md`、Computer Use AX 状态与截图、产品负责人事件驱动确认回执、`make test`、`make verify-app`、`.build/local-dist/DaSheng-local.zip`、`docs/LESSONS.md`。

<a id="t78"></a>

### T78 完成辅助功能重新授权验收与持久等待规则 · 修改时间 2026-12-06 10:26:28（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PERM-02、FR-PERM-03、NFR-13
- 完成时间：2026-12-06 10:26:28（Asia/Shanghai）
- 范围：使用 Computer Use 验证 ad-hoc 重建后的辅助功能申请、列表出现、开关授权、完全退出重启、撤销检测、恢复检测和系统设置深链；将需要产品负责人操作时的无期限同回合等待写入项目规则。
- 明确不做：不改权限判定、TCC 数据库、App 核心逻辑或其他权限的真实授予流程；不用合成结果替代系统界面观察。
- 直接前置：T66、T68、T74
- 写入路径：`AGENTS.md`、`.gitignore`、`reports/accessibility_reauth.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/安装大圣（自用版）.md`。
- 验证结果：当前 `.build/macos-app/DaSheng.app` 出现在辅助功能列表；开关打开后完全退出重启显示“已授权”；关闭开关并重新检测显示“按需申请”且 App 不崩溃；重新打开开关后恢复“已授权”；系统设置按钮准确跳到辅助功能页面。
- 自动回归：`make test` 通过，Python 282 项测试及 870 个子用例、Swift 13 项测试通过；`make verify-app` 通过 Info.plist、签名严格验证和包内 Whisper 转写验证。
- 人工交互规则：需要用户处理时，先播放提示音，再在当前回合显示含“其他意见”的阻塞询问和详细步骤；不得设置自动关闭时限，也不得通过结束回合或最终回复代替等待。
- Tag：`task-t78-operator-wait-tcc-reauth`
- 证据：`reports/accessibility_reauth.md`、Computer Use AX 状态和截图、`make test`、`make verify-app`。

<a id="t77"></a>

### T77 完成真实麦克风与历史闭环复测 · 修改时间 2026-12-06 10:11:07（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AUD-01、FR-SYS-10、FR-UI-02、FR-UI-07、FR-NLU-02
- 完成时间：2026-12-06 10:11:07（Asia/Shanghai）
- 范围：在 Computer Use 提示下由产品负责人真实说“现在几点了”，检查 HUD、执行结果、错误状态和历史窗口。
- 验证结果：HUD 显示转写“现在几点了”、回复“现在是 10:10”，无事件格式错误；历史窗口出现对应条目，意图为 `sys.status.query`，耗时 49,381 ms。
- 前置修复：T75 补齐自然口语状态查询；T76 统一 intent 事件结构。
- 现场等待：复制、重跑、删除按钮实际动作仍需单独验收。
- Tag：`task-t77-real-mic-history`
- 证据：产品负责人弹窗提交“已通过”、Computer Use HUD AX 输出、历史窗口截图。

<a id="t76"></a>

### T76 修复 intent 事件协议导致 HUD 格式错误 · 修改时间 2026-12-06 10:04:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-02、FR-NLU-02
- 完成时间：2026-12-06 10:04:46（Asia/Shanghai）
- 真实失败：真实麦克风时间查询正常执行和播报，但 HUD 同时显示“语音引擎事件格式错误”。
- 根因：Python 的 `intent` 事件使用扁平字段，Swift 将其定义为嵌套 `intent` 对象，JSON 解码失败。
- 范围：Python 事件改为嵌套对象；增加 Python 事件结构和 Swift 解码回归；重建 App 与方案 B 自用 ZIP。
- 验证结果：Python 与 Swift 定向测试通过；`intent` 事件编码为 `{"type":"intent","intent":{...}}`。
- 自动回归：`make test` 通过，Python 282 项测试及 870 个子用例、Swift 13 项测试通过；App 重新构建，自用 ZIP SHA-256 更新为 `9fdc71ca90148df10dfcaefb45a66d675df15b4f696bd47b5888eae7495ec720`。
- Tag：`task-t76-intent-event-schema`
- 证据：`app_engine.py`、`tests/test_app_engine.py`、`macos/DaShengApp/Tests/DaShengAppTests/ProtocolTests.swift`、`docs/LESSONS.md`。

<a id="t75"></a>

### T75 修复真实语音“现在几点了”漏命中状态查询 · 修改时间 2026-12-06 09:58:16（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-10、FR-NLU-02
- 完成时间：2026-12-06 09:58:16（Asia/Shanghai）
- 真实失败：产品负责人通过 App 真实说“现在几点了”，HUD 正确完成转写，但没有命中状态查询，错误进入 LLM 并显示缺少 `LLM_API_KEY`。
- 根因：`fastpath.py`、意图规则和状态槽位映射只覆盖“现在几点/几点了”，没有覆盖自然口语“现在几点了”。
- 范围：同步补齐三层短语规则；增加快路径和意图匹配回归；重建 App 与方案 B 自用 ZIP。
- 验证结果：`--classify-text "现在几点了"` 命中 `sys.status.query`、`target=time`、`R025`；engine 文本注入返回“现在是 HH:mm”，不进入 LLM。
- 自动回归：`make test` 通过，Python 281 项测试及 870 个子用例、Swift 12 项测试通过；App 重新构建，自用 ZIP SHA-256 更新为 `287de2670a9e1a11fde24c1f11756c32f8e59da3b519fecb6073b232996e39df`。
- Tag：`task-t75-time-query-suffix`
- 证据：`fastpath.py`、`intent_matcher.py`、`tests/test_fastpath.py`、`tests/test_intent_matcher.py`、真实 HUD 截图、`docs/LESSONS.md`。

<a id="t74"></a>

### T74 完成方案 B 本机自用分发包 · 修改时间 2026-12-06 09:47:31（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PERM-06、NFR-13
- 完成时间：2026-12-06 09:47:31（Asia/Shanghai）
- 产品决定：产品负责人使用免费 Apple ID，明确选择方案 B；不加入 Developer Program，不申请 Developer ID、Team ID，不做公证。
- 范围：生成本机/受信任 Mac 可用的 ad-hoc ZIP 包、SHA-256、ASCII 安装说明和中文安装文档；保留卸载和权限重置脚本。
- 明确不做：不把 ad-hoc 包描述为公证产物或公开测试版；不要求 Developer ID/notarytool。
- 直接前置：T68、T71、T73
- 写入路径：`scripts/package_local_app.sh`、`docs/安装大圣（自用版）.md`、`reports/distribution.md`、`README.md`、`Makefile`。
- 验证结果：生成 `.build/local-dist/DaSheng-local.zip`，大小约 448 MB；ZIP 包含 `DaSheng.app`、`INSTALL.md`；SHA-256 为 `3fa3c79c8f05f0d22a132ac31ed310392b2feea88d3587a262ee91cd9cc54822`；包内 App `codesign --verify --deep --strict` 通过。
- 自动回归：`make test` 通过，Python 280 项测试及 870 个子用例、Swift 12 项测试通过；本地包脚本通过 `bash -n`。
- Tag：`task-t74-local-self-use-package`
- 证据：`.build/local-dist/DaSheng-local.zip`、`.build/local-dist/DaSheng-local.zip.sha256`、`reports/distribution.md`。

<a id="t70"></a>

### T70 完成干净用户环境与最终分发验收 · 修改时间 2026-12-06 09:45:25（Asia/Shanghai）

- 状态：EXCLUDED
- PRD 需求：FR-PERM-01、FR-PERM-02、FR-PERM-03、FR-PERM-04、FR-PERM-05、FR-PERM-06
- 排除时间：2026-12-06 09:45:25（Asia/Shanghai）
- 排除原因：产品负责人选择方案 B，仅本机/受信任 Mac 自用，不加入 Developer Program、不公证，因此“公证包在干净 Mac 无警告安装”的正式分发验收不适用。
- 保留范围：本机安装说明、权限授予/撤销、真实麦克风和受信任 Mac 手工放行仍由 T64–T67、T73、T74 和 `WAITING_USER.md` 覆盖。
- Tag：不创建。

<a id="t69"></a>

### T69 完成 Developer ID 签名、公证与 DMG · 修改时间 2026-12-06 09:45:25（Asia/Shanghai）

- 状态：EXCLUDED
- PRD 需求：FR-PERM-04、FR-PERM-05、FR-PERM-06
- 排除时间：2026-12-06 09:45:25（Asia/Shanghai）
- 排除原因：产品负责人使用免费 Apple ID，明确不选择方案 A；没有 Apple Developer Program、Team ID 或 App 专用密码，拒绝继续正式公证路线。
- 后续条件：仅当产品负责人未来改为公开分发并重新授权 Apple Developer Program 时，才重新启用 T71 中的 notarize 脚本。
- Tag：不创建。

<a id="t73"></a>

### T73 完成 Computer Use 界面现场验收 · 修改时间 2026-12-06 08:58:26（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-01、FR-UI-02、FR-UI-09、FR-UI-10、FR-PERM-02、NFR-14
- 完成时间：2026-12-06 08:58:26（Asia/Shanghai）
- 范围：使用 Computer Use 验证 HUD、无焦点点击、全屏隐藏、Esc 本地中止、设置与权限状态、双语、三档字号和历史窗口；修复英文历史标题。
- 明确不做：不自动修改系统权限；不用合成按键结果代替真实跨应用快捷键和 VoiceOver 朗读；不测试真实麦克风内容。
- 直接前置：T65、T66、T67、T72
- 写入路径：`DaShengApp.swift`、`reports/gui_acceptance.md`、`docs/WAITING_USER.md`。
- 验证结果：HUD、设置、权限状态、双语、Small/Standard/Large、空历史、全屏隐藏/恢复、HUD 点击焦点保持和本地 Esc 状态切换均通过现场检查。
- 自动回归：`make test` 通过，Python 279 项测试及 870 个子用例、Swift 12 项测试通过；App 重新构建，`make verify-app` 与签名严格验证通过。
- 现场等待：真实麦克风、TCC 授予/撤销、深链、VoiceOver 实际朗读、多显示器、真实屏幕共享、跨 App 全局快捷键、Esc 毫秒延迟和真实历史条目。
- Tag：`task-t73-gui-acceptance`
- 证据：`reports/gui_acceptance.md`、Computer Use AX 状态和截图。

<a id="t72"></a>

### T72 完成界面中英文与字号可访问性 · 修改时间 2026-12-06 04:30:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-10、NFR-14
- 完成时间：2026-12-06 04:30:11（Asia/Shanghai）
- 范围：简体中文/英文切换、系统首选语言初始化、小/标准/大字号、偏好持久化；覆盖菜单栏、HUD、权限页、设置和历史；保留图标加文字的色盲友好状态表达。
- 明确不做：不修改语音、意图、权限判定和执行核心；不把自动测试冒充 VoiceOver 与真实布局验收。
- 直接前置：T65、T66、T67
- 写入路径：`AppLanguage.swift`、`Models.swift`、`MenuBarView.swift`、`HUDView.swift`、`SettingsView.swift`、`HistoryView.swift`、Swift 测试、`reports/accessibility_i18n.md`。
- 验证结果：语言和字号偏好可持久化恢复；中英文状态、权限说明和设置路径有覆盖；HUD 非激活、不抢焦点属性保持通过。
- 自动回归：Swift 12 项测试通过；重新构建 ad-hoc App 并通过 `scripts/verify_macos_app.sh` 与 `codesign --verify --deep --strict`。
- 现场等待：VoiceOver 遍历、真实字号无截断和双语布局仍需 GUI 现场确认。
- Tag：`task-t72-accessibility-i18n`
- 证据：`reports/accessibility_i18n.md`、Swift 测试输出、重建后的 App。

<a id="t71"></a>

### T71 完成分发脚本与卸载能力 · 修改时间 2026-12-06 04:24:13（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PERM-04、FR-PERM-05、FR-PERM-06
- 完成时间：2026-12-06 04:24:13（Asia/Shanghai）
- 范围：实现 Developer ID 构建切换、DMG、notarytool、staple、spctl 检查、卸载和可选 TCC 重置脚本；生成完整 `reports/distribution.md`。
- 明确不做：不在没有证书或凭据时伪造公证通过；不保存 Apple ID 密码或 App 专用密码。
- 直接前置：T68
- 验证结果：4 项分发脚本测试通过；构建、验证、公证和卸载脚本通过 `bash -n`；默认 ad-hoc 构建和 App 验证仍通过；notarize 脚本在缺少身份时明确退出。
- 自动回归：`make test` 通过，Python 279 项测试及 870 个子用例、Swift 11 项测试通过。
- Tag：`task-t71-release-scripts`
- 证据：`scripts/notarize_macos_app.sh`、`scripts/uninstall_dasheng.sh`、`tests/test_distribution_scripts.py`、`reports/distribution.md`。

<a id="t68"></a>

### T68 完成 App 资源打包与 ad-hoc 可运行包 · 修改时间 2026-12-06 04:22:33（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PERM-05、NFR-13
- 完成时间：2026-12-06 04:22:33（Asia/Shanghai）
- 范围：隔离构建 PyInstaller onedir engine；修复 zhconv 数据、helper 默认路径和运行期写入目录；打包模型、whisper-cli 动态库、权限 helper 和 barge-in helper；生成 Hardened Runtime ad-hoc App。
- 明确不做：不直接打包当前开发 `.venv`；不提交模型、构建产物和运行时数据。
- 直接前置：T64、T67
- 写入路径：`scripts/build_macos_app.sh`、`scripts/verify_macos_app.sh`、`macos/DaShengApp/Resources/Info.plist`、`DaSheng.entitlements`、`BargeIn.entitlements`、`app_engine.py`、`reports/app_bundle.md`。
- 验证结果：包大小约 505 MB；App 与 engine 均为 `adhoc,runtime`；最小 entitlements 下 engine 和 App 可运行；bundled Whisper 用 App 内模型成功转写；无 `/opt/homebrew` 绝对依赖；运行期数据和临时文件写到 Application Support，运行后签名仍有效。
- 自动回归：`make test` 通过，Python 275 项测试及 870 个子用例、Swift 11 项测试通过；`scripts/verify_macos_app.sh` 通过；`codesign --verify --deep --strict` 通过。
- 已知限制：ad-hoc 包被 `spctl` 拒绝是预期结果，正式分发需 T69 的 Developer ID 与公证。
- Tag：`task-t68-app-resource-packaging`
- 证据：`reports/app_bundle.md`、`.build/macos-app/DaSheng.app`、验证脚本输出。

<a id="t67"></a>

### T67 完成执行卡片、历史与设置页 · 修改时间 2026-12-06 04:07:00（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-03、FR-UI-04、FR-UI-05、FR-UI-07、FR-UI-08、FR-UI-10、FR-AGENT-01、FR-AGENT-04
- 完成时间：2026-12-06 04:07:00（Asia/Shanghai）
- 范围：逐步执行状态、风险确认、撤销入口、最近 100 条本地历史、复制/重跑/删除、历史窗口、权限与基础设置、系统音量、静音和 HUD 自动隐藏。
- 明确不做：不在 UI 层复制或改写核心编排；语速核心接口留到 T57，当前证据不宣称实际变速。
- 直接前置：T65、T66
- 写入路径：`app_engine.py`、`tests/test_app_engine.py`、`HistoryStore.swift`、`HistoryView.swift`、`HUDView.swift`、`SettingsView.swift`、`reports/ui_events.md`。
- 验证结果：步骤执行器包装发出开始/完成事件；文本注入发出转写、意图、回复、耗时事件；历史最多 100 条并可从磁盘恢复；确认卡片和撤销入口连接到现有安全确认文本。
- 自动回归：清空 Swift 构建缓存后，`make test` 通过，Python 275 项测试及 870 个子用例、Swift 11 项测试通过；release 构建通过；USS 检查和补丁检查通过。
- 现场等待：执行卡片、确认按钮、撤销 Toast、历史窗口和语速界面的真实视觉布局需 GUI 验收；语速实际播放仍需 T57。
- Tag：`task-t67-action-history-settings`
- 证据：`reports/ui_events.md`、`reports/hud_spike.md`、Swift/Python 测试输出。

<a id="t66"></a>

### T66 完成渐进权限页与菜单栏基础交互 · 修改时间 2026-12-06 04:02:22（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-PERM-01、FR-PERM-02、FR-PERM-03、FR-UI-06、FR-UI-08
- 完成时间：2026-12-06 04:02:22（Asia/Shanghai）
- 范围：权限自检、逐项申请、系统设置深链、撤销感知；菜单栏开始/停止、暂停/恢复麦克风、静音、停止当前操作、自动隐藏开关、设置入口和最近状态。
- 明确不做：不在启动时请求全部权限；不缓存权限状态冒充实时结果；不自动更改系统隐私设置。
- 直接前置：T64
- 写入路径：`PermissionCenter.swift`、`SettingsView.swift`、`MenuBarView.swift`、`DaShengApp.swift`、Swift 测试。
- 验证结果：Swift 8 项测试通过；权限状态检查覆盖麦克风、Accessibility、屏幕录制、Speech Recognition 和 Automation；启动只读状态，不触发授权；每项提供按需申请和系统设置入口。
- 现场等待：授权弹窗、系统设置深链和真实权限撤销需要产品负责人操作，已列入 `WAITING_USER.md`。
- Tag：`task-t66-progressive-permissions-menu-bar`
- 证据：Swift 测试输出、`PermissionCenter.swift`、`SettingsView.swift`、`MenuBarView.swift`。

<a id="t65"></a>

### T65 完成无焦点 HUD 与 SP-17 验证 · 修改时间 2026-12-06 04:00:47（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-UI-01、FR-UI-02、FR-UI-06、FR-UI-09、FR-UI-10、FR-PRIV-05
- 完成时间：2026-12-06 04:00:47（Asia/Shanghai）
- 范围：实现 borderless/nonactivating HUD、不可成为 key/main 窗口、位置记忆、Esc 中止、`⌥Space` 录音切换、全屏窗口与常见会议 App 降级、自动隐藏开关、麦克风状态显示。
- 明确不做：不伪造逐字转写；不把全屏几何和常见会议 App 识别冒充系统级屏幕共享状态。
- 直接前置：T64
- 写入路径：`macos/DaShengApp/Sources/DaShengApp/HUDController.swift`、`HUDVisibilityDetector.swift`、`GlobalHotKeyMonitor.swift`、`HUDView.swift`、`MenuBarView.swift`、Swift 测试、`reports/hud_spike.md`。
- 验证结果：`make test` 通过，Python 274 项测试及 870 个子用例、Swift 6 项测试通过；面板同时具备 borderless/nonactivating，`canBecomeKey` 与 `canBecomeMain` 为 false，包含 fullScreenAuxiliary；Esc 和 Option+Space 映射通过。
- 现场等待：Computer Use 连续三次超时，焦点保持、全屏覆盖、多屏、实际屏幕共享、VoiceOver 和 Esc 延迟仍需产品负责人现场确认。
- 降级：屏幕共享检测保留手动开关；真实测试不符合目标时按 SP-17 Plan B 使用菜单栏状态。
- Tag：`task-t65-nonactivating-hud`
- 证据：`reports/hud_spike.md`、Swift 测试输出、HUD 源码。

<a id="t64"></a>

### T64 建立最小 SwiftUI 外壳与 Python headless 事件桥 · 修改时间 2026-12-06 03:57:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TRG-03、FR-PERM-01、FR-PERM-03、FR-UI-01、FR-UI-02、FR-UI-06、NFR-12
- 完成时间：2026-12-06 03:57:11（Asia/Shanghai）
- 范围：建立 Swift Package 菜单栏应用、Python 子进程生命周期、NDJSON 协议、headless 录音桥、无焦点 HUD 和最小菜单；保留现有终端模式。
- 明确不做：不实现完整卡片、历史、权限页和公证；不改现有意图、权限判定和工具执行逻辑。
- 直接前置：T63
- 写入路径：`app_engine.py`、`tests/test_app_engine.py`、`Makefile`、`README.md`、`macos/DaShengApp/**`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`。
- 验证结果：Swift Package 编译和 release 构建通过；headless engine 以“现在几点”文本注入完成 `transcript -> assistant_reply` 闭环；应用进程可启动并保持运行。
- 自动回归：`make test` 通过，Python 273 项测试及 870 个子用例、Swift 3 项测试通过；`py_compile`、USS `check-state.py` 和 `git diff --check` 通过。
- 现场等待：Computer Use 两次超时，无法自动检查菜单栏和 HUD 画面；真实麦克风录音也需产品负责人实际配合。两项已写入 `WAITING_USER.md`，不阻塞后续代码。
- Tag：`task-t64-swiftui-engine-bridge`
- 证据：`app_engine.py`、`tests/test_app_engine.py`、`macos/DaShengApp/Tests/DaShengAppTests/ProtocolTests.swift`、文本注入协议输出。

<a id="t63"></a>

### T63 定义 macOS App 架构与 UX 基线 · 修改时间 2026-12-06 03:49:37（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（App 架构与 UX 基线）
- 完成时间：2026-12-06 03:49:37（Asia/Shanghai）
- 范围：确定 SwiftUI/AppKit、Python headless 桥、NDJSON、资源布局、TCC 权限归属、Hardened Runtime、签名顺序和完整界面导航；建立并核对 PRD 覆盖。
- 明确不做：不写业务界面代码，不改变核心执行逻辑。
- 直接前置：T55、T62；产品负责人已批准方案 A 与分阶段实施策略。
- 写入路径：`docs/ARCHITECTURE.md`、`docs/UX.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证结果：架构定义单 App 进程、Python 子进程、NDJSON、App 内资源根、TCC 主体、无 App Sandbox、Hardened Runtime、签名顺序、失败恢复和不变量；UX 覆盖菜单栏、HUD、执行卡片、确认卡片、权限、历史、设置、键盘和 VoiceOver。
- 自动回归：`make test` 通过，266 项测试及 870 个子用例通过；USS `check-state.py docs` 与 `git diff --check` 通过。
- Tag：`task-t63-app-architecture-ux`
- 证据：`docs/ARCHITECTURE.md`、`docs/UX.md`、`make test` 输出。

<a id="t62"></a>

### T62 完成 macOS 原生界面与分发能力 · 修改时间 2026-12-06 03:46:34（Asia/Shanghai）

- 状态：PENDING
- PRD 需求：FR-TRG-03、FR-UI-01、FR-UI-02、FR-UI-03、FR-UI-04、FR-UI-05、FR-UI-06、FR-UI-07、FR-UI-08、FR-UI-09、FR-UI-10、FR-VOICE-02、FR-PERM-02、FR-PERM-04、FR-PERM-05、FR-PERM-06、NFR-09、NFR-13
- 范围：建立 SwiftUI/AppKit 菜单栏外壳、无焦点 HUD、执行与确认卡片、历史、设置、渐进权限页、流式 TTS 展示、卸载脚本以及 Developer ID 公证分发。
- 明确不做：不启用 App Sandbox；不改变意图、路由、权限判定、风险分级和工具执行核心逻辑。
- 直接前置：T55；实现任务需在架构、UX 和分发生命周期验证通过后细分。
- 完成条件：完整界面可用；权限渐进申请与撤销可感知；Hardened Runtime、签名、公证和干净 Mac 验收通过；`reports/distribution.md` 可复现。
- Tag：完成后按实际任务拆分创建独立 annotated tag。

<a id="t61"></a>

### T61 完成性能、可观测与国际化验收 · 修改时间 2026-12-06 03:46:34（Asia/Shanghai）

- 状态：PENDING
- PRD 需求：NFR-03、NFR-04、NFR-11、NFR-12、NFR-14
- 范围：建立 ASR 质量集、意图成功率、跨层耗时和失败原因记录；提供文本注入回归入口；完成中英文 UI 与可扩展本地化结构。
- 明确不做：不以固定 fixture 代替真实嘈杂环境和真实用户验收；不上传转写正文。
- 直接前置：T55；对应语音、意图和 UI 能力完成后验收。
- 完成条件：指标达到 PRD 底线；每会话 trace 可本地导出；CLI 回归可脱离音频注入文本；中英文界面可切换。
- Tag：完成后按实际任务拆分创建独立 annotated tag。

<a id="t60"></a>

### T60 完成风险确认、审计与隐私能力 · 修改时间 2026-12-06 03:46:34（Asia/Shanghai）

- 状态：PENDING
- PRD 需求：FR-AGENT-05、FR-RISK-01、FR-RISK-02、FR-RISK-03、FR-RISK-06、FR-RISK-08、FR-PRIV-01、FR-PRIV-02、FR-PRIV-03、FR-PRIV-05、FR-PRIV-06、FR-PRIV-07、FR-PRIV-08
- 范围：补齐 30 秒任务超时、关键参数复述、明确确认词、15 秒确认超时、锁屏拒绝、R2/R3 审计日志、隐私存储策略、云处理同意、麦克风视觉指示和隐私仪表盘。
- 明确不做：不保存原始音频；不做用户画像、广告或未经同意的遥测。
- 直接前置：T55；依赖相应执行、状态和 UI 任务。
- 完成条件：模糊确认不执行；审计和隐私行为有自动回归；设置页可清空本地数据并展示上云与存储信息。
- Tag：完成后按实际任务拆分创建独立 annotated tag。

<a id="t59"></a>

### T59 完成系统控制、App 适配与扩展能力 · 修改时间 2026-12-06 03:46:34（Asia/Shanghai）

- 状态：PENDING
- PRD 需求：FR-SYS-02、FR-SYS-03、FR-SYS-04、FR-SYS-05、FR-SYS-07、FR-SYS-08、FR-SYS-09、FR-APP-03、FR-APP-04、FR-APP-06、FR-APP-07、FR-EXT-03、FR-EXT-04、FR-EXT-05、FR-RISK-04、FR-RISK-07、NFR-10
- 范围：补齐剩余 L1 系统控制、Top 20 App 适配、标签页与多窗口布局、自定义意图、导入导出和白名单 Shell；离线基础能力必须可用。
- 明确不做：不启用私有 API 作为主路径；不默认开放任意 Shell；不永久删除文件。
- 直接前置：T55；涉及权限的能力先完成权限 spike。
- 完成条件：逐能力有专项授权、风险分级、权限降级和自动测试；未适配 App 明确失败不猜测。
- Tag：完成后按实际任务拆分创建独立 annotated tag。

<a id="t58"></a>

### T58 完成文字输入与语音编辑能力 · 修改时间 2026-12-06 03:46:34（Asia/Shanghai）

- 状态：PENDING
- PRD 需求：FR-TXT-01、FR-TXT-03、FR-TXT-04、FR-TXT-05、FR-TXT-06、FR-TXT-07、FR-VOICE-01、FR-VOICE-03、FR-VOICE-05、FR-VOICE-06、FR-RISK-05
- 范围：完成任意可编辑控件的长口述、编辑与改写指令、中英混说、自动标点、模式消歧、字数策略和安全输入检测。
- 明确不做：不在密码框或安全输入状态下听写；不覆盖用户原文且无恢复路径。
- 直接前置：T55；T38 的 AX 写入基础和安全输入检测。
- 完成条件：真实 App 矩阵和自动回归通过；长口述不丢字；所有写入失败可恢复原剪贴板和原文。
- Tag：完成后按实际任务拆分创建独立 annotated tag。

<a id="t57"></a>

### T57 完成语音采集、触发方式与会话状态机 · 修改时间 2026-12-06 03:46:34（Asia/Shanghai）

- 状态：PENDING
- PRD 需求：FR-TRG-01、FR-TRG-02、FR-TRG-04、FR-STATE-01、FR-STATE-02、FR-STATE-03、FR-STATE-04、FR-STATE-05、FR-AUD-01、FR-AUD-02、FR-AUD-03、FR-AUD-04、FR-AUD-05、FR-AUD-07、FR-AUD-08、FR-NLU-01、NFR-01、NFR-02、NFR-05、NFR-06、NFR-07、NFR-08
- 范围：建立 AVAudioEngine/VPIO 音频链路、VAD、AEC、PTT、唤醒词、全局快捷键、五态状态机、设备切换、麦克风占用检测和真实性能验收。
- 明确不做：不伪造流式识别；唤醒词默认关闭且必须本地运行；未经真实设备验证不宣称达标。
- 直接前置：T55；T35/T37/T51 的流式、AEC 和真实麦克风问题需要先解决或明确降级。
- 完成条件：真实设备矩阵、五态视觉、Esc 中止、资源占用和唤醒指标达到 PRD 底线。
- Tag：完成后按实际任务拆分创建独立 annotated tag。
- 产品决定（2026-12-08 07:13:13，Asia/Shanghai）：产品负责人选择 B，暂不启动 T57；保留当前 HUD“点击开始/停止”录音交互。本轮不新增 PTT、唤醒词、五态状态机或权限边界变更。

<a id="t55"></a>

### T55 回填现有任务的 PRD 需求编号 · 修改时间 2026-12-06 03:46:34（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（跨需求文档治理任务）
- 完成时间：2026-12-06 03:46:34（Asia/Shanghai）
- 范围：为 T01–T54 中与 PRD 有直接关系的任务补充 `FR-*`/`NFR-*` 编号；对无直接对应项写明原因。
- 明确不做：不改变任务状态、不改变产品实现、不猜测未获批的产品范围。
- 补充映射：T04 对应 FR-AUD-01；T08 对应 NFR-10；T13 对应 NFR-12；T15、T16、T17、T19 对应 FR-SYS-01；T21 对应 FR-SYS-10；T26 对应 FR-EXT-01；T28、T29 对应 FR-VOICE-04；T36 对应 NFR-04；T38 增加 FR-TXT-01、FR-TXT-06。
- 覆盖任务：新增 T57–T62，覆盖当前尚无任务承载的 PRD 功能与非功能需求。
- 验证入口：PRD 与 `TASKS.md` 的唯一编号集合比对；`make test`；USS `check-state.py docs`；`git diff --check`。
- 验证结果：PRD 中 114 个唯一 `FR-*`/`NFR-*` 编号均能在 `TASKS.md` 检索；历史任务状态保持不变。
- Tag：`task-t55-prd-coverage-backfill`
- 证据：`docs/TASKS.md`、PRD 与任务编号集合比对输出。

<a id="t56"></a>

### T56 切换 whisper.cpp small 并移除 MLX 运行时 · 修改时间 2026-12-06 03:03:07（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（本地模型与依赖治理）
- 完成时间：2026-12-06 03:03:07（Asia/Shanghai）
- 范围：卸载 `mlx-whisper`、`mlx-audio`；移除代码和依赖清单中的 MLX 转写路径；改用系统 `whisper-cli 1.9.6` 和 `models/whisper/ggml-small.bin`；真实中文转写通过后完成 T31 模型探针。
- 明确不做：不修改意图匹配、路由、工具执行和风险边界；不安装新的系统依赖；不删除用户模型目录中的其他文件。
- 直接前置：产品负责人明确要求卸载 MLX 运行时，并授权直接下载所需模型。
- 写入路径：`main.py`、`requirements.txt`、`tests/test_transcription.py`、`tests/test_pipeline.py`、`bench.py`、`AGENTS.md`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_transcription.py tests/test_pipeline.py -q`、`make test`、`pip check`、官方 small 权重 SHA-256、真实 Whisper small 中文转写。
- 验证结果：代码改用 `whisper-cli 1.9.6` 与 `models/whisper/ggml-small.bin`；`mlx-whisper`、`mlx-audio` 已卸载且 `pip check` 通过；模型 SHA-256 为 `1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b`。
- 真实转写：`开个终端`、`朗读剪贴板内容`、`音量调到30%` 三条固定中文 WAV 均正确识别。
- 自动回归：定向测试 62 项及 15 个子用例通过；`make test` 通过，266 项测试及 870 个子用例通过。
- Tag：`task-t56-whisper-cpp-small`
- 证据：`main.py`、`requirements.txt`、`tests/test_transcription.py`、`models/whisper/ggml-small.bin`、真实转写输出。

<a id="t31"></a>

### T31 建立 ASR 真实变体统一处理层 · 修改时间 2026-12-06 03:03:07（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-NLU-04、FR-NLU-05
- 完成时间：2026-12-06 03:03:07（Asia/Shanghai）
- 范围：按产品负责人选择的方案 B，新增统一 ASR 归一化模块、繁转简、拼音候选、动作族护栏和真实变体 corpus；接入音量、朗读和应用打开，禁止继续为单个真实变体在各业务模块堆 alias。
- 明确不做：不承诺 ASR 零错误；不用 LLM 兜底分类；不改变各动作权限和风险边界；不上传音频、转写或剪贴板正文。
- 直接前置：T29 `PASSED`；T30 现场 GUI 验收已完成；T56 完成 Whisper small 模型与服务迁移。
- 产品决定：2026-12-05 选择方案 B，同意新增 `pypinyin==0.55.0` 与 `zhconv==1.4.3`。
- 写入路径：`requirements.txt`、`asr_normalize.py`、`fastpath.py`、`main.py`、`tests/test_asr_normalize.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`tests/test_transcription.py`、`tests/fixtures/asr_variants.jsonl`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/TEST-REPORT.md`。
- 验证结果：真实 Whisper small 三句探针依次输出“开个终端”“朗读剪贴板内容”“音量调到30%”，均经统一归一化后保持正确命令文本。
- 自动回归：完整 corpus、定向测试和 `make test` 通过；当前完整回归为 266 项测试及 870 个子用例。
- Tag：`task-t31-asr-normalization`
- 证据：`tests/fixtures/asr_variants.jsonl`、`tests/test_asr_normalize.py`、`tests/test_transcription.py`、真实 Whisper small 三句探针输出。

<a id="t54"></a>

### T54 建立文档记录唯一性规则 · 修改时间 2026-12-06 02:23:12（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（跨需求文档治理任务）
- 完成时间：2026-12-06 02:23:12（Asia/Shanghai）
- 范围：确立 `TASKS.md` 为唯一任务台账；收敛 GOAL、HANDOFF、TEST-REPORT、SAFE-FEATURE-BACKLOG 的重复完成历史；定义 PRD 与 TASKS 的编号映射规则。
- 明确不做：不修改产品代码、不改变已完成任务的产品行为、不删除 TASKS 中的历史任务记录。
- 直接前置：产品负责人要求绝对保持文档记录唯一性，并希望通过 PRD 与 TASKS 判断遗漏。
- 已知限制：现有历史任务尚未回填 PRD 编号，因此自动覆盖比对由 T55 完成。
- 写入路径：`AGENTS.md`、`README.md`、`docs/DOCUMENTATION.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`。
- 验证入口：文档唯一性检索、USS `check-state.py docs`、`git diff --check`、`make test`。
- 验证结果：GOAL、HANDOFF、TEST-REPORT 不再保存逐任务完成历史；WAITING_USER 只保留开放项；任务状态只由 TASKS 承载。
- 自动回归：`make test` 通过，264 项测试及 870 个子用例通过；`check-state.py docs`、`git diff --check` 和唯一性检索通过。
- Tag：`task-t54-document-single-source`
- 证据：`AGENTS.md`、`README.md`、`docs/DOCUMENTATION.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`。

<a id="t53"></a>

### T53 清理等待清单中的已完成项 · 修改时间 2026-12-06 02:15:29（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（文档治理）
- 完成时间：2026-12-06 02:15:29（Asia/Shanghai）
- 范围：把 `docs/WAITING_USER.md` 收敛为真正的待处理清单；删除已完成能力表、重复后续建议和过期完成描述，并同步当前等待项数量。
- 明确不做：不修改产品代码、不改变任何等待项的解锁条件、不删除历史任务记录。
- 直接前置：产品负责人要求已完成能力直接删除，不能继续混在 `WAITING_USER` 文档中。
- 写入路径：`docs/WAITING_USER.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`make test`、`python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs`、`git diff --check`。
- 验证结果：等待清单仅保留 T37、Top 50 `agent.stop` 和 T31；已完成能力统一由 `TASKS.md` 承载。GOAL 中过期的“另有 6 项 Top 50 能力”已校正。
- 自动回归：`make test` 通过，264 项测试及 870 个子用例通过；`check-state.py docs` 与 `git diff --check` 通过。
- Tag：`task-t53-waiting-list-cleanup`
- 证据：`docs/WAITING_USER.md`、`make test` 输出、USS `check-state.py` 输出。

<a id="t52"></a>

### T52 安全打开文件与文件夹 · 修改时间 2026-12-06 02:07:14（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（Top 50 `file.open`）
- 完成时间：2026-12-06 02:07:14（Asia/Shanghai）
- 范围：实现 Top 50 `48 file.open`；打开白名单文件夹或唯一、存在且位于用户目录内的文件/文件夹。
- 明确不做：不打开不存在的路径、不猜测多个搜索结果、不执行文件、不移动/删除/修改文件，不使用 shell 拼接。
- 直接前置：T47；产品负责人要求完成剩余文件打开项。
- 写入路径：`fastpath.py`、`main.py`、`intent_matcher.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`README.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_fastpath.py tests/test_pipeline.py -q`、`make test`、真实打开项目 README。
- 验证结果：白名单文件夹解析为绝对路径；显式路径只允许 `/Users/wuxiancai` 或 `/Applications` 下存在文件/文件夹；搜索结果必须唯一；多个结果、路径不存在和越界路径明确拒绝。
- 现场验收：真实打开 `/Users/wuxiancai/Documents/ChatGPT/wukong/README.md`，产品负责人确认默认 App 或 Finder 已打开。
- 自动回归：定向测试 133 项、54 个子用例通过；`make test` 通过，264 项测试及 870 个子用例通过。
- Tag：`task-t52-file-open`
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、产品负责人 2026-12-06 弹窗选择“已打开”。

<a id="t50"></a>

### T50 撤销最近编排动作 · 修改时间 2026-12-06 01:41:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-03
- 完成时间：2026-12-06 01:41:46（Asia/Shanghai）
- 范围：实现 Top 50 `44 agent.undo_last` 安全子集；记录音量/静音和窗口 frame 的前状态，按逆序恢复并校验。
- 明确不做：不撤销 App 打开、网页搜索、文本写入、文件操作、跨 App 搬运或不可逆动作。
- 直接前置：T49；产品负责人于 2026-12-06 选择仅音量和窗口状态。
- 写入路径：`undo.py`、`orchestration.py`、`orchestration_actions.py`、`fastpath.py`、`permissions.py`、`native/permission_helper.swift`、`main.py`、`tests/test_undo.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`README.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_undo.py tests/test_orchestration.py tests/test_pipeline.py -q`、`make test`、真实撤销音量变化。
- 验证结果：编排会话收集已校验步骤的 `undo_snapshot`；撤销按逆序恢复，每个快照失败重试 1 次并校验最终状态。支持音量/静音和窗口 frame。
- 真实验收：原输出状态 `volume=56, muted=false`；调到 `37` 后执行撤销，最终恢复 `volume=56, muted=false`。
- 自动回归：定向测试 88 项、36 个子用例通过；`make test` 通过，249 项测试及 870 个子用例通过。
- 限制：App 打开、网页搜索、文本写入、文件操作和跨 App 搬运不生成撤销快照。
- Tag：`task-t50-undo-last`
- 证据：`tests/test_undo.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、真实音量恢复输出。

<a id="t49"></a>

### T49 创建持久化语音别名 · 修改时间 2026-12-06 01:36:19（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-EXT-02
- 完成时间：2026-12-06 01:36:19（Asia/Shanghai）
- 范围：实现 Top 50 `35 custom.alias.create`；把完整口令映射到目标命令，保存到 `.dasheng/aliases.json`，文件权限 `0600`。
- 明确不做：不做模糊别名、不执行别名目标创建、不允许空口令/控制字符、不把别名字典提交 Git。
- 直接前置：T48；产品负责人于 2026-12-06 选择项目内持久化、精确匹配、同口令覆盖需确认。
- 写入路径：`alias_store.py`、`main.py`、`orchestration.py`、`tests/test_alias_store.py`、`tests/test_pipeline.py`、`.gitignore`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`README.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_alias_store.py tests/test_pipeline.py -q`、`make test`、真实创建并触发测试别名。
- 验证结果：别名文件使用 `.dasheng/aliases.json`，目录 `0700`、文件 `0600`，原子写入；完整口令精确匹配，重复口令覆盖并要求高风险确认；运行轮次开始时可恢复目标命令。
- 现场验收：产品负责人选择“测试时间 → 现在几点”并确认创建；真实文件写入成功，重新加载解析为“现在几点”。
- 自动回归：`tests/test_alias_store.py`、别名编排和主链路定向测试通过；`make test` 通过，240 项测试及 870 个子用例通过。
- Tag：`task-t49-custom-alias`
- 证据：`tests/test_alias_store.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、产品负责人 2026-12-06 弹窗确认。

<a id="t48"></a>

### T48 运行指定快捷指令 · 修改时间 2026-12-06 01:30:53（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-EXT-01
- 完成时间：2026-12-06 01:30:53（Asia/Shanghai）
- 范围：实现 Top 50 `33 shortcut.run`；仅运行本机列表中存在且名称精确匹配的 Shortcut，执行前展示高风险确认。
- 明确不做：不创建、修改、删除或导入 Shortcut；不传参数；不执行未列出、模糊或带命令拼接的名称。
- 直接前置：T47；产品负责人于 2026-12-06 选择“新建快捷指令”作为真实验收对象。
- 写入路径：`fastpath.py`、`main.py`、`orchestration.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`tests/test_orchestration.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`README.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_fastpath.py tests/test_pipeline.py tests/test_orchestration.py -q`、`make test`、真实运行“新建快捷指令”。
- 验证结果：执行前先读取 `shortcuts list` 并要求名称精确匹配；从原始命令恢复“新建快捷指令”完整名称，避免槽位截成“新建”；固定 argv 执行 `shortcuts run`，失败不泄漏命令输出。
- 现场验收：先显示独立高风险确认，产品负责人选择“确认运行”；随后真实执行“新建快捷指令”，CLI 返回成功，任务报告 1/1 步通过。
- 自动回归：定向测试 147 项、77 个子用例通过；`make test` 通过，232 项测试及 866 个子用例通过。
- Tag：`task-t48-shortcut-run`
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、`tests/test_orchestration.py`、产品负责人 2026-12-06 弹窗确认执行。

<a id="t47"></a>

### T47 浏览器搜索与网址打开 · 修改时间 2026-12-06 01:26:31（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（Top 50 `browser.search`）
- 完成时间：2026-12-06 01:26:31（Asia/Shanghai）
- 范围：实现 Top 50 `31 browser.search`；默认使用系统浏览器和 Google，支持显式百度/必应，安全打开显式 HTTP(S) URL。
- 明确不做：不实现浏览器标签管理、全屏页面读取、默认浏览器切换、文件路径或非 HTTP(S) scheme。
- 直接前置：T30；产品负责人于 2026-12-06 选择默认“Google 搜索”。
- 写入路径：`fastpath.py`、`main.py`、`intent_matcher.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`tests/test_intent_matcher.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`README.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_fastpath.py tests/test_pipeline.py tests/test_intent_matcher.py -q`、`make test`、真实打开 Google 搜索页。
- 验证结果：修正“搜索”被截成“索”的查询槽位；Google/必应/百度 URL 使用固定 HTTPS 模板和 URL 编码；仅允许无凭据 HTTP(S) URL；系统默认浏览器打开成功。
- 现场验收：产品负责人确认“搜索 Swift 教程”打开了 Google Swift 教程搜索结果页。
- 自动回归：定向测试 127 项、788 个子用例通过；`make test` 通过，225 项测试及 867 个子用例通过。
- Tag：`task-t47-browser-search`
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、`tests/test_intent_matcher.py`、产品负责人 2026-12-06 弹窗选择“已打开”。

<a id="t30"></a>

### T30 安全打开应用 · 修改时间 2026-12-06 01:21:14（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-01
- 完成时间：2026-12-06 01:21:14（Asia/Shanghai）
- 范围：按产品负责人选择的方案 A，先用 Spotlight 精确解析唯一已安装 `.app` 路径，再用固定参数 `/usr/bin/open <path>` 打开；Terminal 为授权验收 App。
- 明确不做：不实现应用切换、退出、窗口或菜单控制；不实现默认浏览器别名；不打开普通文件/文件夹或网址；不使用 Accessibility、System Events、AppleScript、模糊名称或 `open -a` 原始名称。
- 直接前置：T29；产品负责人于 2026-12-05 选择方案 A，并指定 Terminal 作为测试 App。
- 写入路径：`fastpath.py`、`main.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/superpowers/specs/2026-12-05-app-open-design.md`、`docs/superpowers/plans/2026-12-05-app-open.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/TEST-REPORT.md`、`README.md`。
- 实现提交：`525ea4b`；后续 ASR 变体和主链路修复见 T31/T37 范围。
- 现场验收：`.venv/bin/python` 调用 `handle_app_open("开个终端")`，Spotlight 唯一解析 `/System/Applications/Utilities/Terminal.app`，固定参数打开返回“已打开 Terminal”。产品负责人在复测弹窗中选择“已看到前台”，并确认没有额外权限弹窗。
- 自动证据：应用名、别名、唯一路径、歧义、非法名称、URL/文件拒绝、`open` 失败和主链路分流回归已通过；最终完整回归见 T37/T46 当前记录。
- Tag：`task-t30-app-open`
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、产品负责人 2026-12-06 弹窗选择“已看到前台”。

<a id="t46"></a>

### T46 校正等待清单与模型目录状态 · 修改时间 2026-12-06 01:12:40（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（等待清单状态校正）
- 完成时间：2026-12-06 01:12:40（Asia/Shanghai）
- 范围：校正 GOAL 中 Top 50 等待项数量与 WAITING_USER 后续处理建议；按产品负责人确认保留 `models/README.md` 删除。
- 明确不做：不修改产品代码、不改变任何 WAITING_USER 的解锁条件。
- 直接前置：产品负责人确认 `models/README.md` 删除正确，并询问 WAITING_USER 是否全部完成。
- 写入路径：`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`models/README.md`。
- 验证入口：`python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs`、`git diff --check`。
- 验证结果：GOAL 的 Top 50 等待项由错误的 8 项校正为 7 项；后续处理建议移除已完成的 23、42，保留真实待处理的 Top 50 21、31、33、35、44、45、48。
- Tag：`task-t46-waiting-status-audit`

<a id="t45"></a>

### T45 跨 App 搬运与编排验收 · 修改时间 2026-12-06 01:05:02（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：无直接对应（跨 App 搬运属于 Top 50 扩展能力）
- 完成时间：2026-12-06 01:05:02（Asia/Shanghai）
- 范围：实现选中文本/窗口 OCR 来源、可选 LLM 变换、目标 App 激活、安全可编辑焦点写入与回读校验；输出编排报告。
- 明确不做：不发送、不退出、不付款、不替换原文、不猜测或坐标点击、不新增 LLM 供应商。
- 直接前置：T44
- 写入路径：`cross_app.py`、`orchestration.py`、`orchestration_actions.py`、`main.py`、`permissions.py`、`tests/test_cross_app.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`.gitignore`、`reports/orchestration.md`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_cross_app.py tests/test_orchestration.py tests/test_pipeline.py -q`、`make test`。
- 验证结果：跨 App 计划先读取选中文本或当前窗口 OCR，可选 LLM 总结/翻译/整理，再对高风险写入步骤单独确认；目标 App 必须已安装且正在运行，写入后回读当前焦点校验，未通过则停止。
- 安全限制：不按 Enter、不发送、不退出、不替换原文；目标无安全可编辑焦点时失败；真实 Notes/微信/Numbers/提醒事项写入未执行，避免污染用户数据。
- 自动回归：跨 App 6 项、编排 25 项、主链路 48 项通过；`make test` 通过，217 项测试及 860 个子用例通过。
- 报告：`reports/orchestration.md`
- Tag：`task-t45-cross-app-transfer`
- 证据：`reports/orchestration.md`、`tests/test_cross_app.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`docs/TEST-REPORT.md`

<a id="t44"></a>

### T44 屏幕总结、解释与可溯源问答 · 修改时间 2026-12-06 01:02:37（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-CTX-01、FR-CTX-03、FR-CTX-04、FR-CTX-05
- 完成时间：2026-12-06 01:02:37（Asia/Shanghai）
- 范围：复用当前窗口捕获/OCR/脱敏，接入 `screen.summarize`、`screen.explain`、`screen.qa`，使用现有 LLM 和固定低温 prompt。
- 明确不做：不上传未脱敏文本、不保存屏幕原文、不允许找不到时推测、不新增供应商。
- 直接前置：T43
- 写入路径：`screen_context.py`、`main.py`、`permissions.py`、`tests/test_screen_context.py`、`tests/test_llm.py`、`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_screen_context.py tests/test_pipeline.py tests/test_llm.py -q`、`make test`。
- 验证结果：总结、解释和问答均只使用 `read_current_window_text()` 返回的脱敏文本；上下文超过 12000 字截断；空屏幕不调用 LLM，直接返回“没找到”；权限和 LLM 失败均明确降级。
- LLM 稳定性：同一脱敏屏幕文本和问题连续调用现有服务商 3 次，均返回“2026年12月20日”；实现固定 `temperature=0`。
- 自动回归：定向测试 59 项、14 个子用例通过；`make test` 通过，208 项测试及 860 个子用例通过。
- Tag：`task-t44-screen-context`
- 证据：`tests/test_screen_context.py`、`tests/test_llm.py`、`tests/test_pipeline.py`、`docs/TEST-REPORT.md`

<a id="t43"></a>

### T43 多动作计划、澄清与高风险确认 · 修改时间 2026-12-06 01:00:07（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-01、FR-AGENT-04
- 完成时间：2026-12-06 01:00:07（Asia/Shanghai）
- 范围：从 `agent.multi_action` 生成 2–5 步计划，顺序执行、展示计划、失败停止、高风险单独确认和最多一次 2–3 选项澄清。
- 明确不做：超过 5 步、静默跳过、重复澄清、全局确认后连续执行多个高风险步骤。
- 直接前置：T42
- 写入路径：`orchestration.py`、`main.py`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`tests/fixtures/orchestration_cases.json`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_orchestration.py tests/test_pipeline.py -q`、`make test`。
- 验证结果：20 条 2–5 步计划 fixture 全部命中 `agent.multi_action`、计划步骤与预期一致并执行到完成，合成成功率 `20/20 = 100%`；超过 5 步拒绝。
- 交互结果：计划执行前展示完整步骤；每个高风险步骤单独暂停确认；取消或无效选项停止；`default_browser` 只问一次 Chrome/Safari/取消，非法回复不再追问。
- 失败路径：已有计划核心覆盖可恢复失败重试 1 次、持续失败停止并列出已完成/失败/未执行；多动作主链路验证了高风险暂停后跨轮恢复。
- 自动回归：`tests/test_orchestration.py` 23 项测试、23 个子用例通过；`tests/test_pipeline.py` 46 项测试、14 个子用例通过；`make test` 通过，200 项测试及 860 个子用例通过。
- Tag：`task-t43-multi-action`
- 证据：`tests/fixtures/orchestration_cases.json`、`tests/test_orchestration.py`、`tests/test_pipeline.py`、`docs/TEST-REPORT.md`

<a id="t42"></a>

### T42 单步执行器、校验与重试 · 修改时间 2026-12-06 00:56:56（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AGENT-02
- 完成时间：2026-12-06 00:56:56（Asia/Shanghai）
- 范围：建立编排数据模型和单步执行适配层；每步校验，失败重试 1 次，仍失败停止并列出已完成/失败/未执行步骤。
- 明确不做：不实现多动作路由、不调用 LLM 规划、不修改 `intent_matcher.py`、不改变现有单步主链路。
- 直接前置：T41
- 写入路径：`orchestration.py`、`orchestration_actions.py`、`permissions.py`、`tests/test_orchestration.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_orchestration.py -q`、`make test`。
- 验证结果：计划模型支持 1–5 步连续序号；单步结果必须显式通过校验；可恢复失败最多重试 1 次；失败报告包含已完成、失败原因和未执行步骤。现有音量、状态、App、窗口、屏幕、文件只读和快捷指令只读入口已适配为安全步骤。
- 自动回归：`tests/test_orchestration.py` 15 项测试、3 个子用例通过；`make test` 通过，190 项测试及 841 个子用例通过。
- Tag：`task-t42-step-executor`
- 证据：`tests/test_orchestration.py`、`docs/TEST-REPORT.md`

<a id="t41"></a>

### T41 Vision OCR、脱敏与权限矩阵 · 修改时间 2026-12-06 00:28:05（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-CTX-01、FR-CTX-02、FR-CTX-03、FR-CTX-05、FR-PRIV-04
- 完成时间：2026-12-06 00:28:05（Asia/Shanghai）
- 范围：验证 Vision OCR 当前窗口与本地图片；接入脱敏后的窗口文字提取；输出完整权限矩阵。
- 明确不做：不新增独立 OCR 权限；不上传未脱敏内容；不扩展意图规则。
- 直接前置：T40
- 写入路径：`native/permission_helper.swift`、`native/accessibility_fixture.swift`、`permissions.py`、`main.py`、`spikes/permission_spike.py`、`tests/test_permissions.py`、`tests/test_pipeline.py`、`Makefile`、`.gitignore`、`README.md`、`reports/vision_ocr_spike.md`、`reports/permission_matrix.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`。
- 验证入口：`.venv/bin/python spikes/permission_spike.py vision-ocr`、`make test`。
- 验证结果：固定窗口三轮 OCR 的 3 条要求文本全部正确，内容准确率 `100%`；原生捕获 `677.03–821.85 ms`，原生 OCR `745.71–1229.54 ms`，完整往返 P50 `2118.22 ms`、P95 `2483.81 ms`；临时图片删除通过。
- 主流程：`screen.extract` 当前窗口纯文本已接入；先打印“正在读取 X”，原始 OCR 只在内存中流转，展示前统一脱敏；超过 2000 字截断展示，语音只报字符总数；不调用 LLM。
- 安全边界：密码、银行卡号、身份证号、API Key 和私钥有脱敏回归；非纯文本、全屏和未脱敏上云均不接管。
- 自动回归：`make test` 通过，175 项测试及 838 个子用例通过。覆盖屏幕权限缺失、Vision 失败、读取中撤销、无文字、非纯文本、脱敏、临时清理、定向 OCR 和主链路分流。
- 验证限制：完整 OCR 往返 P95 明显高于 SP-13 的 800 ms 目标；只验证一个固定中英文印刷体夹具，真实 App、复杂背景、Retina 多屏和表格/代码识别未覆盖。
- 权限矩阵：`reports/permission_matrix.md`
- Tag：`task-t41-vision-ocr`
- 证据：`reports/vision_ocr_spike.md`、`reports/permission_matrix.md`、`tests/test_permissions.py`、`docs/TEST-REPORT.md`

<a id="t40"></a>

### T40 ScreenCaptureKit 当前窗口截图与内容读取 · 修改时间 2026-12-06 00:24:27（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-06、FR-CTX-02、FR-CTX-05
- 完成时间：2026-12-06 00:24:27（Asia/Shanghai）
- 范围：验证并接入只捕获明确窗口的 ScreenCaptureKit；读取前在终端打印“正在读取 X”，临时图片用后即删。
- 明确不做：默认全屏捕获、后台录屏、保存永久截图或修改窗口内容。
- 直接前置：T39
- 写入路径：`native/permission_helper.swift`、`permissions.py`、`main.py`、`spikes/permission_spike.py`、`tests/test_permissions.py`、`tests/test_pipeline.py`、`Makefile`、`.gitignore`、`README.md`、`reports/screencapturekit_spike.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`。
- 验证入口：`.venv/bin/python spikes/permission_spike.py screen-capture`、`make test`。
- 验证结果：固定夹具窗口 `520 × 272` 连续捕获 5 次全部得到有效 PNG；窗口信息枚举 `289.81 ms`，原生截图 P50 `448.79 ms`，Python 到 helper 往返 P50 `711.60 ms`、P95 `1017.64 ms`；临时目录删除通过。
- 安全边界：捕获前打印“正在读取 DaSheng AX Fixture”；只选择明确 PID 和屏幕内活动窗口；临时 PNG 权限为 `0600` 并在使用后删除；全屏和永久保存不接管。
- 主流程：`sys.screenshot` 的当前窗口截图已接入，复制到剪贴板并朗读确认；用户要求保存到桌面、下载或文稿时降级提示不支持永久保存。
- 自动回归：`make test` 通过，169 项测试及 838 个子用例通过。覆盖权限缺失、读取中撤销、全屏不接管、读取前提示、临时文件清理和主链路分流。
- 限制：完整截图往返 P95 已超过 SP-13 的 OCR 总预算，尚未叠加 Vision OCR；真实 App 捕获矩阵未执行。
- Tag：`task-t40-screencapturekit`
- 证据：`reports/screencapturekit_spike.md`、`tests/test_permissions.py`、`docs/TEST-REPORT.md`

<a id="t39"></a>

### T39 AppleEvents Automation 指定 App 控制 · 修改时间 2026-12-06 00:18:17（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-APP-01、FR-PERM-01、FR-PERM-03
- 完成时间：2026-12-06 00:18:17（Asia/Shanghai）
- 范围：预检并渐进申请指定 App 的 Automation 权限，用无副作用 AppleEvent 激活目标 App；spike 通过后接入 `app.switch`。
- 明确不做：不退出 App、不发送消息、不删除或付款；不修改现有意图分类。
- 直接前置：T38
- 写入路径：`native/permission_helper.swift`、`permissions.py`、`main.py`、`spikes/permission_spike.py`、`tests/test_permissions.py`、`tests/test_pipeline.py`、`.gitignore`、`README.md`、`reports/appleevents_spike.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`。
- 验证入口：`.venv/bin/python spikes/permission_spike.py automation`、`.venv/bin/python spikes/permission_spike.py automation --prompt`、`make test`。
- 验证结果：Finder 首次预检返回 `requires_consent`；产品负责人完成授权后，首次无副作用激活成功且前台 App 变为 Finder，包含授权交互耗时 `6710.69 ms`。后续预检返回 `allowed`，无弹窗激活耗时 `183.47 ms`。
- 主流程：`app.switch` 已接入 AppleEvents；目标未运行时不自动启动，上一个/下一个应用循环仍只做识别。真实意图 `切到访达` 返回“已切换到 Finder”，不进入 LLM。
- 自动回归：`tests/test_permissions.py` 21 项通过；`make test` 通过，164 项测试及 838 个子用例通过。覆盖权限缺失、目标未运行、首次成功后撤销、方向切换不接管和主链路分流。
- 权限撤销：真实 TCC 关闭属于用户安全设置变更，本轮未自动操作；回归验证每次调用重新检查权限，下一次返回拒绝时立即中文降级。
- Tag：`task-t39-appleevents`
- 证据：`reports/appleevents_spike.md`、`tests/test_permissions.py`、`docs/TEST-REPORT.md`

<a id="t38"></a>

### T38 Accessibility 窗口、选中文本与菜单能力 · 修改时间 2026-12-06 00:07:46（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-TXT-01、FR-TXT-02、FR-TXT-06、FR-APP-02、FR-APP-05、FR-PERM-01、FR-PERM-03
- 完成时间：2026-12-06 00:07:46（Asia/Shanghai）
- 范围：按风险最低顺序先验证并接入 Accessibility；使用项目内 Swift 适配器读取/写入窗口 frame、读取/写入选中文本、遍历并调用菜单项。先完成独立 spike 和报告，再接入现有终端主流程。
- 明确不做：不修改意图匹配规则；不实现任意坐标点击、键盘注入、发送、删除或其他不可逆菜单操作；不在启动时申请权限。
- 直接前置：产品负责人于 2026-12-05 明确授权四类权限按顺序 spike、接入、测试和提交。
- 写入路径：`native/permission_helper.swift`、`native/accessibility_fixture.swift`、`permissions.py`、`main.py`、`tests/test_permissions.py`、`tests/test_pipeline.py`、`Makefile`、`.gitignore`、`README.md`、`reports/accessibility_spike.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`。
- 验证入口：`.venv/bin/python spikes/permission_spike.py accessibility`、`make test`。
- 人工依赖：无；当前执行环境的 Accessibility 预检已返回已授权。
- 验证结果：固定 Ax fixture 的窗口读、窗口 frame 写、选中文本读、选中文本写、焦点元素读取、菜单 `AXPress`、全屏进入与恢复全部通过；窗口目标 frame 与实际 frame 一致。每次操作重新检查权限，写入正文通过 stdin 传递，安全输入和不可逆菜单均被拒绝。
- 自动回归：`make test` 通过，158 项测试及 838 个子用例全部通过；覆盖权限缺失、执行中撤销、无效原生响应和主链路降级。
- 验证限制：独立 Swift helper 进程往返 P95 为 155.61–450.18 ms，未达到 SP-08 的 150 ms 底线；Top 20 App × 6 能力矩阵尚未执行。当前仅证明 API 与项目夹具可行，不宣称完成全 App 覆盖。
- Tag：`task-t38-accessibility`
- 证据：`reports/accessibility_spike.md`、`tests/test_permissions.py`、`docs/TEST-REPORT.md`、`docs/superpowers/specs/2026-12-05-system-permissions-design.md`、`docs/superpowers/plans/2026-12-05-system-permissions.md`

<a id="t36"></a>

### T36 补齐 Top 50 意图识别与覆盖 · 修改时间 2026-12-05 22:57:09（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-04
- 完成时间：2026-12-05 22:57:09（Asia/Shanghai）
- 范围：按产品负责人批准的推荐方案，完成 Top 50 全部意图的归一化、护栏、匹配、槽位、风险与路径识别；执行顺序为 `L1 → L2 → L3 → L4 → L7 → L5 → L6`。80 条规则缺失或仅部分的 Top 50 意图按清单示例补充“仅识别、不直接执行”规则。
- 明确不做：不给尚未批准的意图新增系统执行能力；不修改已实现音量、状态、朗读、应用和文件执行的既有安全逻辑；不加入 Top 50 之外的意图。
- 产品决定：2026-12-05 产品负责人确认推荐方案，并要求完成 50 项意图。
- 写入路径：`intent_matcher.py`、`main.py`、`tests/test_intent_matcher.py`、`tests/fixtures/intent_cases.json`、`tests/test_pipeline.py`、`tools/generate_intent_coverage.py`、`reports/coverage.md`、`.gitignore`、`README.md`、`docs/快路径 80 条规则.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/REVIEW.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`。
- 验证入口：`.venv/bin/python -m pytest tests/test_intent_matcher.py -q`、`.venv/bin/python -m pytest -q`、`.venv/bin/python main.py --classify-text "打开深色模式"`、`.venv/bin/python tools/generate_intent_coverage.py`。
- 实现提交：10 个批次依次为 `f24bae8`、`5fc7750`、`39c17c0`、`6370cde`、`b295e94`、`e4b4d8a`、`67ac3b7`、`c986f00`、`5b77454`、`ce58343`；主链路与覆盖集成为 `fe12de9`，两轮审查修复为 `6bae6e3`、`5b58453`，最终别名为 `ea78de5`。
- 验证结果：意图 fixture 为 50 项、100 个正例、300 个负例；每条意图有 2 个正例，陈述、疑问、否定负例各 2 个。Top 50 文档的 254 条明确说法全部命中预期意图。当前完整回归 135 项通过、806 个子用例通过；254 条文档示例稳态匹配 P50 0.139 ms、P95 0.144 ms。
- 独立审查：第一轮发现 3 个 Important 和 2 个 Minor，第二轮发现 2 个 Important 和 2 个 Minor，均已修复；最终复审未发现 Critical、Important 或 Minor。
- 人工依赖：无真实设备操作。
- Tag：`task-t36-top50-intent-coverage`（最终提交验证后创建）

<a id="t35"></a>

### T35 SP-07 候选方案先行验证 · 修改时间 2026-12-05 21:48:04（Asia/Shanghai）

- 状态：BLOCKED
- PRD 需求：FR-AUD-06、FR-NLU-03
- 范围：先用独立探针验证本地流式转写与预加载确认声。组件探针达标后继续做组合验证；整链路达到 SP-07 要求后才进入产品代码修改。
- 写入路径：`spikes/sp07_confirmation_probe.py`、`spikes/sp07_asr_probe.py`、`spikes/sp07_apple_asr_probe.swift`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`。
- 产品决定：已批准在隔离的探针目录安装 sherpa-onnx 并下载中英双语 Zipformer 权重。测试录音留在本机。
- 验证结果：预加载确认声 20/20 轮满足 100 毫秒。Zipformer 在干净合成语料仍有截断、错字和超预算；项目已有 Qwen3-ASR 首个结果约 1.04 秒；Apple SpeechAnalyzer 读音更准，但亚秒策略仍会截断长停顿，且 API 要求 macOS 26。证据为 `spikes/sp07_*` 探针输出。
- 阻塞：当前候选没有满足原定 SP-07 设计和 macOS 14 的 D1 验收条件，因此尚未进入产品实现。下一轮需验证 macOS 14 兼容的本地流式识别，或由产品负责人批准调整系统基线。
- 验证入口：`.venv/bin/python spikes/sp07_confirmation_probe.py`、`PYTHONPATH=reports/sp07-runtime/packages .venv/bin/python spikes/sp07_asr_probe.py --energy-end --threshold .45 --flush-ms 640`、`.venv/bin/python spikes/sp07_asr_probe.py --apple .38`。

<a id="t33"></a>

### T33 实测快路径和 LLM 语音延迟 · 修改时间 2026-12-05 20:46:19（Asia/Shanghai）

- 状态：PASSED
- 完成时间：2026-12-05 20:46:19（Asia/Shanghai）
- 范围：独立探针验证当前 macOS `say` 链路，共 20 轮固定语句。复用上次同句的 17 个 ASR 样本，补测剩余 3 个；两类后续阶段均实测。产品代码无变更。
- 验收：快路径和 LLM 路径分别给出 P50、P95、最大值；性能判定和优化建议见 [延迟报告](../reports/latency.md)。
- 验证入口：`HF_HUB_OFFLINE=1 .venv/bin/python bench.py`。运行后输出逐轮计时和两类稳态统计。
- Tag：`task-t33-speech-latency-benchmark`

<a id="t34"></a>

### T34 恢复 macOS 本机朗读 · 修改时间 2026-12-05 20:30:44（Asia/Shanghai）

- 状态：PASSED
- 完成时间：2026-12-05 20:30:44（Asia/Shanghai）
- 范围：按产品负责人决定，恢复 macOS `say` 的 Tingting 本机朗读，从项目依赖清单移除 MLX-Audio。继续使用 Whisper large-v3-turbo 转写。
- 验证入口：`.venv/bin/python main.py --say-text "你好，我是大圣。"`，预期扬声器播放 Tingting 普通话。独立朗读、固定管线与全部回归记录在本任务。
- Tag：`task-t34-restore-macos-say`

<a id="t32"></a>

### T32 切换本地语音识别与朗读模型 · 修改时间 2026-12-05 19:54:26（Asia/Shanghai）

- 状态：PASSED
- 完成时间：2026-12-05 19:54:26（Asia/Shanghai）
- 范围：默认 ASR 切换为本地 Whisper large-v3-turbo，验证后删除旧 small。默认 TTS 切换为 MLX-Audio 和本地 Qwen3-TTS 0.6B CustomVoice 8-bit。
- 产品决定：同意安装 MLX-Audio，提供 8-bit 模型并指定本地目录。默认音色采用 Vivian。
- 验收：独立中文朗读及真实麦克风、时间查询、扬声器朗读、退出和录音清理通过。121 项回归与 73 个子用例通过。命令与环境记录在本任务。
- Tag：`task-t32-local-speech-models`

<a id="t29"></a>

### T29 朗读剪贴板与上一条回复 · 修改时间 2026-12-05 09:46:36（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-04
- 范围：按产品负责人选择的方案 A，支持明确命令读取并朗读剪贴板文本，支持重播上一条助手回复；剪贴板超过 500 字时先询问，确认“全读”后朗读，“不读”则丢弃。剪贴板正文不打印、不写文件、不写日志、不发送给 LLM。
- 明确不做：不读取选中文本或窗口内容，不引入 Accessibility/TCC，不支持无法确定来源的指代，不实现 barge-in、停播或语速调整。
- 直接前置：T28；产品负责人于 2026-12-05 选择方案 A。
- 写入路径：`main.py`、`tests/test_pipeline.py`、`docs/superpowers/specs/2026-12-05-read-aloud-design.md`、`docs/superpowers/plans/2026-12-05-read-aloud.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/TEST-REPORT.md`、`README.md`。
- 人工依赖：产品负责人已完成复审修复后的普通短文本与选项样式短文本真实听感复验并确认通过。
- 验证入口：`python -m pytest`、真实 `say` 朗读与人工听感。
- 验证：实现提交 `ef94959`。ASR 中文漂移、提示词回显和命令变体均已修复。独立复审发现 `say` 命令行选项注入、异常正文泄漏和解码异常，已改为通过 stdin `-f -` 传正文、使用通用失败错误，并补隐私、动作隔离和解码回归；完整回归 84 项通过、20 个子用例通过。产品负责人完成普通短文本和 `-f` 开头的选项样式短文本复验，均确认通过；此前 624 字长文本“不读/全读”也已通过。
- Tag：`task-t29-read-aloud`
- 完成时间：2026-12-05 09:46:36（Asia/Shanghai）
- 证据：`docs/superpowers/specs/2026-12-05-read-aloud-design.md`、`docs/superpowers/plans/2026-12-05-read-aloud.md`、`tests/test_pipeline.py`、`tests/test_speech.py`、`tests/test_transcription.py`、`docs/REVIEW.md`、`docs/LESSONS.md`、`docs/TEST-REPORT.md`、产品负责人复审复验回复。

<a id="t28"></a>

### T28 增加连续会话与输出控制安全子集 · 修改时间 2026-12-05 08:52:57（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-VOICE-04
- 范围：按产品负责人确认的 `1B 2B 3A`，让程序持续处理“两次 Enter”的语音回合；支持“退出对话/结束对话”、进入静音模式、恢复朗读，以及只重播上一条助手回复的“再说一遍”。静音期间终端显示 `[静音模式]` 并跳过 `say`，但仍执行音量、状态、文件、快捷指令和 LLM 路由。
- 明确不做：不实现 barge-in、语音打断、朗读中停播、语速调整、详细/简短回复或跨回合上下文；不改变现有快路径行为。`session.control` 本轮只完成已批准的连续会话与输出控制安全子集。
- 直接前置：T27；产品负责人于 2026-12-05 确认 `1B 2B 3A`。
- 写入路径：`main.py`、`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/TEST-REPORT.md`、`README.md`。
- 人工依赖：产品负责人需在真实终端和麦克风环境中完成连续两轮以上会话，听取朗读、进入静音、恢复朗读并说“退出对话”结束。
- 验证入口：`python -m pytest`。
- 验证：新增退出、静音、恢复朗读和重播分流测试；完整回归 66 项通过、16 个子用例通过。产品负责人在真实终端和麦克风环境按验收清单完成连续会话，回复“通过”；本轮未保存逐项终端原文，验收结论以产品负责人实际回复为准。
- Tag：`task-t28-session-control`
- 完成时间：2026-12-05 08:52:57（Asia/Shanghai）
- 证据：`tests/test_pipeline.py`、`docs/TEST-REPORT.md`、产品负责人 2026-12-05 聊天确认“通过”。

<a id="t27"></a>

### T27 复审新增快捷指令与扩展安全项 · 修改时间 2026-12-05 06:32:18（Asia/Shanghai）

- 状态：PASSED
- 范围：复审 T24–T26，修复原始 Top 50 说法“列一下能跑的流程”的归一化遗漏；核对最终安全计数、等待清单和独立审查结论。
- 明确不做：不实现任何 `WAITING_USER` 或排除项。
- 直接前置：T26
- 写入路径：`fastpath.py`、`tests/test_fastpath.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/REVIEW.md`
- 人工依赖：无。
- 验证入口：`python -m pytest`、USS `check-state.py`、`git diff --check`。
- 验证：第二轮独立审查发现 4 个 Important 和 4 个 Minor；已修复“今天修改”文件名污染、Wi-Fi 关闭判断、正式短语“列一下能跑的流程”、上周自然周范围、知识问题误吞、IP 问法漏路由、音量知识问题误吞和文档计数漂移；完整回归 62 项通过、16 个子用例通过。
- Tag：`task-t27-safe-extension-audit`（提交后创建）
- 完成时间：2026-12-05 06:32:18（Asia/Shanghai）
- 证据：`docs/REVIEW.md`、`tests/test_fastpath.py`、`docs/TEST-REPORT.md`

<a id="t26"></a>

### T26 增加快捷指令只读列表 · 修改时间 2026-12-05 06:24:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-EXT-01
- 范围：实现“我有哪些快捷指令 / 列出能跑的流程 / 有没有跟 X 相关的”只读查询；使用 `shortcuts list`，最多朗读前五个名称；不执行任何 Shortcut。
- 明确不做：不运行 Shortcut，不创建或修改 Shortcut。
- 直接前置：T25
- 写入路径：`fastpath.py`、`main.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/WAITING_USER.md`、`docs/superpowers/plans/2026-12-05-safe-macos-features.md`、`README.md`
- 人工依赖：无；已只读探针确认 `shortcuts list` 不弹权限提示。
- 验证入口：`python -m pytest`。
- 验证：列表、过滤、空列表、失败和主链路测试均先 RED 后 GREEN；完整回归 59 项通过、13 个子用例通过；真实 `shortcuts list` 返回 36 个名称，只朗读前五个，未执行任何 Shortcut。
- Tag：`task-t26-shortcut-list`（提交后创建）
- 完成时间：2026-12-05 06:24:45（Asia/Shanghai）
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TEST-REPORT.md`

<a id="t25"></a>

### T25 增加文件查找 kind 与时间过滤 · 修改时间 2026-12-05 06:23:10（Asia/Shanghai）

- 状态：PASSED
- 范围：为只读文件查找增加 PDF、图片、文档、代码类型过滤，以及今天、昨天、最近 N 天、上周时间过滤；使用 Spotlight 查询表达式，不修改文件。
- 明确不做：不实现 HUD 列表，不打开或修改文件。
- 直接前置：T24
- 写入路径：`fastpath.py`、`tests/test_fastpath.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/WAITING_USER.md`、`docs/superpowers/plans/2026-12-05-safe-macos-features.md`、`README.md`
- 人工依赖：无；Spotlight 表达式已做只读探针。
- 验证入口：`python -m pytest`。
- 验证：先写 PDF、图片、文档、代码、今天、昨天、最近 N 天和上周测试并确认 RED；完整回归 54 项通过、13 个子用例通过；真实查询“今天修改的 README 文件”返回 9 条结果摘要；查询始终只读。
- Tag：`task-t25-file-filters`（提交后创建）
- 完成时间：2026-12-05 06:23:10（Asia/Shanghai）
- 证据：`tests/test_fastpath.py`、`docs/TEST-REPORT.md`

<a id="t24"></a>

### T24 增加 Wi-Fi SSID 只读查询 · 修改时间 2026-12-05 06:21:03（Asia/Shanghai）

- 状态：PASSED
- 范围：验证并实现“我连的哪个 Wi-Fi / 什么 Wi-Fi”的只读查询；通过 `networksetup` 查找 Wi-Fi 硬件端口并读取当前 SSID；未连接或 Wi-Fi 关闭时明确说明。
- 明确不做：不开关 Wi-Fi、不修改网络配置、不读取密码。
- 直接前置：T23
- 写入路径：`fastpath.py`、`tests/test_fastpath.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/WAITING_USER.md`
- 人工依赖：无；已只读探针确认当前 macOS 不弹权限提示。
- 验证入口：`python -m pytest`。
- 验证：先写已连接、未连接、关闭和错误状态测试并确认 RED；完整回归 50 项通过、13 个子用例通过；真实命令未触发权限提示，当前环境返回“当前没有连接 Wi-Fi”。
- Tag：`task-t24-wifi-ssid`（提交后创建）
- 完成时间：2026-12-05 06:21:03（Asia/Shanghai）
- 证据：`tests/test_fastpath.py`、`docs/TEST-REPORT.md`

<a id="t23"></a>

### T23 审计安全自动化完成范围 · 修改时间 2026-12-05 02:38:45（Asia/Shanghai）

- 状态：PASSED
- 范围：审计 R025、R026、R079 和全部 50 项分类；汇总 12 个 `WAITING_USER` 能力；确认没有遗漏不需要私有 API/TCC 的可自动开发项。
- 明确不做：不实现等待清单或排除项。
- 直接前置：T22
- 写入路径：`fastpath.py`、`main.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/WAITING_USER.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/REVIEW.md`、`docs/superpowers/plans/2026-12-05-safe-macos-features.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/TASKS.md`
- 人工依赖：等待清单中的项目需要产品负责人明天统一处理。
- 验证入口：`python -m pytest`、USS `check-state.py`、`git diff --check`。
- 验证：50 项分类审计为 3 项完成、2 项安全子集部分完成、12 项 `WAITING_USER`、33 项排除；无剩余 `SAFE_TODO`；独立审查发现的 3 个 Important 已通过 RED→GREEN 修复；完整回归 48 项通过、13 个子用例通过。
- Tag：`task-t23-safe-scope-audit`（提交后创建）
- 完成时间：2026-12-05 02:38:45（Asia/Shanghai）
- 证据：`docs/SAFE-FEATURE-BACKLOG.md`、`docs/WAITING_USER.md`、`docs/REVIEW.md`、`docs/TEST-REPORT.md`

<a id="t22"></a>

### T22 实现只读文件查找 · 修改时间 2026-12-05 02:30:11（Asia/Shanghai）

- 状态：PASSED
- 范围：实现 R079 的只读安全子集，用 Spotlight `mdfind` 查找文件；只返回少量结果，不移动、重命名、删除或打开文件；普通网页搜索不得误触发。
- 明确不做：不实现文件打开、整理、重命名或删除。
- 直接前置：T21
- 写入路径：`fastpath.py`、`main.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`docs/superpowers/plans/2026-12-05-safe-macos-features.md`、`README.md`
- 人工依赖：无。
- 验证入口：`python -m pytest`。
- 验证：文件查找测试先失败后通过；完整回归 40 项通过、9 个子用例通过；真实 `mdfind` 查询“找一下 README 文件”成功返回只读摘要；超过 10 条时只朗读前三项，普通网页搜索不触发文件查找；不执行任何文件写入。
- Tag：`task-t22-file-find`（提交后创建）
- 完成时间：2026-12-05 02:30:11（Asia/Shanghai）
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TEST-REPORT.md`

<a id="t21"></a>

### T21 实现通用快路径路由与系统状态查询 · 修改时间 2026-12-05 02:28:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-10
- 范围：实现 R025/R026 的安全子集：时间、日期、电量、磁盘、本机 IP、当前音量、CPU；建立顺序快路径路由，保留音量命中与漏命中提示。
- 明确不做：不实现 Wi-Fi SSID、亮度状态或其他需要 Location/TCC/私有 API 的查询。
- 直接前置：T20
- 写入路径：`fastpath.py`、`main.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/superpowers/plans/2026-12-05-safe-macos-features.md`、`docs/SAFE-FEATURE-BACKLOG.md`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`
- 人工依赖：无。
- 验证入口：`python -m pytest`。
- 验证：状态查询测试先失败后通过；完整回归 34 项通过、9 个子用例通过；真实 macOS 查询返回时间、日期、星期、电量、磁盘、IP、当前音量和 CPU；状态失败会抛出中文错误；主链路命中状态查询时不调用 LLM。
- Tag：`task-t21-status-query`（提交后创建）
- 完成时间：2026-12-05 02:28:11（Asia/Shanghai）
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TEST-REPORT.md`

<a id="t20"></a>

### T20 建立安全自动化功能范围矩阵 · 修改时间 2026-12-05 02:26:28（Asia/Shanghai）

- 状态：PASSED
- 范围：依据 PRD、Top 50、80 条规则和 M0 Spike 对全部 50 项能力分类，锁定本轮可安全实现项为 R025、R026、R079；其余标记 `WAITING_USER`、`EXCLUDED_TECH` 或 `EXCLUDED_RISK`。
- 明确不做：不实现在分类矩阵中标为排除或等待人工项的能力。
- 直接前置：T19
- 写入路径：`docs/SAFE-FEATURE-BACKLOG.md`、`docs/superpowers/plans/2026-12-05-safe-macos-features.md`、`docs/TASKS.md`、`docs/GOAL.md`
- 人工依赖：无。
- 验证：分类表覆盖全部 50 个意图；USS `check-state.py` 和 `git diff --check` 通过；计划已明确本轮仅实现 R025、R026、R079。
- Tag：`task-t20-safe-scope`（提交后创建）
- 完成时间：2026-12-05 02:26:28（Asia/Shanghai）
- 证据：`docs/SAFE-FEATURE-BACKLOG.md`、`docs/superpowers/plans/2026-12-05-safe-macos-features.md`

<a id="t19"></a>

### T19 增加音量快路径路由提示与漏命中护栏 · 修改时间 2026-12-05 02:11:23（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-01
- 范围：终端明确显示“命中音量快路径”或“进入 LLM 聊天”；疑似音量指令未命中时提示“我没听清这条音量指令，请再说一次”，不调用 LLM；使用真实 ASR 误识别“请把应量调到30%”建立回归。
- 明确不做：不增加新的系统控制能力，不放宽为通用模糊匹配，不扩展到 App、窗口、GUI 或唤醒词。
- 直接前置：T18
- 写入路径：`fastpath.py`、`main.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`
- 人工依赖：无。
- 验证入口：`python -m pytest`。
- 验证：先写测试并确认 9 项相关失败，再完成最小实现；完整回归 26 项通过、9 个子用例通过；真实 ASR 文本“请把应量调到30%”不执行音量且被判定为疑似音量指令，系统音量前后不变；管线测试确认命中时显示“命中音量快路径”，普通文本显示“进入 LLM 聊天”，疑似漏命中时朗读“我没听清这条音量指令，请再说一次”且不调用 LLM。
- Tag：`task-t19-volume-route-guard`（提交后创建）
- 完成时间：2026-12-05 02:11:23（Asia/Shanghai）
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TEST-REPORT.md`

<a id="t18"></a>

### T18 固化文档一致性与任务级 tag 规则 · 修改时间 2026-12-05 02:01:46（Asia/Shanghai）

- 状态：PASSED
- 范围：修复 GOAL 当前范围漂移；固化“完成即更新文档、完成后 commit、最终 commit 打 annotated tag、tag 不得移动、优先 revert 回退”的项目规则；明确当前状态文档和历史基线文档的边界。
- 明确不做：不修改产品代码，不改变语音或音量功能行为。
- 直接前置：T17
- 写入路径：`AGENTS.md`、`README.md`、`docs/DOCUMENTATION.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/LESSONS.md`、`docs/MVP-1语音链路.md`、`docs/TASKS.md`
- 人工依赖：无；产品负责人已明确要求在任务完成时打 tag，并确保文档不再漂移。
- 路由说明：轻量路径；仅文档和工程流程变更，无技术方案或产品能力增量。
- 验证：运行 USS `check-state.py`、`git diff --check` 和文档一致性关键词检查；核对 GOAL、README、AGENTS、HANDOFF 与 TASKS 的当前范围一致；提交后创建并验证 `task-t18-doc-consistency` annotated tag。
- Tag：`task-t18-doc-consistency`（提交后创建）
- 完成时间：2026-12-05 02:01:46（Asia/Shanghai）
- 证据：`docs/DOCUMENTATION.md`、本任务记录、tag 验证输出

<a id="t17"></a>

### T17 修复 ASR 同音误识导致音量快路径漏命中 · 修改时间 2026-12-05 01:42:11（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-01
- 现象：用户说“音量调到30%”后听到助手回复，但 Mac 音量没有变化。
- 直接前置：T16
- 根因：真实转写结果是“请把应量调到30%”；`fastpath.py` 只识别“音量/声音/volume”，因此返回未命中并进入 LLM。LLM 的文字回复不代表系统音量操作已经执行。
- 范围：在音量快路径归一化中把真实误识别名“应量”归一为“音量”，并用同一条真实转录建立回归测试。
- 写入路径：`fastpath.py`、`tests/test_fastpath.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`、`docs/LESSONS.md`
- 验证：回归测试先因返回 `None` 失败，修复后通过；真实执行“请把应量调到30%”返回“音量 30%”，系统从 `output volume:0, output muted:true` 变为 `output volume:30, output muted:false`，随后恢复原状态；完整回归 23 项通过。
- 完成时间：2026-12-05 01:42:11（Asia/Shanghai）
- Tag：`task-t17-asr-volume-alias`（2026-12-05 回溯创建）
- 后续变更：T19 已把“应量”的自动归一执行改为疑似音量指令澄清，避免自动猜测执行。
- 证据：`reports/recording.txt`、`tests/test_fastpath.py`、`docs/LESSONS.md`

<a id="t16"></a>

### T16 接入 3 条音量快路径 · 修改时间 2026-12-05 01:31:35（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-01
- 范围：实现音量数值设置、相对调大/调小、静音/取消静音三条快路径；转写后先匹配，命中时执行并朗读简短确认，未命中继续走原 LLM；执行失败用中文明确提示。
- 明确不做：App 控制、窗口控制、唤醒词、GUI、其余 77 条快路径规则。
- 直接前置：T15
- 写入路径：`AGENTS.md`、`fastpath.py`、`main.py`、`tests/test_fastpath.py`、`tests/test_pipeline.py`、`requirements.txt`、`README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`
- 人工依赖：无；产品负责人已明确授权本增量接入 3 条音量指令。
- 验证入口：`python -m pytest`。
- 路由说明：轻量路径；需求、技术方案和边界明确，复用已通过的 `osascript` 音量验证，无需新增架构或产品决策。
- 验证：激活 `.venv` 后运行 `python -m pytest`，22 项全部通过；真实调用 `osascript` 将音量从 38 调到 30，再执行“大声一点”到 40、“小声一点”到 30，“静音”和“取消静音”均成功；“我昨天把音量调到30%了”保持 30 不变；“你好”不命中快路径；测试后恢复原音量 38 和未静音状态。
- 失败路径：模拟 `osascript` 返回非零退出码，用户会看到“音量操作失败：请检查当前终端是否有控制系统音量的权限。系统信息：……”，不会静默或转入 LLM。
- 完成时间：2026-12-05 01:31:35（Asia/Shanghai）
- Tag：`task-t16-volume-fastpath`（2026-12-05 回溯创建）
- 后续变更：T19 增加明确路由提示；疑似音量指令未命中时不再进入 LLM，而是提示重说。
- 证据：`tests/test_fastpath.py`、`tests/test_pipeline.py`、`docs/TEST-REPORT.md`

<a id="t15"></a>

### T15 验证 osascript 系统音量控制 spike · 修改时间 2026-12-05 01:25:45（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-SYS-01
- 范围：按 SP-11 验证 `osascript` 设置并回读系统输出音量，测试 `0`、`50`、`100`、`150`；确认 `150` 在执行前钳制为 `100`，记录耗时、权限观察和副作用；不修改 `main.py`，不增加意图解析。
- 直接前置：无
- 写入路径：`.gitignore`、`spikes/volume_probe.py`、`reports/volume_spike.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 人工依赖：无
- 验证：运行 `python spikes/volume_probe.py`，四档均设置成功并与回读一致；`150` 实际写入并回读 `100`，未报错；设置耗时 159.6–192.0 ms；未观察到 Automation、辅助功能或屏幕录制授权提示；输入音量始终为 69；测试后输出音量和静音状态恢复为运行前的 38、未静音。
- 额外发现：当前 macOS 将 `0` 音量回读为 `output muted:true`，随后设置非零音量会恢复未静音。
- 完成时间：2026-12-05 01:25:45（Asia/Shanghai）
- Tag：`task-t15-volume-spike`（2026-12-05 回溯创建）
- 证据：`reports/volume_spike.md`

<a id="t14"></a>

### T14 手动验收完整语音对话 · 修改时间 2026-12-05 00:47:19（Asia/Shanghai）

- 状态：PASSED
- 范围：产品负责人从终端运行完整程序，用真实麦克风说一句中文，确认录音、本地转写、Qwen 回复和 `say` 朗读全部成功。
- 直接前置：T09、T10、T12、T13
- 写入路径：`reports/recording.wav`、`reports/recording.txt`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`
- 人工依赖：产品负责人现场说话并听取朗读。
- 恢复条件：运行环境、模型和 API Key 均已就绪。
- 验证：运行 `python main.py`；第一次回车后说一句中文，第二次回车结束；终端依次显示非空“识别结果”“助手回复”，并听到中文朗读。
- 完成时间：2026-12-05 00:47:19（Asia/Shanghai）
- 证据：`reports/recording.wav` 为 2026-12-05 00:46:27 生成的 5.69 秒、1 声道、16 kHz、Int16 录音；`reports/recording.txt` 内容为“您好 请用一句话介绍你自己”；产品负责人确认终端识别、助手回复和中文朗读均正常。

<a id="t09"></a>

### T09 使用真实模型验收中文转写 · 修改时间 2026-12-05 00:44:44（Asia/Shanghai）

- 状态：PASSED
- 范围：模型下载完成后校验 SHA-256；使用已知中文 WAV 实际调用 `whisper-cli`，确认生成非空中文识别结果。
- 直接前置：T08
- 写入路径：`reports/asr-test.wav`、`reports/asr-test.txt`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`、`docs/TEST-REPORT.md`
- 人工依赖：模型已由产品负责人下载完成并告知。
- 恢复条件：`models/ggml-small.bin` 存在；运行 `shasum -a 256` 得到 `1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b`。
- 验证：模型大小 487,601,967 字节，SHA-256 与官方值一致；用 `Tingting` 生成 4.30 秒已知中文 WAV；真实 `whisper.cpp 1.9.6` 输出“你好,我是大圣,现在测试中文语音转写。”；随后真实 Qwen 返回自然回复并成功执行 `say`。
- 完成时间：2026-12-05 00:44:44（Asia/Shanghai）
- 证据：`models/ggml-small.bin`、`reports/asr-test.wav`、`reports/asr-test.txt`、本任务记录

<a id="t13"></a>

### T13 增加完整语音链路回归 · 修改时间 2026-12-04 23:55:31（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-12
- 范围：增加不访问真实麦克风、模型和网络的端到端测试，验证主流程严格按“检查依赖 → 录音 → 转写 → LLM → say”执行。
- 直接前置：T08、T10、T11
- 写入路径：`tests/test_pipeline.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 人工依赖：无。
- 验证：模拟各环节后调用 `main.main()`，确认调用顺序为 ensure → record → transcribe → chat → speak；终端包含识别结果、助手回复和朗读提示；固定回归共 11 项测试通过；`py_compile` 通过。
- 完成时间：2026-12-04 23:55:31（Asia/Shanghai）
- 证据：`tests/test_pipeline.py`、本任务记录

<a id="t12"></a>

### T12 使用真实 Qwen Key 验收 LLM · 修改时间 2026-12-04 23:54:32（Asia/Shanghai）

- 状态：PASSED
- 范围：产品负责人在本地 `.env` 填写 Qwen API Key；使用 `/models` 查询可用模型，并用 `--ask-text` 验证真实回复。
- 直接前置：T11
- 写入路径：`.env`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 人工依赖：产品负责人已在本地 `.env` 配置 Qwen API Key。
- 验证：`python main.py --list-models` 成功列出大量模型，包括 `qwen-plus`、`qwen3.8-max`、DeepSeek、GLM、Kimi 和 MiniMax 系列；`python main.py --ask-text '请只回复：测试成功。'` 返回 `测试成功。`；命令输出未包含 Key。
- 完成时间：2026-12-04 23:54:32（Asia/Shanghai）
- 证据：真实 `/models` 与 `/chat/completions` 调用结果、本任务记录

<a id="t11"></a>

### T11 接入 OpenAI 兼容 LLM 配置 · 修改时间 2026-12-04 23:42:06（Asia/Shanghai）

- 状态：PASSED
- 范围：实现 OpenAI 兼容 `/chat/completions` 和 `/models`；内置 `qwen`、`openai`、`deepseek`、`custom` 预设；从 `.env` 读取 Key、模型和可覆盖地址；把转写结果发给 LLM 并朗读回复。
- 直接前置：T08、T10
- 写入路径：`main.py`、`.env.example`、`README.md`、`tests/test_llm.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 人工依赖：产品负责人需要填写自己的 Qwen API Key；不得在聊天、日志或 Git 中提交 Key。
- 验证：无 Key 时实际运行输出清楚配置步骤；模拟测试确认发送标准 `Authorization: Bearer`、`model` 和 `messages`；`/models` 解析测试通过；固定回归共 10 项测试通过；`py_compile` 通过；真实 API 调用等待 API Key。
- 完成时间：2026-12-04 23:42:06（Asia/Shanghai）
- 证据：`main.py`、`.env.example`、`tests/test_llm.py`、本任务记录

<a id="t10"></a>

### T10 接入 macOS say 中文朗读 · 修改时间 2026-12-04 23:28:07（Asia/Shanghai）

- 状态：PASSED
- 范围：使用系统 `say` 和固定 `Tingting`（zh_CN）音色朗读文字；增加 `--say-text` 独立测试入口；补充回归测试。
- 直接前置：T04
- 写入路径：`main.py`、`README.md`、`tests/test_speech.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 人工依赖：无；不依赖模型下载和 LLM API。
- 验证：`say -v Tingting -o reports/say-test.aiff` 生成 AIFC、22050 Hz、16-bit、1.76 秒音频；`python main.py --say-text '你好，我是大圣。'` 退出码为 0；模拟测试确认命令包含 `-v Tingting` 和原文；固定回归 5 项通过；`py_compile` 通过。
- 完成时间：2026-12-04 23:28:07（Asia/Shanghai）
- 证据：`main.py`、`tests/test_speech.py`、`reports/say-test.aiff`、本任务记录

<a id="t08"></a>

### T08 接入本地 whisper.cpp 转写 · 修改时间 2026-12-04 23:11:41（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：NFR-10
- 范围：录音前后检查 `whisper-cli` 与模型；调用本地 `whisper-cli`，使用中文识别并生成 `reports/recording.txt`；补充可离线执行的回归测试。
- 直接前置：T07
- 写入路径：`main.py`、`README.md`、`tests/test_transcription.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 人工依赖：产品负责人正在下载 `models/ggml-small.bin`；真实模型转写需等下载完成。
- 验证：模型缺失时实际运行给出中文错误并指出模型路径；模拟命令测试确认传入 `-l zh` 和 `-otxt` 并读取文本；固定回归共 3 项测试通过；`py_compile` 通过。
- 完成时间：2026-12-04 23:11:41（Asia/Shanghai）
- 证据：`main.py`、`tests/test_transcription.py`、本任务记录

<a id="t07"></a>

### T07 安装官方 whisper.cpp · 修改时间 2026-12-04 23:10:37（Asia/Shanghai）

- 状态：PASSED
- 范围：通过本机 Homebrew 安装官方 `whisper.cpp 1.9.6`，确认 `whisper-cli` 可执行并记录路径和版本。
- 直接前置：T06
- 写入路径：`third_party/README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 人工依赖：产品负责人已同意同步安装；模型仍由产品负责人自行下载。
- 验证：`brew list --versions whisper.cpp` 输出 `whisper.cpp 1.9.6`；可执行路径为 `/opt/homebrew/bin/whisper-cli`；`whisper-cli --help` 正常退出并显示 CLI 参数。
- 完成时间：2026-12-04 23:10:37（Asia/Shanghai）
- 证据：Homebrew 安装记录、`/opt/homebrew/bin/whisper-cli`、`third_party/README.md`

<a id="t06"></a>

### T06 准备本地 whisper.cpp 与模型目录 · 修改时间 2026-12-04 22:53:46（Asia/Shanghai）

- 状态：PASSED
- 范围：创建 `models/README.md` 和 `third_party/README.md`，记录官方下载地址、推荐文件名、SHA-256、放置位置和安装方式；忽略模型二进制、源码压缩包与本地编译目录。
- 直接前置：T05
- 写入路径：`.gitignore`、`models/README.md`、`third_party/README.md`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/HANDOFF.md`
- 人工依赖：产品负责人自行下载 `ggml-small.bin`；是否通过 Homebrew 安装 `whisper.cpp` 仍需确认。
- 验证：官方 model 下载地址返回文件大小 487,601,967 字节；GitHub v1.9.6 源码地址可访问；`git check-ignore` 确认 `models/*.bin`、源码 ZIP 和本地编译目录均被忽略；USS 状态检查通过。
- 完成时间：2026-12-04 22:53:46（Asia/Shanghai）
- 证据：`models/README.md`、`third_party/README.md`、`.gitignore`

<a id="t05"></a>

### T05 修复系统 Python 缺少项目依赖的启动错误 · 修改时间 2026-12-04 22:53:17（Asia/Shanghai）

- 状态：PASSED
- 现象：在项目目录运行 `python main.py` 时，系统 Python 在导入 `numpy` 阶段抛出 `ModuleNotFoundError`。
- 根因：系统 Python 与项目 `.venv` 使用不同的依赖目录；用户没有激活 `.venv` 时，`python` 不会自动使用已安装的 `numpy` 和 `sounddevice`。
- 范围：让 `main.py` 从系统 Python 启动时自动切换到项目 `.venv`；依赖缺失时给出可执行的中文安装步骤；增加 `--version` 无麦克风检查；更新 README 和固定回归入口。
- 直接前置：T04
- 写入路径：`main.py`、`README.md`、`tests/test_launcher.py`、`docs/TASKS.md`、`docs/GOAL.md`、`docs/LESSONS.md`、`docs/HANDOFF.md`
- 验证：修复前使用系统 Python 复现 `ModuleNotFoundError: No module named 'numpy'`；修复后运行 `python main.py --version` 输出 `DaSheng 语音智能体 0.1.0`；执行 `.venv/bin/python -m unittest discover -s tests -v`，1 项测试通过；`py_compile` 通过。
- 完成时间：2026-12-04 22:53:17（Asia/Shanghai）
- 证据：`tests/test_launcher.py`、`main.py`、本任务记录

<a id="t04"></a>

### T04 实现回车控制的最小麦克风录音 · 修改时间 2026-12-04 22:44:50（Asia/Shanghai）

- 状态：PASSED
- PRD 需求：FR-AUD-01
- 范围：在项目 `.venv` 安装 `sounddevice` 和 `numpy`；实现第一次回车开始录音、第二次回车结束；把单声道 16 kHz、16-bit PCM WAV 保存到 `reports/recording.wav`；更新 README。
- 直接前置：T03
- 写入路径：`requirements.txt`、`main.py`、`README.md`、`docs/GOAL.md`、`docs/TASKS.md`、`docs/HANDOFF.md`
- 人工依赖：产品负责人已同意安装 `sounddevice`/`numpy`，并选择回车开始/结束；实际麦克风操作由执行者和产品负责人现场验证。
- 验证：`.venv` 中 Python 3.12.14、`sounddevice 0.5.6`、`numpy 2.5.5` 导入成功；默认输入设备查询为“MacBook Air麦克风”；两次 `input()` 之间等待 2 秒后生成 `reports/recording.wav`，格式为 1 声道、16000 Hz、Int16，采样数 32055、时长 2.00 秒、峰值 218；`afinfo` 识别为 WAVE；`py_compile` 通过；USS `check-state.py` 与 `git diff --check` 通过。
- 完成时间：2026-12-04 22:44:50（Asia/Shanghai）
- 证据：`reports/recording.wav`、`.venv` 安装记录、`main.py`、`README.md`、本任务记录

<a id="t03"></a>

### T03 创建可运行入口 · 修改时间 2026-12-04 22:34:06（Asia/Shanghai）

- 状态：PASSED
- 范围：创建 `main.py`，当前只打印版本号 `0.1.0`。
- 直接前置：T02
- 写入路径：`main.py`
- 人工依赖：无
- 验证：运行 `python main.py`，退出码为 0，只输出 `0.1.0`；运行 `python3 main.py` 结果相同；`python3 -m py_compile main.py` 退出码为 0；USS `check-state.py` 与 `git diff --check` 均通过。
- 完成时间：2026-12-04 22:33:38（Asia/Shanghai）
- 证据：`main.py`、本任务记录、本轮 Git 提交历史

<a id="t02"></a>

### T02 创建项目骨架 · 修改时间 2026-12-04 22:32:57（Asia/Shanghai）

- 状态：PASSED
- 范围：创建 `requirements.txt`、`.gitignore`、`README.md`，说明当前运行方式、后续依赖和验证方法。
- 直接前置：T01
- 写入路径：`requirements.txt`、`.gitignore`、`README.md`
- 人工依赖：无；本任务不安装依赖。
- 验证：`git check-ignore -v --no-index` 确认 `.env`、`sample.wav`、`reports/result.json`、Python 缓存、虚拟环境和 `.DS_Store` 均命中规则；README 已写明 `python3 main.py`、预期输出 `0.1.0` 和暂不安装依赖；USS `check-state.py` 通过；`git diff --check` 通过。
- 完成时间：2026-12-04 22:32:57（Asia/Shanghai）
- 证据：`.gitignore`、`requirements.txt`、`README.md`、本任务记录

<a id="t01"></a>

### T01 建立 MVP-1 范围与项目规则 · 修改时间 2026-12-04 22:31:58（Asia/Shanghai）

- 状态：PASSED
- 范围：读取 PRD 中的语音链路，建立 `AGENTS.md`、MVP-1 范围记录、`GOAL.md` 和任务列表。
- 直接前置：无
- 写入路径：`AGENTS.md`、`docs/MVP-1语音链路.md`、`docs/GOAL.md`、`docs/TASKS.md`
- 人工依赖：无
- 验证：运行 USS `check-state.py`，通过；运行 `git diff --check`，通过；检查全部引用文件存在，通过；用关键词核对项目规则和 MVP-1 边界，通过。
- 完成时间：2026-12-04 22:31:58（Asia/Shanghai）
- 证据：本文件 T01 记录、`AGENTS.md`、`docs/MVP-1语音链路.md`、`docs/GOAL.md`
