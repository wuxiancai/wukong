# DaSheng 开发交接

最后更新：2026-12-09 17:42:08（Asia/Shanghai）

## 当前检查点

- 当前分支：`codex/orb-preset-2-hud`。T213 已修复 AX 主窗口选择并完成 T135 现场复核；T203/T205/T208/T210/T212 已完成动作审计语义与会话 no-op 修正/复核，T207 已固化覆盖清单；T183 隐私仪表盘现场验收已通过；T214/T215 已修复 ASR 误识别导致的多步四宫格口令漏命中；T218 已覆盖标签页切换的真实口语变体；T219 已兼容 macOS 本地化 App 名；T220 已修复 Safari 标签栏读取；T221 已实现标签序号/标题切换前激活并复核系统默认浏览器；T222 已为首次激活未生效增加一次有界重试并保持前台复核。T160 真人验收因本地 whisper small 识别率不足保持 WAITING_USER，待 T217 云端 ASR；T216 麦克风自占用误报、T217 云端 ASR 为 PENDING。T165 序号语音路径真人复验通过；最近已选目标 no-op 真实语音转写为“切换到Apple标签页”，因未命中本地意图进入云端不可用回退，失败记录已归档。T223 PortAudio/CoreAudio 停录死锁已通过真实手动开/停录音复验；当前修复 no-op 口令路由并准备重新真人验证。App 已从修复后代码重建、验签并重启到空闲；Safari Apple 测试标签仍已选中。T165 的唯一标题和歧义场景仍待后续现场验证。T174 仍待现场复验。保留未纳入本任务的冻结 PRD 与 `reports/provider-privacy.md` 既有改动。
- 当前任务入口：先读 [GOAL.md](GOAL.md)，再读 [TASKS.md](TASKS.md) 与 [WAITING_USER.md](WAITING_USER.md)。任务状态唯一以 `TASKS.md` 为准。
- 最近完整回归：T223 `make test` 通过，Python 629 项、1033 个子用例，Swift 45 项；环境和固定命令见 [TEST-REPORT.md](TEST-REPORT.md)。
- `.build/macos-app/DaSheng.app` 已从 T223 当前代码重建并通过签名/资源/PortAudio 固定版本核验。`.build/local-dist/DaSheng-local.zip` 仍是 T211 产物，待批次收口从最新代码重建。
- T125 检查点：[验收摘要](../evidence/T124/acceptance-summary.md)。审查发现的历史、问句/前缀、上下文令牌和模式优先级问题已修复；最终真实语音正文写入已复核。
- T126 检查点：[验收摘要](../evidence/T126/acceptance-summary.md)。五种改写、云端前 AX 上下文校验、失败不改原文和“撤销”恢复快照已通过自动回归；真实云端 smoke 成功。现场合成语音被环境无关说话覆盖，未记作通过。
- T127 检查点：[验收摘要](../evidence/T127/acceptance-summary.md)。口述模式按句末标点分段，临时阈值默认 3、可配置；终端与 App 的两条录音链路都完整保留 180 秒 WAV 首尾。真实本人连续 3 分钟语音见 T128。
- T128 检查点：[成功轮次](../evidence/T128/20261208-232602/record.json)与[保留的 fail 轮次](../evidence/T128/20261208-232004/record.json)。实际真实语音约 `105.058` 秒；产品负责人明确接受该时长并要求标记成功。105 秒不回填 `F-17`，不改写冻结版正式门槛。
- T129 检查点：`prd_v1.0.md` 只保留残余项，完整 PASSED 行已删除；T124 最终 tag `task-t124-explicit-dictation-mode-final` 指向 T125 修复提交 `8c6108f`。
- T130 检查点：[验收摘要](../evidence/T130/acceptance-summary.md)。非口述模式普通写入、重复、删除和撤销都写前捕获 AX 上下文；不支持标准上下文的控件继续安全降级。
- T131 检查点：[验收摘要](../evidence/T131/acceptance-summary.md)。两个已运行 App 可左右/上下布局；未运行、歧义、重复、超两窗口和写回失败均停止，底层复用 T38/T39。
- T132 检查点：[验收摘要](../evidence/T132/acceptance-summary.md)。“打开 A 和 B，左右分屏”生成两个 App 打开步骤和一个携带 App/方向的双 App 布局步骤，失败停止。
- T133 检查点：[验收摘要](../evidence/T133/acceptance-summary.md)。Safari/Chrome/Terminal 只执行唯一真实 AX 标签页菜单项；未适配、缺失、多候选和未支持动作均停止。
- T134 检查点：[验收摘要](../evidence/T134/acceptance-summary.md)。单个明确项目临时文件已经真实移动到废纸篓并恢复；R3 GUI 来源令牌与其他来源拒绝复用现有编排回归。
- T213 检查点：[验收摘要](../evidence/T213/acceptance-summary.md)。AX 布局窗口选择已修复，T135 完整 Automation 激活与三栏现场通过；App 已重建，ZIP 待批次收口刷新。
- T135 检查点：[现场通过记录](../evidence/T135/20261209-085409/record.json)。Finder、Terminal、TextEdit 的完整激活和三栏布局已由产品负责人确认，三个窗口均已恢复原 frame；缺陷修复与自动回归见 T213。
- T136 检查点：[验收摘要](../evidence/T136/acceptance-summary.md)。三 App 指令生成三个打开步骤和一个三栏布局步骤；没有新增真实打开操作，底层 frame 写回复用 T135。
- T137 检查点：[验收摘要](../evidence/T137/acceptance-summary.md)。别名配置导入/导出已通过严格校验、原子写入、权限和无效配置不覆盖回归；实际导出未打印别名正文。
- T138 检查点：[验收摘要](../evidence/T138/acceptance-summary.md)。别名创建短语不再被多动作抢占，目标序列保留大小写并由既有计划执行。
- T139 检查点：[适配矩阵](APP-ADAPTER-MATRIX.md)。20 个 App 和 C1–C6 已齐全；真实 20×6 验证因 App 未安装和现场条件登记为 `WAITING_USER`。
- T140 检查点：[验收摘要](../evidence/T140/acceptance-summary.md)。只读探针已发现 5 个运行中 App，完成 C1/C5/C6 观测；没有执行 C2/C3/C4 或菜单点击。
- T143 检查点：[分发报告](../reports/distribution.md)。T142 代码 ZIP `340c52f0babafa16be740de0a4b11f718389127c26eef615e544e81ab6078282` 已通过签名、压缩包和哈希核验；T144 后需再次刷新。
- T142 检查点：[验收摘要](../evidence/T142/acceptance-summary.md)。`ax-capabilities` 已提供 C2/C3/C4 settable 只读结果；真实写回和菜单点击仍是现场等待项。
- T144 检查点：[验收摘要](../evidence/T144/acceptance-summary.md)。精确设备名、默认回退、歧义拒绝和终端/App `InputStream(device=...)` 已回归；真实设备矩阵未冒充实测。
- T145 检查点：[分发报告](../reports/distribution.md)。T144 代码 ZIP `7d88d4abc0d044f5ad9515072ce6c4168debe19d472676283d2c4296e4c5aacc`，包内签名和资源哈希已核验。
- T146 检查点：[验收摘要](../evidence/T146/acceptance-summary.md)。`--list-input-devices` 只读枚举设备，不打开录音；App 构建在 timestamp 服务瞬时失败后第三次重试成功。
- T147 检查点：[分发报告](../reports/distribution.md)。T146 代码 ZIP `c69ce680f1c5e196479a5aebaa9fd064b39c5662b64f27b27ed314cf7d602b42`，包内签名和资源哈希已核验。
- T148 检查点：[公开 API 可行性记录](../evidence/T148/public-brightness-api.md)。`CGDisplayIOServicePort` 当前不可用，未引入私有 API 或快捷键伪造。
- T149 检查点：[验收摘要](../evidence/T149/acceptance-summary.md)。设备索引唯一选择、名称冲突、越界/输出设备拒绝和录音参数已回归；真实设备矩阵未冒充实测。
- T150 检查点：[分发报告](../reports/distribution.md)。T149 代码 ZIP `9484c1253fe31ca4c4eb4475b191168cd0ecde2cee4420125f83d86624bd99d9`，包内签名和资源哈希已核验。
- T151 检查点：[验收摘要](../evidence/T151/acceptance-summary.md)。亮度 Shortcut 名称/输入/拒绝和主链路已回归；真实 Shortcut 与视觉变化未冒充实测。
- T152 检查点：[分发报告](../reports/distribution.md)。T151 代码 ZIP `f94f52e09ff7a56c351eaca1de9b93573bd94f494ab3b690541060fd5d3a5e6f`，包内签名和资源哈希已核验。
- T153 检查点：[验收摘要](../evidence/T153/acceptance-summary.md)。专注模式开启/关闭 Shortcut、可选分钟输入、拒绝边界和主链路已回归；真实系统模式变化未冒充实测，由 T154 现场验证。
- T155 检查点：[分发报告](../reports/distribution.md)。T153 代码 ZIP SHA-256 `13d81b18096064d1f39813690e5d0bb7354289bd30abc6d937e13b9aa3b80ebc`，包内签名和哈希已核验。
- T156 检查点：[验收摘要](../evidence/T156/acceptance-summary.md)。输入法、夜览、键盘背光三类意图与 Shortcut 适配器已回归；真实系统变化未冒充实测，由 T157 现场验证。
- T158 检查点：[分发报告](../reports/distribution.md)。T156 代码 ZIP SHA-256 `69c125f0de26c5f50efb4a7459ebef8e3adde31d56b2823f971d94d1e678477f`，包内签名和哈希已核验。
- T159 检查点：[验收摘要](../evidence/T159/acceptance-summary.md)。四 App 的 2×2 frame 顺序、失败停止和五步打开/布局已回归；真实桌面布局未冒充实测，由 T160 现场验证。
- T161 检查点：[分发报告](../reports/distribution.md)。T159 代码 ZIP SHA-256 `033476cd64c910e0f92a3b977ffb85927f02ab3616533a49f5d088ef0476261a`，包内签名和哈希已核验。
- T162 检查点：[验收摘要](../evidence/T162/acceptance-summary.md)。多说法别名解析、整批原子校验、同目标绑定和既有 R2 计划复用已回归；未新增真实麦克风矩阵，不改变设备边界。
- T163 检查点：[分发报告](../reports/distribution.md)。T162 代码 ZIP SHA-256 `3d6aa8fc6f04a46a7e78ffde489230b23c8903efae0652922d13de41d304e20d`，包内签名和哈希已核验。
- T164 检查点：[验收摘要](../evidence/T164/acceptance-summary.md)。标准 `AXTabGroup` 枚举、序号/唯一标题、已选中状态和 `AXPress` 已回归；真实浏览器标签组未冒充实测，由 T165 现场验证。
- T166 检查点：[分发报告](../reports/distribution.md)。T164 代码 ZIP SHA-256 `11c9fb2266e8cf59bd1de52723f509c43498137497a7a7f2be0acd12baa87296`，包内签名和哈希已核验。
- T167 检查点：[审计状态](../audit/STATE.md)。当前自动工作边界、最新回归、ZIP、开放等待和阻塞已同步；Goal 保持 active。
- T168 检查点：[验收摘要](../evidence/T168/acceptance-summary.md)。连续云端失败会给出可配置引导且成功清零，本地快路径保持可用；默认 3 次仍是临时值。
- T169 检查点：[分发报告](../reports/distribution.md)。T168 代码 ZIP SHA-256 `44eb2e24a41151e11dad721caf10d664344b735216d8bc811fd08d60b84ac1e0`，包内签名和哈希已核验。
- T170 检查点：[覆盖报告](../reports/coverage.md)。54 项意图、108 正例/324 负例、官方示例 254/254 命中；均衡 fixture 的 fast 占比 73.1%，不代表真实流量。
- T171 检查点：[验收摘要](../evidence/T171/acceptance-summary.md)。执行状态标签已与主链路、权限适配器和编排执行器对齐，覆盖报告重新生成；未改匹配或业务判定。
- T172 检查点：[分发报告](../reports/distribution.md)。T171 代码 ZIP SHA-256 `e548b6d1a4acb66d7b98b612a012ddfc60a57ebbbff47c07f3e8979cee36e880`，包内签名和哈希已核验。
- T173 检查点：[验收摘要](../evidence/T173/acceptance-summary.md)。关闭其他标签页已强制进入单步 R2 计划，确认前不调用菜单；真实浏览器 R2 卡片与标签变化由 T174 现场验证。
- T175 检查点：[分发报告](../reports/distribution.md)。T173 代码 ZIP SHA-256 `341ec6b952c2e8e883c78712262d16ea9a973445f8d657083b4c42d369f6d002`，包内签名和哈希已核验。
- T176 检查点：[验收摘要](../evidence/T176/acceptance-summary.md)。超时/熔断环境变量覆盖、非法回退和时间计算已回归；默认 5 秒/30 秒仍为临时值。
- T177 检查点：[分发报告](../reports/distribution.md)。T176 代码 ZIP SHA-256 `43d684620d7999f8a61bef5abe9e07e87a73c8f9490133c3391ffc7f6c512616`，包内签名和哈希已核验。
- T178 检查点：[验收摘要](../evidence/T178/acceptance-summary.md)。任务/确认超时环境变量、默认/覆盖/非法回退和剩余 deadline 压缩已回归；默认 30 秒仍为临时值。
- T179 检查点：[分发报告](../reports/distribution.md)。T178 代码 ZIP SHA-256 `54bc007a223f171a0fab02df21804828d959a38a1b097f39b5f237c4e208c046`，包内签名和哈希已核验。
- T180 检查点：[验收摘要](../evidence/T180/acceptance-summary.md)。历史保留已支持 `1–365` 天、默认 7 天、范围限制、持久化、旧值迁移和不保存语义；`F-25` 仍未冻结。
- T181 检查点：[分发报告](../reports/distribution.md)。T180 代码 ZIP SHA-256 `01da1dac00d1ddb60e124cc7a54af3e6a168b57d82a96c59648a2d972436db70`，包内签名、内容清单和哈希已核验。
- T182 检查点：[验收摘要](../evidence/T182/acceptance-summary.md)。本地统计只保存滚动 7 天时间戳与四类固定类别，设置页显示上云计数、数据类型和历史/统计占用。
- T183 检查点：[现场记录](../evidence/T183/20261209-094046/record.json)。隐私区显示、刷新、取消保留和确认清零均已现场通过，动作/风险审计保留。
- T184 检查点：[分发报告](../reports/distribution.md)。T182 代码 ZIP SHA-256 `799a05876743af9bf07f186611e1855cc39f9b0e805d9bfb91d42696e6618486`，包内签名、内容清单和哈希已核验。
- T185 检查点：[验收摘要](../evidence/T185/acceptance-summary.md)。Esc 待确认中止会取消原计时器、清除确认卡片、标记步骤未执行并写审计；执行器调用次数为 0。
- T186 检查点：[分发报告](../reports/distribution.md)。T185 代码 ZIP SHA-256 `c470af6845fc12048e833883c72ae6eb684603e0bbfeb938a008859be7dd05f0`，包内签名、内容清单和哈希已核验。
- T187 检查点：[验收摘要](../evidence/T187/acceptance-summary.md)。Esc 现在覆盖错误态和权限态；`paused` 保持安全 fail-closed 例外。
- T188 检查点：[分发报告](../reports/distribution.md)。T187 代码 ZIP SHA-256 `979ff07acfe074e9c23e20a85d772b524beb7296ff20c2a8a38d5ea219a2488d`，包内签名、内容清单和哈希已核验。
- T189 检查点：`prd_v1.0` 网络断开条目已按 T168/T112 校正；文档一致性、编号覆盖和定向等待清单测试通过。
- T190 检查点：[验收摘要](../evidence/T190/acceptance-summary.md)。多步 R0/R1 每轮尝试保存最小开始/结束审计，开始写失败阻止执行，结束写失败不重跑动作。
- T191 检查点：[分发报告](../reports/distribution.md)。T190 代码 ZIP SHA-256 `a35de8403dfb8da36b8c14f80768ae5f890ad6e82dc73c2549759c8c76fd436e`，包内签名、内容清单和哈希已核验。
- T192 检查点：[验收摘要](../evidence/T192/acceptance-summary.md)。隐私统计只读加入动作/风险审计文件大小；清理不删除合规审计。
- T193 检查点：[分发报告](../reports/distribution.md)。T192 代码 ZIP SHA-256 `63e38358ff98a30e0e0d2ad6b1cbb1c785a36c397f391bf6cf182c3ec041ebf7`，包内签名、内容清单和哈希已核验。
- T195 检查点：[验收摘要](../evidence/T195/acceptance-summary.md)。单步快速路径已处理动作只写完成态元数据；未命中不写，审计失败不重跑。
- T196 检查点：[分发报告](../reports/distribution.md)。T195 代码 ZIP SHA-256 `17da032b005ca8a6dc30b6a3b9c7651cc46242fc996bcb678b1ea25aab3f8162`，包内签名、内容清单和哈希已核验。
- T197 检查点：[验收摘要](../evidence/T197/acceptance-summary.md)。结构化单步动作已记录成功/失败；审计写失败会降级结果且不重跑。
- T92 现场检查点：[evidence/T92/20261207-190308/record.json](../evidence/T92/20261207-190308/record.json) 与 [第一轮记录](../evidence/T92/20261207-183317/record.json)。真实安全输入在活动录音期间触发后，Computer Use 观察 HUD 停止录音并显示暂停，公开探针 true、麦克风未占用；取消空白表单后探针 false，负责人从菜单栏恢复，HUD 空闲且提示清除。锁屏信号仍 unknown，锁屏分支 blocked。
- T105 Wi-Fi 写入能力已按明确产品决定排除；只读状态查询仍可用。不得尝试网络切换。
- T111 本轮记录：[evidence/T111/20261207-191909/record.json](../evidence/T111/20261207-191909/record.json)。负责人确认 `jarvis` 按量付费 Key 映射，并授权本机模型改为 `qwen3.8-flash`；T126 的文本改写 smoke 使用当前 GUI 已开启的云端同意状态发起过一次付费请求，未显示、记录或提交密钥。官方平台不训练说明已核对，但账户合同范围和 Chat Completions 区域未知，T111 保持 `WAITING_USER`。
- T121 复审修复检查点：引导状态机、完整必验节点封存、统一验收日志 schema、封存后只读和 `pending_writeback` 幂等重试已实现；负责人已确认保留 3 个修复前 pass 轮次并追加 `invalidated: 待复核`。
- 产品决定：负责人选择暂不启动 T57，保留当前 HUD“点击开始/停止”录音交互。T127–T164 已完成；T148、T154、T157、T160、T165 保持 `WAITING_USER`，当前等待真实亮度/专注/输入法/夜览/键盘背光 Shortcut、四 App 现场布局（T214 修复后需真实语音复验收）、浏览器标签组及既有真实设备/授权/供应商材料。
- 完成后的具体顺序遵循 [DOCUMENTATION.md](DOCUMENTATION.md)。

## 启动

完整语音聊天：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py
```

最小 macOS 外壳：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong/macos/DaShengApp
DASHENG_ENGINE_DISABLE_SPEECH=1 swift run DaShengApp
```

构建和验证 ad-hoc App：

```bash
scripts/build_macos_app.sh
scripts/verify_macos_app.sh
```

产物位于 `.build/macos-app/DaSheng.app`。

本机自用 ZIP：

```bash
make package-local
```

产物位于 `.build/local-dist/DaSheng-local.zip`，安装步骤见 [docs/安装大圣（自用版）.md](../docs/安装大圣（自用版）.md)。

现场 GUI 证据见 [reports/gui_acceptance.md](../reports/gui_acceptance.md)。

连续会话中，每轮按第一次回车开始说话，按第二次回车结束；回复后进入下一轮。说“退出对话”结束程序。录音只用于本地转写，完成后自动清理。

常用连续会话控制：

- “别出声，只显示文字”：进入静音模式。
- “恢复朗读”：关闭静音模式。
- “再说一遍”：重播上一条助手回复，不重新执行指令。
- “退出对话”或“结束对话”：退出程序。

## 快速验证

只验证意图识别，不执行动作：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
.venv/bin/python main.py --classify-text "打开深色模式"
```

预期输出包含 `sys.appearance.toggle`、`R013`、`R1` 和 `mode=dark`。

运行完整回归：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
make test
```

预期最后显示 `617 passed, 1033 subtests passed`，Swift Package 测试 45 项通过；具体数量以 `TEST-REPORT.md` 的最新聚合记录为准。

## 恢复入口

1. 读 [GOAL.md](GOAL.md) 确认当前授权和开放项。
2. 读 [TASKS.md](TASKS.md) 查任务状态、证据和 tag；不要从 `GOAL/HANDOFF/TEST-REPORT` 推断任务是否完成。
3. 读 [WAITING_USER.md](WAITING_USER.md) 查仍需产品负责人处理的条目。
4. 需要复测时查 [TEST-REPORT.md](TEST-REPORT.md)；需要技术边界时查对应 `reports/` 证据。
5. App 架构与交互边界见 [ARCHITECTURE.md](ARCHITECTURE.md)、[UX.md](UX.md)。
6. PRD 需求编号见 [macOS 语音智能体 PRD.md](<macOS 语音智能体 PRD.md>)；冻结版未实现需求清单见 [prd_v1.0.md](prd_v1.0.md)，编号差异见 [PRD-TRACEABILITY.md](PRD-TRACEABILITY.md)。
