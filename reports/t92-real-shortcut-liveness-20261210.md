# T92 快捷键锁屏进程持续性证据

仅为本机测试的脱敏聚合，不是完整验收记录。

```json
{
  "source_commit": "a65f3d5",
  "method": "用户手动执行 macOS 锁屏快捷键并自行解锁；单独运行无录音的源码引擎",
  "samples_interval_utc": [
    "2026-12-10T01:39:19+00:00",
    "2026-12-10T01:40:04+00:00"
  ],
  "sample_count": 45,
  "samples_with_same_live_engine": 45,
  "lock_hint_positive_samples": 5,
  "engine_stop_events_observed": 0,
  "lock_hint_before": null,
  "lock_hint_after": null,
  "raw_evidence_sha256": "cb541d3aeccb612433e00cae7a267ac0bad5a7077a924e9f739754e564affe50",
  "accepted": "仅按快捷键真实锁屏的引擎进程持续运行",
  "not_verified": [
    "原生 App",
    "大圣主动锁屏",
    "解锁后语音恢复",
    "真实后台文件任务"
  ]
}
```
