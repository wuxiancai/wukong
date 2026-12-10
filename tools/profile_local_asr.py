"""用固定合成 WAV 测打包 Whisper 的子进程与阶段耗时，不打开麦克风。"""
import argparse
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import tempfile
from time import perf_counter

from asr_normalize import build_asr_prompt_hints, normalize_asr_text


PHRASE = "现在几点"
TIMINGS = re.compile(
    r"^whisper_print_timings:\s*(load|mel|sample|encode|decode|batchd|prompt|total)"
    r" time\s*=\s*(\d+(?:\.\d+)?)\s+ms\b", re.MULTILINE,
)


def parse_timings(stderr: str) -> dict[str, float]:
    return {f"{stage}_ms": float(value) for stage, value in TIMINGS.findall(stderr)}


def measure(resources: Path, runs: int) -> dict:
    cli = resources / "whisper/bin/whisper-cli"
    model = resources / "models/whisper/ggml-small.bin"
    if not cli.is_file() or not model.is_file():
        raise ValueError("找不到打包的 Whisper 或 small 模型，请指定候选 App 的 Contents/Resources")
    prompt = build_asr_prompt_hints()
    measures = []
    with tempfile.TemporaryDirectory(prefix="dasheng-asr-profile-") as temp:
        directory = Path(temp)
        aiff, wav, output = (directory / x for x in ("fixture.aiff", "fixture.wav", "transcript"))
        subprocess.run(["/usr/bin/say", "-v", "Tingting", "-o", str(aiff), PHRASE],
                       check=True, capture_output=True, timeout=15)
        subprocess.run(["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(aiff), str(wav)],
                       check=True, capture_output=True, timeout=15)
        for index in range(1, runs + 1):
            transcript = output.with_suffix(".txt")
            command = [str(cli), "-m", str(model), "-f", str(wav), "-l", "zh",
                       "-nt", "-otxt", "-of", str(output), "--prompt", prompt]
            started = perf_counter()
            result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=45)
            wall_ms = round((perf_counter() - started) * 1000, 2)
            measures.append({
                "run": index, "wall_ms": wall_ms, "phases_ms": parse_timings(result.stderr),
                "fixture_matched": normalize_asr_text(transcript.read_text()) == PHRASE,
            })
            transcript.unlink()
    return {
        "scope": "fresh_whisper_process_os_cache_not_controlled",
        "runs": measures, "median_wall_ms": round(median(row["wall_ms"] for row in measures), 2),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resources", type=Path, help="候选 App 的 Contents/Resources")
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args(argv)
    if not 1 <= args.runs <= 10:
        parser.error("--runs 要在 1 到 10 之间")
    try:
        print(json.dumps(measure(args.resources.resolve(), args.runs), ensure_ascii=False))
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    except (OSError, subprocess.SubprocessError):
        parser.exit(1, "本机诊断未成功；未输出转写、音频或原始命令错误。\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
