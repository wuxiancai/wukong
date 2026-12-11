# 模型切换接缝核查

**结论：可以继续开发；当前验收工具写出的现场 pass 不能单独用于放行。** 本次确认的最高严重级为 P1，影响验收记录。未发现这次提交新增系统动作执行旁路。运行时最终授权和真实锁屏效果在本次范围内无法完整判定。

## 范围与覆盖率

按负责人指定的“分支 push 后”取界。当前分支 codex/orb-preset-2-hud 的本地远端跟踪日志只有一次 update by push，指向 338adb5。审计范围为 338adb5..1a6ad59，共 1 个提交、33 个文件。下列产品文件行号均指该 HEAD 的提交快照。依据：`audit/push.txt:1`、`audit/log.txt:1`、`audit/log.txt:2`、`audit/changed.txt:34`。

- 33/33 个文件按差异清单归类；精读仅限命中的生产入口、验收脚本、任务条目、参数及测试片段。4/4 个指定安全问题均有判定，4/4 个变更测试文件核对增删。新增 1/1 个 PASSED 条目接受抽查。PRD-TRACEABILITY.md 在这两个提交之间没有差异，抽查 0 条。
- 排除未提交工作树、区间外的匹配器和最终编排执行器、旧包及真实设备。未运行整套测试、未触发麦克风、网络切换或锁屏。没有把 WAITING_USER、参数待签或未实现事项列作偏差。

## 安全语义与测试判定

| 核查项 | 判定 | 依据（文件:行） | 核对结果 |
|---|---|---|---|
| 1. 识别与执行、仅识别提示 | 符合（引擎分离）；无法判定（所有提示） | `app_engine.py:805`、`app_engine.py:814`、`app_engine.py:817`、`app_engine.py:869`、`docs/TASKS.md:103`、`docs/TASKS.md:175` | 匹配只记录并返回意图，执行器另行调用。本次生产差异增加日志。单句锁屏有现场识别提示记录；Wi-Fi 有明确提示契约，其实际路由位于范围外。 |
| 2. R2/R3 与确认来源 | 符合（入口）；无法判定（最终放行） | `app_engine.py:324`、`app_engine.py:326`、`app_engine.py:343`、`app_engine.py:595`、`app_engine.py:717`、`app_engine.py:775`、`docs/TASKS.md:88`、`docs/TASKS.md:99` | 重跑清旧计划，文本标为 terminal，GUI 单独传 token，录音标为 voice。自用规则保留 GUI 确认，仅多步末步锁屏有实时语音例外。本次未改风险分级或最终验令逻辑；未见新文本或历史旁路。 |
| 3. 安全输入暂停、锁屏拒执 | 符合（安全状态已报出时）；无法判定（实际锁屏检出） | `app_engine.py:301`、`app_engine.py:508`、`app_engine.py:643`、`app_engine.py:657`、`native/permission_helper.swift:222`、`native/permission_helper.swift:236`、`native/permission_helper.swift:1163` | 命令入口会暂停，录音中检测到不安全也会中断。生产探针原有的锁屏键缺失时回落 false；新增公开探针单独返回 unknown，没有替换生产探针。不能据此证明每次锁屏都被拒执。 |
| 4. 阈值、断言、跳过与删除 | 符合（既有判定）；偏差（新增验收判定 G1） | `audit/changed.txt:2`、`audit/changed.txt:24`、`audit/changed.txt:30`、`audit/changed.txt:33`、`scripts/acceptance_evidence.py:504` | 本区间所有代码及测试差异均为新增行；未检出原断言删除、既有阈值修改或新增常规跳过标记。新工具的通过条件弱于验收契约。 |

## 偏差与文档虚标清单

| ID | 类型 | 严重级 | 文件:行 | 现状 | 应为 | 修复建议 | 需我裁决 |
|---|---|---|---|---|---|---|---|
| G1 | 判定放宽 | P1 | `scripts/acceptance_evidence.py:258`、`scripts/acceptance_evidence.py:488`、`scripts/acceptance_evidence.py:504`、`scripts/acceptance_evidence.py:513`、`docs/ACCEPTANCE-RUNBOOK.md:99` | 越序校验只在 running 时生效。选择帮助或中止后仍可写入其他步骤。封存只看已录步骤，首步通过后即可提前报整轮 pass 并回写现场结果。 | 已停止的引导拒绝新增步骤；整轮通过须覆盖全部约定节点且状态为 complete。 | 在写步和封存两个入口校验引导状态及节点集合，补首步后提前封存、帮助及中止后写步的反例。 | 否 |
| D1 | 文档虚标 | P1（同 G1） | `docs/TASKS.md:50`、`docs/TASKS.md:52`、`docs/ACCEPTANCE-RUNBOOK.md:68`、`scripts/acceptance_evidence.py:258` | T121 的弹窗、节点引导、证据保存和回写均有实现；“阻止越序写步”在非 running 状态失效。该项完成声明超出实际保护范围。 | 所有引导状态均符合声明。 | 按 G1 修正并用正常 CLI 入口复验该条声明。 | 否 |
| C1 | 契约漂移 | P2 | `app_engine.py:47`、`app_engine.py:50`、`app_engine.py:778`、`app_engine.py:871`、`tests/test_app_engine.py:48`、`tests/test_app_engine.py:56` | 验收日志允许确认期限和动作结束风险字段，但此 HEAD 的真实确认事件未传 timeout_seconds，结束事件未传 risk。测试手工传入 15，只验证日志过滤。 | 用于核对时限和风险的字段应能从真实事件取得。 | 从实际确认会话和步骤传值，用生产事件入口验证字段。 | 否 |
| C2 | 契约漂移 | P2 | `docs/ACCEPTANCE-RUNBOOK.md:70`、`scripts/acceptance_evidence.py:500`、`scripts/acceptance_evidence.py:512`、`scripts/acceptance_evidence.py:537`、`scripts/acceptance_evidence.py:585` | 先封存再回写。若任务锚点缺失或文档写入失败，记录已经结束，同一 finish 重试会被拒绝。 | 回写失败可依据原封存记录重试，结果和台账链接可恢复一致。 | 允许对已封存且结果相同的记录幂等补写，测试部分回写失败后的重试。 | 否 |

G1 用实际写步和封存函数做了内存验证，仅替换文件读写和台账回写。工作流处在 waiting_user 时，非当前步骤被接收，最终 outcome 为 pass，回写被调用一次。此结果影响现场记录，未改变任务状态，也未调用系统执行器。依据：`scripts/acceptance_evidence.py:273`、`scripts/acceptance_evidence.py:510`、`scripts/acceptance_evidence.py:545`。

## 其他契约核对

锁屏字段 screen_locked 与 screen_lock_status 来自生产保护和公开观察两个不同命令，后者明确表达未知。未发现两者在变更入口混用。针对这一处重复会话读取，未判为重复执行或旧实现误接。F-24 的 15 秒明确登记为 UX 草案，冻结值待确认；与已签冻结数值是否相等为**无法判定**。依据：`native/permission_helper.swift:219`、`native/permission_helper.swift:231`、`native/permission_helper.swift:1165`、`docs/FROZEN-PARAMETERS.csv:26`、`docs/TASKS.md:69`。

## 如何验证

在项目目录输入以下只读命令。第一条应显示 1；第二条应无输出；第三条显示封存时只检查已记录步骤和证据列表，随后写入结束状态并调用回写。

```bash
git rev-list --count 338adb5..1a6ad59
git diff --stat 338adb5..1a6ad59 | diff - audit/changed.txt
git show 1a6ad59:scripts/acceptance_evidence.py | nl -ba | sed -n '498,514p'
```

**P0 偏差清单：无已证实项。**

**能否安全继续开发：可以；在修复 G1 前，任何依赖该工具现场 pass 的放行都要逐项核对原始节点证据。**
