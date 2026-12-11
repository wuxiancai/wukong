# Safe Text Editing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为冻结版 `FR-TXT-03` 实现当前可编辑控件内的安全删除、撤销/重做和重复上次写入。

**Architecture:** Python 纯函数计算目标文本和光标；原生 AX helper 读取文本上下文并生成内容令牌，写回前重新计算令牌，保证焦点或文本变化时不写入。全部文本只在当前进程内存中短暂存在，不进入日志。

**Tech Stack:** Python 3.12、Swift/AppKit Accessibility、现有 `NativePermissionRunner`、pytest、Swift 编译检查。

**Spec:** `docs/superpowers/specs/2026-12-08-safe-text-editing-design.md`

## Global Constraints

- 只在当前前台 App 的标准可编辑 AX 控件内工作；不模拟退格、不注入坐标、不修改剪贴板。
- `SECURE_FIELD`、无焦点、不可读/不可写或上下文变化时必须无副作用失败。
- “全部删除”保持现有 R2 风险与确认流程；其余本切片删除命令保持现有 R1。
- 文本正文不得进入日志、审计、错误消息或测试快照。
- 不改变语音打断、确认超时或 R2/R3 授权判定。
- 每个任务先运行失败测试，再实现，再跑定向测试并提交。

## Review Focus

- 光标位于文档开头、连续标点、空白和换行附近时，不能误删整段或越界。
- 读取后焦点、控件或文本发生变化时，必须拒绝写回而不是改到别的控件。
- 中英文、Emoji 和组合字符必须按 Python Unicode 字符边界删除，不破坏代理对。
- 所有删除与重复写入都必须保持安全输入门禁；不能因 AX 可读就绕过密码框。
- “全部删除”不能绕过 R2 确认，过期确认或被“停”取消后不得写入。

---

### Task 1: 纯文本编辑算法

**Files:**
- Create: `text_editing.py`
- Test: `tests/test_text_editing.py`

**Interfaces:**
- Produces:
  - `TextEditContext(text: str, selection_start: int, selection_length: int, context_token: str)`
  - `TextEditResult(text: str, selection_start: int, selection_length: int)`
  - `delete_sentence(context: TextEditContext) -> TextEditResult`
  - `delete_paragraph(context: TextEditContext) -> TextEditResult`
  - `delete_characters(context: TextEditContext, count: int) -> TextEditResult`
  - `delete_all(context: TextEditContext) -> TextEditResult`

- [ ] **Step 1: 写纯函数失败测试**

测试至少包含：

```python
def test_delete_sentence_uses_previous_sentence_boundary():
    ctx = TextEditContext("第一句。第二句！", 8, 0, "token")
    assert delete_sentence(ctx) == TextEditResult("第一句。", 4, 0)

def test_delete_sentence_at_start_is_noop():
    ctx = TextEditContext("abc", 0, 0, "token")
    assert delete_sentence(ctx) == TextEditResult("abc", 0, 0)

def test_delete_paragraph_keeps_previous_paragraph():
    ctx = TextEditContext("第一段\n第二段", 6, 0, "token")
    assert delete_paragraph(ctx).text == "第一段\n"

def test_delete_characters_never_cross_start():
    ctx = TextEditContext("abc", 2, 0, "token")
    assert delete_characters(ctx, 9) == TextEditResult("c", 0, 0)

def test_delete_all_returns_empty_value():
    ctx = TextEditContext("全部内容", 2, 1, "token")
    assert delete_all(ctx) == TextEditResult("", 0, 0)

def test_selection_is_deleted_before_directional_edit():
    ctx = TextEditContext("abcdef", 1, 3, "token")
    assert delete_sentence(ctx) == TextEditResult("aef", 1, 0)
```

同时覆盖中文标点、英文标点、连续空白、Emoji、越界选区。

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/bin/python -m pytest -q tests/test_text_editing.py`

Expected: 因 `text_editing.py` 或目标函数不存在而失败。

- [ ] **Step 3: 实现纯函数**

使用不可变 dataclass；所有输入先验证范围，非法上下文抛 `ValueError`，不得静默改错位置。

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/bin/python -m pytest -q tests/test_text_editing.py`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add text_editing.py tests/test_text_editing.py
git commit -m "feat: add safe text editing transforms"
```

### Task 2: AX 上下文令牌与原子写回

**Files:**
- Modify: `native/permission_helper.swift`
- Modify: `permissions.py`
- Modify: `scripts/verify_macos_app.sh` or existing helper compile check only if required
- Test: `tests/test_permissions.py`

**Interfaces:**
- Produces helper commands:
  - `ax-text-context [--pid PID]` → `{ok, pid, role, text, selection_start, selection_length, context_token}`
  - `ax-replace-value --context-token TOKEN --selection-start N --selection-length N --stdin [--pid PID]`
  - `ax-text-history --action undo|redo [--pid PID]`
- Error codes:
  - `AX_TEXT_CONTEXT_UNAVAILABLE`
  - `AX_TEXT_CONTEXT_CHANGED`
  - `AX_TEXT_WRITE_FAILED`
  - `MENU_ITEM_NOT_FOUND` / `MENU_ITEM_DISABLED`

- [ ] **Step 1: 写原生命令回归/契约测试**

在 `tests/test_permissions.py` 增加 fake runner 断言和错误映射测试；测试命令参数精确，不启动 GUI：

```python
def test_text_context_passes_optional_pid():
    runner = Mock()
    runner.run.return_value = {"ok": True, "text": "abc", "selection_start": 1,
                               "selection_length": 0, "context_token": "token"}
    result = read_text_context(pid=42, runner=runner)
    runner.run.assert_called_once_with(["ax-text-context", "--pid", "42"])
    assert result.text == "abc"
```

另测上下文令牌、`SECURE_FIELD`、写回失败和 undo/redo 菜单发现失败。

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/bin/python -m pytest -q tests/test_permissions.py -k 'text_context or text_replace or text_history'`

Expected: 新函数不存在，测试失败。

- [ ] **Step 3: 实现 Swift 命令**

令牌由 `PID|role|SHA256(text)|selection_start|selection_length` 计算；写回前重新读取焦点控件并比较令牌，不一致拒绝。撤销/重做通过菜单项的 Cmd+Z/Cmd+Shift+Z 键等价属性查找，避免语言依赖。

- [ ] **Step 4: 编译并运行定向测试**

Run:

```bash
make build-permissions
.venv/bin/python -m pytest -q tests/test_permissions.py -k 'text_context or text_replace or text_history'
```

Expected: helper 构建成功，新增测试 PASS。

- [ ] **Step 5: 提交**

```bash
git add native/permission_helper.swift permissions.py tests/test_permissions.py
git commit -m "feat: add atomic accessibility text editing"
```

### Task 3: 执行层、R2 门禁与重复写入

**Files:**
- Modify: `permissions.py`
- Modify: `main.py`
- Modify: `intent_matcher.py`
- Modify: `tests/test_pipeline.py`
- Modify: `tests/test_intent_matcher.py`

**Interfaces:**
- `permissions.handle_accessibility_command` consumes `text.edit.delete` and `text.edit.undo`.
- `main.SessionState.last_inserted_text: str | None`.
- New intent `text.edit.repeat` with RID `R036`.

- [ ] **Step 1: 写失败测试**

覆盖：

```python
def test_delete_all_requires_r2_confirmation(): ...
def test_delete_sentence_executes_after_voice_confirmation(): ...
def test_text_edit_context_changed_keeps_original_text(): ...
def test_repeat_inserts_last_successful_dictation_only(): ...
def test_unsafe_secure_field_never_calls_replace(): ...
```

并断言 `last_inserted_text` 只在成功 `text.dictate` 后更新，失败不更新。

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/bin/python -m pytest -q tests/test_pipeline.py tests/test_intent_matcher.py -k 'text_edit or delete_all or repeat'`

Expected: 新执行路径失败。

- [ ] **Step 3: 实现最小执行链**

`handle_accessibility_command` 读取上下文、调用 `text_editing`、再原子写回；撤销/重做使用 helper；`main` 成功口头写入后保存原文，重复命令再次写入。

- [ ] **Step 4: 运行定向与完整回归**

Run:

```bash
.venv/bin/python -m pytest -q tests/test_pipeline.py tests/test_intent_matcher.py tests/test_permissions.py tests/test_text_editing.py
make test
```

Expected: 定向与完整回归全部通过。

- [ ] **Step 5: 提交**

```bash
git add permissions.py main.py intent_matcher.py tests/test_pipeline.py tests/test_intent_matcher.py
git commit -m "feat: execute safe voice text edits"
```

### Task 4: TextEdit 现场验收与文档收口

**Files:**
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`
- Modify: `docs/UX.md` if command copy changed

**Interfaces:**
- Consumes completed Task 1–3.
- Produces task evidence and annotated tag.

- [ ] **Step 1: 准备临时文本**

用 Computer Use 在 TextEdit 写入固定测试段：“第一句。第二句。\n\n第二段。”，保存前后截图。

- [ ] **Step 2: 执行真实命令**

依次说：

1. “删掉上一句”
2. “撤销”
3. “重做”
4. “删掉上一段”
5. “删除最后三个字”
6. “重复上一句”

只验证当前 TextEdit 控件；不点击其他 App。

- [ ] **Step 3: 记录结果**

每步记录操作、实际观察、截图引用和时间；任何步骤不支持时保留真实 blocked，不把自动测试当现场通过。

- [ ] **Step 4: 更新唯一台账**

完成时更新 `TASKS.md` 任务证据、`GOAL.md` 当前状态、`HANDOFF.md` 检查点和 `TEST-REPORT.md` 当前基线。

- [ ] **Step 5: 最终验证、提交和 tag**

Run:

```bash
make test
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
git diff --check
```

提交本任务；创建 annotated tag `task-t123-safe-text-editing`；不 push。
