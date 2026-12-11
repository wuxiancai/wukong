# 快路径意图：纯文本匹配实测

规则基线 `ebe7b90`，macOS arm64，Python 3.12.14。采用既有 `tests/fixtures/intent_cases.json` 的全部正例：108 行、108 条不同文本。与期望意图一致且返回 fast 的有 **79 条**，其余 **29 条**正确返回 escalate，无错配或未匹配。未计负例。

这 79 条的纯意图匹配 **P50 = 0.0238 ms，P95 = 0.0385 ms**。以完整 `match_intent(text)` 为计时边界，包含其内部归一化；每个不同文本预热一次，再按固定顺序计时一次。预热不计样本，百分位按 nearest-rank（排序后向上取整）。这不是生产流量分布，也不含冷启动、真实录音/ASR、动作执行、扬声器或云端请求，不能验收 F-19 或真人端到端延迟。

在有项目依赖的当前开发目录复跑（结果随机器负载浮动）：

```sh
/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' ./.venv/bin/python -B tools/measure_fast_intent.py
```
