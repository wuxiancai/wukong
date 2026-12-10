# v1.0 Release Gate 工作清单

最后更新：2026-12-10 14:59:40（Asia/Shanghai）

本文只定义验收关系和所需证据，不保存任务状态。任务状态、完成时间和 tag 只查 [TASKS.md](TASKS.md)；现场待办只查 [WAITING_USER.md](WAITING_USER.md)；冻结值只查冻结版 PRD 与 [FROZEN-PARAMETERS.csv](FROZEN-PARAMETERS.csv)。自检命令为 `python3 scripts/check_frozen_prd.py`；任何红项都不能宣称冻结或 Release Gate 通过。

当前剩余证据及准备顺序见 [发布证据工作单](RELEASE-BACKFILL.md)。候选 AC、ADR、ECR 不构成发布放行。

## 冻结版安全与范围阻塞

| 阻塞 | 关联范围 | 放行所需事实 | 当前唯一状态源 |
|---|---|---|---|
| R3 锁屏例外 | §7.1、S8、FR-RISK-01/02；T90/T91/T93 | 完成 T90 真实麦克风与锁屏验收、T91 超时验收、T93 审计；正式发布前以 ECR 记录产品负责人保留的本机自用例外及冻结版 GUI-only 差异；按已选口径实际取得 T90 锁屏/登录画面证据；公开探针 `unknown` 不作通过证明 | [TASKS.md](TASKS.md)、[WAITING_USER.md](WAITING_USER.md) |
| 安全输入与锁屏持续运行 | S10、FR-RISK-05/06、FR-TXT-06；T92 | 真实安全输入暂停、锁屏进程保留、已开始的本地只读工作不因锁屏中断；录音、新指令和桌面操作仍须满足安全门禁。分别验证主动锁屏、系统菜单、快捷键与自动锁屏；恢复不重放。本机兼容判定须单列验收；测试替身或未文档化字段不能证明已解锁或覆盖全部锁屏路径 | [TASKS.md](TASKS.md)、[WAITING_USER.md](WAITING_USER.md) |
| Wi-Fi 范围差异 | FR-SYS-04；T105 | 产品负责人于 2026-12-07 17:00:29 明确“永久搁置。不开发”，并于 2026-12-08 00:12:34 确认：T105 不阻塞当前自用交付，但冻结 PRD 的 FR-SYS-04 仍未满足，不能宣称完整符合 v1.0，Release Gate 保留范围例外。当前只保留 Wi-Fi 状态只读查询和 R016 识别，不执行任何 Wi-Fi/蓝牙写入；未来若要求完整符合 v1.0，必须另行授权并建立有来源的基线变更 | [TASKS.md](TASKS.md)、[SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md) |
| 供应商隐私门槛 | FR-PRIV-08；T111 | 产品负责人选择并提供账户级证据、明确支持不训练的供应商/套餐，或确认永久关闭云端问答；口头确认不构成证据 | [TASKS.md](TASKS.md)、[WAITING_USER.md](WAITING_USER.md) |
| 冻结参数与签字 | F-00–F-36、§13、§15、NFR-01–20 | 每项冻结值有真实来源、数据文件、样本数、采集时间和关闭条件；六个角色签字齐全；F-36 需核验 ADR-001–008 的正式状态、结论和批准证据 | [FROZEN-PARAMETERS.csv](FROZEN-PARAMETERS.csv)、冻结版 PRD §13/§15 |

## NFR 实测清单

NFR 编号和冻结值只来自冻结版 PRD §6。当前不得使用草案同编号代填；NFR-01–11、14–20 仍依赖 F-20/F-21 参数。即使冻结正文已有 `100%` 文本的 NFR-12/13，也仍需真实数据文件、样本数和验收证据。

| 验收组 | NFR | 来源/证据最低要求 |
|---|---|---|
| 唤醒词与 ASR | NFR-01–06 | SP-04/SP-05 数据；按安静、55dB、65dB、中英混说分别报告样本数和指标 |
| 意图与可靠性 | NFR-07–10 | SP-14/SP-19 语料、正负样本、分母和误触发统计 |
| 文本/剪贴板/密码框 | NFR-11–13 | SP-09 原始用例；分别核对插入、剪贴板恢复、密码框检出分母与失败样本 |
| 资源/稳定性 | NFR-14–20 | SP-20；空闲/唤醒/会话资源、8 小时耗电、72 小时崩溃、冷启动记录 |

对每项报告冻结值与草案参考值两个字段。没有源文件和样本数时状态必须为待确认，不得计算为通过。

## S1–S10 场景验收

| 场景 | 冻结版 §2.2 | 验收关联 | 结果来源 |
|---|---|---|---|
| S1 | 一句话多系统动作 | FR 多步执行、NFR-08 | [TASKS.md](TASKS.md) 对应任务与证据 |
| S2 | 窗口左右分屏 | 已运行的两个普通窗口同屏并排；如实反馈失败与已完成部分 | [任务台账](TASKS.md#t414) |
| S3 | 口述 + 语气改写 | 文字处理与隐私门槛 | [TASKS.md](TASKS.md) 对应任务与证据 |
| S4 | 跨 App 搬运信息 | Accessibility、脱敏、文本插入和撤销 | [TASKS.md](TASKS.md) 对应任务与证据 |
| S5 | 屏幕报错解释 | 截图/OCR、提示、脱敏和云端同意 | [TASKS.md](TASKS.md) 对应任务与证据 |
| S6 | 调用快捷指令 | 权限、目标名称和风险确认 | [TASKS.md](TASKS.md) 对应任务与证据 |
| S7 | 语音打断 | ASR/TTS 实测与冻结指标 | [TASKS.md](TASKS.md) 对应任务与证据 |
| S8 | 高危操作确认 | T90 → T91 与 T93；解决 GUI-only 冻结文字与已批准例外冲突 | 真实 HUD、麦克风、确认来源、执行状态、审计日志 |
| S9 | 离线基础操作 | 沿用已验证的夜览开／关与网络依赖不可用提示；不新增物理断网复测，出站另验 | [S9 证据](TASKS.md#t413)；[范围](<macOS语音智能体 PRD 冻结版.md>) |
| S10 | 密码框自动暂停 | T92；FR-RISK-05/06 与 FR-TXT-06 | 安全输入状态、HUD 暂停、录音停止、显式恢复；不得读取密码 |

每项结果必须回写任务台账；没有真实现场条件的场景保持未验收。

## 发布门槛与未关闭差异

- SP-08 / G-04 跨 App 兼容性：按负责人裁决，Top 20 批量验证移至正式版发布前。届时按拟承诺支持的 App 与动作逐项实测；若拟缩窄清单，先明确产品范围和发布文案，不视为旧指标已通过。原 C5 至少 10/20、C1–C4 至少 14/20 的历史指标和现有证据见 [适配矩阵](APP-ADAPTER-MATRIX.md)。不阻塞本机自用交付。

- FR-AUD-04 外接输入验收：正式版发布前使用真实外接/蓝牙麦克风，验证精确选择、实际录音、切换与录音中断开设备后的安全结果。保留设备类型、结果与采集时间，不保存私人录音；状态和证据查 [T144](TASKS.md#t144)。

冻结版 §9.3 要求全部 FR 用例通过、§6 NFR 达标、安全红线 100%、承诺 App 复测、72 小时稳定性、干净 Mac 安装/权限/公证、无障碍检查、Beta 指标和口径一致。§13/§15 当前未完成，因此这些门槛不能被当前草案或旧任务 tag 代替。

已知范围差异必须在正式冻结前有明确产品决定：

- FR-SYS-09 键盘背光按负责人裁决永久不开发，不排入正式版验收；冻结版原条目保持不变，不能把此范围差异写成原需求已通过。输入法、夜览另见 [T157](TASKS.md#t157)。

- GOAL 当前选择自用方案 B、不加入 Developer ID、不公证；冻结版 §9.3 仍要求公证。需要经产品负责人确认的 ECR/版本处置，不能静默改写冻结基线。
- 外部干净 Mac 安装的包任务及候选产物指针只查 [WAITING_USER.md](WAITING_USER.md) 的「方案 B 外部干净 Mac」；T84 是流式语音停止验收。
- `CGSessionCopyCurrentDictionary()` 是公开函数，但 Apple 文档列出的标准会话属性未包含屏幕锁定键；当前锁屏探针回报 `unknown`，该信号不能作为 S8/S10 通过证据。[Apple 会话函数文档](https://developer.apple.com/documentation/coregraphics/cgsessioncopycurrentdictionary%28%29)；[Apple 标准会话属性](https://developer.apple.com/documentation/coregraphics/window-server-session-properties)

```mermaid
flowchart TD
    F[F-00–F-36 来源与六方签字] --> N[NFR-01–20 实测]
    F --> S[S1–S10 验收]
    S --> S8[S8: T90 → T91 + T93]
    S --> S10[S10: T92]
    S8 --> R[§9.3 Release Gate]
    S10 --> R
    N --> R
    W[T105: FR-SYS-04 已排除但未满足] --> R
    P[T111: FR-PRIV-08 证据/产品决定] --> R
    D[干净 Mac 分发与安装验收] --> R
```
