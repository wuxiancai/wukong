# 文档一致性与任务完成规则

最后更新：2026-12-05 02:01:46（Asia/Shanghai）

## 目标

已完成能力必须立即写入项目文档。文档不能被当作事后汇总，也不能长期保存与代码事实相反的范围说明。

## 单一事实来源

| 文档 | 唯一职责 |
|---|---|
| `AGENTS.md` | 稳定项目规则、完成流程和 tag 强制要求 |
| `docs/GOAL.md` | 当前阶段、已实现能力、当前授权范围、下一步和阻塞项的唯一入口 |
| `docs/TASKS.md` | 每项任务的稳定 ID、状态、范围、写入路径、验证、完成时间和 tag |
| `docs/TEST-REPORT.md` | 自动测试、真实设备和系统验收证据 |
| `docs/HANDOFF.md` | 会话恢复方式、当前状态摘要和等待项 |
| `README.md` | 面向使用者的当前运行方式和支持能力 |
| `docs/MVP-1语音链路.md` | 已冻结的历史 MVP-1 基线，不代表后续增量范围 |
| PRD、M0、Top 50、80 条规则 | 产品规划和技术参考，不代表当前实现状态 |

发生冲突时，以 `docs/GOAL.md` 的当前状态和 `docs/TASKS.md` 的 `PASSED` 证据为准；同时必须修复冲突文档，而不是只声明 GOAL 优先。

## 任务完成顺序

每个任务严格按照以下顺序完成：

1. 运行该任务要求的测试和实际验收，保存真实结果。
2. 更新 `docs/TASKS.md`：状态改为 `PASSED`，记录实际完成时间、验证结果、证据和任务 tag 名称。
3. 更新 `docs/GOAL.md`：同步当前能力、下一步、最近完成任务和阻塞项。
4. 同步所有受影响的当前状态文档；历史文档如有旧范围，增加明确的“历史基线”说明。
5. 执行文档一致性检查、代码回归、`git diff --check` 和 USS `check-state.py`。
6. 只暂存本任务文件，执行本地 commit。
7. 在当前任务最终 commit 上创建 annotated tag。
8. 验证 tag 指向、任务状态、工作树和 Git 日志。

任一步骤失败，任务都不能视为最终交付。

## Tag 规范

任务 tag 格式：

```text
task-tNN-kebab-name
```

示例：

```text
task-t18-doc-consistency
```

规则：

- 使用 annotated tag，不使用 lightweight tag。
- tag 必须指向任务最终 commit。
- tag message 必须包含任务 ID、完成时间和一句验证摘要。
- 已创建的 tag 不得移动、覆盖或删除。
- `mvp-N` 是里程碑 tag，可用于更大范围回退，但不能替代每个新任务的 `task-tNN-*` tag。
- 历史任务 T01–T14 由 `mvp-1` 提供聚合回退点；从 T15 起补任务级 tag，从 T18 起严格执行本规范。

创建和验证示例：

```bash
git tag -a task-t18-doc-consistency \
  -m "T18 文档一致性规则完成 2026-12-05 02:01:46 +0800；check-state 与一致性检查通过" \
  HEAD
git show --no-patch --format=fuller task-t18-doc-consistency
git rev-parse task-t18-doc-consistency^{commit}
git status --short --branch
```

## 文档一致性检查

每个任务完成前检查以下内容：

- `docs/GOAL.md` 的当前能力与 `docs/TASKS.md` 的 `PASSED` 任务一致。
- `AGENTS.md` 没有重复维护易变化的当前能力清单。
- `README.md` 的支持能力与 `docs/GOAL.md` 一致。
- `docs/HANDOFF.md` 的恢复入口和等待项与 `docs/GOAL.md` 一致。
- `docs/TEST-REPORT.md` 引用的测试数量、命令和结果与实际验证一致。
- 历史文档明确标注历史基线，不与当前状态竞争。
- 文档中的 tag 名称与实际 tag 一致。
- 链接指向存在的文件和任务锚点。

可使用下列命令辅助审计：

```bash
rg -n "当前只|不提前实现|明确不做|系统控制|App 操作|tag|回退" \
  AGENTS.md README.md docs/GOAL.md docs/HANDOFF.md docs/TASKS.md docs/DOCUMENTATION.md
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
git diff --check
```

## 回退方式

查看任务快照：

```bash
git show --stat task-t18-doc-consistency
```

临时检查历史版本：

```bash
git switch --detach task-t18-doc-consistency
```

正式撤销已合入的改动时，优先创建反向提交，不重写历史：

```bash
git revert task-t18-doc-consistency^{commit}
```

回退后必须重新运行验证，并更新 `docs/GOAL.md`、`docs/TASKS.md` 和 `docs/HANDOFF.md`，不能只回退代码或只回退文档。

## 禁止事项

- 不允许任务 commit 后推迟创建 tag，也不允许在 tag 创建和验证前进入下一任务。
- 任务记录可以预先写入目标 tag 名称；如果 tag 创建或验证失败，必须立即把任务改回未完成状态并停止后续开发。
- 不允许 tag 指向共享中途状态或未验证提交。
- 不允许移动或删除已存在的任务 tag。
- 不允许批量推迟完成状态和 tag，除非任务明确是历史迁移。
- 不允许只修改代码而不修改受影响文档，或只修改文档而不核对实现证据。
