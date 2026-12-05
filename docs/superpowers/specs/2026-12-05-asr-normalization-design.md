# ASR 真实变体统一处理短设计

最后更新：2026-12-05 10:35:05（Asia/Shanghai）

状态：已由产品负责人于 2026-12-05 批准

## 意图与原因

当前音量、朗读和应用打开分别维护零散的同音字别名。真实 ASR 失败每次出现一个新变体，就要回到对应业务代码打补丁，既容易遗漏，也无法防止同一变体进入 LLM 后生成“已完成”的假确认。

目标是建立统一的 ASR 命令归一化层：繁转简、领域词匹配、拼音近似、动作族护栏和真实失败语料库。每次真实失败只进入统一语料库和通用算法，不再把单独 alias 当作最终修复。

## 目标

- 所有本地转写结果先统一使用简体中文。
- 音量、朗读、应用打开共用同一套文本归一化与拼音匹配接口。
- 完整名称或唯一同音候选可以执行；近似匹配只能要求复述，不能静默执行。
- 识别出明显动作族但目标无法确认时，不进入 LLM。
- 所有真实失败保存为可重复运行的语料，真实变体不依赖聊天记忆。
- 在项目规则中禁止“每个功能单独堆 alias”作为最终修复。

## 非目标

- 不承诺 ASR 零错误；语音相同、语义歧义和严重截断无法用规则完全消除。
- 不使用 LLM 作为电脑操作的兜底分类器。
- 不自动执行低置信候选、不自动补全用户未说出的 App 或动作。
- 不改变现有音量、应用打开和朗读的权限与风险边界。
- 不引入云端 ASR、向量数据库或大型模型。

## 方案比较

### A. 统一手工变体表

所有词表集中到一处，但新同音字仍需手工维护。风险较低，但不能系统利用拼音关系。

### B. 简体转换 + 拼音近似 + 统一语料库

使用 `zhconv` 统一繁简，使用 `pypinyin` 将候选转换为无声调拼音，再以标准库字符串相似度排序。完整匹配和唯一同音匹配可执行；近似匹配要求复述；动作族疑似命中时不进入 LLM。

### C. LLM 兜底分类

无需新增依赖，但需要联网、增加延迟和成本，并可能把低置信语音误判成可执行动作，不采用。

## 已选方案

产品负责人选择 B。

## 依赖

经产品负责人同意，新增两个纯 Python 依赖并固定版本：

```text
pypinyin==0.55.0
zhconv==1.4.3
```

用途：

- `zhconv`：仅做本地繁转简。
- `pypinyin`：仅做本地无声调拼音转换。

两者不联网、不读取项目外数据，不发送语音或剪贴板正文。

## 模块边界

新增 `asr_normalize.py`，负责通用文本处理，不包含具体 App 打开或音量执行：

```python
@dataclass(frozen=True)
class PhoneticMatch:
    candidate: str
    score: float
    exact_pinyin: bool

@dataclass(frozen=True)
class CanonicalMatch:
    candidate: str | None
    confidence: str
```

首批接口：

```python
normalize_asr_text(text: str) -> str
phonetic_key(text: str) -> str
rank_phonetic_matches(text: str, candidates: Sequence[str]) -> list[PhoneticMatch]
canonicalize_unique(text: str, candidates: Sequence[str]) -> CanonicalMatch
build_asr_prompt_hints() -> str
```

`confidence` 固定为：

```text
exact
high
low
none
```

## 匹配规则

1. `normalize_asr_text()` 执行 NFKC、去首尾空白、繁转简和空白规范化。
2. 完整文本命中候选：`exact`。
3. 无声调拼音完全相同，候选唯一且领先第二名：`high`，允许执行 R0/R1 动作；该分支允许汉字不同，不要求字符相似度达到近似阈值。
4. 拼音或字符相似度高但非完全相同：`low`，只允许要求用户复述，不执行。
5. 无候选或最高两个候选差距不足：`none`，不执行。
6. 拼音与字符相似度使用 Python 标准库 `difflib.SequenceMatcher`；不新增模糊检索库。

首批阈值：

```text
近似拼音相似度 >= 0.86
近似字符相似度 >= 0.45
最高与第二候选分差 >= 0.08
```

完全同音分支使用拼音 key 相等判定，不经过近似阈值。阈值作为单一模块常量；真实语料证明不合适时统一调整，不在业务模块另设阈值。

## 业务接入

### 转写

`transcribe_audio()` 读取 whisper 文本后调用 `normalize_asr_text()`，所有路由统一得到简体、规范化文本。

### App 打开

- 保留 Spotlight 精确名称查询。
- 精确查询无结果时，从已安装 App 目录读取候选名称，做拼音匹配。
- 唯一 `high` 候选才允许交给现有 `/usr/bin/open <path>`。
- `low` 返回“你是要打开 <候选> 吗？请再说一次完整命令”，不调用 `open` 或 LLM。
- 删除业务代码中的“中端”专用 alias。

### 朗读

- 朗读候选统一为完整命令短语，例如“朗读剪贴板内容”“读一下上一条回复”“全读”“不读”。
- 繁体和同音变体通过同一 canonicalizer 匹配。
- `high` 候选沿用现有剪贴板/上一条回复逻辑。
- `low` 要求复述，不读取剪贴板。

### 音量

- “应量”等近似词不能升级为自动执行。
- 动作和数值完整、目标为 `high`/`low` 时仍要求复述；现有疑似音量护栏保留。
- 目的是避免 LLM 假确认，同时不因模糊匹配盲目改系统状态。

## 真实变体语料库

新增 `tests/fixtures/asr_variants.jsonl`。首批必须包含：

```json
{"raw":"请把应量调到30%","family":"volume.set","expected":"clarify","candidate":"音量","confidence":"low"}
{"raw":"朗读简帖版内容","family":"text.read_aloud","expected":"execute","candidate":"朗读剪贴板内容","confidence":"high"}
{"raw":"朗讀簡帖板上的內容","family":"text.read_aloud","expected":"execute","candidate":"朗读剪贴板内容","confidence":"high"}
{"raw":"打开一个中端","family":"app.open","expected":"execute","candidate":"Terminal","confidence":"high"}
{"raw":"开一个中端","family":"app.open","expected":"execute","candidate":"Terminal","confidence":"high"}
{"raw":"帮我写：打开 Safari 然后搜索天气","family":"none","expected":"ignore","candidate":null,"confidence":"none"}
```

规则：

- 每条真实 ASR 失败都必须追加到该文件。
- Bug 修复至少引用一条 corpus 记录建立 RED。
- 不允许只改单个业务 alias 而让 corpus 继续失败。

## 动作族护栏

新增一个受限的 `classify_command_family(text)`：

- `app.open`：完整命中打开类动词或高置信同音动词。
- `text.read_aloud`：完整命中朗读类动词或高置信同音动词。
- `volume.set`：包含音量目标或数值设置结构。

若 family 非空但 canonical 目标为 `low/none`，返回统一澄清提示，不进入 LLM：

```text
我没听清这条电脑指令，请再说一次完整名称
```

不把普通问句、教程、否定句和口述内容识别为动作族。

## Prompt 与词汇

`build_asr_prompt_hints()` 从统一命令候选生成 whisper 初始提示，不再在 `main.py` 手工维护朗读/应用词汇。首批包含：

- 朗读：剪贴板、上一条回复、全读、不读。
- App：终端、Terminal、Safari。
- 音量：音量、静音。

应用精确名称仍由本地已安装目录和 Spotlight 决定，不在 prompt 中写入全部 App。

## 项目硬规则

在项目 `AGENTS.md` 增加：

1. 真实 ASR 失败必须先进入统一 corpus。
2. 禁止把单个业务 alias 当作最终修复。
3. 动作族命中但目标不确定时，不得回退 LLM。
4. 模糊匹配只能执行唯一高置信同音候选；近似候选必须要求复述。
5. 修改 ASR 规则必须运行完整 corpus 与项目固定回归。

## 性能与隐私

- 简体转换、拼音和相似度均在本地内存完成。
- 目标单次归一化 P95 小于 50 ms；App 目录允许进程内缓存。
- 语料只保存合成或已脱敏转写，不保存用户音频、剪贴板正文、API Key 或账号数据。

## 验收

- 依赖安装后，existing 96 项回归全部通过。
- 六条首批 corpus 全部按 expectation 路由。
- “应量”不会执行音量，只要求复述。
- “简帖版/簡帖板”统一命中剪贴板，不打印正文。
- “中端/开一个”由通用拼音候选命中 Terminal；业务代码不存在“中端”专用 alias。
- 普通对话、教程、否定句和口述负例不触发动作族澄清。
- 真实 Terminal 应用打开验收通过。
