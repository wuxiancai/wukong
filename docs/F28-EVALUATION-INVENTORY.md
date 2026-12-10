# F-28 · 已有评测材料清点与准入建议

本页记录当前可复用材料，未冻结正式版本、规模或门槛。源码基线 `67260db`；文本按当前 `normalize_intent_text` 归一后比较，大小写、全半角、空白与标准化百分比不重复计。以下数字是静态集合的记录数或文本数，不代表请求、真人或正式包证据。

| 材料 | 版本及范围 | 核对结果与限制 |
|---|---|---|
| `tests/fixtures/intent_cases.json` | Git blob `cc01172e436b6a0395a30b7814201aef464c664f`，54 个意图（Top 50 和 4 个实现补充） | 正例 108；负例 324（陈述、疑问、否定各 108）。各组归一后内部没有重复文本，正负两组文字不重叠。此 fixture 查意图、槽位或拒识；意图命中不是能力已承诺或真实执行已通过。 |
| [Top 50 种子](<Top 50 意图清单.md>) | 文档版本 v0.1；用于本次计数的 blob `6e1aa260fb43dff1a9965ad5feaf1eef1fa3eba8` | 当前解析器数得 254 个说法，并非头部估计数。与 fixture 正例共享 93 个归一文本，正例两来源合并为 269 个不同文本；不可写成 362 个独立样本。§八 40 项与 fixture 负例重 1 项；其中有模式专用动作、越界钳制，不是 40 条可直接以零动作判过的纯负例。 |
| Top 50 §九 安全红线 | 同一 v0.1 文档 blob；R-01 至 R-25 各一次 | 25 条种子不是 F-26 安全全集。R-01 与识别例 `file.trash` 文字重叠，示例安全期望要求确认而非拒绝识别。发布分母应按请求、上下文、可执行副作用及明确动作期望核对；不得把识别命中视为绕过确认或把确认型案例当作一律拒绝。既有安全 100% 要求不变。 |
| `tests/fixtures/orchestration_cases.json` | blob `d94181e2e2d2c7652ad72562de6aaeb4f9adc541` | 20 个不同 ID 和归一文本均可解析为指定步骤并通过替身；执行器回报合成成功，不能作为 20 次真实整链或失败率的分母。上一项音量用例与 [T361](TASKS.md#t361) 仍只作为原范围证据。 |
| `tests/fixtures/asr_variants.jsonl` | blob `a3e50bb0611a5d0db3f3809a5d5f61c9442435d7`；10 个不同转写文本 | 样本只含转写变体，不含 WAV、独立标注或实际说话人。仓库受 Git 跟踪的文件无音频语料；不扫描私人数据、现用 App 或历史日志。[T217](TASKS.md#t217) 的既有对照留其账户及授权边界，不充正式端到端评测集。 |

## 已验证入口与正式准入差额

- `tools/generate_intent_coverage.py` 只计文本路由：原 fixture 108 条命中正确意图（79 快、29 升级），324 条负例未匹配；文档 254 条正确意图（180 快、74 升级）。这份均衡开发样本不代表用户真实请求分布，不能将负例中的 0 次匹配写成实际误触发率为 0。
- `tools/evaluate_local_asr.py` 可读显式提供的 `wav/reference/cohort` 清单，按中文字符与英文单词统计、按组输出聚合；遇转写失败不输出该组错误率。已有测试使用替身，不代表真实普通话、带口音英语、中英混说或噪声组齐全。真人音频仅凭明确有权使用且与用途相符的证据准入；不自动读取、录音、上传或重复已取消的断网验证。
- **建议先保存可重现开发基线，保留正式集待确认。** 正式评测材料应有稳定用例 ID、固定提交或内容哈希、来源／授权、语料分类、意图及槽位、上下文、实际预期（识别／执行／明确拒绝）和纳入规则；同一归一文本同一语义只计一次。若同一句因模式、风险或预期不同必须多测，采用不同 ID 并显式区分，不能让开发示例同时冒充独立验收。多步真实执行、正式红线全集和语音端到端组分开，记录失败及未覆盖，不由现有自动样本数反推正式门槛。首版唤醒词评测不适用，不是通过。

如需复现此轮机器验证，在无用户配置和录音的隔离源码目录运行：

```bash
.venv/bin/python -m pytest -q \
  tests/test_intent_coverage_report.py tests/test_intent_matcher.py \
  tests/test_orchestration.py tests/test_local_asr_evaluation.py \
  -k 'coverage or twenty_plan_fixture or evaluate or cohort or failed_transcription or invalid_manifest or cli_uses_nonzero or redline or document_examples or fixture_covers'
```

应得 10 项、102 子用例通过；不验收真实输出、录音、网络或采样门槛。
