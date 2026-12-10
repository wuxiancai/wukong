"""ASR 路由只产生文字；不选择或执行系统动作。"""
import base64
from collections.abc import Callable
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
import wave

from asr_normalize import correct_command_text, normalize_asr_text, phonetic_key
from intent_matcher import match_intent

MODES = ("offline", "local_first", "cloud_first")
MODELS = ("qwen-audio-3.1-asr-flash", "qwen-audio-3.0-asr-flash")
ASR_ENDPOINT = re.compile(
    r"https://[a-z0-9-]+\.(?:cn-beijing|ap-southeast-1)\.maas\.aliyuncs\.com/api/v1/?"
)
QIANWEN_NATIVE_BASE = "https://maas.qianwenaiapi.com/api/v1"
QIANWEN_COMPATIBLE_BASE = "https://maas.qianwenaiapi.com/compatible-mode/v1"
ASR_PATH = "/services/aigc/multimodal-generation/generation"
MAX_AUDIO_SECONDS = 30
MAX_RESPONSE = 256 * 1024
TIMEOUT = 5.0


@dataclass(frozen=True)
class Settings:
    mode: str = "offline"
    model: str = ""
    profile: str = ""


@dataclass(frozen=True)
class Result:
    text: str
    notice: str | None = None


class CloudASRError(RuntimeError):
    """只传播固定状态，不传播供应商正文、密钥或录音。"""


def read_settings(path: Path) -> Settings:
    try:
        data = json.loads(path.read_text())
        profile = data.get("profile", "") if isinstance(data, dict) else ""
        if valid_settings(data["mode"], data["model"], profile):
            return Settings(data["mode"], data["model"], profile)
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return Settings()


def valid_profile(profile: str) -> bool:
    return isinstance(profile, str) and bool(re.fullmatch(r"[0-9a-fA-F-]{36}", profile))


def valid_settings(mode: str, model: str, profile: str = "") -> bool:
    return (mode in MODES and (model in MODELS or (mode == "offline" and model == ""))
            and (profile == "" or valid_profile(profile)))


def write_settings(path: Path, settings: Settings) -> None:
    if not valid_settings(settings.mode, settings.model, settings.profile):
        raise ValueError("invalid ASR settings")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
        try:
            data = {"mode": settings.mode, "model": settings.model}
            if settings.profile:
                data["profile"] = settings.profile
            json.dump(data, f)
            f.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def _recognized(text: str) -> bool:
    correction = correct_command_text(text)
    match = match_intent(correction.canonical_text)
    return (not correction.requires_confirmation and match is not None
            and not match.slots.get("_unrecognized_plan_part"))


def _repair_candidate(text: str) -> bool:
    correction = correct_command_text(text)
    if correction.requires_confirmation:
        return True
    match = match_intent(correction.canonical_text)
    if match is not None:
        return match.intent == "agent.multi_action" and bool(match.slots.get("_unrecognized_plan_part"))
    # 普通问答不应因未命中本地意图而把录音上传。
    if text.rstrip().endswith(("?", "？")):
        return False
    clean = re.sub(r"\s+", "", normalize_asr_text(text))
    match = re.fullmatch(r"现在([\u4e00-\u9fff]{2})(?:.{1,4}锁屏)?", clean)
    return match is not None and phonetic_key(match[1]) == "jidian"


def route(audio_path: Path, *, mode: str, local: Callable[[], str],
          cloud: Callable[[Path], str], may_upload: Callable[[], bool]) -> Result:
    if mode == "cloud_first" and may_upload():
        try:
            return Result(cloud(audio_path))
        except CloudASRError as exc:
            return Result(local(), str(exc))
    text = local()
    if mode != "local_first" or not _repair_candidate(text) or not may_upload():
        return Result(text)
    try:
        repaired = cloud(audio_path)
    except CloudASRError as exc:
        return Result("", str(exc))
    return Result(repaired) if _recognized(repaired) else Result("", "unrecognized")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _provider_status(status: int, code: str) -> str:
    if status == 402 or code in {"AllocationQuota.FreeTierOnly", "Arrearage", "Account.Arrearage"}:
        return "quota"
    if status == 429:
        return "rate_limited"
    if status in (401, 403):
        return "authentication"
    return "service"


def _request(req: Request, timeout: float) -> dict:
    try:
        with build_opener(_NoRedirect()).open(req, timeout=timeout) as response:
            return json.loads(response.read(MAX_RESPONSE))
    except HTTPError as exc:
        try:
            body = json.loads(exc.read(MAX_RESPONSE))
            code = body.get("code", "") if isinstance(body, dict) else ""
        except (OSError, ValueError):
            code = ""
        finally:
            exc.close()
        if req.get_method() == "GET" and exc.code in (404, 405):
            raise CloudASRError("catalog_unsupported") from None
        raise CloudASRError(_provider_status(exc.code, str(code))) from None
    except TimeoutError:
        raise CloudASRError("timeout") from None
    except URLError as exc:
        status = "timeout" if isinstance(exc.reason, TimeoutError) else "network"
        raise CloudASRError(status) from None
    except (OSError, ValueError):
        raise CloudASRError("network") from None


def native_base_url(endpoint: str) -> str | None:
    if not isinstance(endpoint, str):
        return None
    if endpoint in {QIANWEN_COMPATIBLE_BASE, QIANWEN_COMPATIBLE_BASE + "/",
                    QIANWEN_NATIVE_BASE, QIANWEN_NATIVE_BASE + "/"}:
        # 只转换同一个官方域名的精确入口，不转发到另一个服务商。
        return QIANWEN_NATIVE_BASE
    return endpoint.rstrip("/") if ASR_ENDPOINT.fullmatch(endpoint) else None


def valid_connection(endpoint: str, key: str) -> bool:
    return (native_base_url(endpoint) is not None
            and isinstance(key, str) and len(key) <= 512 and bool(re.fullmatch(r"[!-~]+", key)))


def list_qwen_models(endpoint: str, key: str, *, request: Callable = _request) -> list[str]:
    """实查此工作空间的模型目录，仅交付现有同步 ASR 适配器能处理的模型。"""
    if not valid_connection(endpoint, key):
        raise CloudASRError("configuration")
    result = []
    for model in MODELS:
        data = request(Request(native_base_url(endpoint) + "/models?model=" + model,
                               headers={"Authorization": "Bearer " + key}, method="GET"), TIMEOUT)
        if isinstance(data, dict) and data.get("code"):
            raise CloudASRError(_provider_status(0, str(data["code"])))
        try:
            items = data["output"]["models"]
            if not isinstance(items, list):
                raise TypeError
        except (KeyError, TypeError):
            raise CloudASRError("service") from None
        if any(isinstance(x, dict) and x.get("model") == model for x in items):
            result.append(model)
    return result


def discover_qwen_models(endpoint: str, key: str) -> tuple[list[str], str]:
    try:
        models = list_qwen_models(endpoint, key)
    except CloudASRError as exc:
        if str(exc) == "catalog_unsupported" and native_base_url(endpoint) == QIANWEN_NATIVE_BASE:
            # 官方文档列出的候选，不代表账户可用性。不能把鉴权错误当成目录缺失。
            return list(MODELS), "catalog_reference"
        raise
    return models, "listed" if models else "models_empty"


def transcribe_qwen(audio_path: Path, model: str, endpoint: str, key: str,
                    *, request: Callable = _request) -> str:
    if model not in MODELS or not valid_connection(endpoint, key):
        raise CloudASRError("configuration")
    try:
        if audio_path.stat().st_size > MAX_AUDIO_SECONDS * 32000 + 4096:
            raise CloudASRError("audio_limit")
        with wave.open(str(audio_path), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
                raise CloudASRError("audio_limit")
            if not 0 < wav.getnframes() <= MAX_AUDIO_SECONDS * 16000:
                raise CloudASRError("audio_limit")
        audio = base64.b64encode(audio_path.read_bytes()).decode("ascii")
    except (OSError, wave.Error, EOFError):
        raise CloudASRError("audio_limit") from None
    body = {
        "model": model,
        "input": {"messages": [{"role": "user", "content": [
            {"type": "input_audio", "input_audio": {"data": "data:audio/wav;base64," + audio}},
        ]}]},
        "parameters": {"format": "wav", "sample_rate": "16000"},
    }
    data = request(Request(native_base_url(endpoint) + ASR_PATH,
        data=json.dumps(body).encode(), headers={"Authorization": "Bearer " + key,
        "Content-Type": "application/json", "X-DashScope-SSE": "disable"}, method="POST"), TIMEOUT)
    if isinstance(data, dict) and data.get("code"):
        raise CloudASRError(_provider_status(0, str(data["code"])))
    try:
        text = data["output"]["text"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError
        return text.strip()
    except (ValueError, KeyError, TypeError):
        raise CloudASRError("unrecognized") from None


def credentials(env_path: Path) -> tuple[str, str]:
    """只读本机专用配置；不复用云端问答的密钥。"""
    allowed = {"DASHENG_ASR_BASE_URL", "DASHENG_ASR_API_KEY"}
    values: dict[str, str] = {}
    if env_path.is_file():
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            name, separator, value = raw.strip().removeprefix("export ").partition("=")
            if separator and name.strip() in allowed:
                values[name.strip()] = value.strip().strip("'\"")
    return values.get("DASHENG_ASR_BASE_URL", ""), values.get("DASHENG_ASR_API_KEY", "")
