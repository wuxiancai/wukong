import json
import math
import os
import queue
import re
import subprocess
import sys
import time
import wave
from collections.abc import Callable, Mapping
from contextlib import nullcontext
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from alias_store import (
    AliasError,
    LearnedAppAlias,
    delete_learned_app_alias,
    load_learned_app_aliases,
    normalize_alias_text,
    save_learned_app_alias,
    save_learned_command,
    load_learned_commands,
    delete_learned_command,
    export_alias_config,
    import_alias_config,
    resolve_alias,
)
from audio_input import list_input_devices, resolve_input_device
from audio_temp import recording_workspace, whisper_recording_lease
from barge_in import BARGE_IN_HELPER, BargeInError, BargeInMonitor
from llm_transport import (
    CloudConsentRequired,
    LLMRequestConfigurationError,
    TextEgressBlocked,
    TextRedactionBlocked,
    TextTurnCancelled,
    request_llm_json,
)
import action_audit
import risk_audit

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

import fastpath
from fastpath import (
    ClockReadError,
    VolumeCommand,
    VolumeReadbackError,
    execute_volume_command,
    handle_app_open,
    handle_appearance_command,
    handle_brightness_shortcut,
    handle_browser_search,
    handle_extended_system_shortcut,
    handle_file_find,
    handle_file_open,
    handle_media_control,
    handle_shortcut_list,
    handle_focus_shortcut,
    handle_status_query,
    query_current_time,
    handle_volume_command,
    WIFI_CONTROL_DISABLED_MESSAGE,
    is_probable_volume_command,
    match_volume_command,
)
from intent_matcher import (
    IntentMatch,
    match_intent,
    missing_relative_volume_target,
    normalize_intent_text,
    recognized_intent_notice,
    unmatched_intent_guard,
)
from orchestration import (
    OrchestrationProgress,
    OrchestrationSession,
    StepExecutor,
    StepOutcome,
    TaskPlan,
    TaskStep,
    build_cross_app_plan,
    build_multi_action_plan,
    continue_plan_session,
    confirmation_timeout_seconds,
    describe_plan_preview,
    is_local_background_step,
    render_confirmation_summary,
    resume_locked_plan,
    start_plan_session,
)
from orchestration_actions import ExistingActionExecutor
from cross_app import CrossAppActionExecutor
from screen_context import ScreenContextResult, handle_screen_context_command
from undo import UndoRecord, undo_last
from permissions import (
    MicrophoneBusy,
    PermissionCommandResult,
    PermissionUnavailable,
    TextSelectionContext,
    accessibility_message,
    handle_accessibility_command,
    handle_automation_command,
    handle_screen_capture_command,
    handle_vision_command,
    microphone_occupancy,
    permission_status,
    read_text_context,
    AmbiguousSensitiveText,
    redact_sensitive_text,
    runtime_safety_state,
)
from operation_timeout import effective_command_timeout
import privacy_usage
from text_editing import insert_dictation_paragraphs
from text_rewriting import TextRewriteOutcome, rewrite_text
from window_layout import LayoutOutcome, layout_running_apps
from tab_control import TabOutcome, handle_tab_command, tab_close_target
from file_trash import (
    TrashTargetError,
    parse_trash_target,
    identify_trash_target,
)
from asr_normalize import (
    CommandCorrection,
    build_asr_prompt_hints,
    canonicalize_unique,
    classify_command_family,
    correct_command_text,
    normalize_asr_text,
)

VERSION = "0.1.0"
SAMPLE_RATE = 16_000
CHANNELS = 1
MODEL_PATH = PROJECT_ROOT / "models" / "whisper"
WHISPER_CLI = Path("/opt/homebrew/bin/whisper-cli")
WHISPER_MODEL_FILENAME = "ggml-small.bin"
SAY_COMMAND = Path("/usr/bin/say")
SAY_VOICE = "Tingting"
SAY_BASE_WORDS_PER_MINUTE = 175
PBPASTE_COMMAND = Path("/usr/bin/pbpaste")
LONG_READ_THRESHOLD = 500
READ_ALOUD_CANDIDATES = (
    "朗读剪贴板内容",
    "朗读剪贴板上的内容",
    "朗读剪贴板",
    "读一下上一条回复",
    "全读",
    "不读",
)
CLIPBOARD_READ_CANDIDATES = frozenset(
    {"朗读剪贴板内容", "朗读剪贴板上的内容", "朗读剪贴板"}
)
COMMON_COMMAND_CLARIFICATION = "我没听清这条电脑指令，请再说一次完整名称"
ENV_PATH = PROJECT_ROOT / ".env"
ASR_OBSERVATION_PATH = PROJECT_ROOT / "reports" / "asr_observations.jsonl"
SENSITIVE_ASR_PATTERN = re.compile(
    r"(?:密码|口令|密钥|验证码|银行卡|身份证|护照|私人对话|"
    r"api\s*key|password|credential|secret|token)",
    re.IGNORECASE,
)
PRIVATE_ASR_INTENTS = frozenset(
    {
        "text.dictate",
        "screen.qa",
        "screen.translate",
        "agent.cross_app_transfer",
    }
)
LLM_PROVIDER_PRESETS = {
    "qwen": (
        "https://maas.qianwenaiapi.com/compatible-mode/v1",
        "qwen-plus",
    ),
    "openai": (
        "https://api.openai.com/v1",
        "gpt-5.5",
    ),
    "deepseek": (
        "https://api.deepseek.com/v1",
        "deepseek-flash",
    ),
    "custom": ("", ""),
}
DEFAULT_SYSTEM_PROMPT = (
    "你是一个运行在 macOS 终端中的中文语音助手。"
    "请用简洁、自然、适合直接朗读的中文回答，默认不超过 60 个字。"
)
LLM_REQUEST_TIMEOUT_SECONDS = 5.0
LLM_CIRCUIT_OPEN_SECONDS = 30.0
LLM_TIMEOUT_ENV = "DASHENG_LLM_TIMEOUT_SECONDS"
LLM_CIRCUIT_ENV = "DASHENG_LLM_CIRCUIT_SECONDS"
_llm_circuit_open_until = 0.0
_cloud_consent_override: bool | None = None
_cloud_consent_generation = 0
DETAIL_FOLLOWUP_PHRASES = frozenset(
    {"详细点", "说详细点", "再详细点", "详细一点", "展开说说", "具体说说"}
)
DICTATION_PARAGRAPH_SENTENCES_ENV = (
    "DASHENG_DICTATION_PARAGRAPH_SENTENCES"
)
DICTATION_PARAGRAPH_SENTENCES_DEFAULT = 3
LLM_FAILURE_GUIDANCE_THRESHOLD_ENV = (
    "DASHENG_LLM_FAILURE_GUIDANCE_THRESHOLD"
)
LLM_FAILURE_GUIDANCE_THRESHOLD_DEFAULT = 3


@dataclass(frozen=True)
class LLMConfig:
    provider: str
    base_url: str
    model: str
    api_key: str

    def conversation_scope(self) -> tuple[str, str, str]:
        # 只绑定文字连接实际使用的非密钥字段，不把凭据放进会话状态。
        return self.provider, self.base_url, self.model


def set_cloud_consent(value: bool | None) -> None:
    global _cloud_consent_override, _cloud_consent_generation
    if _cloud_consent_override != value:
        _cloud_consent_generation += 1
    _cloud_consent_override = value


def dictation_paragraph_sentences() -> int:
    raw_value = os.getenv(
        DICTATION_PARAGRAPH_SENTENCES_ENV,
        "",
    ).strip()
    if not raw_value:
        return DICTATION_PARAGRAPH_SENTENCES_DEFAULT
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise RuntimeError(
            f"{DICTATION_PARAGRAPH_SENTENCES_ENV} 必须是 1–20 的整数"
        ) from exc
    if not 1 <= value <= 20:
        raise RuntimeError(
            f"{DICTATION_PARAGRAPH_SENTENCES_ENV} 必须是 1–20 的整数"
        )
    return value


def cloud_consent_enabled() -> bool:
    if _cloud_consent_override is not None:
        return _cloud_consent_override
    return os.getenv("DASHENG_CLOUD_CONSENT", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _positive_float_env(name: str, default: float) -> float:
    raw_value = os.getenv(name, "").strip()
    if not raw_value:
        return default
    try:
        value = float(raw_value)
    except ValueError:
        return default
    return value if math.isfinite(value) and value > 0 else default


def llm_request_timeout_seconds() -> float:
    return _positive_float_env(LLM_TIMEOUT_ENV, LLM_REQUEST_TIMEOUT_SECONDS)


def llm_circuit_open_seconds() -> float:
    return _positive_float_env(LLM_CIRCUIT_ENV, LLM_CIRCUIT_OPEN_SECONDS)


def ensure_cloud_consent() -> None:
    if not cloud_consent_enabled():
        raise CloudConsentRequired(
            "云端问答未开启；请先在设置中允许云端问答，本地命令仍可使用"
        )


@dataclass(frozen=True)
class ConversationContext:
    question: str
    reply: str
    consent_generation: int
    scope: tuple[str, str, str]


@dataclass(frozen=True)
class AppAliasOffer:
    expression: str
    requested_name: str
    label: str
    target: LearnedAppAlias
    expires_at: float
    token: str = field(default_factory=lambda: uuid4().hex)


APP_ALIAS_CONFIRMATION_INDEX = 0
APP_ALIAS_CONFIRMATIONS = frozenset({"是", "是的"})
SEMANTIC_CONFIRMATIONS = APP_ALIAS_CONFIRMATIONS | {"确认", "确认执行", "正确", "yes"}
APP_ALIAS_DECLINES = frozenset({"不是", "否", "不用", "取消", "不记住"})
APP_ALIAS_BROWSE = "查看已记住的应用说法"
COMMAND_ALIAS_BROWSE = "查看已记住的命令说法"
COMMAND_ALIAS_DELETE = re.compile(r"^忘记命令说法[「“](?P<expression>[^「」“”]{2,40})[」”]$")
APP_ALIAS_DELETE = re.compile(r"^忘记应用说法[「“](?P<expression>[^「」“”]{2,40})[」”]$")
monotonic_app_alias_time = time.monotonic


def app_alias_input_text(text: str) -> str:
    # 允许断句句号，不把问句或句子片段当作同意。
    return text.strip().rstrip("。.")


def is_semantic_confirmation(text: str) -> bool:
    return app_alias_input_text(text).casefold() in SEMANTIC_CONFIRMATIONS


def is_local_app_alias_input(text: str) -> bool:
    clean = app_alias_input_text(text)
    return (is_semantic_confirmation(text) or clean in {APP_ALIAS_BROWSE, COMMAND_ALIAS_BROWSE}
            or APP_ALIAS_DELETE.fullmatch(clean) is not None or COMMAND_ALIAS_DELETE.fullmatch(clean) is not None)


@dataclass(frozen=True)
class PendingSemanticIntent:
    transcript: str
    match: IntentMatch
    command: str
    check_current: Callable[[], None]
    expires_at: float


@dataclass
class SessionState:
    silent_mode: bool = False
    last_reply: str | None = None
    pending_read_text: str | None = None
    pending_orchestration: OrchestrationSession | None = None
    pending_app_alias: AppAliasOffer | None = None
    deferred_orchestration: OrchestrationSession | None = None
    last_undo: UndoRecord | None = None
    confirmation_source: str = "voice"
    confirmation_token: str | None = None
    confirmation_step_index: int | None = None
    last_conversation: ConversationContext | None = None
    last_inserted_text: str | None = None
    rewrite_requires_app_undo: bool = False
    dictation_mode: bool = False
    consecutive_llm_failures: int = 0
    on_undo_unavailable: Callable[[], None] | None = None
    audit_standalone_risk: bool = False
    audit_request_transcript: str = ""
    last_reply_from_screen: bool = False
    turn_replays_screen_reply: bool = False
    private_app_alias_reply: bool = False
    app_alias_text_replayed: bool = False
    app_alias_turn_aborted: Callable[[], bool] | None = None
    app_alias_offer_closed: Callable[[AppAliasOffer], None] | None = None
    pending_semantic: PendingSemanticIntent | None = None
    semantic_offer: PendingSemanticIntent | None = None

    def take_app_alias_offer(self) -> AppAliasOffer | None:
        offer, self.pending_app_alias = self.pending_app_alias, None
        if offer is not None and self.app_alias_offer_closed is not None:
            self.app_alias_offer_closed(offer)
        return offer

    @property
    def last_user_text(self) -> str | None:
        return None if self.last_conversation is None else self.last_conversation.question

    def remember_reply(self, text: str | None, *, from_screen: bool = False) -> None:
        self.last_conversation = None
        self.last_reply = text
        self.last_reply_from_screen = from_screen and text is not None

    def discard_volume_undo(self) -> None:
        record = self.last_undo
        if record is None:
            return
        snapshots = tuple(snapshot for snapshot in record.snapshots if snapshot.get("kind") != "volume")
        if snapshots == record.snapshots:
            return
        self.last_undo = replace(record, snapshots=snapshots) if snapshots else None
        if self.last_undo is None and self.on_undo_unavailable is not None:
            self.on_undo_unavailable()


def llm_failure_guidance_threshold() -> int:
    raw_value = os.getenv(LLM_FAILURE_GUIDANCE_THRESHOLD_ENV, "").strip()
    if not raw_value:
        return LLM_FAILURE_GUIDANCE_THRESHOLD_DEFAULT
    try:
        value = int(raw_value)
    except ValueError:
        return LLM_FAILURE_GUIDANCE_THRESHOLD_DEFAULT
    return value if value >= 1 else LLM_FAILURE_GUIDANCE_THRESHOLD_DEFAULT


@dataclass(frozen=True)
class ReadAloudResult:
    handled: bool
    message: str | None = None
    speech_text: str | None = None
    performed: bool = False
    replays_screen_reply: bool = False


@dataclass(frozen=True)
class SessionCommandResult:
    reply: str | None
    should_exit: bool = False
    performed: bool = False
    replays_screen_reply: bool = False


def should_record_asr_observation(
    raw_transcript: str,
    correction: CommandCorrection,
    match: IntentMatch | None,
) -> bool:
    """只记录命令类转写，跳过私聊、凭据、口述和敏感内容。"""
    normalized = normalize_asr_text(raw_transcript).lower()
    if SENSITIVE_ASR_PATTERN.search(normalized):
        return False
    if match is not None and match.intent == "blocked":
        return False
    if match is not None and match.intent in PRIVATE_ASR_INTENTS:
        return False
    if match is not None:
        return True
    return classify_command_family(raw_transcript) is not None


def append_asr_observation(
    raw_transcript: str,
    correction: CommandCorrection,
    match: IntentMatch | None,
    *,
    path: Path = ASR_OBSERVATION_PATH,
) -> bool:
    """追加一行本地 ASR 观测，不保存音频或剪贴板正文。"""
    if not should_record_asr_observation(raw_transcript, correction, match):
        return False
    payload: dict[str, object] = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "raw_transcript": raw_transcript,
        "canonical_transcript": correction.canonical_text,
        "correction_candidate": correction.candidate,
        "correction_confidence": correction.confidence,
        "correction_reason": correction.reason,
        "requires_confirmation": correction.requires_confirmation,
        "intent": match.intent if match is not None else None,
        "rid": match.rid if match is not None else None,
        "risk": match.risk if match is not None else None,
        "path": match.path if match is not None else None,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_APPEND
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor = os.open(path, flags, 0o600)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "a", encoding="utf-8") as stream:
            descriptor = -1
            stream.write(
                json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n"
            )
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    return True


def wait_for_runtime_safety() -> None:
    """在安全输入或锁屏期间停止开始新的录音，状态变化时只提示一次。"""
    last_reason: str | None = None
    while True:
        state = runtime_safety_state()
        if state.safe:
            if last_reason is not None:
                print("运行时安全状态已恢复")
            return
        reason = state.pause_reason
        if reason != last_reason:
            if reason == "screen_locked":
                print("屏幕已锁定，等待解锁后再开始录音")
            elif reason == "secure_input":
                print("检测到安全输入，已暂停麦克风与听写")
            else:
                print("无法确认锁屏状态，已暂停录音")
            last_reason = reason
        time.sleep(0.5)


def ensure_microphone_available() -> None:
    state = microphone_occupancy()
    if state.busy:
        raise MicrophoneBusy(state.device_name)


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

    device = resolve_input_device(query_devices=sd.query_devices)
    print(f"输入设备：{device.name}")
    print("准备好了吗？按 Enter 开始录音...")
    input()
    print("正在录音。再按一次 Enter 结束...")

    stream_options = {
        "samplerate": SAMPLE_RATE,
        "channels": CHANNELS,
        "dtype": "int16",
        "callback": callback,
    }
    if device.index is not None:
        stream_options["device"] = device.index

    with sd.InputStream(
        **stream_options,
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
    print(f"录音时长：{duration:.2f} 秒")
    return output_path


def ensure_transcription_ready(*, model_path: Path = MODEL_PATH) -> None:
    """检查 whisper.cpp 命令和本地 small 权重。"""
    if not WHISPER_CLI.is_file() or not os.access(WHISPER_CLI, os.X_OK):
        raise RuntimeError(f"找不到可执行的 whisper-cli：{WHISPER_CLI}")
    model_file = model_path / WHISPER_MODEL_FILENAME
    if not model_file.is_file():
        raise RuntimeError(f"Whisper 模型目录 {model_path} 缺少：{WHISPER_MODEL_FILENAME}")


def build_whisper_command(audio_path: Path, model_path: Path, output_base: Path) -> list[str]:
    """静音预热和真实转写使用同一套本地 Whisper 参数。"""
    return [
        str(WHISPER_CLI),
        "-m",
        str(model_path / WHISPER_MODEL_FILENAME),
        "-f",
        str(audio_path),
        "-l",
        "zh",
        "-nt",
        "-otxt",
        "-of",
        str(output_base),
        "-np",
        "--prompt",
        build_asr_prompt_hints(),
    ]


def _run_whisper_cli(audio_path: Path, model_path: Path) -> str:
    """调用 whisper-cli 转写 WAV，临时文本用后删除。"""
    lease = whisper_recording_lease(audio_path)
    # 本回合产生的文本与 WAV 一起由租约保护；外部文件入口保持原行为。
    workspace = nullcontext(audio_path.parent) if lease else TemporaryDirectory(
        prefix="dasheng-whisper-", dir=PROJECT_ROOT,
    )
    with workspace as temp_dir:
        output_base = Path(temp_dir) / "transcript"
        command = build_whisper_command(audio_path, model_path, output_base)
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
                **lease,
            )
        except OSError as exc:
            raise RuntimeError("whisper.cpp 转写失败") from exc
        if completed.returncode != 0:
            raise RuntimeError("whisper.cpp 转写失败")
        try:
            return output_base.with_suffix(".txt").read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise RuntimeError("whisper.cpp 没有生成有效转写文本") from exc


REPEAT_COMMAND_PROMPT = "我没听明白，请重说一遍"


class UnclearSpeech(RuntimeError):
    """录音有效，但未识别出明确指令；不等同于模型或执行出错。"""


def transcribe_audio(
    audio_path: Path, *, model_path: Path = MODEL_PATH, preserve_format: bool = False,
) -> str:
    """使用 whisper.cpp small 在本地转写录制好的中文 WAV。"""
    ensure_transcription_ready(model_path=model_path)

    # whisper.cpp 只接收固定格式 WAV；提前拒绝错误格式，避免误导性空结果。
    with wave.open(str(audio_path), "rb") as wav_file:
        if (wav_file.getframerate(), wav_file.getnchannels(), wav_file.getsampwidth()) != (
            SAMPLE_RATE, CHANNELS, 2
        ):
            raise RuntimeError("转写需要 16 kHz 单声道 Int16 WAV")
        if wav_file.getnframes() == 0:
            raise RuntimeError("没有收到麦克风音频数据")

    raw_transcript = _run_whisper_cli(audio_path, model_path)
    # 已进入口述时保留正文标点与内部换行，只移除输出文件末尾换行。
    transcript = raw_transcript.rstrip("\r\n") if preserve_format else normalize_asr_text(raw_transcript)
    if not transcript.strip():
        raise UnclearSpeech("本地转写结果为空，可能没有识别到语音")
    return transcript


def speak_text(
    text: str,
    *,
    say_command: Path = SAY_COMMAND,
    voice: str = SAY_VOICE,
    barge_in_helper: Path | None = BARGE_IN_HELPER,
    rate: float = 1.0,
    stop_requested: Callable[[], bool] | None = None,
    on_listener_started: Callable[[], None] | None = None,
) -> bool:
    """使用 macOS say 朗读；返回是否由停用词提前中止。"""
    text = text.strip()
    if not text:
        raise RuntimeError("朗读文本不能为空")
    if not isinstance(rate, (int, float)) or not 0.8 <= float(rate) <= 1.6:
        raise RuntimeError("语速必须在 0.8–1.6 之间")
    if not say_command.is_file() or not os.access(say_command, os.X_OK):
        raise RuntimeError(f"找不到可执行的 say 命令：{say_command}")
    command = [str(say_command), "-v", voice]
    words_per_minute = round(SAY_BASE_WORDS_PER_MINUTE * float(rate))
    if words_per_minute != SAY_BASE_WORDS_PER_MINUTE:
        command.extend(["-r", str(words_per_minute)])
    command.extend(["-f", "-"])

    if stop_requested is not None and stop_requested():
        return False
    monitor: BargeInMonitor | None = None
    can_listen = barge_in_helper is not None and barge_in_helper.exists()
    if not can_listen and stop_requested is None:
        try:
            completed = subprocess.run(
                command,
                input=text,
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:
            raise RuntimeError("say 朗读失败") from exc
        if completed.returncode != 0:
            raise RuntimeError("say 朗读失败")
        return False

    process: subprocess.Popen[str] | None = None
    try:
        if stop_requested is not None and stop_requested():
            return False
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if process.stdin is None:
            raise RuntimeError("say 朗读失败")
        if stop_requested is not None and stop_requested():
            process.stdin.close()
            return False
        process.stdin.write(text)
        process.stdin.close()

        # 可选停词监听不能挡住出声。朗读和监听仍由同一轮负责停止与清理。
        listening = False
        if (can_listen and barge_in_helper is not None and process.poll() is None
                and (stop_requested is None or not stop_requested())):
            monitor = BargeInMonitor(
                barge_in_helper, timeout=max(10, min(60, len(text) / 3 + 5))
            )
            try:
                monitor.start()
                if on_listener_started is not None:
                    on_listener_started()
                listening = True
            except BargeInError as exc:
                print(f"实时打断不可用：{exc.message}")

        while process.poll() is None:
            if stop_requested is not None and stop_requested():
                return False
            if not listening or monitor is None:
                time.sleep(0.04)
                continue
            try:
                if monitor.poll():
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=2)
                    print("朗读已停止")
                    return True
            except BargeInError as exc:
                # 可选监听失败不打断剩下的语音；退出时仍撤票并回收进程。
                listening = False
                print(f"实时打断不可用：{exc.message}")
        if process.stdout is not None:
            process.stdout.read()
        if process.stderr is not None:
            process.stderr.read()
        process.wait()
        if process.returncode != 0:
            raise RuntimeError("say 朗读失败")
        return False
    except OSError as exc:
        raise RuntimeError("say 朗读失败") from exc
    finally:
        # 先停掉旧的 say，不等监听辅助进程退出才停止出声。
        try:
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=2)
        finally:
            if monitor is not None:
                monitor.close()


def load_env_file(path: Path) -> None:
    """读取简单的 KEY=VALUE 配置，不覆盖已有环境变量。"""
    if not path.is_file():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line.removeprefix("export ").strip()
        key, separator, value = line.partition("=")
        if not separator or not key.strip():
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        os.environ.setdefault(key.strip(), value)


def get_llm_config() -> LLMConfig:
    """从 .env 和内置预设解析 OpenAI 兼容接口配置。"""
    load_env_file(ENV_PATH)
    provider = os.getenv("LLM_PROVIDER", "qwen").strip().lower()
    preset = LLM_PROVIDER_PRESETS.get(provider)
    if preset is None:
        supported = "、".join(LLM_PROVIDER_PRESETS)
        raise LLMRequestConfigurationError(
            f"不支持的 LLM_PROVIDER：{provider}\n可选值：{supported}"
        )

    preset_base_url, preset_model = preset
    base_url = os.getenv("LLM_BASE_URL", "").strip() or preset_base_url
    model = os.getenv("LLM_MODEL", "").strip() or preset_model
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not base_url:
        raise LLMRequestConfigurationError("缺少 LLM_BASE_URL；custom 服务商必须配置该地址")
    if not model:
        raise LLMRequestConfigurationError("缺少 LLM_MODEL；请填写服务商支持的模型名称")
    if not api_key:
        raise LLMRequestConfigurationError(
            "缺少 LLM_API_KEY\n"
            "请先执行：cp .env.example .env\n"
            "然后在 .env 中填写 API Key。"
        )
    return LLMConfig(
        provider=provider,
        base_url=base_url.rstrip("/"),
        model=model,
        api_key=api_key,
    )


# 仅打包 App 安装按其当前语音回合的显式取消检查；终端无需此接线。
check_text_turn_current: Callable[[], None] | None = None


def request_json(
    method: str,
    url: str,
    *,
    api_key: str,
    payload: dict[str, object] | None = None,
    usage_category: str | None = None,
    before_send_check: Callable[[], None] | None = None,
) -> dict[str, object]:
    """调用 OpenAI 兼容 HTTP 接口并返回 JSON 对象。"""
    check_turn = check_text_turn_current if method == "POST" else None
    if check_turn is not None:
        check_turn()
    ensure_cloud_consent()
    if payload is not None:
        payload = _redact_payload(payload)
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    timeout = effective_command_timeout(llm_request_timeout_seconds())
    dispatched = False

    def before_send() -> None:
        nonlocal dispatched
        # 脱敏及传输准备期间可能进入受保护会话或撤回同意，二者都须在发出前确认。
        if before_send_check is not None:
            before_send_check()
        ensure_cloud_consent()
        if check_turn is not None:
            check_turn()
        dispatched = True

    try:
        try:
            result = request_llm_json(
                method, url, api_key=api_key, data=data, timeout=timeout, before_send=before_send,
            )
        finally:
            if dispatched and usage_category is not None:
                try:
                    privacy_usage.record_cloud_request(usage_category)
                except (OSError, ValueError):
                    pass
    except RuntimeError:
        if check_turn is not None:
            check_turn()
        raise
    if check_turn is not None:
        check_turn()
    return result


def _redact_payload(value: object) -> object:
    if isinstance(value, str):
        try:
            return redact_sensitive_text(value, reject_ambiguous=True)
        except AmbiguousSensitiveText:
            raise TextRedactionBlocked() from None
    if isinstance(value, dict):
        return {
            key: _redact_payload(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_payload(item) for item in value]
    return value


class LLMCircuitOpen(RuntimeError):
    """本机在冷却窗口拦下请求，不算新的服务故障。"""


def _ensure_llm_circuit_closed() -> None:
    if time.monotonic() < _llm_circuit_open_until:
        seconds = llm_circuit_open_seconds()
        raise LLMCircuitOpen(
            f"LLM 服务暂时不可用，已熔断 {seconds:g} 秒；本地命令仍可执行"
        )


def _mark_llm_request_failed() -> None:
    global _llm_circuit_open_until
    _llm_circuit_open_until = (
        time.monotonic() + llm_circuit_open_seconds()
    )


def _mark_llm_request_succeeded() -> None:
    global _llm_circuit_open_until
    _llm_circuit_open_until = 0.0


def _prepare_llm_chat_config(config: LLMConfig | None) -> LLMConfig:
    # App 的显式撤回无需再读连接；终端仍可从现有配置加载同意值。
    if _cloud_consent_override is False:
        ensure_cloud_consent()
    config = config or get_llm_config()
    ensure_cloud_consent()
    _ensure_llm_circuit_closed()
    return config


def chat_completion(
    text: str,
    config: LLMConfig | None = None,
    *,
    usage_category: str = "conversation",
    on_success_scope: Callable[[tuple[str, str, str]], None] | None = None,
) -> str:
    """向 OpenAI 兼容接口发送一轮对话并返回助手文字。"""
    text = text.strip()
    if not text:
        raise RuntimeError("对话文本不能为空")
    config = _prepare_llm_chat_config(config)
    system_prompt = os.getenv("LLM_SYSTEM_PROMPT", DEFAULT_SYSTEM_PROMPT).strip()
    try:
        result = request_json(
            "POST",
            f"{config.base_url}/chat/completions",
            api_key=config.api_key,
            payload={
                "model": config.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text},
                ],
                "stream": False,
            },
            usage_category=usage_category,
        )
        content = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        _mark_llm_request_failed()
        raise RuntimeError("LLM API 返回中缺少 choices.message.content") from exc
    except (CloudConsentRequired, TextEgressBlocked, LLMRequestConfigurationError):
        # 请求在本机被拦截，不能算作服务故障。
        raise
    except RuntimeError:
        _mark_llm_request_failed()
        raise
    if not isinstance(content, str) or not content.strip():
        _mark_llm_request_failed()
        raise RuntimeError("LLM API 返回了空回复")
    _mark_llm_request_succeeded()
    if on_success_scope is not None:
        on_success_scope(config.conversation_scope())
    return content.strip()


def chat_from_system_prompt(
    system_prompt: str,
    user_text: str,
    config: LLMConfig | None = None,
    *,
    usage_category: str = "conversation",
    before_send_check: Callable[[], None] | None = None,
) -> str:
    """使用固定低温配置回答已有本地上下文，不新增供应商。"""
    system_prompt = system_prompt.strip()
    user_text = user_text.strip()
    if not system_prompt or not user_text:
        raise RuntimeError("LLM 上下文不能为空")
    config = _prepare_llm_chat_config(config)
    try:
        result = request_json(
            "POST",
            f"{config.base_url}/chat/completions",
            api_key=config.api_key,
            payload={
                "model": config.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_text},
                ],
                "temperature": 0,
                "stream": False,
            },
            usage_category=usage_category,
            before_send_check=before_send_check,
        )
        content = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        _mark_llm_request_failed()
        raise RuntimeError("LLM API 返回中缺少 choices.message.content") from exc
    except (CloudConsentRequired, TextEgressBlocked, LLMRequestConfigurationError):
        # 请求在本机被拦截，不能把用户的同意设置算成服务故障。
        raise
    except RuntimeError:
        _mark_llm_request_failed()
        raise
    if not isinstance(content, str) or not content.strip():
        _mark_llm_request_failed()
        raise RuntimeError("LLM API 返回了空回复")
    _mark_llm_request_succeeded()
    return content.strip()


def classify_text(text: str) -> dict[str, object]:
    """供命令行验收 Top 50 意图识别，不执行命中的系统操作。"""
    correction = correct_command_text(text)
    match = match_intent(correction.canonical_text)
    correction_fields = {
        "canonical_text": correction.canonical_text,
        "correction_candidate": correction.candidate,
        "correction_confidence": correction.confidence,
        "requires_confirmation": correction.requires_confirmation,
    }
    if match is None:
        return {"matched": False, "text": text, **correction_fields}
    return {
        "matched": True,
        "text": text,
        **correction_fields,
        "intent": match.intent,
        "slots": match.slots,
        "rid": match.rid,
        "risk": match.risk,
        "path": match.path,
        "confidence": match.confidence,
    }


def unsupported_plan_reason(plan: TaskPlan, executor: StepExecutor) -> str | None:
    check = getattr(executor, "unsupported_reason", None)
    if not callable(check):
        return None
    for step in plan.steps:
        reason = check(step)
        if isinstance(reason, str) and reason:
            return f"第 {step.index} 步「{step.description}」：{reason}。计划未执行"
    return None


def preview_plan_text(text: str) -> dict[str, object]:
    """仅用现有识别规则与计划生成器查看结构化候选。"""
    empty: dict[str, object] = {"executed": False, "steps": []}
    correction = correct_command_text(text)
    if correction.requires_confirmation:
        return {**empty, "status": "needs_correction_confirmation"}
    match = match_intent(correction.canonical_text)
    if match is not None and match.path == "blocked":
        return {**empty, "status": "rejected"}
    builders = {
        "agent.multi_action": build_multi_action_plan,
        "agent.cross_app_transfer": build_cross_app_plan,
    }
    builder = builders.get(match.intent) if match is not None else None
    if builder is None:
        return {**empty, "status": "not_a_plan"}
    try:
        plan = builder(match)
        preview = describe_plan_preview(plan)
        if match.intent == "agent.multi_action":
            reason = unsupported_plan_reason(plan, ExistingActionExecutor())
            if reason:
                return {**empty, "status": "invalid_plan", "reason": reason}
        return preview
    except ValueError as exc:
        return {**empty, "status": "invalid_plan", "reason": str(exc)}


def list_llm_models(config: LLMConfig | None = None) -> list[str]:
    """列出 OpenAI 兼容接口当前 Key 可用的模型。"""
    config = config or get_llm_config()
    result = request_json(
        "GET",
        f"{config.base_url}/models",
        api_key=config.api_key,
    )
    models = result.get("data")
    if not isinstance(models, list):
        raise RuntimeError("LLM API 的 /models 返回中缺少 data 列表")

    model_ids = [
        item["id"]
        for item in models
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    ]
    if not model_ids:
        raise RuntimeError("LLM API 没有返回可用模型")
    return sorted(model_ids)


CLI_MODES = {
    "--help": "",
    "--version": "",
    "--list-models": "",
    "--list-input-devices": "",
    "--permission-status": "",
    "--classify-text": "文本",
    "--preview-plan": "多步指令",
    "--ask-text": "问题",
    "--say-text": "文本",
    "--export-aliases": "文件",
    "--import-aliases": "文件",
    "--list-learned-app-aliases": "",
    "--forget-learned-app-alias": "完整口令",
}


def parse_cli_mode(args: list[str]) -> tuple[str | None, str]:
    """只有无参数才进入录音；先拒绝拼错、缺值和混用的模式。"""
    if not args:
        return None, ""
    mode = args[0]
    value_label = CLI_MODES.get(mode)
    value = args[1] if len(args) == 2 else ""
    if (value_label is None or len(args) != (2 if value_label else 1)
            or (value_label and (not value.strip() or value.startswith("-")))):
        raise SystemExit("参数无效；每次只可独立使用一种模式。运行 python main.py --help 查看用法。")
    return mode, value


def normalize_session_phrase(text: str) -> str:
    """归一化会话命令，只移除空白和常见标点。"""
    return re.sub(r"[\s，。！？、,.!?]", "", text)


def is_exit_command(text: str) -> bool:
    """只接受明确的退出短语，避免误伤“退出某应用”等普通文本。"""
    return normalize_session_phrase(text) in {"退出对话", "结束对话"}


def read_clipboard_text(*, pbpaste_command: Path = PBPASTE_COMMAND) -> str:
    """只读获取剪贴板文本，不向终端输出正文。"""
    try:
        completed = subprocess.run(
            [str(pbpaste_command)],
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, UnicodeError) as exc:
        raise RuntimeError("读取剪贴板失败") from exc
    if completed.returncode != 0:
        raise RuntimeError("读取剪贴板失败")
    return completed.stdout.strip()


def read_aloud_action(text: str) -> str | None:
    """只识别明确来源，不读取剪贴板或改变待确认状态。"""
    normalized = normalize_asr_text(text)
    structural = normalized.replace("一下", "").replace("的", "")
    if re.fullmatch(r"(?:朗读|读|念)(?:上一条|刚才)回复(?:内容)?", structural):
        return "previous"
    if re.fullmatch(r"(?:朗读|读|念)(?:剪贴板|剪贴板上)(?:内容)?", structural):
        return "clipboard"
    if re.fullmatch(r"(?:朗读|读|念)选中(?:内容)?", structural):
        return None
    match = canonicalize_unique(normalized, READ_ALOUD_CANDIDATES)
    if match.confidence == "low":
        return "unclear"
    if match.confidence not in ("exact", "high"):
        return None
    if match.candidate in CLIPBOARD_READ_CANDIDATES:
        return "clipboard"
    return {"读一下上一条回复": "previous", "全读": "all", "不读": "cancel"}.get(match.candidate)


def handle_read_aloud_command(text: str, state: SessionState) -> ReadAloudResult:
    """识别明确来源的朗读命令，正文只进入待朗读字段。"""
    action = read_aloud_action(text)
    if action == "unclear":
        state.pending_read_text = None
        return ReadAloudResult(handled=True, message=COMMON_COMMAND_CLARIFICATION,
                               speech_text=None if state.silent_mode else COMMON_COMMAND_CLARIFICATION)
    is_clipboard, is_previous_reply = action == "clipboard", action == "previous"
    is_full_read, is_cancel_read = action == "all", action == "cancel"
    if state.silent_mode and (is_previous_reply or is_clipboard or is_full_read):
        state.pending_read_text = None
        return ReadAloudResult(
            handled=True,
            message="当前是静音模式，请先恢复朗读",
        )

    if state.pending_read_text is not None:
        if is_full_read:
            pending_text = state.pending_read_text
            state.pending_read_text = None
            return ReadAloudResult(
                handled=True,
                message=f"正在朗读剪贴板内容，共 {len(pending_text)} 个字符。",
                speech_text=pending_text,
                performed=True,
            )
        if is_cancel_read:
            state.pending_read_text = None
            return ReadAloudResult(
                handled=True,
                message="已取消朗读",
                speech_text="已取消朗读",
            )
        state.pending_read_text = None

    if is_previous_reply:
        if state.last_reply is None:
            return ReadAloudResult(
                handled=True,
                message="还没有可朗读的上一条回复",
                speech_text="还没有可朗读的上一条回复",
            )
        return ReadAloudResult(
            handled=True,
            message="正在朗读上一条回复。",
            speech_text=state.last_reply,
            performed=True,
            replays_screen_reply=state.last_reply_from_screen,
        )
    if is_clipboard:
        try:
            clipboard_text = read_clipboard_text()
        except RuntimeError:
            return ReadAloudResult(
                handled=True,
                message="读取剪贴板失败，请稍后重试",
                speech_text="读取剪贴板失败，请稍后重试",
            )
        if not clipboard_text:
            return ReadAloudResult(
                handled=True,
                message="剪贴板没有可朗读的文本",
                speech_text="剪贴板没有可朗读的文本",
            )
        if len(clipboard_text) > LONG_READ_THRESHOLD:
            state.pending_read_text = clipboard_text
            prompt = (
                f"剪贴板共 {len(clipboard_text)} 个字符，"
                "内容较长，要全读吗？"
            )
            return ReadAloudResult(
                handled=True,
                message=prompt,
                speech_text=prompt,
            )
        return ReadAloudResult(
            handled=True,
            message=f"剪贴板共 {len(clipboard_text)} 个字符，正在朗读。",
            speech_text=clipboard_text,
            performed=True,
        )
    return ReadAloudResult(handled=False)


def session_command_action(text: str) -> str | None:
    """先决定会话动作；判断阶段不读写会话状态。"""
    if is_exit_command(text):
        return "exit"
    normalized = normalize_session_phrase(text)
    if normalized in {"别出声只显示文字", "进入静音模式"}:
        return "mute"
    if normalized in {"恢复朗读", "关闭静音模式"}:
        return "unmute"
    if normalized in {"再说一遍", "重复一遍", "刚才说什么"}:
        return "repeat"
    return None


def handle_session_command(text: str, state: SessionState) -> SessionCommandResult:
    """处理会改变当前会话状态的命令，返回回复和是否退出。"""
    action = session_command_action(text)
    if action == "exit":
        return SessionCommandResult(None, should_exit=True)
    if action == "mute":
        state.silent_mode = True
        return SessionCommandResult(
            "已进入静音模式，之后只显示文字",
            performed=True,
        )
    if action == "unmute":
        state.silent_mode = False
        return SessionCommandResult("已恢复语音朗读", performed=True)
    if action == "repeat":
        if state.last_reply is None:
            return SessionCommandResult("还没有可重复的回复")
        return SessionCommandResult(
            state.last_reply, performed=True, replays_screen_reply=state.last_reply_from_screen,
        )
    return SessionCommandResult(None)


def is_detail_followup(text: str) -> bool:
    return normalize_session_phrase(text) in DETAIL_FOLLOWUP_PHRASES


def handle_detail_followup(
    text: str,
    previous: ConversationContext | None,
) -> SessionCommandResult:
    if not is_detail_followup(text):
        return SessionCommandResult(None)
    if previous is None or previous.consent_generation != _cloud_consent_generation:
        return SessionCommandResult("还没有可展开的上一轮问答")
    config = _prepare_llm_chat_config(None)
    if config.conversation_scope() != previous.scope:
        return SessionCommandResult("还没有可展开的上一轮问答")

    def check_consent_generation() -> None:
        if previous.consent_generation != _cloud_consent_generation:
            raise TextTurnCancelled()

    system_prompt = os.getenv(
        "LLM_SYSTEM_PROMPT",
        DEFAULT_SYSTEM_PROMPT,
    ).strip()
    system_prompt += (
        "\n本轮用户要求详细说明：请给出更完整、结构清楚的回答，"
        "最多约 300 个中文字符，避免重复空话。"
    )
    context = (
        f"用户原问题：{previous.question}\n"
        f"你上一条回复：{previous.reply}"
    )
    reply = chat_from_system_prompt(
        system_prompt, context, config=config, before_send_check=check_consent_generation,
    )
    check_consent_generation()
    return SessionCommandResult(reply, performed=True)


def respond(
    text: str,
    state: SessionState,
    *,
    speaking_label: str,
    remember: bool = True,
) -> None:
    """显示助手回复，并在非静音模式下朗读。"""
    print(f"助手回复：{text}")
    if remember:
        state.remember_reply(text)
    if state.silent_mode:
        print("[静音模式] 跳过语音朗读")
        return
    print(speaking_label)
    speak_text(text)


def runtime_safety_block_reason() -> str | None:
    try:
        safety = runtime_safety_state()
    except Exception:
        return "state_check_failed"
    return None if safety.safe else safety.pause_reason or "state_check_failed"


def require_text_egress_safe() -> None:
    if (reason := runtime_safety_block_reason()) is not None:
        raise TextEgressBlocked(reason)


# 只有打包 App 引擎接管此入口；终端保持原安全行为。
locked_plan_can_run_locally: Callable[[], bool] | None = None
# 普通多步计划开始时由 App 先显示全列表；终端保持原反馈。
present_plan_started: Callable[[TaskPlan], None] | None = None


def runtime_guarded_executor(executor: StepExecutor) -> StepExecutor:
    can_run = locked_plan_can_run_locally

    def block_reason(step: TaskStep) -> str | None:
        reason = runtime_safety_block_reason()
        if (can_run is not None and reason in {"screen_locked", "screen_lock_unknown"}
                and is_local_background_step(step) and can_run()):
            return None
        return reason

    def execute(step: TaskStep, shared: Mapping[str, object]) -> StepOutcome:
        reason = block_reason(step)
        if reason is None:
            return executor(step, shared)
        return StepOutcome.failure(
            "锁屏或安全输入状态不允许继续执行",
            data={"safety_block_reason": reason, "defer_before_execution": can_run is not None},
        )

    if can_run is not None:
        execute.locked_plan_gate = block_reason
    cancelled = vars(executor).get("plan_cancelled") if hasattr(executor, "__dict__") else None
    if callable(cancelled):
        execute.plan_cancelled = cancelled
    return execute


def store_orchestration_progress(progress: OrchestrationProgress, state: SessionState) -> None:
    if progress.session is not None and progress.session.pending_kind == "locked":
        state.deferred_orchestration = progress.session
        state.pending_orchestration = None
    else:
        state.pending_orchestration = progress.session
    state.last_undo = (
        UndoRecord(label="最近编排", snapshots=progress.undo_snapshots)
        if progress.undo_snapshots and not _lock_was_attempted(progress) else None
    )


def present_orchestration(
    progress: OrchestrationProgress,
    state: SessionState,
    *,
    label: str,
    state_is_current: bool = False,
) -> None:
    """显示计划/结果，并保存等待用户确认或澄清的编排。"""
    print(label)
    print(f"助手回复：{progress.message}")
    state.remember_reply(progress.message)
    if not state_is_current:
        store_orchestration_progress(progress, state)
    if state.silent_mode:
        print("[静音模式] 跳过语音朗读")
        return
    if progress.safety_block_reason is not None or (
        locked_plan_can_run_locally is not None and runtime_safety_block_reason() is not None
    ):
        print("[安全暂停] 跳过语音反馈")
        return
    if _lock_was_attempted(progress):
        print("[锁屏后] 跳过语音反馈")
        return
    print("正在朗读编排结果...")
    speak_text(progress.speech_text)


def _lock_was_attempted(progress: OrchestrationProgress) -> bool:
    return progress.lock_attempted or any(
        item.step.intent == "sys.power"
        and item.step.slots.get("action") == "lock"
        for item in progress.completed
    )


def orchestration_executor(session: OrchestrationSession) -> object:
    if any(step.intent.startswith("cross_app.") for step in session.plan.steps):
        return CrossAppActionExecutor(
            lambda system_prompt, user_text: chat_from_system_prompt(
                system_prompt,
                user_text,
                usage_category="cross_app",
                before_send_check=require_text_egress_safe,
            ),
            check_safety=runtime_safety_block_reason,
        )
    return ExistingActionExecutor(check_safety=runtime_safety_block_reason)


def _standalone_risk_executor(
    executor: StepExecutor,
    session: OrchestrationSession,
    *,
    request: str,
    confirmation: str,
    source: str,
) -> StepExecutor:
    """独立终端无 App 事件适配器，但实际执行的高风险步骤仍须写同一强审计。"""
    def execute(step: TaskStep, shared: Mapping[str, object]) -> StepOutcome:
        if step.risk not in risk_audit.RISK_LEVELS:
            return executor(step, shared)
        audit_id = risk_audit.new_audit_id()

        def audit(event: str, status: str, result: str = "") -> None:
            risk_audit.append_event(
                event=event, audit_id=audit_id, step_index=step.index,
                transcript=request, normalized_transcript=normalize_asr_text(request),
                intent=step.intent, risk=step.risk,
                key_parameters=render_confirmation_summary(step, session.completed),
                confirmation_source=source, confirmation_transcript=confirmation,
                status=status, result=result,
            )

        try:
            audit("action_started", "running")
        except risk_audit.RiskAuditError:
            return StepOutcome.failure("高风险动作审计记录失败，未执行")
        try:
            outcome = executor(step, shared)
        except Exception:
            try:
                audit("action_finished", "failure", "执行抛出异常")
            except risk_audit.RiskAuditError:
                return StepOutcome.failure("动作可能已执行，但审计结果写入失败")
            raise
        try:
            status = "success" if outcome.ok and outcome.validated else "failure"
            audit("action_finished", status, outcome.message)
        except risk_audit.RiskAuditError:
            return StepOutcome.failure("动作可能已执行，但审计结果写入失败")
        return outcome

    return execute


def _audit_fastpath_action(
    intent: str,
    risk: str,
    action: Callable[[], str | None],
) -> str | None:
    result = action()
    if result is None:
        return None
    try:
        action_audit.append_completed_action(
            intent=intent,
            risk=risk,
            source="fastpath",
        )
    except action_audit.ActionAuditError:
        return "动作可能已执行，但审计记录失败；请检查本机存储权限"
    return result


def _audit_structured_action(
    intent: str,
    risk: str,
    succeeded: bool,
    *,
    result_code: str | None = None,
) -> str | None:
    if risk not in action_audit.LOW_RISK_LEVELS:
        return None
    try:
        action_audit.append_completed_action(
            intent=intent,
            risk=risk,
            source="single_step",
            status="succeeded" if succeeded else "failed",
            result_code=result_code or ("ok" if succeeded else "failed"),
        )
    except action_audit.ActionAuditError:
        return "动作可能已执行，但审计记录失败；请检查本机存储权限"
    return None


def perform_recent_undo(state: SessionState, *, expected_hud_token: str | None = None) -> None:
    record = state.last_undo
    if expected_hud_token is not None and (record is None or record.hud_token != expected_hud_token):
        respond("撤销入口已变更，未执行撤销。", state, speaking_label="正在朗读撤销提示...")
        return
    result = undo_last(record, before_restore=runtime_safety_block_reason)
    if state.last_undo is record:
        if result.success:
            state.last_undo = None
        elif record is not None and result.restored:
            # 撤销按逆序执行，只留下尚未确认恢复的快照。
            remaining = record.snapshots[:-len(result.restored)]
            state.last_undo = replace(record, snapshots=remaining) if remaining else None
    if result.safety_block_reason is not None:
        present_orchestration(
            OrchestrationProgress(
                message=result.message,
                speech_text="",
                session=None,
                undo_snapshots=state.last_undo.snapshots if state.last_undo is not None else (),
                safety_block_reason=result.safety_block_reason,
            ),
            state,
            label="安全暂停",
        )
        return
    audit_warning = _audit_structured_action(
        "agent.undo_last",
        "R1",
        result.success,
    )
    respond(
        audit_warning or result.message,
        state,
        speaking_label="正在朗读撤销结果...",
    )


def _answer_screen_context(
    system_prompt: str, user_text: str, *, recheck_source: Callable[[], None] | None = None,
) -> str:
    def before_send() -> None:
        require_text_egress_safe()
        if recheck_source is not None:
            recheck_source()
            require_text_egress_safe()

    return chat_from_system_prompt(
        system_prompt, user_text, usage_category="screen_context",
        before_send_check=before_send if recheck_source is not None else require_text_egress_safe,
    )


def present_screen_context_result(
    result: ScreenContextResult, state: SessionState, *, terminal_output: bool = True,
) -> None:
    print("命中屏幕理解")
    if terminal_output and result.message is not None:
        print(f"助手回复：{result.message}")
    state.remember_reply(result.message or result.speech_text, from_screen=True)
    if result.speech_text is not None:
        if state.silent_mode:
            print("[静音模式] 跳过语音朗读")
        else:
            print("正在朗读屏幕理解结果...")
            speak_text(result.speech_text)


def _same_app_alias_target(target: LearnedAppAlias, requested_name: str) -> bool:
    # 若后来安装了有冲突的同名 App，旧说法不能静默指向其中之一。
    literal = fastpath.resolve_app_path(requested_name)
    if literal.match_count and (literal.match_count != 1 or literal.path != target.path):
        return False
    exact = fastpath.resolve_app_path(target.name)
    return (
        exact.match_count == 1 and exact.path == target.path
        and fastpath.read_learnable_app_identity(target.name, target.path) == target
    )


def _app_alias_cancelled(state: SessionState) -> bool:
    return state.app_alias_text_replayed or (
        state.app_alias_turn_aborted is not None and state.app_alias_turn_aborted()
    )


def _use_app_alias_offer(offer: AppAliasOffer, state: SessionState) -> str:
    target = offer.target

    def refusal() -> str | None:
        if _app_alias_cancelled(state):
            return "应用确认已取消"
        if monotonic_app_alias_time() >= offer.expires_at:
            return "应用确认已过期"
        return None

    if blocked := refusal():
        return f"{blocked}，请重新发起；没有打开或记住任何应用。"
    try:
        if resolve_alias(offer.expression) is not None or not _same_app_alias_target(target, offer.requested_name):
            return "应用目标已变或说法有冲突；没有打开或记住任何应用。"
        before = fastpath.read_exact_app_state(target.bundle_id, target.path)
        if target.signature is not None and not _same_app_alias_target(target, offer.requested_name):
            return "应用目标已变或说法有冲突；没有打开或记住任何应用。"
    except (AliasError, RuntimeError, OSError):
        return "未能核实指定应用；没有打开或记住任何应用。"
    if runtime_safety_block_reason() is not None:
        return "安全状态发生变化；没有打开或记住任何应用。"
    if blocked := refusal():
        return f"{blocked}，请重新发起；没有打开或记住任何应用。"
    try:
        fastpath.open_app_path(target.path)
    except (RuntimeError, OSError):
        return _audit_structured_action("app.open", "R1", False) or "打开应用失败，未记住这个说法。"
    try:
        after = fastpath.read_exact_app_state(target.bundle_id, target.path, wait=True)
        observed = ((before == "absent" and after in ("running", "frontmost"))
                    or (before == "running" and after == "frontmost"))
        if observed and target.signature is not None:
            observed = _same_app_alias_target(target, offer.requested_name)
    except (RuntimeError, OSError):
        observed = False
    if warning := _audit_structured_action("app.open", "R1", observed):
        return warning
    if not observed or runtime_safety_block_reason() is not None:
        return f"已请求打开 {offer.label}，未能确认本轮的打开效果，没有记住这个说法。"
    def before_replace() -> None:
        reason = "安全状态发生变化" if runtime_safety_block_reason() is not None else refusal()
        if reason is not None:
            raise AliasError(reason)

    if blocked := refusal():
        return f"已打开 {offer.label}，但{blocked}，没有记住这个说法。"
    try:
        save_learned_app_alias(offer.expression, target, before_replace=before_replace)
    except AliasError:
        if blocked := refusal():
            return f"已打开 {offer.label}，但{blocked}，没有记住这个说法。"
        return f"已打开 {offer.label}，但没能保存这个说法。"
    return f"已打开 {offer.label}，并记住「{offer.expression}」。"


def _open_learned_app(target: LearnedAppAlias, requested_name: str, state: SessionState) -> str:
    try:
        if not _same_app_alias_target(target, requested_name):
            return "已记住的应用目标不存在、已变更或有重名冲突，未打开。"
        if runtime_safety_block_reason() is not None:
            return "安全状态发生变化，未打开应用。"
        if state.app_alias_turn_aborted is not None and state.app_alias_turn_aborted():
            return "本轮已取消，未打开应用。"
        fastpath.open_app_path(target.path)
    except (RuntimeError, OSError):
        return _audit_structured_action("app.open", "R1", False) or "打开已记住的应用失败。"
    return _audit_structured_action("app.open", "R1", True) or f"已打开 {target.name}。"


def _manage_learned_app_alias(text: str) -> str | None:
    clean = app_alias_input_text(text)
    if clean == COMMAND_ALIAS_BROWSE or (removal := COMMAND_ALIAS_DELETE.fullmatch(clean)):
        try:
            if clean == COMMAND_ALIAS_BROWSE:
                aliases = load_learned_commands()
                return ("已记住的命令说法：" + "；".join(f"「{k}」→ {v}" for k, v in aliases.items())
                        if aliases else "没有已记住的命令说法。")
            if delete_learned_command(removal["expression"]):
                return f"已忘记「{removal['expression']}」。"
            return "没有找到这个已记住的命令说法。"
        except AliasError:
            return "无法读取或更新已记住的命令说法。"
    removal = APP_ALIAS_DELETE.fullmatch(clean)
    if clean != APP_ALIAS_BROWSE and removal is None:
        return None
    try:
        if removal is not None:
            expression = removal["expression"]
            if delete_learned_app_alias(expression):
                return f"已忘记「{expression}」。"
            return "没有找到这个已记住的应用说法；手工别名未改变。"
        aliases = load_learned_app_aliases()
    except AliasError:
        return "无法读取或更新已记住的应用说法。"
    if not aliases:
        return "没有已记住的应用说法。"
    return "已记住的应用说法：" + "；".join(f"「{expression}」→ {app.name}" for expression, app in aliases.items())


def _respond_app_alias(reply: str, state: SessionState) -> None:
    state.private_app_alias_reply = True
    respond(reply, state, speaking_label="正在朗读应用说法...", remember=False)


def _respond_extended_system(intent_match: IntentMatch | None, state: SessionState, *,
                             check_current: Callable[[], None] | None = None) -> bool:
    if check_current is not None:
        check_current()

    def execute() -> str | None:
        if check_current is None:
            return handle_extended_system_shortcut(intent_match)
        return handle_extended_system_shortcut(intent_match, before_run=check_current)

    reply = _audit_fastpath_action(
        intent_match.intent if intent_match is not None else "single_step",
        intent_match.risk if intent_match is not None else "R1",
        execute,
    )
    if reply is None:
        return False
    print("命中扩展系统控制快捷指令")
    respond(reply, state, speaking_label="正在朗读系统控制结果...")
    return True


def _respond_appearance(intent_match: IntentMatch | None, state: SessionState, *,
                        check_current: Callable[[], None] | None = None) -> bool:
    if check_current is not None:
        check_current()

    def execute() -> str | None:
        try:
            if check_current is None:
                return handle_appearance_command(intent_match)
            return handle_appearance_command(intent_match, before_write=check_current)
        except RuntimeError as exc:
            return str(exc)

    reply = _audit_fastpath_action(
        intent_match.intent if intent_match is not None else "sys.appearance.toggle",
        intent_match.risk if intent_match is not None else "R1",
        execute,
    )
    if reply is None:
        return False
    print("命中外观模式快路径")
    respond(reply, state, speaking_label="正在朗读外观模式结果...")
    return True


def _respond_system_time(intent_match: IntentMatch, state: SessionState, *,
                         check_current: Callable[[], None] | None = None) -> bool:
    if check_current is not None:
        check_current()
    try:
        reply = _audit_fastpath_action(intent_match.intent, intent_match.risk, query_current_time)
    except ClockReadError as exc:
        reply = str(exc)
    print("命中系统状态快路径")
    respond(reply or "状态查询失败：无法读取本机时间", state, speaking_label="正在朗读结果...")
    return True


def _confirm_semantic(offer: PendingSemanticIntent, answer: str, state: SessionState) -> None:
    match = offer.match
    reply = REPEAT_COMMAND_PROMPT
    state.private_app_alias_reply = True
    if (not state.app_alias_text_replayed and not state.dictation_mode
            and state.pending_orchestration is None and state.pending_read_text is None
            and is_semantic_confirmation(answer)):
        succeeded = False
        verified_for_learning = False
        shortcut_completed = False

        def shortcut_finished() -> None:
            nonlocal shortcut_completed
            shortcut_completed = True

        def appearance_verified() -> None:
            nonlocal verified_for_learning
            verified_for_learning = True

        try:
            offer.check_current()
            if resolve_alias(offer.transcript) is not None:
                raise TextTurnCancelled()
            if match.intent == "sys.nightshift.set":
                reply = handle_extended_system_shortcut(
                    match, before_run=offer.check_current, after_run=shortcut_finished,
                ) or REPEAT_COMMAND_PROMPT
                if shortcut_completed:
                    # 进程退出码不是夜览真实状态。明确区分运行、回读和学习。
                    reply = "已运行对应的夜览快捷指令，但无法核实系统夜览状态，未记住这个说法。"
            elif match.intent == "sys.appearance.toggle":
                reply = handle_appearance_command(
                    match, before_write=offer.check_current, after_verified_change=appearance_verified,
                )
                succeeded = reply is not None
                if succeeded and not verified_for_learning:
                    reply += "。本次没有发生新的可核实变更，未记住这个说法。"
            elif match.intent == "sys.status.query":
                offer.check_current()
                reply = query_current_time()
                succeeded = verified_for_learning = True
        except TextTurnCancelled:
            reply = REPEAT_COMMAND_PROMPT
        except (RuntimeError, OSError) as exc:
            reply = str(exc)
        warning = (
            _audit_structured_action(match.intent, match.risk, False, result_code="effect_unverified")
            if shortcut_completed else _audit_structured_action(match.intent, match.risk, succeeded)
        )
        if warning:
            reply = warning
        elif succeeded and verified_for_learning:
            try:
                save_learned_command(offer.transcript, offer.command, before_replace=offer.check_current)
                reply += "。已在本机记住这个说法。"
            except (AliasError, TextTurnCancelled, OSError):
                reply += "。本次没有记住这个说法。"
    respond(reply or REPEAT_COMMAND_PROMPT, state, speaking_label="正在朗读结果...", remember=False)


def run_voice_turn(state: SessionState) -> bool:
    """完成一次录音和回复；返回是否继续连续会话。"""
    state.turn_replays_screen_reply = False
    state.private_app_alias_reply = False
    state.pending_semantic = None
    # 只允许本轮明确追问继承上一轮成功问答；其他回合不能保留旧上下文。
    previous_conversation, state.last_conversation = state.last_conversation, None
    if (state.pending_app_alias is not None or state.semantic_offer is not None) and runtime_safety_block_reason() is not None:
        state.take_app_alias_offer()
        state.semantic_offer = None
    wait_for_runtime_safety()
    paragraph_sentences = (
        dictation_paragraph_sentences()
        if state.dictation_mode
        else DICTATION_PARAGRAPH_SENTENCES_DEFAULT
    )
    dictation_context: TextSelectionContext | None = None
    dictation_context_error: PermissionUnavailable | None = None
    if state.dictation_mode:
        try:
            dictation_context = read_text_context()
        except PermissionUnavailable as exc:
            dictation_context_error = exc
    with recording_workspace(PROJECT_ROOT) as recording_path:
        audio_path = record_audio(recording_path)
        print("正在使用本地 Whisper small 转写...")
        try:
            if state.dictation_mode and not (
                state.pending_orchestration is not None
                and state.pending_orchestration.pending_kind == "confirm"
            ):
                transcript = transcribe_audio(audio_path, preserve_format=True)
            else:
                transcript = transcribe_audio(audio_path)
        except UnclearSpeech:
            transcript = ""
        if state.dictation_mode and transcript:
            transcript = insert_dictation_paragraphs(
                transcript,
                sentences_per_paragraph=paragraph_sentences,
            )
    semantic, state.pending_semantic = state.pending_semantic, None
    current_safety = runtime_safety_state()
    if not current_safety.safe:
        state.take_app_alias_offer()
        state.semantic_offer = None
        wait_for_runtime_safety()
        print("运行时安全状态发生变化，本轮转写已丢弃")
        return True
    # 确认只绑定下一轮收到的输入，低置信度/继续任务等早退也会消耗旧提示。
    semantic_offer, state.semantic_offer = state.semantic_offer, None
    if semantic_offer is not None:
        _confirm_semantic(semantic_offer, transcript, state)
        return True
    offer = state.take_app_alias_offer()
    pending_confirmation = (
        state.pending_orchestration is not None
        and state.pending_orchestration.pending_kind == "confirm"
    )
    # 确认回合一律交回当前卡片判定，不能走普通重说或换模式而保留旧卡。
    ordinary_command = not state.dictation_mode and not pending_confirmation
    if not transcript and ordinary_command:
        state.take_app_alias_offer()
        respond(REPEAT_COMMAND_PROMPT, state, speaking_label="正在朗读重说提示...", remember=False)
        return True
    print(f"识别结果：{transcript}")

    correction = correct_command_text(transcript)
    alias_target = None
    if state.dictation_mode:
        working_transcript = transcript
        intent_match = match_intent(
            working_transcript,
            {"mode": "dictate"},
        )
    else:
        working_transcript = (
            correction.canonical_text
            if correction.confidence in {"exact", "high", "low"}
            else transcript
        )
        if ordinary_command and correction.confidence != "low":
            try:
                alias_target = resolve_alias(working_transcript)
            except AliasError:
                print("语音别名文件读取失败，继续使用普通命令")
        intent_match = match_intent(alias_target or working_transcript)
    # 原始说法可能成为私有别名，不复制到 ASR 观测文件。
    if (
        (intent_match is None or intent_match.intent != "app.open")
        and offer is None and semantic is None and alias_target is None
        and not is_local_app_alias_input(transcript)
        and should_record_asr_observation(transcript, correction, intent_match)
    ):
        try:
            append_asr_observation(transcript, correction, intent_match)
        except OSError:
            print("ASR 观测日志写入失败，不影响本轮")

    if ordinary_command and correction.confidence == "low":
        print(
            f"ASR候选纠正：{correction.canonical_text}（低置信）"
        )
        prompt = (
            f"我听到的是「{transcript}」，可能是「{correction.canonical_text}」。"
            "请再重复一次完整指令"
        )
        respond(prompt, state, speaking_label="正在朗读确认提示...")
        return True
    if (
        ordinary_command
        and correction.confidence == "high"
        and correction.canonical_text != transcript
    ):
        print(f"ASR命令归一：{transcript} -> {correction.canonical_text}")

    if ordinary_command and locked_plan_can_run_locally is not None:
        resume_request = normalize_asr_text(working_transcript).strip("。！？，.!?, ")
        if resume_request == "取消暂停任务":
            state.deferred_orchestration = None
            respond("已清除暂停的任务", state, speaking_label="正在朗读取消结果...")
            return True
        if resume_request == "继续任务" and state.pending_orchestration is None:
            suspended = state.deferred_orchestration
            if suspended is None:
                respond("没有暂停的任务", state, speaking_label="正在朗读任务状态...")
            else:
                state.deferred_orchestration = None
                progress = resume_locked_plan(suspended, runtime_guarded_executor(orchestration_executor(suspended)))
                present_orchestration(progress, state, label="继续暂停任务")
            return True

    if ordinary_command:
        if state.pending_orchestration is None:
            answer = app_alias_input_text(transcript)
            if is_semantic_confirmation(transcript) and answer not in APP_ALIAS_CONFIRMATIONS:
                respond(REPEAT_COMMAND_PROMPT, state, speaking_label="正在朗读重说提示...", remember=False)
                return True
            if answer in APP_ALIAS_CONFIRMATIONS:
                reply = (_use_app_alias_offer(offer, state) if offer is not None
                         else "现在没有待确认的应用。")
                _respond_app_alias(reply, state)
                return True
            if offer is not None and answer in APP_ALIAS_DECLINES:
                _respond_app_alias("已取消，没有打开或记住应用。", state)
                return True
            management = _manage_learned_app_alias(transcript)
            if management is not None:
                _respond_app_alias(management, state)
                return True
        if alias_target is not None:
            print(f"命中语音别名：{working_transcript} -> {alias_target}")
            working_transcript = alias_target
        if intent_match is None and unmatched_intent_guard(working_transcript) is not None:
            respond(COMMON_COMMAND_CLARIFICATION, state, speaking_label="正在朗读提示...")
            return True

    if semantic is not None:
        # 只能来自同一轮主动语音；本机已明确的新命中或仍待澄清的上下文优先。
        if (ordinary_command and offer is None and state.pending_orchestration is None
                and intent_match is None and transcript == semantic.transcript):
            try:
                semantic.check_current()
            except TextTurnCancelled:
                pass
            else:
                state.semantic_offer = semantic
                state.private_app_alias_reply = True
                respond(f"你是想执行「{semantic.command}」吗？请说“确认”或“不是”。",
                        state, speaking_label="正在询问命令...", remember=False)
                return True
        if intent_match is None:
            respond(REPEAT_COMMAND_PROMPT, state, speaking_label="正在朗读重说提示...", remember=False)
            return True

    if (ordinary_command and intent_match is not None and intent_match.slots.get("_invalid_explicit_namespace")
            and intent_match.intent in {"app.open", "shortcut.run"}):
        respond("请在冒号后说出完整的应用名或快捷指令名。", state, speaking_label="正在朗读提示...")
        return True

    if not pending_confirmation and intent_match is not None and intent_match.intent == "text.dictate":
        mode = intent_match.slots.get("mode")
        if mode in {"on", "off"}:
            state.dictation_mode = mode == "on"
            message = (
                "已进入口述模式，说“退出口述”结束"
                if state.dictation_mode
                else "已退出口述模式，恢复普通命令"
            )
            audit_warning = _audit_structured_action(
                intent_match.intent,
                intent_match.risk,
                True,
            )
            pending = state.pending_orchestration
            if state.dictation_mode and pending is not None and pending.pending_kind == "clarify":
                # 口述正文不得落入旧计划的选项匹配；只结束尚待选择的编排。
                notice = f"{audit_warning or message}。上一计划的选择已结束，继续请重新发起。"
                present_orchestration(
                    OrchestrationProgress(
                        message=notice,
                        speech_text=notice,
                        session=None,
                        undo_snapshots=tuple(pending.undo_snapshots),
                    ),
                    state,
                    label="结束旧计划选择并进入口述",
                )
            else:
                respond(
                    audit_warning or message,
                    state,
                    speaking_label="正在朗读口述模式提示...",
                )
            return True

    if state.audit_standalone_risk and ordinary_command and state.pending_orchestration is None:
        state.audit_request_transcript = transcript

    if state.pending_orchestration is not None:
        is_stop_request = normalize_asr_text(working_transcript) in {
            "停",
            "停止",
            "取消",
        }
        confirmation_source = state.confirmation_source
        confirmation_token = state.confirmation_token
        confirmation_step_index = state.confirmation_step_index
        state.confirmation_source = "voice"
        state.confirmation_token = None
        state.confirmation_step_index = None
        session = state.pending_orchestration
        executor = orchestration_executor(session)
        if state.audit_standalone_risk and pending_confirmation:
            executor = _standalone_risk_executor(
                executor, session, request=state.audit_request_transcript,
                confirmation=transcript, source=confirmation_source,
            )
        progress = continue_plan_session(
            session,
            transcript if pending_confirmation else working_transcript,
            runtime_guarded_executor(executor),
            confirmation_source=confirmation_source,
            confirmation_token=confirmation_token,
            confirmation_step_index=confirmation_step_index,
        )
        if is_stop_request and not progress.waiting:
            audit_warning = _audit_structured_action(
                "agent.stop",
                "R0",
                True,
            )
            if audit_warning is not None:
                progress = replace(
                    progress,
                    message=audit_warning,
                    speech_text=audit_warning,
                    success=False,
                )
        present_orchestration(progress, state, label="继续多步编排")
        return True

    if state.dictation_mode and intent_match is None:
        respond(
            "没有可写入的文字",
            state,
            speaking_label="正在朗读口述模式提示...",
            remember=False,
        )
        return True

    if (
        intent_match is not None
        and intent_match.intent == "text.edit.undo"
        and intent_match.slots.get("action") == "undo"
        and state.rewrite_requires_app_undo
    ):
        # 无法在新回合核实原控件，不向当前焦点写旧正文或转发通用撤销键。
        audit_warning = _audit_structured_action(intent_match.intent, intent_match.risk, False)
        respond(
            audit_warning or "无法确认是刚才改写的控件，未恢复文字；请回原应用使用它的撤销功能",
            state,
            speaking_label="正在朗读文本恢复提示...",
            remember=False,
        )
        return True

    requires_text_context = (
        intent_match is not None
        and (
            intent_match.intent in {"text.edit.delete", "text.edit.undo", "text.edit.repeat"}
            or (
                intent_match.intent == "text.dictate"
                and intent_match.slots.get("mode") not in {"on", "off"}
            )
        )
    )
    dictation_token: str | None = None
    if requires_text_context:
        if dictation_context is None and not state.dictation_mode:
            try:
                dictation_context = read_text_context()
            except PermissionUnavailable as exc:
                dictation_context_error = exc
        if state.dictation_mode and dictation_context_error is not None:
            respond(
                accessibility_message(dictation_context_error),
                state,
                speaking_label="正在朗读文本上下文错误...",
                remember=False,
            )
            return True
        if dictation_context is not None:
            dictation_token = dictation_context.context_token

    if not state.dictation_mode:
        detail = handle_detail_followup(working_transcript, previous_conversation)
        if detail.reply is not None:
            print("命中详细追问")
            respond(
                detail.reply,
                state,
                speaking_label="正在朗读详细回答...",
            )
            if (detail.performed and previous_conversation is not None
                    and previous_conversation.consent_generation == _cloud_consent_generation):
                state.last_conversation = replace(previous_conversation, reply=detail.reply)
            return True

        read_aloud = handle_read_aloud_command(working_transcript, state)
        if read_aloud.handled:
            state.turn_replays_screen_reply = read_aloud.replays_screen_reply
            print("命中剪贴板朗读")
            if read_aloud.message is not None:
                if state.silent_mode:
                    respond(read_aloud.message, state, speaking_label="正在朗读...", remember=False)
                else:
                    print(f"助手回复：{read_aloud.message}")
            if read_aloud.speech_text is not None and not state.silent_mode:
                print("正在朗读...")
                speak_text(read_aloud.speech_text)
            if read_aloud.performed:
                audit_warning = _audit_structured_action(
                    "text.read_aloud",
                    "R0",
                    True,
                )
                if audit_warning is not None:
                    if state.silent_mode:
                        respond(audit_warning, state, speaking_label="正在朗读...", remember=False)
                    else:
                        print(f"助手回复：{audit_warning}")
                        speak_text(audit_warning)
            return True

        was_silent = state.silent_mode
        session_command = handle_session_command(
            working_transcript,
            state,
        )
        if session_command.should_exit:
            audit_warning = _audit_structured_action(
                "session.control",
                "R0",
                True,
            )
            if audit_warning is not None:
                print(f"助手回复：{audit_warning}")
                if not state.silent_mode:
                    speak_text(audit_warning)
            else:
                print("已退出连续会话。")
            return False
        if session_command.reply is not None:
            state.turn_replays_screen_reply = session_command.replays_screen_reply
            audit_warning = (
                _audit_structured_action("session.control", "R0", True)
                if session_command.performed
                else None
            )
            print("命中会话控制")
            if not was_silent and state.silent_mode:
                print("[静音模式] 已开启")
            elif was_silent and not state.silent_mode:
                print("[静音模式] 已关闭")
            respond(
                audit_warning or session_command.reply,
                state,
                speaking_label="正在朗读会话提示...",
                remember=False,
            )
            return True

    if (
        intent_match is not None
        and intent_match.intent == "window.layout_multi"
    ):
        apps = intent_match.slots.get("apps")
        layout = intent_match.slots.get("layout")
        print("命中多 App 窗口布局")
        if (
            not isinstance(apps, list)
            or not all(isinstance(app, str) for app in apps)
            or not isinstance(layout, str)
        ):
            outcome = LayoutOutcome(False, "窗口布局参数无效")
        else:
            outcome = layout_running_apps(apps, layout)
        audit_warning = _audit_structured_action(
            intent_match.intent,
            intent_match.risk,
            outcome.success,
        )
        if audit_warning is not None:
            outcome = replace(
                outcome,
                success=False,
                message=audit_warning,
            )
        respond(
            outcome.message,
            state,
            speaking_label="正在朗读窗口布局结果...",
            remember=False,
        )
        return True

    if (
        intent_match is not None
        and intent_match.intent in {"tab.manage", "tab.navigate"}
    ):
        if (
            intent_match.intent == "tab.manage"
            and intent_match.slots.get("action") == "close_others"
        ):
            try:
                target = tab_close_target()
            except PermissionUnavailable as exc:
                respond(exc.message, state, speaking_label="正在朗读窗口提示...", remember=False)
                return True
            except (OSError, RuntimeError):
                respond(
                    "无法确认原窗口，未关闭标签页。请切回要操作的窗口后重新发起。",
                    state,
                    speaking_label="正在朗读窗口提示...",
                    remember=False,
                )
                return True
            plan = TaskPlan(
                (
                    TaskStep(
                        index=1,
                        intent="tab.manage",
                        slots={
                            "action": "close_others",
                            "target": f"{target['app']} 发起时的窗口",
                            "_target_pid": target["pid"],
                            "_target_window": target["window_id"],
                        },
                        description="关闭其他标签页",
                        risk="R2",
                    ),
                )
            )
            progress = start_plan_session(plan, runtime_guarded_executor(ExistingActionExecutor()))
            present_orchestration(
                progress,
                state,
                label="命中关闭其他标签页确认",
            )
            return True
        print("命中标签页安全子集")
        outcome = handle_tab_command(intent_match)
        audit_warning = _audit_structured_action(
            intent_match.intent,
            intent_match.risk,
            outcome.success,
        )
        if audit_warning is not None:
            outcome = replace(
                outcome,
                success=False,
                message=audit_warning,
            )
        respond(
            outcome.message,
            state,
            speaking_label="正在朗读标签页操作结果...",
            remember=False,
        )
        return True

    if intent_match is not None and intent_match.intent == "file.trash":
        try:
            target, target_identity = identify_trash_target(
                parse_trash_target(working_transcript)
            )
        except TrashTargetError as exc:
            respond(
                str(exc),
                state,
                speaking_label="正在朗读废纸篓安全检查...",
                remember=False,
            )
            return True
        plan = TaskPlan(
            (
                TaskStep(
                    index=1,
                    intent="file.trash",
                    slots={"target": str(target), "_trash_identity": target_identity},
                    description=f"移到废纸篓：{target}",
                    risk="R3",
                ),
            )
        )
        progress = start_plan_session(plan, runtime_guarded_executor(ExistingActionExecutor()))
        present_orchestration(progress, state, label="命中安全废纸篓")
        return True

    if _respond_appearance(intent_match, state):
        return True

    brightness_reply = _audit_fastpath_action(
        intent_match.intent if intent_match is not None else "sys.brightness.set",
        intent_match.risk if intent_match is not None else "R1",
        lambda: handle_brightness_shortcut(intent_match),
    )
    if brightness_reply is not None:
        print("命中屏幕亮度快捷指令")
        respond(
            brightness_reply,
            state,
            speaking_label="正在朗读屏幕亮度结果...",
        )
        return True

    focus_reply = _audit_fastpath_action(
        intent_match.intent if intent_match is not None else "sys.focus.set",
        intent_match.risk if intent_match is not None else "R1",
        lambda: handle_focus_shortcut(intent_match),
    )
    if focus_reply is not None:
        print("命中专注模式快捷指令")
        respond(
            focus_reply,
            state,
            speaking_label="正在朗读专注模式结果...",
        )
        return True

    if _respond_extended_system(intent_match, state):
        return True

    media_reply = _audit_fastpath_action(
        intent_match.intent if intent_match is not None else "sys.media.control",
        intent_match.risk if intent_match is not None else "R1",
        lambda: handle_media_control(intent_match),
    )
    if media_reply is not None:
        print("命中媒体控制快路径")
        respond(
            media_reply,
            state,
            speaking_label="正在朗读媒体控制结果...",
        )
        return True

    if intent_match is not None and intent_match.intent == "sys.network.wifi":
        respond(
            WIFI_CONTROL_DISABLED_MESSAGE,
            state,
            speaking_label="正在朗读识别结果...",
            remember=False,
        )
        return True

    if (
        intent_match is not None
        and intent_match.intent == "text.edit.delete"
        and intent_match.slots.get("unit") == "all"
    ):
        plan = TaskPlan(
            (
                TaskStep(
                    index=1,
                    intent="text.edit.delete",
                    slots={
                        **intent_match.slots,
                        **(
                            {"_context_token": dictation_token}
                            if dictation_token is not None
                            else {}
                        ),
                    },
                    description="删除当前控件全部文本",
                    risk="R2",
                ),
            )
        )
        progress = start_plan_session(plan, runtime_guarded_executor(ExistingActionExecutor()))
        present_orchestration(progress, state, label="命中安全文本编辑")
        return True

    if intent_match is not None and intent_match.intent == "text.edit.repeat":
        if state.last_inserted_text is None:
            respond(
                "还没有可重复的口述内容",
                state,
                speaking_label="正在朗读重复口述提示...",
            )
            return True
        intent_match = replace(
            intent_match,
            slots={
                **intent_match.slots,
                "content": state.last_inserted_text,
            },
        )

    if (
        intent_match is not None
        and intent_match.intent
        in {
            "text.rewrite.tone",
            "text.rewrite.length",
            "text.translate",
            "text.format",
        }
    ):
        print("命中文本改写")
        try:
            outcome = rewrite_text(
                intent_match,
                transform=lambda system_prompt, user_text: chat_from_system_prompt(
                    system_prompt,
                    user_text,
                    usage_category="selected_text",
                    before_send_check=require_text_egress_safe,
                ),
                context_reader=read_text_context,
                check_safety=runtime_safety_block_reason,
            )
        except TextRedactionBlocked:
            outcome = TextRewriteOutcome(False, "选区无法安全脱敏，未发送内容")
        except TextEgressBlocked as exc:
            outcome = TextRewriteOutcome(
                False, "已停止文本改写，未发送选区", safety_block_reason=exc.reason,
            )
        except CloudConsentRequired as exc:
            respond(
                str(exc),
                state,
                speaking_label="正在朗读云端问答设置提示...",
                remember=False,
            )
            return True
        except PermissionUnavailable as exc:
            respond(
                accessibility_message(exc),
                state,
                speaking_label="正在朗读文本上下文错误...",
                remember=False,
            )
            return True
        except (OSError, RuntimeError):
            respond(
                "文本改写失败，原文未改变",
                state,
                speaking_label="正在朗读文本改写错误...",
                remember=False,
            )
            return True

        if outcome.succeeded:
            state.rewrite_requires_app_undo = True
        audit_warning = _audit_structured_action(
            intent_match.intent,
            intent_match.risk,
            outcome.succeeded,
        )
        if outcome.safety_block_reason is not None:
            print(f"助手回复：{outcome.message}")
            return True
        if audit_warning is not None:
            respond(
                audit_warning,
                state,
                speaking_label="正在朗读文本改写错误...",
                remember=False,
            )
            return True
        respond(
            outcome.message,
            state,
            speaking_label="正在朗读文本改写结果...",
            remember=False,
        )
        return True

    permission_result = handle_accessibility_command(
        working_transcript,
        intent_match,
        context_token=dictation_token,
    )
    if permission_result.handled:
        audit_warning = _audit_structured_action(
            intent_match.intent if intent_match is not None else "single_step",
            intent_match.risk if intent_match is not None else "R1",
            permission_result.succeeded,
        )
        if audit_warning is not None:
            permission_result = replace(
                permission_result,
                message=audit_warning,
                speech_text=audit_warning,
                succeeded=False,
            )
        print("命中辅助功能快路径")
        if permission_result.message is not None:
            print(f"助手回复：{permission_result.message}")
        if (
            intent_match is not None
            and intent_match.intent == "text.dictate"
            and permission_result.succeeded
        ):
            content = intent_match.slots.get("content")
            if isinstance(content, str) and content:
                state.last_inserted_text = content
                state.rewrite_requires_app_undo = False
        elif (
            intent_match is not None
            and intent_match.intent == "text.edit.repeat"
            and permission_result.succeeded
        ):
            state.rewrite_requires_app_undo = False
        elif (
            intent_match is not None
            and intent_match.intent
            in {"text.edit.delete", "text.edit.undo"}
            and permission_result.succeeded
        ):
            state.rewrite_requires_app_undo = False
        state.remember_reply(permission_result.message or permission_result.speech_text)
        if permission_result.speech_text is not None:
            if state.silent_mode:
                print("[静音模式] 跳过语音朗读")
            else:
                print("正在朗读...")
                speak_text(permission_result.speech_text)
        return True

    automation_result = handle_automation_command(intent_match)
    if automation_result.handled:
        audit_warning = _audit_structured_action(
            intent_match.intent if intent_match is not None else "single_step",
            intent_match.risk if intent_match is not None else "R1",
            automation_result.succeeded,
        )
        if audit_warning is not None:
            automation_result = replace(
                automation_result,
                message=audit_warning,
                speech_text=audit_warning,
                succeeded=False,
            )
        print("命中 AppleEvents 快路径")
        if automation_result.message is not None:
            print(f"助手回复：{automation_result.message}")
        state.remember_reply(automation_result.message or automation_result.speech_text)
        if automation_result.speech_text is not None:
            if state.silent_mode:
                print("[静音模式] 跳过语音朗读")
            else:
                print("正在朗读...")
                speak_text(automation_result.speech_text)
        return True

    screen_capture_result = handle_screen_capture_command(
        intent_match, before_publish=runtime_safety_block_reason,
    )
    if screen_capture_result.handled:
        audit_warning = _audit_structured_action(
            intent_match.intent if intent_match is not None else "single_step",
            intent_match.risk if intent_match is not None else "R1",
            screen_capture_result.succeeded,
        )
        if audit_warning is not None and screen_capture_result.safety_block_reason is None:
            screen_capture_result = replace(
                screen_capture_result,
                message=audit_warning,
                speech_text=audit_warning,
                succeeded=False,
            )
        print("命中屏幕读取快路径")
        if screen_capture_result.message is not None:
            print(f"助手回复：{screen_capture_result.message}")
        state.remember_reply(screen_capture_result.message or screen_capture_result.speech_text)
        if screen_capture_result.speech_text is not None:
            if state.silent_mode:
                print("[静音模式] 跳过语音朗读")
            else:
                print("正在朗读...")
                speak_text(screen_capture_result.speech_text)
        return True

    vision_result = handle_vision_command(
        intent_match, before_publish=runtime_safety_block_reason,
    )
    if vision_result.handled:
        audit_warning = _audit_structured_action(
            intent_match.intent if intent_match is not None else "single_step",
            intent_match.risk if intent_match is not None else "R1",
            vision_result.succeeded,
        )
        if audit_warning is not None and vision_result.safety_block_reason is None:
            vision_result = replace(
                vision_result,
                message=audit_warning,
                speech_text=audit_warning,
                succeeded=False,
            )
        print("命中屏幕文字提取快路径")
        if vision_result.message is not None:
            print(f"助手回复：{vision_result.message}")
        state.remember_reply(vision_result.message or vision_result.speech_text)
        if vision_result.speech_text is not None:
            if state.silent_mode:
                print("[静音模式] 跳过语音朗读")
            else:
                print("正在朗读...")
                speak_text(vision_result.speech_text)
        return True

    screen_context_result = handle_screen_context_command(
        intent_match, _answer_screen_context, before_answer=runtime_safety_block_reason,
    )
    if screen_context_result.handled:
        audit_warning = _audit_structured_action(
            intent_match.intent if intent_match is not None else "single_step",
            intent_match.risk if intent_match is not None else "R1",
            screen_context_result.succeeded,
        )
        if audit_warning is not None and screen_context_result.speech_text is not None:
            screen_context_result = replace(
                screen_context_result,
                message=audit_warning,
                speech_text=audit_warning,
                succeeded=False,
            )
        present_screen_context_result(screen_context_result, state)
        return True

    if intent_match is not None and intent_match.intent == "agent.multi_action":
        try:
            plan = build_multi_action_plan(intent_match)
        except ValueError as exc:
            respond(
                f"无法生成任务计划：{exc}",
                state,
                speaking_label="正在朗读任务计划错误...",
            )
            return True
        executor = ExistingActionExecutor(check_safety=runtime_safety_block_reason)
        unsupported = unsupported_plan_reason(plan, executor)
        if unsupported:
            respond(unsupported, state, speaking_label="正在朗读任务计划错误...")
            return True
        progress = start_plan_session(
            plan, runtime_guarded_executor(executor), on_plan_started=present_plan_started,
        )
        # 只读日历／时间结果可在语音查询成功时逐条读；不泛读其它计划的数据。
        if (
            state.confirmation_source == "voice" and progress.success and not progress.contains_screen_text
            and len(progress.completed) >= 2
            and all(
                item.step.intent == "sys.status.query"
                and item.step.slots.get("target") in ("date", "weekday", "time")
                for item in progress.completed
            )
        ):
            answers = (item.outcome.message.rstrip("。") for item in progress.completed)
            progress = replace(progress, speech_text="。".join(answers) + "。")
        present_orchestration(progress, state, label="命中多步编排")
        return True

    if intent_match is not None and intent_match.intent == "agent.cross_app_transfer":
        try:
            plan = build_cross_app_plan(intent_match)
        except ValueError as exc:
            respond(
                f"无法执行跨 App 搬运：{exc}",
                state,
                speaking_label="正在朗读跨 App 搬运错误...",
            )
            return True
        session = OrchestrationSession(plan=plan)
        progress = start_plan_session(
            plan,
            runtime_guarded_executor(orchestration_executor(session)),
        )
        present_orchestration(progress, state, label="命中跨 App 搬运")
        return True

    if intent_match is not None and intent_match.intent == "shortcut.run":
        name = intent_match.slots.get("name")
        if not isinstance(name, str) or not name.strip():
            respond(
                "快捷指令名称无效",
                state,
                speaking_label="正在朗读快捷指令错误...",
            )
            return True
        plan = TaskPlan(
            (
                TaskStep(
                    index=1,
                    intent="shortcut.run",
                    slots={
                        "name": name,
                        **({"_exact_shortcut_name": True} if intent_match.slots.get("_exact_shortcut_name")
                           else {"original_text": working_transcript}),
                    },
                    description=f"运行快捷指令 {name}",
                    risk="R2",
                ),
            )
        )
        progress = start_plan_session(plan, runtime_guarded_executor(ExistingActionExecutor()))
        present_orchestration(progress, state, label="命中快捷指令运行")
        return True

    if intent_match is not None and intent_match.intent == "custom.alias.create":
        alias = intent_match.slots.get("alias")
        aliases = intent_match.slots.get("aliases")
        target = intent_match.slots.get("target")
        if not isinstance(target, str):
            respond(
                "语音别名参数无效",
                state,
                speaking_label="正在朗读别名错误...",
            )
            return True
        if isinstance(aliases, list) and all(
            isinstance(item, str) for item in aliases
        ):
            step_slots = {
                "aliases": aliases,
                "target": target,
                "original_text": working_transcript,
            }
            alias_label = "、".join(aliases)
        elif isinstance(alias, str):
            step_slots = {
                "alias": alias,
                "target": target,
                "original_text": working_transcript,
            }
            alias_label = alias
        else:
            respond(
                "语音别名参数无效",
                state,
                speaking_label="正在朗读别名错误...",
            )
            return True
        plan = TaskPlan(
            (
                TaskStep(
                    index=1,
                    intent="custom.alias.create",
                    slots=step_slots,
                    description=f"创建语音别名 {alias_label} → {target}",
                    risk="R2",
                ),
            )
        )
        progress = start_plan_session(plan, runtime_guarded_executor(ExistingActionExecutor()))
        present_orchestration(progress, state, label="命中语音别名创建")
        return True

    if intent_match is not None and intent_match.intent == "agent.undo_last":
        perform_recent_undo(state)
        return True

    if intent_match is not None and intent_match.intent == "agent.stop":
        if state.pending_orchestration is None:
            respond(
                "当前没有正在执行的任务",
                state,
                speaking_label="正在朗读停止结果...",
            )
            return True
        state.pending_orchestration = None
        audit_warning = _audit_structured_action(
            intent_match.intent,
            intent_match.risk,
            True,
        )
        respond(
            audit_warning or "已停止任务，未执行后续步骤",
            state,
            speaking_label="正在朗读停止结果...",
        )
        return True

    if intent_match is not None and intent_match.intent == "blocked":
        print("命中永久拒绝护栏")
        respond(
            recognized_intent_notice(intent_match),
            state,
            speaking_label="正在朗读识别结果...",
        )
        return True

    browser_reply = _audit_fastpath_action(
        "browser.search",
        "R1",
        lambda: handle_browser_search(intent_match),
    )
    if browser_reply is not None:
        print("命中浏览器搜索快路径")
        respond(browser_reply, state, speaking_label="正在朗读结果...")
        return True

    file_open_reply = _audit_fastpath_action(
        "file.open",
        "R1",
        lambda: handle_file_open(intent_match, working_transcript),
    )
    if file_open_reply is not None:
        print("命中文件打开快路径")
        respond(file_open_reply, state, speaking_label="正在朗读结果...")
        return True

    # 只有未识别或明确为 app.open 时才进入宽泛应用解析，避免吞掉其他意图。
    if intent_match is None or intent_match.intent == "app.open":
        app_input = (
            intent_match.app_open_target
            if intent_match is not None and intent_match.app_open_target is not None
            else working_transcript
        )
        if isinstance(app_input, fastpath.AppOpenTarget) and alias_target is None and ordinary_command:
            expression = normalize_alias_text(transcript)
            try:
                learned = load_learned_app_aliases().get(expression)
            except AliasError:
                learned = None
            if learned is not None:
                _respond_app_alias(_open_learned_app(learned, app_input.name, state), state)
                return True

            suggestion: str | None = None

            def offer_app(name: str, label: str, target: LearnedAppAlias) -> str | None:
                nonlocal suggestion
                if not 2 <= len(expression) <= 40 or any(ord(c) < 32 for c in expression):
                    return None
                if runtime_safety_block_reason() is not None or _app_alias_cancelled(state):
                    return None
                state.pending_app_alias = AppAliasOffer(
                    expression, name, label, target, monotonic_app_alias_time() + confirmation_timeout_seconds(),
                )
                app_label = f"苹果的「{label}」" if target.signature is None else f"「{label}」"
                suggestion = f"没找到「{name}」。你是想打开{app_label}，并记住「{expression}」这个叫法吗？"
                return suggestion

            def open_or_offer() -> str | None:
                result = handle_app_open(app_input, on_suggestion=offer_app)
                # 只显示询问，不写动作成功记录。
                return None if suggestion is not None else result

            app_reply = _audit_fastpath_action("app.open", "R1", open_or_offer)
            if suggestion is not None:
                _respond_app_alias(suggestion, state)
                return True
        else:
            app_reply = _audit_fastpath_action(
                "app.open",
                "R1",
                lambda: handle_app_open(app_input),
            )
        if app_reply is not None:
            print("命中应用打开快路径")
            respond(app_reply, state, speaking_label="正在朗读结果...")
            return True

    volume_intent = (
        intent_match.intent
        if intent_match is not None
        and intent_match.intent.startswith("sys.volume.")
        else "sys.volume.set"
    )
    volume_risk = (
        intent_match.risk
        if intent_match is not None
        and intent_match.intent.startswith("sys.volume.")
        else "R1"
    )
    volume_command: VolumeCommand | None = None
    if intent_match is not None and intent_match.intent == "sys.volume.relative" and intent_match.rid == "R007":
        if missing_relative_volume_target(intent_match, working_transcript):
            respond("请说清要调整什么，例如「音量调小 5%」。", state, speaking_label="正在朗读提示...")
            return True
        # 复用分类器已解析的明确方向和步长，避免退回只支持默认步长的文本匹配。
        volume_command = VolumeCommand(
            action="relative",
            direction=intent_match.slots.get("direction"),
            step=intent_match.slots.get("step"),
        )
    elif intent_match is not None and intent_match.intent == "sys.volume.set" and (
        intent_match.rid == "R002A" or intent_match.absolute_volume_unit == "percent"
    ):
        volume_command = VolumeCommand(
            action="set",
            value=intent_match.slots.get("value"),
            requested_value=intent_match.slots.get("requested_value"),
        )

    if volume_command is not None:
        # 写出失败也可能已改变音量，先丢弃旧编排的同资源撤销快照。
        state.discard_volume_undo()
        try:
            volume_reply = _audit_fastpath_action(
                volume_intent, volume_risk,
                lambda: execute_volume_command(volume_command, verify_absolute=volume_command.action == "set"),
            )
        except VolumeReadbackError as exc:
            volume_reply = _audit_structured_action(volume_intent, volume_risk, False) or str(exc)
    elif intent_match is not None and intent_match.absolute_volume_unit in ("percentage_points", "other_percent"):
        volume_reply = None
    else:
        if state.last_undo is not None and match_volume_command(working_transcript) is not None:
            state.discard_volume_undo()
        volume_reply = _audit_fastpath_action(
            volume_intent, volume_risk, lambda: handle_volume_command(working_transcript),
        )
    if volume_reply is not None:
        print("命中音量快路径")
        respond(volume_reply, state, speaking_label="正在朗读确认...")
        return True

    status_intent = (
        intent_match.intent
        if intent_match is not None
        and intent_match.intent == "sys.status.query"
        else "sys.status.query"
    )
    status_risk = (
        intent_match.risk
        if intent_match is not None
        and intent_match.intent == "sys.status.query"
        else "R0"
    )
    matched_time = (
        intent_match is not None
        and intent_match.intent == "sys.status.query"
        and intent_match.slots.get("target") == "time"
    )
    if matched_time:
        _respond_system_time(intent_match, state)
        return True
    status_reply = _audit_fastpath_action(
        status_intent,
        status_risk,
        lambda: handle_status_query(working_transcript),
    )
    if status_reply is not None:
        print("命中系统状态快路径")
        respond(status_reply, state, speaking_label="正在朗读结果...")
        return True

    file_reply = _audit_fastpath_action(
        "file.find",
        "R0",
        lambda: handle_file_find(working_transcript),
    )
    if file_reply is not None:
        print("命中文件查找快路径")
        respond(file_reply, state, speaking_label="正在朗读结果...")
        return True

    shortcut_reply = _audit_fastpath_action(
        "shortcut.list",
        "R1",
        lambda: handle_shortcut_list(working_transcript),
    )
    if shortcut_reply is not None:
        print("命中快捷指令列表快路径")
        respond(shortcut_reply, state, speaking_label="正在朗读结果...")
        return True

    if intent_match is not None:
        print(
            "命中意图识别："
            f"{intent_match.intent} [{intent_match.rid} "
            f"{intent_match.risk} {intent_match.path}]"
        )
        reply = recognized_intent_notice(intent_match)
        respond(reply, state, speaking_label="正在朗读识别结果...")
        return True

    if is_probable_volume_command(working_transcript):
        prompt = "我没听清这条音量指令，请再说一次"
        print("未命中音量快路径：疑似音量指令")
        respond(prompt, state, speaking_label="正在朗读提示...")
        return True

    if classify_command_family(working_transcript) is not None:
        print("未命中快路径：疑似电脑指令")
        respond(
            COMMON_COMMAND_CLARIFICATION,
            state,
            speaking_label="正在朗读提示...",
        )
        return True

    if normalize_intent_text(working_transcript).startswith("查"):
        respond(REPEAT_COMMAND_PROMPT, state, speaking_label="正在朗读重说提示...", remember=False)
        return True

    if offer is not None:
        _respond_app_alias(REPEAT_COMMAND_PROMPT, state)
        return True

    print("进入 LLM 聊天")
    print("正在请求 LLM 回复...")
    consent_generation = _cloud_consent_generation
    scope: tuple[str, str, str] | None = None

    def remember_scope(actual_scope: tuple[str, str, str]) -> None:
        nonlocal scope
        scope = actual_scope

    try:
        reply = chat_completion(working_transcript, on_success_scope=remember_scope)
    except TextTurnCancelled:
        raise
    except TextRedactionBlocked:
        respond("内容无法安全脱敏，未发送到云端", state, speaking_label="正在朗读本机隐私提示...", remember=False)
        return True
    except CloudConsentRequired as exc:
        respond(
            str(exc),
            state,
            speaking_label="正在朗读云端问答设置提示...",
        )
        return True
    except LLMCircuitOpen as exc:
        respond(str(exc), state, speaking_label="正在朗读云端熔断提示...", remember=False)
        return True
    except LLMRequestConfigurationError:
        respond(
            "云端问答设置不完整或无效；请检查服务地址、模型和 API Key。本地命令仍可使用",
            state,
            speaking_label="正在朗读云端问答设置提示...",
            remember=False,
        )
        return True
    except RuntimeError:
        state.consecutive_llm_failures += 1
        threshold = llm_failure_guidance_threshold()
        if state.consecutive_llm_failures >= threshold:
            message = (
                f"云端问答连续 {state.consecutive_llm_failures} 次不可用。"
                "请检查网络、云端问答设置或服务状态后稍后再试；"
                "本地命令仍可使用。"
            )
        else:
            message = "云端问答暂不可用；本地命令仍可使用"
        respond(
            message,
            state,
            speaking_label="正在朗读云端问答降级提示...",
            remember=False,
        )
        return True
    state.consecutive_llm_failures = 0
    respond(reply, state, speaking_label="正在朗读回复...")
    if scope is not None and consent_generation == _cloud_consent_generation:
        state.last_conversation = ConversationContext(working_transcript, reply, consent_generation, scope)
    return True


def run_conversation() -> None:
    """持续处理语音回合，直到用户明确退出。"""
    print("连续会话已启动。每轮按两次 Enter；说“退出对话”结束。")
    state = SessionState(audit_standalone_risk=True)
    while True:
        try:
            ensure_microphone_available()
        except MicrophoneBusy as exc:
            print(str(exc))
            time.sleep(1)
            continue
        if not run_voice_turn(state):
            break


def main() -> None:
    """打印版本，并处理命令行模式或连续语音会话。"""
    mode, value = parse_cli_mode(sys.argv[1:])
    if mode == "--help":
        print("用法：python main.py [一种模式及其参数]；无参数进入录音。")
        for option, label in CLI_MODES.items():
            print(f"  {option}" + (f' "{label}"' if label else ""))
        return
    if mode == "--preview-plan":
        print(json.dumps(preview_plan_text(value), ensure_ascii=False))
        return

    print(f"DaSheng 语音智能体 {VERSION}")
    if mode == "--version":
        return

    try:
        if mode == "--list-models":
            for model_id in list_llm_models():
                print(model_id)
            return

        if mode == "--list-input-devices":
            print(json.dumps(list_input_devices(), ensure_ascii=False))
            return

        if mode == "--ask-text":
            print(f"助手回复：{chat_completion(value)}")
            return

        if mode == "--classify-text":
            print(json.dumps(classify_text(value), ensure_ascii=False))
            return

        if mode == "--permission-status":
            print(json.dumps(permission_status(), ensure_ascii=False))
            return

        if mode == "--export-aliases":
            count = export_alias_config(Path(value))
            print(f"已导出语音别名：{count} 条 -> {value}")
            return

        if mode == "--import-aliases":
            result = import_alias_config(Path(value))
            print(f"已导入语音别名：{result.imported} 条，覆盖 {result.overwritten} 条")
            return

        if mode == "--list-learned-app-aliases":
            print(_manage_learned_app_alias(APP_ALIAS_BROWSE))
            return

        if mode == "--forget-learned-app-alias":
            reply = _manage_learned_app_alias(f"忘记应用说法「{value}」")
            if reply is None:
                raise RuntimeError("请输入要忘记的完整应用说法")
            print(reply)
            return

        if mode == "--say-text":
            speak_text(value)
            return

        ensure_transcription_ready()
        run_conversation()
    except KeyboardInterrupt:
        print("\n已取消操作。")
    except (RuntimeError, OSError, wave.Error, sd.PortAudioError) as exc:
        raise SystemExit(f"错误：{exc}") from exc


if __name__ == "__main__":
    main()
