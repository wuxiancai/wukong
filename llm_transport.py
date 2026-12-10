"""问答和模型目录共用的鉴权传输；不读取配置、不决定是否允许上云。"""
from collections.abc import Callable
from http.client import HTTPException
from ipaddress import ip_address
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

MAX_RESPONSE = 256 * 1024
MAX_CATALOG_RESPONSE = 4 * 1024 * 1024


class CloudConsentRequired(RuntimeError):
    """用户尚未明确同意把问答内容发送到云端。"""


class LLMRequestConfigurationError(RuntimeError):
    """本机配置校验拒绝，未尝试连接云端。"""


class TextTurnCancelled(Exception):
    """本轮已由用户取消；不作为云服务错误，也不交付旧结果。"""


class TextEgressBlocked(RuntimeError):
    """发送前会话进入保护或状态不可判定。"""

    def __init__(self, reason: str) -> None:
        super().__init__()
        self.reason = reason



class TextRedactionBlocked(TextEgressBlocked):
    """正文无法安全脱敏，未发送，与会话暂停无关。"""

    def __init__(self) -> None:
        super().__init__("text_redaction_ambiguous")

class _NoRedirect(HTTPRedirectHandler):
    # 不解析 Location、不读错误正文，让默认错误处理器交回原 HTTP 状态。
    def http_error_302(self, req, fp, code, msg, headers):
        return None

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def _destination(url: str) -> tuple[str, bool]:
    invalid = "LLM 地址无效；远程服务须使用 HTTPS，本机 HTTP 仅限回环地址"
    try:
        parts = urlsplit(url)
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise LLMRequestConfigurationError(invalid) from None
    if (not host or not re.fullmatch(r"(?:[a-zA-Z0-9._-]+|\[[a-fA-F0-9:.]+\])(?::[0-9]+)?", parts.netloc)
            or parts.scheme not in ("http", "https") or "?" in url or "#" in url or "\\" in url
            or any(c.isspace() or not c.isprintable() for c in url)):
        raise LLMRequestConfigurationError(invalid)
    if parts.scheme == "https":
        return url, False
    # 明文永不经过环境代理。localhost 固定到数字回环，不依赖外部名称解析。
    try:
        addr = ip_address("127.0.0.1" if host == "localhost" else host)
    except ValueError:
        raise LLMRequestConfigurationError(invalid) from None
    if not addr.is_loopback:
        raise LLMRequestConfigurationError(invalid)
    authority = f"[{addr}]" if addr.version == 6 else str(addr)
    if port is not None:
        authority += f":{port}"
    return parts._replace(netloc=authority).geturl(), True


def request_llm_json(method: str, url: str, *, api_key: str, data: bytes | None,
                     timeout: float, before_send: Callable[[], None] | None = None) -> dict:
    url, direct = _destination(url)
    if method not in ("GET", "POST"):
        raise RuntimeError("LLM 请求方法无效")
    if not api_key or not api_key.isascii() or not api_key.isprintable():
        raise LLMRequestConfigurationError("LLM 凭据格式无效")
    req = Request(url, data=data, headers={"Content-Type": "application/json"}, method=method)
    req.add_unredirected_header("Authorization", f"Bearer {api_key}")
    handlers = [_NoRedirect()]
    if direct:
        handlers.append(ProxyHandler({}))
    opener = build_opener(*handlers)
    if before_send is not None:
        before_send()
    limit = MAX_CATALOG_RESPONSE if method == "GET" else MAX_RESPONSE
    try:
        with opener.open(req, timeout=timeout) as response:
            body = response.read(limit + 1)
    except HTTPError as exc:
        # 错误正文读取上限为零；供应商文本、错误 URL、响应头均不向外传播。
        exc.close()
        raise RuntimeError(f"LLM API 返回 HTTP {exc.code}") from None
    except (OSError, HTTPException, ValueError):
        raise RuntimeError("无法连接 LLM API") from None
    if len(body) > limit:
        raise RuntimeError("LLM API 响应过大")
    try:
        result = json.loads(body.decode("utf-8"))
    except (ValueError, RecursionError):
        raise RuntimeError("LLM API 返回了无法解析的 JSON") from None
    if not isinstance(result, dict):
        raise RuntimeError("LLM API 返回格式不是 JSON 对象")
    return result
