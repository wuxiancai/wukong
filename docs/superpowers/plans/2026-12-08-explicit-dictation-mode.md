# 显式口述模式 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现显式口述模式、正文直写和现有标点/编辑口令闭环。

**Architecture:** `SessionState` 增加 `dictation_mode`；口述模式中的转写以原始文本调用现有 `match_intent(..., {"mode":"dictate"})`，再由 T123 的安全 AX 写入链执行。模式控制词和已有编辑口令仍走现有意图规则，不新增权限或协议。

**Tech Stack:** Python 3.12、pytest/unittest、现有 Whisper/意图匹配/AX helper、Swift HUD/App。

**Spec:** `docs/superpowers/specs/2026-12-08-explicit-dictation-mode-design.md`

## Global Constraints

- 不实现 T57 的按住说话、唤醒词或五态状态机。
- 不改变 R2/R3 判定、确认窗口、T123 的 AX 安全写回或剪贴板行为。
- 口述正文不得进入日志、历史或审计。
- 口述模式内控制词必须与普通正文明确分流；无法识别的控制词按正文处理。
- 所有新行为先写失败测试，再实现；每个任务结束后提交。

## Review Focus

- 正文包含“打开”“删除”“朗读”等命令词时，模式内仍必须作为正文写入，不能误触发系统操作。
- “删掉上一句”和“全部删除”必须作为控制命令，不能写入正文。
- 退出、停止和标点词不能产生意外文本。
- 进入/退出模式不能访问当前 App 或要求新的权限。
- 密码框或上下文变化时不得写入，且不能把失败伪装成成功。

---

### Task 1: 模式状态与正文/控制分流

**Files:**
- Modify: `main.py`
- Modify: `tests/test_pipeline.py`
- Modify: `tests/test_intent_matcher.py`

**Interfaces:**
- Consumes: `main.SessionState`, `intent_matcher.match_intent(text, context)`, `permissions.handle_accessibility_command(...)`.
- Produces: `SessionState.dictation_mode: bool`; mode-entry/exit routing through existing `text.dictate` slots `mode=on|off`.

- [ ] **Step 1: 写失败测试**

新增并运行：

```python
def test_dictation_mode_starts_without_writing_text(): ...
def test_dictation_mode_writes_raw_transcript_without_llm_or_alias(): ...
def test_dictation_mode_punctuation_uses_existing_r038_mapping(): ...
def test_dictation_mode_delete_command_does_not_become_text(): ...
def test_dictation_mode_exit_restores_command_routing(): ...
```

Run: `.venv/bin/python -m pytest -q tests/test_pipeline.py tests/test_intent_matcher.py -k 'dictation_mode'`

Expected: failures show `SessionState` has no mode or main does not route dictated text.

- [ ] **Step 2: Implement mode state and routing**

Add `dictation_mode: bool = False` to `SessionState`. While enabled, use raw `transcript` rather than ASR command correction/alias and pass `{"mode": "dictate"}` to `match_intent`. Handle `text.dictate` `mode=on|off` before ordinary command handlers. Extend `_is_dictation_control` so existing deletion, undo/redo, repeat and punctuation commands are not treated as body text.

- [ ] **Step 3: Run focused tests**

Run: `.venv/bin/python -m pytest -q tests/test_pipeline.py tests/test_intent_matcher.py -k 'dictation_mode or dictate'`

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add main.py tests/test_pipeline.py tests/test_intent_matcher.py
git commit -m "feat: add explicit dictation mode"
```

### Task 2: TextEdit acceptance and documentation closeout

**Files:**
- Create: `docs/acceptance-prompts/T124-dictation-mode.md`
- Modify: `docs/TASKS.md`, `docs/GOAL.md`, `docs/HANDOFF.md`, `docs/TEST-REPORT.md`, `docs/prd_v1.0.md`, `docs/PRD-TRACEABILITY.md`

**Interfaces:**
- Consumes: Task 1 mode and existing T123 AX writeback.
- Produces: T124 evidence, task status, accepted tag `task-t124-explicit-dictation-mode`.

- [ ] **Step 1: Run real TextEdit/Computer Use acceptance**

Prepare a blank TextEdit document. Verify enter mode, write a plain sentence, write “逗号”, write “句号”, write “换行”, use “删掉上一句” or “全部删除” only if the displayed result is unambiguous, then exit mode. Capture the before/after screenshots and one owner-voice confirmation.

- [ ] **Step 2: Record evidence**

Save observation, prompt response, screenshots and timestamps under `evidence/T124/`. Do not record dictated body text in audit/log files.

- [ ] **Step 3: Update the unique task ledger and current pointers**

Write the T124 record only in `docs/TASKS.md`; refresh `GOAL`, `HANDOFF`, `TEST-REPORT`, `prd_v1.0` and `PRD-TRACEABILITY` without duplicating task history.

- [ ] **Step 4: Run final checks**

```bash
make test
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
git diff --check
```

Expected: Python tests pass, Swift tests pass, documentation check exits 0, and patch check is clean.

- [ ] **Step 5: Commit and create annotated tag**

```bash
git add main.py tests/test_pipeline.py tests/test_intent_matcher.py docs evidence
git commit -m "docs: complete T124 explicit dictation acceptance"
git tag -a task-t124-explicit-dictation-mode -m "T124 explicit dictation mode completed"
```
