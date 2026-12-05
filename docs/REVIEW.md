# 安全范围独立审查

最后更新：2026-12-05 09:41:24（Asia/Shanghai）

## 第一轮审查

- 基线：`task-t20-safe-scope`
- 范围：T21 系统状态查询、T22 只读文件查找、T23 分类审计
- 方式：独立 subagent 只读审查；未编辑或提交文件

## Important findings

| 编号 | 问题 | 处理 | 验证 |
|---:|---|---|---|
| 1 | 疑似音量护栏先于文件/状态路由，吞掉搜索 | 调整为精确音量 → 状态 → 文件 → 疑似音量澄清 | 文件查询交叉用例通过 |
| 2 | 文件查找误判普通搜索、破坏空格和“里”字 | 增加 URL/教程/模板/疑问守卫；文件查询保留原始空格和字符边界 | Docker、invoice 模板、PDF 疑问、URL、英文空格、阿里文件用例通过 |
| 3 | 安全子集被误标为整个意图完成 | 新增 `PARTIAL_SAFE`，把 Wi-Fi SSID、kind、时间和 HUD 列入等待清单 | 50 项计数审计通过 |

## Minor findings

- 已修复：状态音量错误上下文、磁盘读取错误、系统命令缺失错误。
- 已修复：T23 文档计数、等待项和测试数量矛盾。
- 后续更新：`shortcut.list` 已在 T26 实现为只读列表，不再等待。
- 保留观察：`mdfind` 仍会先收集完整输出再生成前三项摘要；真实宽查询当前可在 5 秒内完成，后续可改为流式读取和提前终止。

## 第二轮审查

- 基线：`task-t23-safe-scope-audit`
- 范围：T24 Wi-Fi SSID、T25 文件 kind/时间过滤、T26 快捷指令只读列表

| 严重度 | 问题 | 处理 |
|---|---|---|
| Important | “今天修改的 README”把“修改”混入文件名查询 | 时间过滤下移除修改/更新/新建词，并真实验证 9 条结果 |
| Important | Wi-Fi 关闭状态只匹配错误文案 | 增加 `-getairportpower` 判断 `Off`，分别测试 On/Off/未连接 |
| Important | 正式说法“列一下能跑的流程”归一化后未命中 | 补充 `列能跑的流程` 回归 |
| Important | “上周”错误映射为滚动 7 天且包含今天 | 改为上一个自然周起止日期 |
| Minor | “代码优化最佳实践”误当文件查找 | 增加知识类守卫 |
| Minor | “本机 IP 是多少”漏路由 | 增加安全短语 |
| Minor | “讲一下音量调节技巧”被疑似音量护栏吞掉 | 增加知识类守卫 |
| Minor | 文档计数和描述漂移 | 同步 WAITING_USER、HANDOFF、TEST-REPORT 和本文件 |

## 结论

两轮审查均未发现 Critical。所有 Important 已修复；当前无剩余的、不依赖私有 API/TCC/高风险验证的完整功能项。保留一个 Minor 观察：`mdfind` 结果仍先完整收集再摘要。

## T29 第三轮审查

- 基线：`afe7909..9c15e75`
- 范围：T29 剪贴板/上一条回复朗读、长文本确认、ASR 提示与命令归一化
- 方式：独立 subagent 只读审查；未编辑或提交文件

| 严重度 | 问题 | 处理 |
|---|---|---|
| Critical | 剪贴板正文作为 `say` 命令行参数，`-f/-o` 开头会被当作选项 | 改为 `say -v <voice> -f -`，正文只通过 stdin；新增选项样式正文回归和真实 `say` AIFF 输出探针 |
| Important | `say` 失败时把子进程 stdout/stderr 拼进异常，可能泄漏正文 | 改为通用 `say 朗读失败`，新增 canary 不泄漏测试 |
| Important | 隐私测试未锁定 `last_reply` 和上一动作不执行 | 增加 sentinel、动作处理器负向调用和剪贴板正文不覆盖测试 |
| Important | `pbpaste` 解码异常会越过中文提示 | 捕获 `UnicodeError` 并映射为“读取剪贴板失败” |
| Important | 验收报告把可覆盖的临时录音当作永久证据 | 标记临时产物已被覆盖，不作为可复核磁盘证据 |
| Important | 审查时尚无最终 tag | 复审修复后的真实听感通过后，在最终 commit 创建 `task-t29-read-aloud` |
| Minor | `run_voice_turn()` 对 `speech_text` 未再次检查静音状态 | 正常状态迁移难以触发；保留观察 |
| Minor | “剪贴板里的文字”等自然明确变体尚未覆盖 | 当前不扩展为通用模糊匹配；保留观察 |

当前结论：Critical/Important 已修复并有 RED→GREEN 证据；产品负责人完成普通短文本和选项样式短文本修复后复验。T29 可以进入最终 commit 和 annotated tag；两个 Minor 继续保留观察。
