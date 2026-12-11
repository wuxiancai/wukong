# 文档记录唯一性与任务完成规则

最后更新：2026-12-06 02:23:12（Asia/Shanghai）

## 目标

每类事实只允许一个权威记录位置。任务完成历史不得在多个文档各存一份，否则就会出现状态冲突、重复维护和无法判断遗漏。

## 唯一事实来源

| 文档 | 唯一职责 |
|---|---|
| `AGENTS.md` | 稳定项目规则、完成流程和 tag 强制要求 |
| `docs/TASKS.md` | 任务状态、范围、完成时间、验证证据、PRD 需求映射和 tag |
| `docs/GOAL.md` | 当前阶段、当前授权范围、开放项和唯一指针 |
| `docs/HANDOFF.md` | 恢复入口、启动方式和当前检查点 |
| `docs/TEST-REPORT.md` | 当前可复现测试环境、命令、聚合结果和已知缺口 |
| `docs/WAITING_USER.md` | 当前仍需产品负责人处理的开放条目 |
| `README.md` | 用户当前可用的运行方式和支持能力 |
| PRD | 需求文本、稳定需求编号、验收目标、风险和产品边界 |
| Top 50、M0、80 条规则 | 产品和技术参考基线 |
| `reports/` | 特定验证的原始证据快照，不作为任务状态来源 |

发生冲突时：

- 任务是否完成，只以 `docs/TASKS.md` 为准。
- 当前是否获准开发，只以 `docs/GOAL.md` 为准。
- 产品要求是什么，只以 PRD 的 `FR-*`/`NFR-*` 编号为准。
- 当前还必须等什么，只以 `docs/WAITING_USER.md` 为准。

## 绝对唯一性规则

1. 任务完成历史只能在 `docs/TASKS.md` 保存一次。
2. `GOAL.md` 不得列出逐任务完成结果、完成耗时或重复验证证据。
3. `HANDOFF.md` 不得复制任务历史；只保留恢复所需的当前检查点。
4. `TEST-REPORT.md` 不得为每个已完成任务建立通过记录；只保留当前测试基线。
5. `WAITING_USER.md` 不得保留已完成项；完成后直接删除。
6. PRD 不得写任务状态、commit、tag 或“已完成/未完成”。
7. `reports/` 可以保留历史测量，但必须由 `TASKS.md` 引用，且不得被解释为当前状态。
8. 发现重复记录时，先删除重复副本并改成唯一指针，再继续下一任务。

允许的重复只有短指针、链接和无法避免的标题，不允许复制同一完成事实的完整描述。

## PRD 与 TASKS 比对

PRD 中每个可执行需求必须有稳定编号，例如 `FR-APP-01`、`FR-CTX-03`。

每个任务必须包含：

```text
- PRD 需求：FR-APP-01、FR-APP-05
```

或：

```text
- PRD 需求：无直接对应（原因）
```

覆盖判断规则：

- PRD 编号出现在 `TASKS.md` 且任务为 `PASSED`：该需求已有实现证据。
- PRD 编号出现在 `TASKS.md` 且任务为 `PENDING/IN_PROGRESS/WAITING_USER/BLOCKED/EXCLUDED`：该需求已有任务，但未完成。
- PRD 编号完全没有出现在 `TASKS.md`：该需求尚未建立开发任务，属于覆盖缺口。
- 一个任务可以覆盖多个 PRD 编号；一个 PRD 也可以由多个任务分阶段覆盖。
- “Top 50 编号”和“PRD 编号”是两套不同标识，必须分别记录，不能互相替代。

历史任务在 T54 之前没有回填 `PRD 需求` 字段。回填完成前，只能人工核对，不能宣称已经具备完整自动比对能力；回填任务必须在 `TASKS.md` 中单独登记。

## 任务完成顺序

每个任务严格按照以下顺序完成：

1. 运行任务要求的测试和实际验收，保存真实结果。
2. 在 `docs/TASKS.md` 写入唯一任务记录，包括状态、PRD 需求、范围、完成时间、验证结果、证据和 tag。
3. 只更新 `docs/GOAL.md` 中的当前授权、当前开放项和指针。
4. 只更新 `docs/HANDOFF.md` 中的恢复入口和当前检查点。
5. 只更新 `docs/TEST-REPORT.md` 中的当前测试基线和聚合结果。
6. 从 `docs/WAITING_USER.md` 删除已经完成的等待项。
7. 执行文档唯一性检查和任务要求的定向回归；完整 `make test` 按当前 WAITING_USER 批次稳定点或发布收口执行。
8. 只暂存本任务文件，执行本地 commit。
9. 在当前任务最终 commit 上创建 annotated tag。
10. 验证 tag 指向、任务状态、工作树和 Git 日志。

任一步骤失败，任务都不能视为最终交付。

批次验证补充规则：

- 纯验收或仅文档任务无需每项重跑完整 `make test`，也无需每项重建 final ZIP。
- 验收中发现代码缺陷时，定向失败回归必须在提交前转绿；完整回归可延后到批次稳定点。
- 核心流程、共享状态、安全红线和高影响构建变化必须在提交前跑完整回归。
- final ZIP、全量回归和构建/签名/压缩校验集中执行，并必须对应当前最新代码。

## Tag 规范

任务 tag 格式：

```text
task-tNN-kebab-name
```

- 使用 annotated tag，不使用 lightweight tag。
- tag 必须指向任务最终 commit。
- tag message 包含任务 ID、完成时间和一句验证摘要。
- 已创建的 tag 不得移动、覆盖或删除。
- `mvp-N` 是里程碑 tag，不能替代任务级 tag。

## 文档唯一性检查

每个任务完成前至少检查：

- `docs/TASKS.md` 中是否存在唯一完整任务记录。
- 其他文档是否复制了同一完成历史。
- 新任务是否填写了 `PRD 需求`。
- `docs/WAITING_USER.md` 是否仍包含已完成项。
- `docs/GOAL.md` 是否只保留当前状态和指针。
- `docs/HANDOFF.md` 是否仍可作为恢复入口，但没有历史副本。
- `docs/TEST-REPORT.md` 是否只有当前测试基线和聚合结果。
- PRD 编号与 `TASKS.md` 的映射是否可检索。
- 历史基线是否明确标注，不能冒充当前状态。
- 文档中的 tag 名称与实际 tag 一致。
- 所有链接和任务锚点存在。

辅助检查：

```bash
rg -n "已完成|完成时间|验证结果|Tag：" \
  docs/GOAL.md docs/HANDOFF.md docs/TEST-REPORT.md docs/WAITING_USER.md
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
git diff --check
```

除当前检查点、开放项和用户能力的必要描述外，上述历史关键词不应出现在 `TASKS.md` 之外的完成记录中。

## 回退方式

- 查看任务快照：`git show --stat task-tNN-name`。
- 临时检查：`git switch --detach task-tNN-name`。
- 正式撤销：优先 `git revert task-tNN-name^{commit}`，不重写已发布历史。

回退后必须重新运行验证，并只更新 `TASKS.md` 的唯一状态记录和 `GOAL/WAITING_USER` 的当前状态。

## 禁止事项

- 不允许在多个文档维护同一任务完成历史。
- 不允许任务 commit 后推迟创建 tag。
- 不允许 tag 指向未验证的中途提交。
- 不允许移动、覆盖或删除已有任务 tag。
- 不允许只修改代码不更新 `TASKS.md`。
- 不允许在没有 `PRD 需求` 映射的情况下宣称 PRD/TASKS 覆盖比对已经完成。
