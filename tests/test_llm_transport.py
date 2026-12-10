"""只用内存替身；不读取真实配置、不接触网络。"""
import io
import json
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler
from unittest.mock import Mock, patch

import pytest

import llm_transport as tx


class Body(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.read_sizes = []

    def read(self, size=-1):
        assert size >= 0, "传输不得无限读取响应"
        self.read_sizes.append(size)
        return super().read(size)


def call(url="https://provider.example/v1/chat/completions", method="POST", **kwargs):
    return tx.request_llm_json(method, url, api_key="test-only",
                               data=b"{}" if method == "POST" else None, timeout=3, **kwargs)


@pytest.mark.parametrize("url", [
    "http://provider.example/v1", "http://localhost.example/v1", "http://10.0.0.1/v1",
    "file:///tmp/model", "https:///v1", "https://user:test-only@provider.example/v1",
    "https://provider.example:99999/v1", "http://[::1]extra/v1", "http://127.0.0.1%2fother/v1",
])
def test_rejected_destinations_never_dispatch(url):
    ready = Mock()
    with patch.object(tx, "build_opener") as factory, pytest.raises(RuntimeError):
        call(url, before_send=ready)
    ready.assert_not_called()
    factory.assert_not_called()


@pytest.mark.parametrize(("url", "expected"), [
    ("http://localhost:11434/v1", "http://127.0.0.1:11434/v1"),
    ("http://127.0.0.2/v1", "http://127.0.0.2/v1"),
    ("http://[::1]:8080/v1", "http://[::1]:8080/v1"),
    ("https://provider.example/v1", "https://provider.example/v1"),
])
def test_valid_destination_and_request(url, expected):
    response = Body(b'{"ok":true}')
    ready = Mock()
    with patch.object(tx, "build_opener") as factory:
        def dispatch(req, timeout):
            ready.assert_called_once()
            assert (req.full_url, req.data, req.get_method(), timeout) == (expected, b"{}", "POST", 3)
            assert req.get_header("Authorization") == "Bearer test-only"
            assert "Authorization" not in req.headers
            return response
        factory.return_value.open.side_effect = dispatch
        assert call(url, before_send=ready) == {"ok": True}
    handlers = factory.call_args.args
    assert any(isinstance(h, tx._NoRedirect) for h in handlers)
    if expected.startswith("http:"):
        assert any(isinstance(h, ProxyHandler) and h.proxies == {} for h in handlers)
    assert response.closed


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
def test_redirect_policy_never_creates_or_dispatches_next_request(code):
    handler = tx._NoRedirect()
    handler.parent = Mock()
    assert getattr(handler, f"http_error_{code}")(Mock(), Body(b""), code, "", {
        "location": "https://other.example"
    }) is None
    handler.parent.open.assert_not_called()


@pytest.mark.parametrize("method,limit", [("GET", 4 * 1024**2), ("POST", 256 * 1024)])
@pytest.mark.parametrize("extra", [0, 1])
def test_body_boundary_counts_wire_bytes_and_closes(method, limit, extra):
    encoded = json.dumps({"x": "你"}, ensure_ascii=False).encode()
    body = Body(encoded.ljust(limit + extra))
    with patch.object(tx, "build_opener") as factory:
        factory.return_value.open.return_value = body
        if extra:
            with pytest.raises(RuntimeError, match="响应过大"):
                call(method=method)
        else:
            assert call(method=method) == {"x": "你"}
    assert body.read_sizes == [limit + 1]
    assert body.closed


@pytest.mark.parametrize("code", [302, 403, 500])
def test_http_error_body_is_never_read_or_disclosed(code):
    body = Body(b"private-provider-content")
    exc = HTTPError("https://unused", code, "private-provider-content", {}, body)
    with patch.object(tx, "build_opener") as factory:
        factory.return_value.open.side_effect = exc
        with pytest.raises(RuntimeError) as error:
            call()
    assert str(error.value) == f"LLM API 返回 HTTP {code}"
    assert not body.read_sizes and body.closed
    assert error.value.__suppress_context__


@pytest.mark.parametrize("data", [b"test-only", b"\xff", b"[]"])
def test_invalid_response_is_not_disclosed(data):
    body = Body(data)
    with patch.object(tx, "build_opener") as factory:
        factory.return_value.open.return_value = body
        with pytest.raises(RuntimeError) as error:
            call()
    assert "test-only" not in str(error.value) and body.closed


def test_connection_failure_omits_private_details():
    with patch.object(tx, "build_opener") as factory:
        factory.return_value.open.side_effect = URLError("test-only")
        with pytest.raises(RuntimeError, match="^无法连接 LLM API$") as error:
            call()
        assert error.value.__suppress_context__


def test_revocation_before_send_escapes_without_network_dispatch():
    class ConsentRequired(RuntimeError):
        pass
    with patch.object(tx, "build_opener") as factory:
        with pytest.raises(ConsentRequired):
            call(before_send=Mock(side_effect=ConsentRequired))
        factory.return_value.open.assert_not_called()
