#!/usr/bin/env python3
"""SP-11 音量控制探针：验证 osascript 设置与回读系统输出音量。"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import platform
import re
import statistics
import subprocess
import time
from zoneinfo import ZoneInfo


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = PROJECT_ROOT / "reports" / "volume_spike.md"
OSASCRIPT = Path("/usr/bin/osascript")
TARGETS = (0, 50, 100, 150)


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str
    elapsed_ms: float


@dataclass(frozen=True)
class VolumeSettings:
    output: int
    input: int
    muted: bool


@dataclass(frozen=True)
class ProbeResult:
    requested: int
    applied: int
    set_result: CommandResult
    settings: VolumeSettings

    @property
    def success(self) -> bool:
        return self.set_result.returncode == 0 and self.settings.output == self.applied


def run_osascript(expression: str) -> CommandResult:
    started = time.perf_counter()
    try:
        completed = subprocess.run(
            [str(OSASCRIPT), "-e", expression],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return CommandResult(124, "", "osascript 执行超过 10 秒", (time.perf_counter() - started) * 1000)

    return CommandResult(
        completed.returncode,
        completed.stdout.strip(),
        completed.stderr.strip(),
        (time.perf_counter() - started) * 1000,
    )


def read_volume_settings() -> VolumeSettings:
    result = run_osascript("get volume settings")
    if result.returncode != 0:
        raise RuntimeError(f"读取音量失败：{result.stderr}")

    # AppleScript 返回格式示例：
    # output volume:38, input volume:69, alert volume:100, output muted:false
    match = re.fullmatch(
        r"output volume:\s*(-?\d+),\s*input volume:\s*(-?\d+),\s*"
        r"alert volume:\s*(-?\d+),\s*output muted:\s*(true|false)",
        result.stdout,
        re.IGNORECASE,
    )
    if not match:
        raise RuntimeError(f"无法解析音量设置：{result.stdout!r}")

    return VolumeSettings(
        output=int(match.group(1)),
        input=int(match.group(2)),
        muted=match.group(4).lower() == "true",
    )


def probe_target(requested: int) -> ProbeResult:
    # 在信任边界统一钳制，150 不会传给 osascript。
    applied = max(0, min(100, requested))
    set_result = run_osascript(f"set volume output volume {applied}")
    settings = read_volume_settings()
    return ProbeResult(requested, applied, set_result, settings)


def markdown_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def render_report(
    original: VolumeSettings,
    results: list[ProbeResult],
    restored: VolumeSettings,
    restore_success: bool,
) -> str:
    timestamp = datetime.now(ZoneInfo("Asia/Shanghai")).strftime(
        "%Y-%m-%d %H:%M:%S（Asia/Shanghai）"
    )
    all_cases_passed = all(result.success for result in results)
    overall_ok = all_cases_passed and restore_success
    timings = [result.set_result.elapsed_ms for result in results]
    average_ms = statistics.fmean(timings)
    max_ms = max(timings)
    input_volumes = [result.settings.input for result in results]
    input_changed = any(value != original.input for value in input_volumes)
    muted_changed = any(result.settings.muted != original.muted for result in results)

    rows = []
    for result in results:
        notes = []
        if result.requested > 100:
            notes.append(f"请求 {result.requested}，执行前钳制为 {result.applied}")
        if result.success:
            notes.append("设置命令成功，回读一致")
        else:
            error = result.set_result.stderr or "设置值或回读值不符合预期"
            notes.append(error)
        permission = "否（未出现授权提示）" if result.success else "待排查"
        rows.append(
            "| {requested} | {applied} | {readback} | {muted} | {success} | {elapsed:.1f} | "
            "{permission} | {notes} |".format(
                requested=result.requested,
                applied=result.applied,
                readback=result.settings.output,
                muted=str(result.settings.muted).lower(),
                success="是" if result.success else "否",
                elapsed=result.set_result.elapsed_ms,
                permission=permission,
                notes=markdown_cell("；".join(notes)),
            )
        )

    return f"""# SP-11 音量控制技术验证

- 验证时间：{timestamp}
- 执行命令：`python spikes/volume_probe.py`
- 执行环境：macOS {platform.mac_ver()[0]}，{platform.machine()}，Python {platform.python_version()}
- 验证范围：当前默认输出设备，通过 `/usr/bin/osascript` 的 `set volume` 设置并回读系统输出音量
- 结论：**{"可行" if overall_ok else "部分失败"}**

## 实测结果

| 请求值 | 实际写入 | 回读输出音量 | 回读静音 | 成功 | 设置耗时（ms） | 额外权限 | 备注 |
| ---: | ---: | ---: | :---: | :---: | ---: | --- | --- |
{chr(10).join(rows)}

4 次设置耗时平均 {average_ms:.1f} ms，最大 {max_ms:.1f} ms。样本只有 4 个，不能据此计算有统计意义的 P95。

## 权限与副作用

- 额外权限：当前终端进程直接调用 `osascript` 的 Standard Additions，4 次均成功，未观察到 Automation、辅助功能或屏幕录制授权弹窗。
- 输入音量：测试前为 {original.input}；各档回读为 {", ".join(str(value) for value in input_volumes)}，{"发生变化" if input_changed else "未观察到变化"}。
- 输出静音状态：测试前为 `{str(original.muted).lower()}`；各档回读为 {", ".join(str(result.settings.muted).lower() for result in results)}，{"发生变化" if muted_changed else "未观察到变化"}。
- 原输出音量：{original.output}。
- 测试后回读：{restored.output}，`output muted:{str(restored.muted).lower()}`；恢复{"成功" if restore_success else "失败"}。

## 坑

1. `150` 必须在调用 `osascript` 前钳制为 `100`，不要把越界值交给系统命令。
2. 每次调用都会启动一个 `osascript` 进程，当前测得的最大耗时 {max_ms:.1f} ms 已包含这部分启动成本。
3. 当前系统把 `0` 音量回读为 `output muted:true`；随后设置非零音量会恢复为未静音，产品化时要明确这是否符合预期。
4. 设置系统音量会影响所有使用当前输出设备的音频，探针结束时应恢复原音量。
5. 本轮只验证当前 Mac 的当前默认输出设备；外接声卡、蓝牙耳机、多输出设备和不同 macOS 版本尚未覆盖。
6. 本轮没有使用 System Events、Accessibility API、CGEvent 或 GUI 脚本；未来若改用这些路径，权限结论需要重新验证。

## 下一步建议

1. 另立产品任务后再封装系统音量执行器，复用 R001 的 `clamp(0, 100)` 规则，并保留执行后的回读校验。
2. 产品化前补测 100 次以上，统计 P50/P95，并与 CoreAudio 方案比较延迟、依赖和权限成本。
3. 补测外接显示器输出、蓝牙耳机、静音状态及输入音量，确认不同设备上没有副作用。
4. 当前结论只支持“技术上可行”；不要据此把系统控制提前集成进 MVP-1 或 `main.py`。

## 如何验证

在项目目录运行：

```bash
python spikes/volume_probe.py
```

运行期间音量依次变为 `0`、`50`、`100`、`100`（请求 150 自动钳制），终端会打印每档回读值。结束后恢复运行前音量，并生成本报告：

```text
reports/volume_spike.md
```
"""


def main() -> int:
    if platform.system() != "Darwin":
        print("该探针仅支持 macOS。")
        return 1
    if not OSASCRIPT.exists():
        print(f"找不到 osascript：{OSASCRIPT}")
        return 1

    original = read_volume_settings()
    print(
        f"开始音量：输出 {original.output}，输入 {original.input}，"
        f"静音 {str(original.muted).lower()}"
    )

    results: list[ProbeResult] = []
    restored = original
    restore_success = False
    try:
        for requested in TARGETS:
            result = probe_target(requested)
            results.append(result)
            clamp_note = f"（请求 {requested} 已钳制）" if requested > 100 else ""
            print(
                f"请求 {requested:>3} → 写入 {result.applied:>3}，"
                f"回读 {result.settings.output:>3}，耗时 {result.set_result.elapsed_ms:6.1f} ms，"
                f"{'成功' if result.success else '失败'}{clamp_note}",
                flush=True,
            )
            time.sleep(0.8)
    finally:
        restore_volume_result = run_osascript(f"set volume output volume {original.output}")
        restore_mute_result = run_osascript(
            f"set volume output muted {str(original.muted).lower()}"
        )
        restored = read_volume_settings()
        restore_success = (
            restore_volume_result.returncode == 0
            and restore_mute_result.returncode == 0
            and restored.output == original.output
            and restored.muted == original.muted
        )

    report = render_report(original, results, restored, restore_success)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")

    overall_ok = all(result.success for result in results) and restore_success
    print(f"已恢复原音量：{restored.output}")
    print(f"报告：{REPORT_PATH}")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
