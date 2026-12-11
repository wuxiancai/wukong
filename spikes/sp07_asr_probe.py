"""在隔离目录用固定音频检测流式识别的端点、收尾和准确性。"""

import argparse
import json
import math
from pathlib import Path
import re
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
import wave

import numpy as np
from zhconv import convert

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "reports" / "sp07-runtime"
RATE = 16_000
FRAME = RATE // 50
CASES = (
    ("time", "现在几点", 180),
    ("battery", "还剩多少电", 180),
    ("volume_read", "当前音量多少", 170),
    ("volume_set", "音量调到百分之三十", 185),
    ("pause", "把音量|调到百分之三十", 180),
    ("safari", "打开 Safari", 155),
    ("terminal", "打开 Terminal", 165),
    ("query_en", "这个 Safari 怎么清除缓存", 175),
    ("sky", "请用一句话解释为什么天空是蓝色的", 190),
    ("rainbow", "请用一句话解释彩虹是怎么形成的", 200),
    ("wifi", "我连的是哪个 Wi-Fi", 170),
    ("calendar", "今天星期几", 160),
)


def synthesize(text, speed, temp):
    source = temp / "fixture.aiff"
    target = temp / "fixture.wav"
    subprocess.run(["/usr/bin/say", "-v", "Tingting", "-r", str(speed),
                    "-o", str(source), text], check=True)
    subprocess.run(["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI16@16000",
                    "-c", "1", str(source), str(target)], check=True)
    with wave.open(str(target), "rb") as audio:
        samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
    samples = samples.astype(np.float32) / 32768
    # 已知干净语料的可闻首尾用于标注说完时刻；噪声在标注后添加。
    audible = np.flatnonzero(np.abs(samples) >= max(.002, .012 * np.max(np.abs(samples))))
    return samples[max(0, audible[0] - 80):audible[-1] + 1]


def fixtures():
    # 片段只保存在忽略的探针目录，供同一组配置重放；不含用户录音。
    cache = RUNTIME / "synthetic-fixtures-v1.npz"
    if cache.is_file():
        with np.load(cache) as audio:
            return {name: audio[name] for name, _, _ in CASES}
    clips = {}
    with TemporaryDirectory(prefix="sp07-asr-", dir=RUNTIME) as folder:
        for name, phrase, speed in CASES:
            parts = [synthesize(part, speed, Path(folder)) for part in phrase.split("|")]
            if len(parts) == 2:
                parts.insert(1, np.zeros(round(.35 * RATE), dtype=np.float32))
            clips[name] = np.concatenate(parts)
            print(f"语料 {name}: {len(clips[name]) / RATE:.2f}s", flush=True)
    np.savez(cache, **clips)
    return clips


def tokens(text):
    text = convert(text.lower(), "zh-cn").replace("wi-fi", "wifi")
    text = re.sub(r"(?:百分之三十|百分之\s*30|30\s*%)", "百分之30", text)
    return re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text)


def edit_distance(reference, recognized):
    previous = list(range(len(recognized) + 1))
    for index, token in enumerate(reference, 1):
        current = [index]
        for pos, other in enumerate(recognized, 1):
            current.append(min(current[-1] + 1, previous[pos] + 1,
                               previous[pos - 1] + (token != other)))
        previous = current
    return previous[-1]


def recognize(recognizer, clip, noise_seed=None, endpoint_mode="model", threshold=.20, flush_ms=0):
    stream = recognizer.create_stream()
    front = round(.20 * RATE)
    last = front + len(clip)
    signal = np.pad(clip, (front, RATE * 2))
    if noise_seed is not None:
        # 15 dB SNR 合成噪声缩样，不能代替 SP-05 的办公室实录。
        rms = np.sqrt(np.mean(clip ** 2))
        signal += np.random.default_rng(noise_seed).normal(
            0, rms / 10 ** (15 / 20), signal.shape,
        ).astype(np.float32)
    start = perf_counter()
    end_waveform = start + last / RATE
    first_partial = None
    noise_levels = []
    last_speech = None
    for index in range(0, len(signal), FRAME):
        chunk = signal[index:index + FRAME]
        ready_at = start + (index + len(chunk)) / RATE
        remaining = ready_at - perf_counter()
        if remaining > 0:
            sleep(remaining)
        stream.accept_waveform(RATE, chunk)
        while recognizer.is_ready(stream):
            recognizer.decode_stream(stream)
        text = recognizer.get_result(stream)
        if text.strip() and first_partial is None:
            first_partial = (perf_counter() - start - front / RATE) * 1000
        if endpoint_mode == "model":
            ended = recognizer.is_endpoint(stream)
        elif endpoint_mode == "energy":
            rms = float(np.sqrt(np.mean(chunk ** 2)))
            if index < front:
                noise_levels.append(rms)
            elif rms >= max(.003, 1.8 * median(noise_levels)):
                last_speech = index + len(chunk)
            ended = (last_speech is not None
                     and index + len(chunk) - last_speech >= round(threshold * RATE))
        else:
            # 这个上界对照由语料的真实结束点触发，只量解码收尾成本。
            ended = index + len(chunk) >= last
        if ended:
            endpoint = perf_counter()
            if flush_ms:
                # 结束后送入合成零值，触发解码器冲刷最后一块，计入实际计算耗时。
                stream.accept_waveform(RATE, np.zeros(round(RATE * flush_ms / 1000), dtype=np.float32))
            stream.input_finished()
            while recognizer.is_ready(stream):
                recognizer.decode_stream(stream)
            text = recognizer.get_result(stream)
            done = perf_counter()
            return {
                "text": text,
                "partial_ms": first_partial,
                "endpoint_ms": round((endpoint - end_waveform) * 1000, 2),
                "final_ms": round((done - endpoint) * 1000, 2),
                "end_to_final_ms": round((done - end_waveform) * 1000, 2),
                "cutoff": index + len(chunk) < last,
            }
    return {"text": recognizer.get_result(stream), "timeout": True}


def percentiles(values):
    ordered = sorted(values)
    return {"p50": round(median(ordered), 2),
            "p95": ordered[math.ceil(.95 * len(ordered)) - 1],
            "max": ordered[-1]}


def apple_trials(clips, silence, limit):
    binary = RUNTIME / "apple_asr_probe"
    swift = Path(__file__).with_name("sp07_apple_asr_probe.swift")
    subprocess.run(["xcrun", "swiftc", "-O", str(swift), "-o", str(binary)], check=True)
    with TemporaryDirectory(prefix="sp07-apple-wav-", dir=RUNTIME) as folder:
        paths = []
        for name, _, _ in CASES[:limit]:
            file = Path(folder) / f"{name}.wav"
            with wave.open(str(file), "wb") as wav:
                wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                wav.writeframes((clips[name] * 32768).astype("<i2").tobytes())
            paths.append(str(file))
        with subprocess.Popen([str(binary), silence, paths[0], *paths],
                              stdout=subprocess.PIPE, text=True) as child:
            results = []
            for line in child.stdout:
                row = json.loads(line)
                print(row, flush=True)
                results.append(row)
            if child.wait() != 0:
                raise RuntimeError("SpeechAnalyzer 探针未跑完")
    if len(results) != len(paths) + 1:
        raise RuntimeError("SpeechAnalyzer 样本数异常")
    rows = results[1:]
    for row, (name, phrase, _) in zip(rows, CASES[:limit], strict=True):
        if row["name"] != name:
            raise RuntimeError("语料顺序异常")
        reference = tokens(phrase.replace("|", ""))
        row.update(reference=phrase, errors=edit_distance(reference, tokens(row["text"])),
                   reference_units=len(reference))
    valid = [row for row in rows if not row["cutoff"]]
    summary = {"valid": len(valid), "total": len(rows),
               "cer": sum(r["errors"] for r in rows) / sum(r["reference_units"] for r in rows)}
    for metric in ("endpoint_ms", "final_ms", "end_to_final_ms"):
        if valid:
            summary[metric] = percentiles([r[metric] for r in valid])
    print(summary, flush=True)
    path = RUNTIME / f"apple-replay-{silence}-quiet.json"
    path.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2) + "\n")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--apple", choices=("0", ".20", ".38", ".45", "adaptive"))
    parser.add_argument("--threshold", type=float, default=.20)
    end_modes = parser.add_mutually_exclusive_group()
    end_modes.add_argument("--oracle-end", action="store_true")
    end_modes.add_argument("--energy-end", action="store_true")
    parser.add_argument("--noise", action="store_true")
    parser.add_argument("--flush-ms", type=int, default=0)
    parser.add_argument("--hotwords", action="store_true")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--limit", type=int, default=len(CASES))
    args = parser.parse_args()
    RUNTIME.mkdir(exist_ok=True)
    clips = fixtures()
    if args.prepare_only:
        return
    if args.apple:
        apple_trials(clips, args.apple, args.limit)
        return
    import sherpa_onnx

    model = RUNTIME / "zipformer-int8"
    decoding = {}
    if args.hotwords:
        hotword_file = RUNTIME / "hotwords-apps.txt"
        hotword_file.write_text("SAFARI\nTERMINAL\nWIFI\n音 量\n", encoding="utf-8")
        decoding = {
            "decoding_method": "modified_beam_search",
            "hotwords_file": str(hotword_file),
            "bpe_vocab": str(model / "bpe.vocab"),
            "modeling_unit": "cjkchar+bpe",
            "hotwords_score": 2.5,
        }
    recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
        tokens=str(model / "tokens.txt"),
        encoder=str(model / "encoder-epoch-99-avg-1.int8.onnx"),
        decoder=str(model / "decoder-epoch-99-avg-1.int8.onnx"),
        joiner=str(model / "joiner-epoch-99-avg-1.int8.onnx"),
        model_type="zipformer",
        num_threads=args.threads,
        enable_endpoint_detection=not (args.oracle_end or args.energy_end),
        rule2_min_trailing_silence=args.threshold,
        **decoding,
    )
    mode = "oracle" if args.oracle_end else "energy" if args.energy_end else "model"
    recognize(recognizer, clips["time"], endpoint_mode=mode, threshold=args.threshold, flush_ms=args.flush_ms)
    rows = []
    for index, (name, phrase, _) in enumerate(CASES[:args.limit]):
        result = recognize(recognizer, clips[name], index if args.noise else None, mode, args.threshold, args.flush_ms)
        reference = tokens(phrase.replace("|", ""))
        recognized = tokens(result["text"])
        row = {"name": name, "reference": phrase, "errors": edit_distance(reference, recognized),
               "reference_units": len(reference), **result}
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    valid = [row for row in rows if not row.get("timeout") and not row["cutoff"]]
    summary = {"valid": len(valid), "total": len(rows),
               "cer": sum(r["errors"] for r in rows) / sum(r["reference_units"] for r in rows),
               "exact": sum(row["errors"] == 0 for row in rows)}
    for metric in ("endpoint_ms", "final_ms", "end_to_final_ms"):
        if valid:
            summary[metric] = percentiles([r[metric] for r in valid])
    print(summary, flush=True)
    label = "oracle" if args.oracle_end else f"{mode}-endpoint-{args.threshold:.2f}"
    if args.flush_ms:
        label += f"-flush{args.flush_ms}"
    if args.hotwords:
        label += "-hotwords"
    if args.threads != 2:
        label += f"-threads{args.threads}"
    path = RUNTIME / f"{label}-{'noise' if args.noise else 'quiet'}.json"
    path.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
