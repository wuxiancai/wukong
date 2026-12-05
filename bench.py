"""SP-07 缩样实测。在录音结束处送入固定 WAV，测量大圣到扬声器首声。"""

import argparse
from collections import deque
from contextlib import ExitStack, redirect_stdout
from datetime import datetime
from functools import wraps
import io
import json
import math
from pathlib import Path
import platform
import shutil
import socket
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from unittest.mock import patch
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import fastpath
import main
import numpy as np


CASES = (
    ("快路径", "还剩多少电"),
    ("LLM", "请用一句话解释为什么天空是蓝色的"),
    ("快路径", "当前音量多少"),
    ("LLM", "请用一句话解释彩虹是怎么形成的"),
)
ROOT = main.PROJECT_ROOT
REPORTS = ROOT / "reports"
STAGES = (
    ("收尾与转写", "record_end", "asr_final"),
    ("意图匹配", "asr_final", "intent"),
    ("执行或等待 LLM", "intent", "action_done"),
    ("等待朗读首声", "action_done", "play"),
    ("录音结束到首声", "record_end", "play"),
)
SAMPLE_RATE = 48_000
BLOCK_SIZE = 240


def local_time():
    return datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %z")


class PlaybackMeter:
    """只保留短时能量与声卡时间，音频既不保存也不交给 ASR。"""

    def __init__(self):
        self.blocks = deque(maxlen=400)
        self.armed_at = None
        self.threshold = 0.0
        self.first_sound = None

    def callback(self, data, frames, timing, status):
        timestamp = perf_counter() + timing.inputBufferAdcTime - timing.currentTime
        rms = float(np.sqrt(np.mean(data ** 2)))
        if self.armed_at is None:
            self.blocks.append((timestamp, rms))
        elif timestamp >= self.armed_at and self.first_sound is None and rms >= self.threshold:
            self.first_sound = timestamp

    def speak(self, function, text, *args, **kwargs):
        start = perf_counter()
        quiet = [rms for timestamp, rms in self.blocks.copy() if start - 0.15 <= timestamp < start]
        if len(quiet) < 5:
            raise RuntimeError("麦克风环境底噪样本不足")
        self.threshold = max(0.0015, 4 * max(quiet))
        self.first_sound = None
        self.armed_at = start
        try:
            function(text, *args, **kwargs)
            # 给最后一批 PortAudio 回调留时间，首声仍使用设备采样时间。
            sleep(0.08)
            if self.first_sound is None:
                raise RuntimeError("麦克风未捕捉到超过底噪阈值的扬声器首声")
            return self.first_sound
        finally:
            self.armed_at = None


def measure_turn(fixture, expected_path, phrase, state, meter, previous_asr):
    marks = {}
    transcribe, complete = main.transcribe_audio, main.chat_completion
    respond, speak = main.respond, main.speak_text
    response_size = None
    path = None

    def replay_recording(output_path):
        marks["record_end"] = perf_counter()
        if previous_asr is None:
            shutil.copyfile(fixture, output_path)
        return output_path

    def capture_transcript(audio_path):
        recognized = transcribe(audio_path) if previous_asr is None else phrase
        marks["asr_final"] = perf_counter()
        if main.normalize_session_phrase(recognized) != main.normalize_session_phrase(phrase):
            raise RuntimeError("录音转写与固定句不符，已拦截；未记录转写原文")
        return recognized

    def timed_action(function, actual_path):
        @wraps(function)
        def run(*args, **kwargs):
            nonlocal path
            if actual_path != expected_path:
                raise RuntimeError("实际调用路径与试验计划不符")
            path = actual_path
            marks["intent"] = perf_counter()
            result = function(*args, **kwargs)
            marks["action_done"] = perf_counter()
            return result
        return run

    def capture_reply(text, *args, **kwargs):
        nonlocal response_size
        response_size = len(text)
        return respond(text, *args, **kwargs)

    def capture_speech(text, *args, **kwargs):
        marks["play"] = meter.speak(speak, text, *args, **kwargs)

    with ExitStack() as stack:
        for obj, name, replacement in (
            (main, "record_audio", replay_recording),
            (main, "transcribe_audio", capture_transcript),
            (main, "chat_completion", timed_action(complete, "LLM")),
            (main, "respond", capture_reply),
            (main, "speak_text", capture_speech),
            (fastpath, "query_battery", timed_action(fastpath.query_battery, "快路径")),
            (fastpath, "read_current_volume", timed_action(fastpath.read_current_volume, "快路径")),
        ):
            stack.enter_context(patch.object(obj, name, replacement))
        stack.enter_context(redirect_stdout(io.StringIO()))
        if not main.run_voice_turn(state):
            raise RuntimeError("固定语句意外退出会话")

    if path != expected_path or "play" not in marks:
        raise RuntimeError("未获得预期路由或声学首声时间")
    if previous_asr is not None:
        # 将历史 ASR 耗时拼接到本轮实测时间轴，避免把替换函数的时间误报为 ASR。
        marks["record_end"] = marks["asr_final"] - previous_asr / 1000
    durations = {label: round((marks[end] - marks[start]) * 1000, 3)
                 for label, start, end in STAGES}
    if min(durations.values()) < 0:
        raise RuntimeError("标记顺序异常，请检查首声时间")
    timeline = {label: round((stamp - marks["record_end"]) * 1000, 3)
                for label, stamp in marks.items()}
    return {"回复字数": response_size, "毫秒": durations, "时间戳毫秒": timeline}


def read_asr_samples(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return {row["轮次"]: row for row in rows if row["type"] == "turn" and "毫秒" in row}


def statistics(rows, stage):
    values = sorted(row["毫秒"][stage] for row in rows)
    return median(values), values[math.ceil(len(values) * 0.95) - 1], max(values)


def network_probe(config):
    endpoint = urlsplit(config.base_url)
    if not endpoint.hostname:
        return []
    rtt = []
    for _ in range(3):
        start = perf_counter()
        try:
            with socket.create_connection(
                (endpoint.hostname, endpoint.port or (443 if endpoint.scheme == "https" else 80)),
                timeout=5,
            ):
                rtt.append(round((perf_counter() - start) * 1000, 1))
        except OSError:
            break
    return rtt


def main_bench():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycles", type=int, default=5, choices=range(1, 6),
                        help="每次循环四句，默认五次，共 20 轮")
    parser.add_argument("--reuse-asr", type=Path, metavar="JSONL",
                        help="复用相同轮次及语句的旧转写耗时；缺失轮次用当前 ASR 实测")
    args = parser.parse_args()
    previous = read_asr_samples(args.reuse_asr) if args.reuse_asr else {}
    main.ensure_transcription_ready()
    config = main.get_llm_config()
    REPORTS.mkdir(exist_ok=True)
    name = f"latency-{datetime.now().strftime('%Y%m%d-%H%M%S')}.jsonl"
    output = REPORTS / name
    with TemporaryDirectory(prefix="latency-", dir=REPORTS) as temp, output.open("x", encoding="utf-8") as log:
        def save(record):
            print(json.dumps(record, ensure_ascii=False), file=log, flush=True)

        context = {
            "type": "context", "开始": local_time(), "计划轮数": args.cycles * len(CASES),
            "macOS": platform.mac_ver()[0],
            "芯片": subprocess.check_output(["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip(),
            "内存": int(subprocess.check_output(["/usr/sbin/sysctl", "-n", "hw.memsize"])) // 1024**3,
            "输入": "预生成的单声道 16 kHz Int16 WAV，录音结束处注入",
            "输出": main.sd.query_devices(kind="output")["name"],
            "ASR": "Whisper large-v3-turbo / mlx-whisper",
            "TTS": f"{main.SAY_COMMAND.name}/{main.SAY_VOICE}",
            "首声检测": main.sd.query_devices(kind="input")["name"],
            "复用 ASR": args.reuse_asr.name if args.reuse_asr else None,
            "LLM": f"{config.provider}/{config.model}",
        }
        save(context)
        print(f"逐轮记录：{output}", flush=True)
        fixtures = []
        for index, (_, phrase) in enumerate(CASES):
            aiff = Path(temp) / f"speech-{index}.aiff"
            wav = Path(temp) / f"speech-{index}.wav"
            subprocess.run(["/usr/bin/say", "-v", "Tingting", "-o", str(aiff), phrase], check=True)
            subprocess.run(
                ["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1",
                 str(aiff), str(wav)],
                check=True,
            )
            fixtures.append(wav)

        results = []
        state = main.SessionState()
        meter = PlaybackMeter()
        asr_warmed = False
        with main.sd.InputStream(samplerate=SAMPLE_RATE, blocksize=BLOCK_SIZE, channels=1,
                                 dtype="float32", callback=meter.callback):
            sleep(0.25)
            for index in range(args.cycles * len(CASES)):
                case_index = index % len(CASES)
                path, phrase = CASES[case_index]
                record = {"type": "turn", "轮次": index + 1,
                          "路径": path, "语句": phrase,
                          "阶段": ("进程冷启动" if index == 0 else "首次 LLM" if index == 1 else "稳态")}
                sample = previous.get(index + 1)
                if sample and (sample["语句"], sample["路径"], sample["阶段"]) != (phrase, path, record["阶段"]):
                    raise ValueError(f"旧 ASR 第 {index + 1} 轮的语句、路径或阶段与本轮不一致")
                asr_ms = sample["毫秒"]["收尾与转写"] if sample else None
                record["ASR来源"] = "历史实测" if sample else "本轮实测"
                if sample is None and index > 1 and not asr_warmed:
                    print("补测前预热 Whisper，预热耗时不计入样本。", flush=True)
                    main.transcribe_audio(fixtures[0])
                    asr_warmed = True
                print(f"第 {index + 1}/{context['计划轮数']} 轮 · {path} · {phrase}", flush=True)
                try:
                    record.update(measure_turn(fixtures[case_index], path, phrase, state, meter, asr_ms))
                    asr_warmed = asr_warmed or sample is None
                except (RuntimeError, OSError, main.sd.PortAudioError) as exc:
                    # 真实供应商异常可能带有响应正文，输出只留类型和 HTTP 状态。
                    if exc.__cause__ is not None and isinstance(exc.__cause__, main.HTTPError):
                        record["失败"] = f"LLM HTTP {exc.__cause__.code}"
                    else:
                        record["失败"] = str(exc) if exc.__cause__ is None else type(exc).__name__
                save(record)
                results.append(record)
                print(record.get("毫秒", record.get("失败")), flush=True)
                sleep(0.2)
        save({"type": "finish", "结束": local_time(), "TCP 建连时间毫秒": network_probe(config)})

    for path in ("快路径", "LLM"):
        rows = [row for row in results if row["路径"] == path and row["阶段"] == "稳态" and "毫秒" in row]
        if rows:
            print(f"\n{path}稳态 · {len(rows)} 轮 · 毫秒（复用 ASR 时总数为拼接值）")
            for stage, _, _ in STAGES:
                p50, p95, top = statistics(rows, stage)
                print(f"{stage:12} P50 {p50:9.1f}  P95 {p95:9.1f}  最大 {top:9.1f}")
    return int(any("失败" in row for row in results))


if __name__ == "__main__":
    raise SystemExit(main_bench())
