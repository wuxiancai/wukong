# 朗读剪贴板与上一条回复 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在不读取选中文本、不引入 Accessibility/TCC 的前提下，安全朗读剪贴板文本或上一条助手回复；超过 500 字时先确认。

**Architecture:** 继续使用单文件 `main.py`。在 `SessionState` 中只暂存等待确认的剪贴板正文；新增强制返回安全显示信息与待朗读正文的 `ReadAloudResult`，由 `run_voice_turn()` 统一打印状态并调用现有 `speak_text()`。剪贴板正文不进入 `respond()`、`last_reply`、LLM、文件或日志。

**Tech Stack:** Python 3.12、`pytest`、macOS `/usr/bin/pbpaste`、现有 `/usr/bin/say`。

**Spec:** `docs/superpowers/specs/2026-12-05-read-aloud-design.md`

**Approval:** 产品负责人于 2026-12-05 批准计划，选择 Native 执行。

**Status:** Task 1 完成并提交为 `ef94959`；Task 2 真实验收依次发现中文 ASR 漂移和提示词回显，已完成提示词、`-nt` 与命令变体修复；等待重新进行真实听感验收。

## Global Constraints

- 只接受明确来源：“剪贴板”和“上一条回复”；不得猜测“这段”“选中的”或窗口内容。
- 剪贴板正文不得打印到终端、写入文件、写入日志、传给 LLM 或保存到 `last_reply`。
- 剪贴板不超过 500 个 Python 字符时直接朗读；超过 500 字时必须等待“全读”或“不读”。
- 待确认文字在朗读、取消、退出或收到其他命令后立即从内存清空。
- 静音模式下不得读取或暂停保存剪贴板正文，只提示先“恢复朗读”。
- 不新增第三方依赖，不实现 barge-in、停播或语速调整。
- 每个行为先写测试、观察预期 RED，再写最小实现并观察 GREEN。

## Review Focus

- 剪贴板正文泄漏到 stdout、异常、`last_reply` 或 LLM 请求：终端只能看到字数和状态。
- 待确认长文本在用户说了其他命令后仍被读出：任何非“全读/不读”输入先清空旧内容。
- 静音模式仍读取剪贴板：静音时必须先于 `pbpaste` 调用返回提示。
- 空剪贴板、图片/文件剪贴板或 `pbpaste` 失败导致程序退出：应给出中文提示并继续会话。
- “读一下上一条回复”被误当作选中文本或重新执行上一条动作：只能重播 `state.last_reply`。

---

### Task 1: 实现剪贴板朗读、长文本确认和上一回复重播

**Files:**
- Modify: `main.py`
- Modify: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `SessionState.silent_mode: bool`、`SessionState.last_reply: str | None`、`speak_text(text: str, *, say_command: Path = SAY_COMMAND, voice: str = SAY_VOICE) -> None`
- Produces: `PBPASTE_COMMAND: Path`、`LONG_READ_THRESHOLD: int`、`ReadAloudResult`、`read_clipboard_text(*, pbpaste_command: Path = PBPASTE_COMMAND) -> str`、`handle_read_aloud_command(text: str, state: SessionState) -> ReadAloudResult`

**Result contract:**

```python
@dataclass(frozen=True)
class ReadAloudResult:
    handled: bool
    message: str | None = None
    speech_text: str | None = None
```

`message` 只允许包含状态、字数、确认问题或上一条助手回复；`speech_text` 可以是剪贴板正文，但 `run_voice_turn()` 不得打印它。

- [x] **Step 1: Write failing tests for short clipboard, privacy and previous reply**

Add tests with these exact assertions:

```python
def test_short_clipboard_read_is_spoken_without_exposing_body():
    # transcribe: "朗读剪贴板内容"
    # read_clipboard_text -> "这是剪贴板测试正文"
    # speak receives "这是剪贴板测试正文"
    # chat_completion is not called
    # stdout contains "剪贴板共 9 个字符"
    # stdout does not contain "这是剪贴板测试正文"

def test_previous_reply_read_replays_without_llm():
    # state.last_reply = "上一条助手回复"
    # transcribe: "读一下上一条回复"
    # speak receives "上一条助手回复"
    # chat_completion is not called
```

- [x] **Step 2: Run focused tests to verify RED**

Run:

```bash
source .venv/bin/activate
python -m pytest tests/test_pipeline.py -k "short_clipboard or previous_reply_read" -q
```

Expected: FAIL because the read-aloud handler does not exist and the commands currently enter LLM.

- [x] **Step 3: Add `ReadAloudResult`, `PBPASTE_COMMAND`, `LONG_READ_THRESHOLD` and `SessionState.pending_read_text`**

Implement `read_clipboard_text()` with:

```python
subprocess.run(
    [str(pbpaste_command)],
    capture_output=True,
    text=True,
    check=False,
)
```

Return `stdout.strip()`. On process failure or `OSError`, raise only `RuntimeError("读取剪贴板失败")`; do not include clipboard contents.

- [x] **Step 4: Implement explicit command normalization and short/previous routing**

Accept explicit variants:

```text
朗读剪贴板内容
朗读剪贴板
读一下剪贴板
念一下剪贴板
读一下上一条回复
朗读上一条回复
读一下刚才的回复
```

`run_voice_turn()` must call this handler after clearing pending state semantics and before `handle_session_command()` and all other fast paths. Print only `ReadAloudResult.message`, then call `speak_text(result.speech_text)` when present and not silent.

- [x] **Step 5: Run the two focused tests to verify GREEN**

Run the same focused command.

Expected: `2 passed`.

- [x] **Step 6: Write failing tests for long-text confirmation, cancel and stale-state clearing**

Add tests with these exact assertions:

```python
def test_long_clipboard_waits_for_full_read_confirmation():
    # clipboard length = 501
    # first command does not call speak with body
    # next transcript "全读" speaks body once
    # pending_read_text becomes None

def test_cancel_discards_pending_clipboard():
    # after long prompt, "不读" does not speak body
    # says "已取消朗读" and pending_read_text becomes None

def test_unrelated_command_discards_pending_clipboard():
    # after long prompt, "现在几点" never speaks old clipboard
    # pending_read_text becomes None before status routing
```

- [x] **Step 7: Run long-text tests to verify RED**

Run:

```bash
python -m pytest tests/test_pipeline.py -k "long_clipboard or cancel_discards or unrelated_command" -q
```

Expected: FAIL because confirmation state is not implemented.

- [x] **Step 8: Implement long-text confirmation**

When `len(text) > LONG_READ_THRESHOLD`, save the text in `state.pending_read_text`, return a message containing the exact character count and `内容较长，要全读吗？`, and do not include the body in `speech_text`.

At the start of every read-aloud handling call:

- `全读` with pending text returns a result whose `speech_text` is the pending body, then clears pending state.
- `不读` returns `已取消朗读`, speaks that message, then clears pending state.
- Any other input clears pending state before normal routing.

- [x] **Step 9: Run long-text tests and full regression**

Run:

```bash
python -m pytest tests/test_pipeline.py -k "long_clipboard or cancel_discards or unrelated_command" -q
python -m pytest -q
```

Expected: focused tests pass and the full suite has no failures.

- [x] **Step 10: Write failing edge-case tests for silent mode, empty clipboard, read failure and no previous reply**

Add tests with these exact assertions:

```python
def test_silent_mode_does_not_read_clipboard():
    # state.silent_mode = True
    # read_clipboard_text is not called
    # output asks to restore speech first

def test_empty_clipboard_returns_text_only():
    # read_clipboard_text -> " \n"
    # speak receives "剪贴板没有可朗读的文本"
    # no LLM request

def test_clipboard_read_failure_does_not_end_session():
    # read_clipboard_text raises RuntimeError("读取剪贴板失败")
    # speak receives "读取剪贴板失败，请稍后重试"
    # run_voice_turn returns True

def test_previous_reply_read_without_history_returns_clear_message():
    # state.last_reply is None
    # speak receives "还没有可朗读的上一条回复"
```

- [x] **Step 11: Run edge-case tests to verify RED**

Run:

```bash
python -m pytest tests/test_pipeline.py -k "silent_mode_does_not_read or empty_clipboard or clipboard_read_failure or previous_reply_read_without" -q
```

Expected: FAIL for the missing branches.

- [x] **Step 12: Implement the four edge branches and `pbpaste` command test**

Add a unit test asserting `read_clipboard_text()` invokes exactly:

```python
["/usr/bin/pbpaste"]
```

and returns stripped stdout. A non-zero return code must raise `RuntimeError("读取剪贴板失败")`. Implement the branches named by the failed tests without changing unrelated routing.

- [x] **Step 13: Run focused tests, full regression, syntax and diff checks**

Run:

```bash
python -m pytest tests/test_pipeline.py -q
python -m pytest -q
python -m py_compile main.py
git diff --check
```

Expected: all pass; no clipboard text appears in test output; no formatting errors.

- [x] **Step 14: Commit the implementation**

```bash
git add main.py tests/test_pipeline.py
git commit -m "feat: 增加剪贴板朗读"
```

### Task 2: 真实验收、文档与任务交付

**Files:**
- Modify: `docs/superpowers/specs/2026-12-05-read-aloud-design.md`
- Modify: `docs/superpowers/plans/2026-12-05-read-aloud.md`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`
- Modify: `docs/WAITING_USER.md`
- Modify: `docs/SAFE-FEATURE-BACKLOG.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: Task 1 implementation and automated evidence.
- Produces: T29 `PASSED` evidence, updated current capability docs and `task-t29-read-aloud` annotated tag.

- [ ] **Step 1: Run the real short-text acceptance**

Product owner copies a non-sensitive short text, runs `python main.py`, says “朗读剪贴板内容”，and confirms the spoken text matches while the terminal does not print the body.

- [ ] **Step 2: Run the real long-text acceptance**

Product owner copies a non-sensitive text longer than 500 characters, verifies no immediate read, then tests “不读” and “全读”.

- [ ] **Step 3: Record actual acceptance evidence**

Update `docs/TEST-REPORT.md` with the exact command, environment, observed result categories and any missing evidence. Do not copy the clipboard body into the report.

- [ ] **Step 4: Update task and current-state documents**

Mark T29 `PASSED` with actual time, result, evidence and tag. Update `GOAL.md`, `HANDOFF.md`, `README.md`, `WAITING_USER.md` and `SAFE-FEATURE-BACKLOG.md` to describe the safe subset only.

- [ ] **Step 5: Run final verification**

```bash
source .venv/bin/activate
python -m pytest -q
python -m py_compile main.py
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
git diff --check
```

Expected: full regression passes, state check has no output and diff check has no errors.

- [ ] **Step 6: Commit documents and create annotated tag**

```bash
git add README.md docs
git commit -m "docs: 完成剪贴板朗读验收"
git tag -a task-t29-read-aloud -m "T29 剪贴板朗读完成 <实际时间>；自动回归与真实听感验收通过" HEAD
git show --no-patch --format=fuller task-t29-read-aloud
git status --short --branch
```
