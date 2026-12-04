import os
import queue
import subprocess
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
MODEL_PATH = PROJECT_ROOT / "models" / "ggml-small.bin"
WHISPER_CLI = Path("/opt/homebrew/bin/whisper-cli")
SAY_COMMAND = Path("/usr/bin/say")
SAY_VOICE = "Tingting"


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


def ensure_transcription_ready(
    *,
    whisper_cli: Path = WHISPER_CLI,
    model_path: Path = MODEL_PATH,
) -> None:
    """检查本地转写所需的可执行文件和模型。"""
    if not whisper_cli.is_file() or not os.access(whisper_cli, os.X_OK):
        raise RuntimeError(
            f"找不到可执行的 whisper-cli：{whisper_cli}\n"
            "请先执行：brew install whisper.cpp"
        )
    if not model_path.is_file():
        raise RuntimeError(
            f"找不到模型文件：{model_path}\n"
            "请按 models/README.md 的地址完成下载。"
        )


def transcribe_audio(
    audio_path: Path,
    *,
    whisper_cli: Path = WHISPER_CLI,
    model_path: Path = MODEL_PATH,
) -> str:
    """使用本地 whisper.cpp 把 WAV 转成中文文字。"""
    ensure_transcription_ready(whisper_cli=whisper_cli, model_path=model_path)

    output_base = audio_path.with_suffix("")
    transcript_path = output_base.with_suffix(".txt")
    transcript_path.unlink(missing_ok=True)
    completed = subprocess.run(
        [
            str(whisper_cli),
            "-m",
            str(model_path),
            "-f",
            str(audio_path),
            "-l",
            "zh",
            "-otxt",
            "-of",
            str(output_base),
            "-np",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError(f"whisper.cpp 转写失败：{detail}")
    if not transcript_path.is_file():
        raise RuntimeError(f"whisper.cpp 没有生成转写文件：{transcript_path}")

    transcript = transcript_path.read_text(encoding="utf-8").strip()
    if not transcript:
        raise RuntimeError("本地转写结果为空，可能没有识别到语音")
    return transcript


def speak_text(
    text: str,
    *,
    say_command: Path = SAY_COMMAND,
    voice: str = SAY_VOICE,
) -> None:
    """使用 macOS say 和固定中文音色朗读文字。"""
    text = text.strip()
    if not text:
        raise RuntimeError("朗读文本不能为空")
    if not say_command.is_file() or not os.access(say_command, os.X_OK):
        raise RuntimeError(f"找不到可执行的 say 命令：{say_command}")

    completed = subprocess.run(
        [str(say_command), "-v", voice, text],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError(f"say 朗读失败：{detail}")


def main() -> None:
    """打印版本，并完成一次回车控制的录音。"""
    print(f"DaSheng 语音智能体 {VERSION}")
    if "--version" in sys.argv[1:]:
        return

    try:
        if "--say-text" in sys.argv[1:]:
            text_index = sys.argv.index("--say-text") + 1
            if text_index >= len(sys.argv):
                raise RuntimeError(
                    '用法：python main.py --say-text "要朗读的文字"'
                )
            speak_text(sys.argv[text_index])
            return

        ensure_transcription_ready()
        audio_path = record_audio(OUTPUT_PATH)
        print("正在使用本地 whisper.cpp 转写...")
        transcript = transcribe_audio(audio_path)
        print(f"识别结果：{transcript}")
    except KeyboardInterrupt:
        print("\n已取消操作。")
    except FileNotFoundError as exc:
        raise SystemExit(f"找不到本地转写工具：{exc}") from exc
    except (RuntimeError, sd.PortAudioError) as exc:
        raise SystemExit(f"错误：{exc}") from exc


if __name__ == "__main__":
    main()
