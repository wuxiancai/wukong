# ASR 真实变体统一处理 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建立统一 ASR 归一化、拼音候选、动作族澄清和真实变体 corpus，让新增变体通过通用机制处理，而不是在音量、朗读、App 打开中分别堆 alias。

**Architecture:** 新增 `asr_normalize.py` 负责繁转简、拼音、候选排名和命令族识别。`main.py` 在 whisper 输出后统一简化；`fastpath.py` 与朗读命令使用 canonicalizer，业务模块只保留具体执行逻辑。真实失败统一进入 `tests/fixtures/asr_variants.jsonl`。

**Tech Stack:** Python 3.12、`pytest`、`zhconv==1.4.3`、`pypinyin==0.55.0`、标准库 `difflib.SequenceMatcher`。

**Spec:** `docs/superpowers/specs/2026-12-05-asr-normalization-design.md`

**Approval:** 产品负责人于 2026-12-05 批准计划，选择 Subagent-driven 执行。

## Global Constraints

- 所有转写结果统一繁转简；不得上传音频、转写、剪贴板正文或 App 目录。
- 完整匹配和唯一完全同音候选可执行；近似候选只能要求复述。
- 动作族疑似命中但目标不确定时，不得进入 LLM。
- 真实 ASR 失败必须进入统一 corpus；禁止单功能 alias 作为最终修复。
- 不改变音量、应用打开和朗读的权限、隐私和风险边界。
- 依赖固定为 `pypinyin==0.55.0`、`zhconv==1.4.3`。
- 真实验收重新打开 Terminal；只使用已授权的测试 App。

## Review Focus

- “中端市场”“朗读困难”等普通语义被误判为电脑动作：动作族必须要求命令边界，不能只凭词频。
- 同音候选同时命中多个 App/命令：不得静默选择，必须澄清。
- “应量调到30%”被近似匹配后直接改音量：必须保持 `low` 并要求复述。
- 繁体转换改变普通聊天含义：统一转换只做字形转换，不做同义改写。
- 全部已安装 App 导致每次命令都慢：App 目录必须进程内缓存，精确查询优先。

---

### Task 1: 建立统一 ASR 归一化与真实变体 corpus

**Files:**
- Modify: `requirements.txt`
- Create: `asr_normalize.py`
- Create: `tests/test_asr_normalize.py`
- Create: `tests/fixtures/asr_variants.jsonl`

**Interfaces:**
- Consumes: Python 3.12、`pypinyin==0.55.0`、`zhconv==1.4.3`
- Produces:
  - `normalize_asr_text(text: str) -> str`
  - `phonetic_key(text: str) -> str`
  - `PhoneticMatch`
  - `CanonicalMatch`
  - `rank_phonetic_matches(text: str, candidates: Sequence[str]) -> list[PhoneticMatch]`
  - `canonicalize_unique(text: str, candidates: Sequence[str]) -> CanonicalMatch`
  - `find_best_match(text: str, candidates: Sequence[str]) -> CanonicalMatch`
  - `classify_command_family(text: str) -> str | None`
  - `build_asr_prompt_hints() -> str`

**Contracts:**

```python
@dataclass(frozen=True)
class PhoneticMatch:
    candidate: str
    pinyin_score: float
    char_score: float
    score: float
    exact_pinyin: bool

@dataclass(frozen=True)
class CanonicalMatch:
    candidate: str | None
    confidence: str  # exact | high | low | none
```

近似阈值：

```python
PINYIN_THRESHOLD = 0.86
CHAR_THRESHOLD = 0.45
MARGIN_THRESHOLD = 0.08
```

- [ ] **Step 1: Add and install approved dependencies**

Append to `requirements.txt`:

```text
pypinyin==0.55.0
zhconv==1.4.3
```

Run:

```bash
source .venv/bin/activate
python -m pip install pypinyin==0.55.0 zhconv==1.4.3
```

Expected: both packages install successfully for Python 3.12.

- [ ] **Step 2: Write failing normalization and ranking tests**

`tests/test_asr_normalize.py` must assert:

```python
normalize_asr_text("朗讀簡帖板上的內容") == "朗读简帖板上的内容"
canonicalize_unique("中端", ["终端", "Terminal"]).confidence == "high"
canonicalize_unique("简帖版", ["剪贴板"]).confidence == "high"
canonicalize_unique("应量", ["音量"]).confidence == "low"
find_best_match("请把应量调到30%", ["音量"]).candidate == "音量"
classify_command_family("打开一个终端") == "app.open"
classify_command_family("朗读简帖版内容") == "text.read_aloud"
classify_command_family("应量调到30%") == "volume.set"
classify_command_family("中端市场分析") is None
classify_command_family("朗读困难怎么办") is None
```

- [ ] **Step 3: Run core tests to verify RED**

Run:

```bash
python -m pytest tests/test_asr_normalize.py -q
```

Expected: FAIL because `asr_normalize.py` does not exist.

- [ ] **Step 4: Implement normalization and exact-phonetic matching**

Implement `normalize_asr_text()` with NFKC, `zhconv.convert(..., "zh-cn")`, whitespace collapse and trailing punctuation cleanup.

Implement `phonetic_key()` with `pypinyin.lazy_pinyin(..., style=Style.NORMAL, errors=lambda chars: [char.lower() for char in chars])`, then join keys without spaces/punctuation.

Implement `rank_phonetic_matches()` with:

- exact text equality → score `1.0`;
- exact pinyin key equality → score `0.98`, `exact_pinyin=True`;
- otherwise use `SequenceMatcher` on pinyin and characters;
- sort by score descending, then candidate text for deterministic ties.

- [ ] **Step 5: Implement confidence and substring matching**

`canonicalize_unique()`:

- exact candidate → `exact`;
- one exact-pinyin candidate with margin ≥ `0.08` → `high`;
- one approximate candidate meeting `0.86/0.45` and margin → `low`;
- otherwise `none`.

`find_best_match()` compares candidates with text windows of candidate length ±1 and returns the best canonicalized result. It is used for a marker embedded inside a longer sentence.

- [ ] **Step 6: Implement restricted command-family detection**

Recognize only command-shaped input:

- `app.open`: full-string opening verb/object structure;
- `text.read_aloud`: full-string or leading read-aloud verb plus explicit target;
- `volume.set`: explicit numeric/relative volume structure.

Do not classify tutorials, questions containing “怎么/如何/为什么”, negated instructions, or ordinary mentions such as “中端市场”“朗读困难”.

- [ ] **Step 7: Implement central prompt hints**

`build_asr_prompt_hints()` returns:

```text
以下是普通话的简体中文句子。用户可能会说：
朗读剪贴板内容、读一下上一条回复、全读、不读、开个终端、打开 Terminal、Safari、音量、静音。
```

- [ ] **Step 8: Add the initial real-variant corpus**

Create `tests/fixtures/asr_variants.jsonl` with the six records from the design. Add a test that loads every JSONL line and asserts:

- `family` matches `classify_command_family(raw)`;
- expected canonical candidate is returned when specified;
- `confidence` equals the canonicalizer result: exact/high/low/none as specified.

- [ ] **Step 9: Run core tests and full regression**

```bash
python -m pytest tests/test_asr_normalize.py -q
python -m pytest -q
python -m py_compile asr_normalize.py
git diff --check
```

Expected: all pass; corpus tests expose no missing entry.

- [ ] **Step 10: Commit core module**

```bash
git add requirements.txt asr_normalize.py tests/test_asr_normalize.py tests/fixtures/asr_variants.jsonl
git commit -m "feat: 增加 ASR 归一化核心"
```

### Task 2: 接入转写、App 打开、朗读与音量

**Files:**
- Modify: `main.py`
- Modify: `fastpath.py`
- Modify: `tests/test_transcription.py`
- Modify: `tests/test_fastpath.py`
- Modify: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: Task 1 `asr_normalize.py` APIs.
- Produces: all existing command handlers consume unified normalization and return clarification instead of LLM fallback for low-confidence command families.

**App interfaces:**

```python
@dataclass(frozen=True)
class InstalledApp:
    name: str
    path: Path

list_installed_apps(*, mdfind_command: Path = MDFIND) -> tuple[InstalledApp, ...]
```

- [ ] **Step 1: Write failing transcription and prompt tests**

Assert:

- `transcribe_audio()` returns simplified output for traditional whisper text.
- `main` transcription command contains `build_asr_prompt_hints()`, not a local vocabulary constant.
- `-nt` remains present.

- [ ] **Step 2: Integrate global simplification and central prompt**

After reading whisper text, call `normalize_asr_text()`. Replace `WHISPER_INITIAL_PROMPT` with `build_asr_prompt_hints()`.

- [ ] **Step 3: Write failing app phonetic integration tests**

Assert:

- `parse_app_open_target("打开中端") == "中端"` and contains no business-level “中端→Terminal” alias.
- Installed candidate mapping includes exact alias keys and installed App names.
- `中端` returns a unique `high` match to the candidate key `终端`, mapping to Terminal path.
- Multiple high candidates produce ambiguity and do not call `open`.
- `low` candidate returns “你是要打开 X 吗？请再说一次完整应用名” without open.
- Exact Spotlight match remains first and does not scan all Apps.

- [ ] **Step 4: Implement cached installed-app catalog and phonetic fallback**

Use a process-local cache for one broad Spotlight application query. Build candidates from:

```text
installed .app file basenames + exact alias keys
```

Map alias candidate keys through `APP_ALIASES`; remove the bespoke `"中端"` alias. Only `high` with one path calls `open_app_path()`.

- [ ] **Step 5: Write failing read-aloud canonicalization tests**

Candidates:

```text
朗读剪贴板内容
读一下上一条回复
全读
不读
```

Assert exact/traditional/same-pinyin variants map through `canonicalize_unique()`. Low confidence does not read clipboard. Remove local `normalize_read_aloud_phrase` translation table.

- [ ] **Step 6: Write failing volume/family guard tests**

Assert:

- exact volume commands still execute.
- “应量调到30%” yields `volume.set` family but `low` marker confidence, so it asks to repeat and does not execute.
- ordinary chat/tutorial/negative cases are not classified.
- command family detected with no handler result produces:

```text
我没听清这条电脑指令，请再说一次完整名称
```

and does not call LLM.

- [ ] **Step 7: Integrate handlers and common fallback**

Update `normalize_text()`, `handle_app_open()`, `handle_read_aloud_command()` and `is_probable_volume_command()` to use Task 1. In `run_voice_turn()`, after all fast-path handlers and probable-volume guard, if `classify_command_family()` is non-null, speak the common clarification and return.

- [ ] **Step 8: Run corpus, focused routes and full regression**

```bash
python -m pytest tests/test_asr_normalize.py tests/test_fastpath.py tests/test_pipeline.py tests/test_transcription.py -q
python -m pytest -q
python -m py_compile asr_normalize.py fastpath.py main.py
git diff --check
```

Expected: all corpus entries and prior 96 tests pass.

- [ ] **Step 9: Run real whisper variant probes**

Generate non-sensitive audio for at least:

```text
开个终端
朗读剪贴板内容
音量调到30%
```

Run through `transcribe_audio()` and assert the unified normalizer maps:

```text
中端 → Terminal candidate
简帖版 → 剪贴板 candidate
应量 → low-confidence 音量 marker (clarify, no execution)
```

- [ ] **Step 10: Commit integration**

```bash
git add main.py fastpath.py tests/test_transcription.py tests/test_fastpath.py tests/test_pipeline.py
git commit -m "feat: 接入 ASR 统一归一化"
```

### Task 3: 固化规则、文档与真实验收

**Files:**
- Modify: `AGENTS.md`
- Modify: `docs/superpowers/specs/2026-12-05-asr-normalization-design.md`
- Modify: `docs/superpowers/plans/2026-12-05-asr-normalization.md`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`
- Modify: `docs/LESSONS.md`
- Modify: `docs/WAITING_USER.md`

**Interfaces:**
- Consumes: Task 1–2 implementation and corpus evidence.
- Produces: project hard rule, T31 `PASSED` evidence and `task-t31-asr-normalization` annotated tag.

- [ ] **Step 1: Add the project hard rule**

Add to `AGENTS.md`:

1. 真实 ASR 失败必须先进入统一 corpus。
2. 禁止把单个业务 alias 当作最终修复。
3. 动作族命中但目标不确定时，不得回退 LLM。
4. 模糊匹配只能执行唯一高置信同音候选；近似候选必须要求复述。
5. 修改 ASR 规则必须运行完整 corpus 与固定回归。

- [ ] **Step 2: Verify completed-state documentation**

Mark T31 `PASSED` only after:

- dependencies are installed and importable;
- corpus and full regression pass;
- real whisper probes pass;
- T30 Terminal GUI acceptance is re-run and passes;
- no bespoke “中端/简帖版/应量” alias remains in business handlers.

- [ ] **Step 3: Run final verification**

```bash
source .venv/bin/activate
python -m pytest -q
python -m py_compile asr_normalize.py fastpath.py main.py
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
git diff --check
```

Expected: full regression and corpus pass; state check and diff check are clean.

- [ ] **Step 4: Commit docs and create tag**

```bash
git add AGENTS.md docs
git commit -m "docs: 完成 ASR 统一归一化验收"
git tag -a task-t31-asr-normalization -m "T31 ASR 真实变体统一处理完成 <实际时间>；corpus、回归与真实验收通过" HEAD
git show --no-patch --format=fuller task-t31-asr-normalization
git status --short --branch
```
