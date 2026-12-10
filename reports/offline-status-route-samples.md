# 离线只读口令：固定样音与路由分段复测

MacBook Air，2026-12-10（Asia/Shanghai），开发基线 `0ad3b59`。用同一候选包中的 Whisper small 二进制和模型，配合工作区的转写与意图代码。四句本机合成语音各跑三次；无麦克风、无云端、无播放，也不执行识别结果。

| 固定样句 | 修正前正确路由 | 修正后正确路由 |
| --- | ---: | ---: |
| 现在几点 | 3/3 | 3/3 |
| 还剩多少电 | 3/3 | 3/3 |
| 查询 Wi-Fi 状态 | 3/3 | 3/3 |
| 查询无线网络状态 | 0/3 | 3/3 |

修正前，最后一条转写成「查询无限网络状态」，匹配到网页搜索。本机合成复核三次，得到同一结果；文字回归也命中这一错误分支。修正仅针对完整误听句，不改变 ASR 模型和明确的搜索、教程请求。

前后每组 12 次，转写中位数分别为 1079.40 ms 和 1061.03 ms，意图判断最大值分别为 1.25 ms 和 1.10 ms。测试未清系统缓存、未控制其他负载；两个中位数不可解读为优化收益。数据不覆盖麦克风、真实语音、播报首声或正式时延验收。不从四条合成句推算自然口语准确率。

## 复现

在项目目录执行下列命令；预期末尾显示 `target_matches=12/12`，耗时随机器负载变化。候选包路径必须指向含内置 Whisper 和模型的 `Contents/Resources`。若只复测文本分流，运行 `./.venv/bin/python -m pytest -q tests/test_wifi_status_routing.py`，预期 20 项通过。

```bash
./.venv/bin/python - <<'PY'
from collections import defaultdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
import json
import subprocess

import main
from intent_matcher import match_intent

resources = Path(".build/asr-prewarm-dev.RGdJr2/.build/macos-app/DaSheng.app/Contents/Resources").resolve()
main.WHISPER_CLI = resources / "whisper/bin/whisper-cli"
fixtures = (
    ("time", "现在几点", "time"),
    ("battery", "还剩多少电", "battery"),
    ("wifi", "查询 Wi-Fi 状态", "wifi_ssid"),
    ("wireless", "查询无线网络状态", "wifi_ssid"),
)

with TemporaryDirectory(prefix="dasheng-route-check-") as temp:
    directory = Path(temp)
    main.PROJECT_ROOT = directory
    for case, phrase, target in fixtures:
        aiff, wav = directory / (case + ".aiff"), directory / (case + ".wav")
        subprocess.run(["/usr/bin/say", "-v", "Tingting", "-o", str(aiff), phrase], check=True, timeout=15)
        subprocess.run(["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(aiff), str(wav)], check=True, timeout=15)

    samples = defaultdict(list)
    for _ in range(3):
        for case, phrase, target in fixtures:
            start = perf_counter()
            result = main.transcribe_audio(directory / (case + ".wav"), model_path=resources / "models/whisper")
            asr_ms = (perf_counter() - start) * 1000
            start = perf_counter()
            match = match_intent(result)
            route_ms = (perf_counter() - start) * 1000
            matched = bool(match and (match.intent, match.slots.get("target"), match.risk) == ("sys.status.query", target, "R0"))
            samples[case].append((round(asr_ms, 2), round(route_ms, 2), matched))

    print(json.dumps(samples))
    print(f"target_matches={sum(row[2] for rows in samples.values() for row in rows)}/12")
    print(f"asr_median_ms={median(row[0] for rows in samples.values() for row in rows):.2f}")
    print(f"routing_max_ms={max(row[1] for rows in samples.values() for row in rows):.2f}")
PY
```
