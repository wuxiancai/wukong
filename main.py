import os
import queue
import sys
import wave
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
VENV_PYTHON = PROJECT_ROOT / ".venv" / "bin" / "python"


def restart_in_project_venv() -> None:
    """系统 Python 启动时，切换到项目自己的虚拟环境。"""
    if sys.prefix != sys.base_prefix or not VENV_PYTHON.exists():
        return

    os.execv(
        str(VENV_PYTHON),
        [str(VENV_PYTHON), str(PROJECT_ROOT / "main.py"), *sys.argv[1:]],
    )


if __name__ == "__main__":
    restart_in_project_venv()

try:
    import numpy as np
    import sounddevice as sd
except ModuleNotFoundError as exc:
    missing_package = exc.name or "第三方依赖"
    raise SystemExit(
        f"缺少依赖：{missing_package}\n"
        "请在项目目录执行：\n"
        "  python3 -m venv .venv\n"
        f"  {VENV_PYTHON} -m pip install -r {PROJECT_ROOT / 'requirements.txt'}"
    ) from None

VERSION = "0.1.0"
SAMPLE_RATE = 16_000
CHANNELS = 1
OUTPUT_PATH = Path("reports/recording.wav")


def record_audio(output_path: Path) -> Path:
    """录音到第二次回车，并把音频保存为 16 kHz 单声道 WAV。"""
    audio_chunks: queue.Queue[np.ndarray] = queue.Queue()

    def callback(
        indata: np.ndarray,
        frames: int,
        time_info: object,
        status: sd.CallbackFlags,
    ) -> None:
        if status:
            print(f"录音状态提示：{status}")
        audio_chunks.put(indata.copy())

    device_name = sd.query_devices(kind="input")["name"]
    print(f"输入设备：{device_name}")
    print("准备好了吗？按 Enter 开始录音...")
    input()
    print("正在录音。再按一次 Enter 结束...")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="int16",
        callback=callback,
    ):
        input()

    chunks: list[np.ndarray] = []
    while True:
        try:
            chunks.append(audio_chunks.get_nowait())
        except queue.Empty:
            break

    if not chunks:
        raise RuntimeError("没有收到麦克风音频数据")

    audio = np.concatenate(chunks, axis=0)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as wav_file:
        wav_file.setnchannels(CHANNELS)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(audio.tobytes())

    duration = len(audio) / SAMPLE_RATE
    print(f"录音已保存：{output_path}")
    print(f"录音时长：{duration:.2f} 秒")
    return output_path


def main() -> None:
    """打印版本，并完成一次回车控制的录音。"""
    print(f"DaSheng 语音智能体 {VERSION}")
    if "--version" in sys.argv[1:]:
        return

    try:
        record_audio(OUTPUT_PATH)
    except KeyboardInterrupt:
        print("\n已取消录音。")
    except (RuntimeError, sd.PortAudioError) as exc:
        raise SystemExit(f"录音失败：{exc}") from exc


if __name__ == "__main__":
    main()
