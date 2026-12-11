"""转写路由只产生文字；独立语义网关只提议命令，不执行系统动作。"""
import base64
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import Enum, auto
import json
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.parse import urlsplit
import wave

from asr_normalize import correct_command_text, normalize_asr_text
from intent_matcher import IntentMatch, missing_relative_volume_target, resolve_intent
import privacy_usage

MODES = ("offline", "local_repair")
MODELS = ("qwen-audio-3.1-asr-flash", "qwen-audio-3.0-asr-flash")
ASR_ENDPOINT = re.compile(
    r"https://[a-z0-9-]+\.(?:cn-beijing|ap-southeast-1)\.maas\.aliyuncs\.com/api/v1/?"
)
QIANWEN_NATIVE_BASE = "https://maas.qianwenaiapi.com/api/v1"
QIANWEN_COMPATIBLE_BASE = "https://maas.qianwenaiapi.com/compatible-mode/v1"
ASR_PATH = "/services/aigc/multimodal-generation/generation"
MAX_AUDIO_SECONDS = 30
MAX_RESPONSE = 256 * 1024
MAX_CATALOG_RESPONSE = 4 * 1024 * 1024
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
    protected: bool = False  # 本机主动终止，与上游故障 notice 分开。
    semantic_pending: bool = False  # 只标识本机原始转写，不能来自云 ASR。


class CommandDisposition(Enum):
    LOCAL = auto()
    PROTECTED = auto()
    NO_MATCH = auto()
    CLARIFY = auto()  # 文字已听清，保留给本机追问，不视为可执行。
    LOCAL_INPUT = auto()  # 本机原始转写可用；不扩大复识结果可走的入口。


class CloudASRError(RuntimeError):
    """只传播固定状态，不传播供应商正文、密钥或录音。"""


def read_settings(path: Path) -> Settings:
    try:
        data = json.loads(path.read_text())
        profile = data.get("profile", "") if isinstance(data, dict) else ""
        # 旧策略可保留连接资料，但它的同意不涵盖任意未匹配的主动录音。
        if isinstance(data, dict) and data.get("mode") in ("local_first", "cloud_first"):
            if valid_settings("offline", data.get("model"), profile):
                return Settings("offline", data["model"], profile)
        if valid_settings(data["mode"], data["model"], profile):
            return Settings(data["mode"], data["model"], profile)
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return Settings()


def valid_profile(profile: str) -> bool:
    return isinstance(profile, str) and bool(re.fullmatch(r"[0-9a-fA-F-]{36}", profile))


def valid_model_id(model: str) -> bool:
    return isinstance(model, str) and 0 < len(model) <= 512 and all(c.isprintable() for c in model)


def valid_settings(mode: str, model: str, profile: str = "") -> bool:
    return (mode in MODES and (valid_model_id(model) or (mode == "offline" and model == ""))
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


def command_disposition(text: str) -> CommandDisposition:
    correction = correct_command_text(text)
    if correction.requires_confirmation:
        return CommandDisposition.NO_MATCH
    # 与实际执行入口一致：没有确定纠正时用原文，保留问号、否定等护栏。
    command = correction.canonical_text if correction.confidence in {"exact", "high"} else text
    decision = resolve_intent(command)
    if decision.terminal_guard is not None:
        return CommandDisposition.PROTECTED
    match = decision.match
    if match is None:
        return CommandDisposition.NO_MATCH
    if match.slots.get("_invalid_explicit_namespace"):
        return CommandDisposition.CLARIFY
    if missing_relative_volume_target(match, command):
        # 本轮只确定明确百分比缺目标可本机澄清，格/档仍走旧复识口径。
        source = normalize_asr_text(command)
        if "%" in source or "百分之" in source:
            return CommandDisposition.CLARIFY
        return CommandDisposition.NO_MATCH
    # 已知本机可指出计划错误时，交由既有计划入口拒绝，不让复识改写整组。
    if match.intent == "agent.multi_action" and (
        match.slots.get("_missing_relative_percent_target") or match.slots.get("_incomplete_open_plan")
    ):
        return CommandDisposition.CLARIFY
    # 宽泛的 App 名槽不能把未识别的后半段多步命令吞成应用名称。
    if match.intent in {"app.open", "app.quit"} and re.search(r"然后|并且|[,，、]", str(match.slots.get("app", ""))):
        return CommandDisposition.NO_MATCH
    if any(match.slots.get(flag) for flag in ("_unrecognized_plan_part", "_missing_volume_target", "requires_clarification")):
        return CommandDisposition.NO_MATCH
    if any(step.get("slots", {}).get("requires_clarification") for step in match.slots.get("steps", [])):
        return CommandDisposition.NO_MATCH
    return CommandDisposition.LOCAL


def recognized_command(text: str) -> bool:
    return command_disposition(text) is CommandDisposition.LOCAL


def route(audio_path: Path, *, mode: str, local: Callable[[], str],
          cloud: Callable[[Path], str], may_upload: Callable[[], bool],
          classify: Callable[[str], CommandDisposition] = command_disposition,
          take_semantic: Callable[[str], bool] | None = None) -> Result:
    text = local()
    disposition = classify(text)
    if disposition in (CommandDisposition.LOCAL, CommandDisposition.CLARIFY, CommandDisposition.LOCAL_INPUT):
        return Result(text)
    if disposition is CommandDisposition.PROTECTED:
        return Result("", protected=True)
    if take_semantic is not None and take_semantic(text):
        # 同一轮只使用一个兜底用途；从未匹配的本机转写择语义，不对云 ASR 结果再出站。
        return Result(text, semantic_pending=True)
    if mode != "local_repair" or not may_upload():
        return Result("", "unrecognized")
    try:
        repaired = cloud(audio_path)
    except CloudASRError as exc:
        return Result("", str(exc))
    disposition = classify(repaired)
    if disposition in (CommandDisposition.LOCAL, CommandDisposition.CLARIFY):
        return Result(repaired)
    if disposition is CommandDisposition.PROTECTED:
        return Result("", protected=True)
    return Result("", "unrecognized")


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


def _request(req: Request, timeout: float, *, before_send: Callable[[], None] | None = None) -> dict:
    try:
        opener = build_opener(_NoRedirect())
        if before_send is not None:
            before_send()
        with opener.open(req, timeout=timeout) as response:
            limit = MAX_CATALOG_RESPONSE if req.get_method() == "GET" else MAX_RESPONSE
            body = response.read(limit + 1)
            if len(body) > limit:
                raise CloudASRError("response_limit")
            try:
                return json.loads(body)
            except (ValueError, UnicodeError):
                raise CloudASRError("invalid_response") from None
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
        status = _provider_status(exc.code, str(code))
        raise CloudASRError(f"http_{exc.code}" if status == "service" else status) from None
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


def provider_base_url(endpoint: str) -> str | None:
    if not isinstance(endpoint, str) or len(endpoint) > 2048 or any(
        c.isspace() or ord(c) < 32 or c in r"\?#" for c in endpoint
    ):
        return None
    try:
        parsed = urlsplit(endpoint)
        if (parsed.scheme == "https" and parsed.hostname and parsed.username is None
                and parsed.password is None and parsed.port != 0):
            return endpoint.rstrip("/")
    except ValueError:
        pass
    return None


def normalized_key(key: str) -> str | None:
    if not isinstance(key, str):
        return None
    value = key.strip(" \t\r\n\u200b\ufeff")
    value = re.sub(r"^(?:Authorization:[ \t]*)?Bearer[ \t]+", "", value, count=1, flags=re.I)
    return value if len(value) <= 8192 and re.fullmatch(r"[!-~]+", value) else None


def connection_error(endpoint: str, key: str) -> str | None:
    if provider_base_url(endpoint) is None:
        return "invalid_base_url"
    if normalized_key(key) is None:
        return "invalid_api_key"
    return None


def valid_connection(endpoint: str, key: str) -> bool:
    return connection_error(endpoint, key) is None


def list_models(endpoint: str, key: str, *, request: Callable = _request,
                may_request: Callable[[], bool] | None = None) -> list[str]:
    """查询用户指定的目录，不按供应商、模型名或模态筛选。"""
    base = provider_base_url(endpoint)
    error = connection_error(endpoint, key)
    if error is not None:
        raise CloudASRError(error)
    key = normalized_key(key)
    models: dict[str, None] = {}
    for page in range(1, 51):
        if may_request is not None and not may_request():
            raise CloudASRError("unavailable")
        suffix = "" if page == 1 else f"?page_no={page}&page_size={page_size}"
        data = request(Request(base + "/models" + suffix,
                               headers={"Authorization": "Bearer " + key}, method="GET"), TIMEOUT)
        if not isinstance(data, dict):
            raise CloudASRError("invalid_response")
        if data.get("code"):
            raise CloudASRError(_provider_status(0, str(data["code"])))
        if isinstance(data.get("data"), list):
            items, native = data["data"], False
        elif isinstance(data.get("output"), dict) and isinstance(data["output"].get("models"), list):
            items, native = data["output"]["models"], True
        elif isinstance(data.get("models"), dict):
            items, native = list(data["models"]), False
        elif isinstance(data.get("models"), list):
            items, native = data["models"], False
        else:
            raise CloudASRError("invalid_response")
        for item in items:
            model = item.get("id", item.get("model")) if isinstance(item, dict) else item
            if valid_model_id(model):
                models[model] = None
        if not native:
            if data.get("has_more"):
                raise CloudASRError("catalog_incomplete")
            return list(models)
        total = data["output"].get("total")
        page_size = data["output"].get("page_size", len(items))
        if type(total) is not int or total <= page * (page_size if type(page_size) is int else 0):
            return list(models)
        if not items or type(page_size) is not int or page_size < 1:
            break
    raise CloudASRError("catalog_incomplete")


def discover_models(endpoint: str, key: str, *,
                    may_request: Callable[[], bool] | None = None) -> tuple[list[str], str]:
    # 千问中国按量兼容入口没有 GET /models；仅对这个官方域名取同域原生目录。
    base = QIANWEN_NATIVE_BASE if provider_base_url(endpoint) == QIANWEN_COMPATIBLE_BASE else endpoint
    models = list_models(base, key, may_request=may_request) if may_request is not None else list_models(base, key)
    return models, "listed" if models else "models_empty"



# 这是出站隐私词表，不是命令词典：只允许无姓名、路径、数字、正文的封闭词元。
# 对写入类提议还必须验证原文明确的开关极性，不允许回包自行把“开”改成“关”。
_SEMANTIC_PUBLIC_WORDS = {"请帮我", "帮我", "请", "把", "将", "一下", "模式", "功能", "的", "吧", "给我"}
_SEMANTIC_ANCHORS = {
    "sys.nightshift.set": {"夜览", "夜间护眼", "屏幕护眼"},
    "sys.status.query": {"本机时间", "系统时间", "本机时钟", "时钟"},
    "sys.appearance.toggle": {"深色", "暗色", "浅色", "亮色"},
}
_SEMANTIC_VERBS = {
    "sys.nightshift.set": {
        "on": {"打开", "开启", "启用", "激活", "开"},
        "off": {"关闭", "关掉", "停用", "关"},
    },
    "sys.status.query": {"time": {"告诉我", "报告下", "报一下", "报", "查询", "查看"}},
    "sys.appearance.toggle": {
        "select": {"换为", "改为", "切到", "改成", "切换成", "打开", "启用", "开启"},
    },
}
_SEMANTIC_FILLERS = {
    "sys.nightshift.set": {"我想"},
    "sys.status.query": {"现在", "当前", "当下", "此刻", "这个电脑"},
    "sys.appearance.toggle": {"系统外观", "外观", "系统", "主题"},
}
_SEMANTIC_APPEARANCE_VALUES = {"深色": "dark", "暗色": "dark", "浅色": "light", "亮色": "light"}
# 供应商只选现有标准口令；路由、参数和风险始终以本机规则为准。
SEMANTIC_COMMANDS = {
    "sys.nightshift.set": ("state", {"on": "打开夜览", "off": "关闭夜览"}),
    "sys.status.query": ("target", {"time": "现在几点"}),
    "sys.appearance.toggle": ("mode", {"dark": "打开深色模式", "light": "打开浅色模式"}),
}
# 这类描述只验证由公开控制词组成，不在本机给它们指定目标意图。
_SEMANTIC_DESCRIPTION = re.compile(
    r"(?:请帮我|帮我|请)?(?:把|让)(?:屏幕|系统界面|系统外观)"
    r"(?:调得|调成|调|变得|变)(?:暖|冷|暗|亮)(?:一点|一些)"
)
_SEMANTIC_WORDS = _SEMANTIC_PUBLIC_WORDS | frozenset().union(
    *_SEMANTIC_ANCHORS.values(), *_SEMANTIC_FILLERS.values(),
    *(words for groups in _SEMANTIC_VERBS.values() for words in groups.values()),
)
_SEMANTIC_TOKEN = re.compile("|".join(map(re.escape, sorted(_SEMANTIC_WORDS, key=lambda w: (-len(w), w)))))
SEMANTIC_TIMEOUT = 3.0
SEMANTIC_PROBE_TEXT = "打开夜览模式"
SEMANTIC_THINKING_CONTROLS = ("provider_default", "reasoning_effort", "enable_thinking")


@dataclass(frozen=True)
class SemanticSettings:
    enabled: bool = False
    model: str = ""
    profile: str = ""
    thinking: bool = False
    thinking_control: str = "provider_default"
    endpoint: str = ""


def read_semantic_settings(path: Path) -> SemanticSettings:
    try:
        data = json.loads(path.read_text())
        policy = data.pop("policy_version", None)
        if type(policy) is int and policy == 1:
            settings = SemanticSettings(**data)
            if valid_semantic_settings(settings):
                return settings
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return SemanticSettings()


def valid_semantic_settings(settings: SemanticSettings) -> bool:
    return (
        type(settings.enabled) is bool and type(settings.thinking) is bool
        and settings.thinking_control in SEMANTIC_THINKING_CONTROLS
        and (
            not settings.enabled and not settings.profile and not settings.model and not settings.endpoint
            or valid_profile(settings.profile) and valid_model_id(settings.model)
            and provider_base_url(settings.endpoint) == settings.endpoint
            and (not settings.enabled or settings.thinking or settings.thinking_control != "provider_default")
        )
    )


def write_semantic_settings(path: Path, settings: SemanticSettings) -> None:
    if not valid_semantic_settings(settings):
        raise ValueError("invalid semantic settings")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
        try:
            json.dump({"policy_version": 1, **settings.__dict__}, f)
            f.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def _semantic_consent_text(text: str) -> tuple[str, str | None, str | None] | None:
    if not isinstance(text, str) or not 2 <= len(text) <= 40 or "\n" in text or "\r" in text:
        return None
    text = text.strip(" ").rstrip("。！!").strip(" ")
    if _SEMANTIC_DESCRIPTION.fullmatch(text):
        return text, None, None
    tokens, next_start = [], 0
    for found in _SEMANTIC_TOKEN.finditer(text):
        if text[next_start:found.start()].strip(" "):
            return None
        tokens.append(found[0])
        next_start = found.end()
    if text[next_start:] or not tokens:
        return None
    domains = [
        (intent, token) for token in tokens
        for intent, domain_words in _SEMANTIC_ANCHORS.items() if token in domain_words
    ]
    if len(domains) != 1:
        return None
    intent, anchor = domains[0]
    allowed = _SEMANTIC_PUBLIC_WORDS | _SEMANTIC_FILLERS[intent] | {anchor}
    verbs = _SEMANTIC_VERBS[intent]
    marks = [state for token in tokens for state, words in verbs.items() if token in words]
    if len(marks) != 1 or not all(token in allowed or any(token in words for words in verbs.values())
                                  for token in tokens):
        return None
    value = _SEMANTIC_APPEARANCE_VALUES[anchor] if intent == "sys.appearance.toggle" else marks[0]
    return text, intent, value


def semantic_text_eligible(text: str) -> bool:
    return _semantic_consent_text(text) is not None


def _unique_json_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON property")
    return fields


def propose_semantic_intent(text: str, model: str, endpoint: str, key: str, *,
                            thinking: bool, thinking_control: str, may_send: Callable[[], bool],
                            synthetic: bool = False, request: Callable = _request) -> IntentMatch | None:
    allowed = _semantic_consent_text(text)
    if allowed is None or not may_send():
        return None
    text, explicit_action, explicit_state = allowed
    catalog = {intent: choices for intent, (_, choices) in SEMANTIC_COMMANDS.items()}
    states = [value for choices in catalog.values() for value in choices]
    if (not valid_model_id(model) or not valid_connection(endpoint, key)
            or type(thinking) is not bool or thinking_control not in SEMANTIC_THINKING_CONTROLS):
        raise CloudASRError("configuration")
    payload = {
        "model": model,
        "max_completion_tokens": 96,
        "messages": [
            {"role": "system", "content": (
                "仅判断这条单句是否在明确请求现有 macOS 系统操作。"
                f"按语义选择最匹配的一条标准命令。候选库（意图、state与动作）：{json.dumps(catalog, ensure_ascii=False)}。"
                "如果没有明确请求、歧义或不支持，返回 intent=clarify,state=null。"
                "不得输出指令、工具、正文、解释或推测。"
            )},
            {"role": "user", "content": text},
        ],
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "dasheng_semantic_proposal",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "intent": {"type": "string", "enum": [*catalog, "clarify"]},
                    "state": {"type": ["string", "null"], "enum": [*states, None]},
                },
                "required": ["intent", "state"],
                "additionalProperties": False,
            },
        }},
    }
    if not thinking:
        if thinking_control == "reasoning_effort":
            payload["reasoning_effort"] = "none"
        elif thinking_control == "enable_thinking":
            payload["enable_thinking"] = False
        else:
            raise CloudASRError("thinking_unsupported")

    generation: int | None = None

    def before_send() -> None:
        nonlocal generation
        current = privacy_usage.usage_generation()
        if not may_send():
            raise CloudASRError("unavailable")
        generation = current

    req = Request(
        provider_base_url(endpoint) + "/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={"Authorization": "Bearer " + normalized_key(key), "Content-Type": "application/json"},
        method="POST",
    )
    try:
        data = request(req, SEMANTIC_TIMEOUT, before_send=before_send)
    finally:
        if generation is not None:
            try:
                privacy_usage.record_cloud_request(
                    "semantic_synthetic_sample" if synthetic else "semantic_text",
                    expected_generation=generation,
                )
            except OSError:
                pass
    if not may_send() or not isinstance(data, dict):
        return None
    choices = data.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return None
    choice = choices[0]
    message = choice.get("message")
    if (choice.get("finish_reason") != "stop" or not isinstance(message, dict)
            or message.get("refusal") or message.get("tool_calls") or message.get("function_call")):
        return None
    usage = data.get("usage")
    details = usage.get("completion_tokens_details") if isinstance(usage, dict) else None
    if not thinking and (message.get("reasoning_content") or (
            isinstance(details, dict) and details.get("reasoning_tokens"))):
        raise CloudASRError("thinking_unsupported")
    content = message.get("content")
    if not isinstance(content, str) or len(content) > 512:
        return None
    try:
        result = json.loads(content, object_pairs_hook=_unique_json_fields)
    except (ValueError, RecursionError):
        return None
    if not isinstance(result, dict) or result.keys() != {"intent", "state"}:
        return None
    action, value = result["intent"], result["state"]
    if not isinstance(action, str) or not isinstance(value, str) or action not in catalog:
        return None
    if explicit_action is not None and (action, value) != (explicit_action, explicit_state):
        return None
    command = catalog[action].get(value)
    if command is None:
        return None
    match = resolve_intent(command).match
    slot, _ = SEMANTIC_COMMANDS[action]
    if match is None or match.intent != action or match.slots != {slot: value} or match.risk not in {"R0", "R1"}:
        return None
    return replace(match, reason="semantic-proposal", source="cloud_semantic")


def _read_clip(audio_path: Path) -> bytes:
    try:
        if audio_path.stat().st_size > MAX_AUDIO_SECONDS * 32000 + 4096:
            raise CloudASRError("audio_limit")
        with wave.open(str(audio_path), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
                raise CloudASRError("audio_limit")
            if not 0 < wav.getnframes() <= MAX_AUDIO_SECONDS * 16000:
                raise CloudASRError("audio_limit")
        return audio_path.read_bytes()
    except (OSError, wave.Error, EOFError):
        raise CloudASRError("audio_limit") from None


def _submit_audio(req: Request, *, request: Callable | None, synthetic: bool,
                  may_send: Callable[[], bool] | None) -> dict:
    generation: int | None = None

    def before_send() -> None:
        nonlocal generation
        current = privacy_usage.usage_generation()
        # 构造请求、读取音频和准备传输后再核对，避免取消后仍发送旧请求。
        if may_send is not None and not may_send():
            raise CloudASRError("unavailable")
        generation = current

    try:
        if request is None:
            return _request(req, TIMEOUT, before_send=before_send)
        before_send()
        return request(req, TIMEOUT)
    finally:
        if generation is not None:
            try:
                privacy_usage.record_asr_request(synthetic=synthetic, expected_generation=generation)
            except OSError:
                # 统计失败不改变已有转写行为。
                pass


def transcribe_cloud(audio_path: Path, model: str, endpoint: str, key: str,
                     *, request: Callable | None = None, synthetic: bool = False,
                     may_send: Callable[[], bool] | None = None) -> str:
    base = provider_base_url(endpoint)
    if base is None or not valid_model_id(model) or not valid_connection(endpoint, key):
        raise CloudASRError("configuration")
    if model in MODELS and native_base_url(endpoint):
        return transcribe_qwen(audio_path, model, endpoint, key, request=request, synthetic=synthetic, may_send=may_send)
    key = normalized_key(key)
    boundary = "dasheng-" + uuid4().hex
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\n{model}\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="clip.wav"\r\n'
        f'Content-Type: audio/wav\r\n\r\n'
    ).encode() + _read_clip(audio_path) + f"\r\n--{boundary}--\r\n".encode()
    data = _submit_audio(Request(base + "/audio/transcriptions", data=body, method="POST",
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "multipart/form-data; boundary=" + boundary}),
        request=request, synthetic=synthetic, may_send=may_send)
    text = data.get("text") if isinstance(data, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise CloudASRError("invalid_response")
    return text.strip()


def transcribe_qwen(audio_path: Path, model: str, endpoint: str, key: str,
                    *, request: Callable | None = None, synthetic: bool = False,
                    may_send: Callable[[], bool] | None = None) -> str:
    if model not in MODELS or not native_base_url(endpoint) or not valid_connection(endpoint, key):
        raise CloudASRError("configuration")
    key = normalized_key(key)
    audio = base64.b64encode(_read_clip(audio_path)).decode("ascii")
    body = {
        "model": model,
        "input": {"messages": [{"role": "user", "content": [
            {"type": "input_audio", "input_audio": {"data": "data:audio/wav;base64," + audio}},
        ]}]},
        "parameters": {"format": "wav", "sample_rate": "16000"},
    }
    data = _submit_audio(Request(native_base_url(endpoint) + ASR_PATH,
        data=json.dumps(body).encode(), headers={"Authorization": "Bearer " + key,
        "Content-Type": "application/json", "X-DashScope-SSE": "disable"}, method="POST"),
        request=request, synthetic=synthetic, may_send=may_send)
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
