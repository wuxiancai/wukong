# 发布候选资源采样口径（校验用，非 F-21）

`tools/check_release_latency_samples.py` 只读已经整理好的不含正文的 CSV；不会启动 App 或采样。资源模式退出 0 只表示记录可读且口径一致，不表示达到发布门槛。现有延迟模式和 100 样本逻辑不变。

```text
metric,configuration,sample_id,outcome,candidate_sha,machine,macos_version,process_scope,process_count,checkpoint,value
```

- 每次选定指标和配置只统计同一完整 Git SHA、同一台设备（使用无个人信息的机型/实验设备代号）、同一 macOS 版本及构建号。记录配置中的本地模式、是否预热、HUD 状态与采样周期；不要混入其他设置或热启动。
- `process_scope` 固定为 `app_and_own_children`：桌面 App、引擎及各采样时点为该 App 启动的子进程。仅合计这些进程，不加其他程序，不计同一进程两次。每个样本记录实际进程数；成功要求至少 App 与引擎，失败按实记（无法启动可为 0）。`sample_id` 在该组内唯一。
- 结果只允许 `ok`、`failed`。失败留空 `value`，仍计入总次数，不作为零耗时或零占用。工具给出成功数、失败数、成功样本进程数范围、中位数和观测最大值，不判合格线。

| metric | checkpoint | 如何取得 value |
| --- | --- | --- |
| `idle_cpu_pct` | `idle_no_wake` | 待启动和可选预热结束、无唤醒和无会话时，按固定区间取上述进程 CPU 时间差之和÷墙钟区间×100。一核满载为 100%，不可混用整机归一口径。 |
| `resident_rss_mib` | `resident_stable` | 固定稳定区间内每个时点汇总上述进程 RSS，以字节÷1,048,576；这是汇总 RSS，不是去重后的物理内存。区间长度和采样间隔写在该配置说明，峰值仅指实际观测。 |
| `gui_cold_start_ms` | `launch_to_gui_ready_and_first_local_reply` | 从确认上次 App 和其子进程已退出后的启动发起时刻算起，用同一单调时钟，到 GUI 可操作且合成文本「现在几点」已得到本地回复为止。无需麦克风、不调用云端。只见 `engine_ready`、只测 CLI 版本或 Whisper 首句都不能填此行。 |

## 空闲 CPU（NFR-14）

记录候选、设备／系统、HUD 可见状态、预热配置和固定稳定区间；无唤醒词、不录音、不转写、不播报、不处理任务。按同一计时窗口核对 App、实际引擎及自有子进程的归属与 CPU 时间。如果引擎未运行、进程重启或区间内子进程无法可靠归集，记异常／失败，不用 App 单进程、仅瞬间列表或补零代替。这里是采样建议，CSV 只验证提交的字段，不能证明运行态、进程身份、覆盖完整性或签名真实性。

[T85](TASKS.md#t85) 的旧版 HUD 空闲约 9.0% 是不同候选的观察，未证明同窗完整进程和稳定区间。SP-20 的历史试验值也不能替代 F-21。

## 会话 CPU（NFR-16）

复用空闲采样的身份、归属和单核百分比，但不能复用空闲区间。拟由获批任务标记录音、转写、执行和朗读起止；整次会话及各阶段分别输出，不能拿单段或简单平均代替完整会话。同一计时窗内专属短命进程（例如本机转写进程或朗读子进程）不能漏计，覆盖不全、阶段边界不可核实或有进程重启记失败／缺失，不补零。旧 HUD 聆听点不是整段，SP-20 的 25%／45%也不是 F-21。

T375 没有会话 CPU 的专用资源类型；现有校验器没有经过批准的会话边界，不能将它作为 `idle_cpu_pct` 提交。正式场景、阶段合计口径及门槛确认后才能完善校验和测量。

以已有预脱敏 CSV 离线核对：

```sh
python3 -B tools/check_release_latency_samples.py resource-samples.csv \
  --metric gui_cold_start_ms --configuration offline_no_prewarm
```

已可复用的是 `scripts/verify_macos_app.sh` 所用的隔离引擎就绪和本地报时信号；它单独运行不是桌面冷启动计时。CPU/RSS 延续 SP-20 的空闲观测和常驻区间，正式候选仍需独立采样。本页和工具没有新增性能实测或冻结阈值。
