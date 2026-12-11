import json
import os
import socket
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import URLError

import llm_transport
import main


class FakeResponse:
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self, size: int) -> bytes:
        return self.payload[:size]


class LLMTest(unittest.TestCase):
    def setUp(self) -> None:
        main._llm_circuit_open_until = 0.0
        self.enterContext(patch.object(main, "_cloud_consent_override", True))
        self.opener = SimpleNamespace(open=self.unexpected_transport_open)
        self.enterContext(
            patch.object(llm_transport, "build_opener", return_value=self.opener),
        )
        privacy_directory = tempfile.TemporaryDirectory()
        self.addCleanup(privacy_directory.cleanup)
        privacy_path_patcher = patch(
            "main.privacy_usage._usage_path",
            return_value=Path(privacy_directory.name) / "usage.json",
        )
        privacy_path_patcher.start()
        self.addCleanup(privacy_path_patcher.stop)

        self.enterContext(
            patch("socket.create_connection", side_effect=self.unexpected_transport_open),
        )

    @staticmethod
    def unexpected_transport_open(*args, **kwargs):
        raise AssertionError("未模拟的 LLM 请求不得访问网络")

    def test_test_fixture_blocks_unmocked_connections(self) -> None:
        with self.assertRaisesRegex(AssertionError, "未模拟的 LLM 请求不得访问网络"):
            socket.create_connection(("guard.invalid", 443))

    def test_env_file_loads_without_overriding_existing_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            env_path.write_text(
                "LLM_PROVIDER=qwen\nLLM_API_KEY='secret'\n",
                encoding="utf-8",
            )
            with patch.dict(
                os.environ,
                {"LLM_API_KEY": "existing"},
                clear=True,
            ):
                main.load_env_file(env_path)
                self.assertEqual(os.environ["LLM_PROVIDER"], "qwen")
                self.assertEqual(os.environ["LLM_API_KEY"], "existing")

    def test_qwen_default_config(self) -> None:
        with patch("main.load_env_file"), patch.dict(
            os.environ,
            {"LLM_API_KEY": "test-key"},
            clear=True,
        ):
            config = main.get_llm_config()

        self.assertEqual(config.provider, "qwen")
        self.assertEqual(
            config.base_url,
            "https://maas.qianwenaiapi.com/compatible-mode/v1",
        )
        self.assertEqual(config.model, "qwen-plus")
        self.assertEqual(config.api_key, "test-key")

    def test_missing_api_key_has_clear_error(self) -> None:
        with patch("main.load_env_file"), patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "缺少 LLM_API_KEY"):
                main.get_llm_config()

    def test_chat_completion_uses_openai_compatible_payload(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        captured_request = None

        def fake_urlopen(request: object, timeout: float) -> FakeResponse:
            nonlocal captured_request
            captured_request = request
            self.assertEqual(timeout, 5)
            return FakeResponse(
                {"choices": [{"message": {"content": "你好，我是大圣。"}}]}
            )

        with patch.dict(
            os.environ,
            {"LLM_SYSTEM_PROMPT": "请简洁回答。"},
            clear=True,
        ), patch.object(self.opener, "open", side_effect=fake_urlopen):
            reply = main.chat_completion("你好", config)

        self.assertEqual(reply, "你好，我是大圣。")
        self.assertIsNotNone(captured_request)
        request = captured_request
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], "qwen-plus")
        self.assertEqual(payload["messages"][0]["content"], "请简洁回答。")
        self.assertEqual(payload["messages"][1]["content"], "你好")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")

    def test_slow_text_paths_only_deliver_full_json_not_partial_tokens(self) -> None:
        config = main.LLMConfig(
            provider="synthetic", base_url="https://fixture.invalid/v1",
            model="fixture", api_key="test-only",
        )

        def request(request, timeout):
            self.assertEqual(request.get_method(), "POST")
            self.assertIs(json.loads(request.data)["stream"], False)
            return response

        for entry in (
            lambda: main.chat_completion("合成问答", config),
            lambda: main.chat_from_system_prompt("合成规则", "合成选区", config),
        ):
            for partial in (False, True):
                stages = []

                class TracedResponse(FakeResponse):
                    def __enter__(self):
                        stages.append("headers")
                        return self

                    def read(self, size):
                        self.assert_read_cap(size)
                        stages.append("bounded_body_read")
                        if partial:
                            return b'data: {"choices":[{"delta":{"content":"synthetic-first-token"}}]}\n\n'
                        return super().read(size)

                    def assert_read_cap(self, size):
                        if size != llm_transport.MAX_RESPONSE + 1:
                            raise AssertionError("unexpected text response read limit")

                    def __exit__(self, *args):
                        stages.append("closed")

                response = TracedResponse({
                    "choices": [{"message": {"content": "合成完整回复"}}],
                })
                with (
                    patch.object(main, "_llm_circuit_open_until", 0.0),
                    patch.object(self.opener, "open", side_effect=request),
                    self.subTest(partial=partial),
                ):
                    if partial:
                        with self.assertRaisesRegex(RuntimeError, "无法解析的 JSON") as exc:
                            entry()
                        self.assertNotIn("synthetic-first-token", str(exc.exception))
                    else:
                        self.assertEqual(entry(), "合成完整回复")
                    self.assertEqual(stages, ["headers", "bounded_body_read", "closed"])

    def test_chat_completion_records_declared_usage_category(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        with (
            patch.object(
                self.opener, "open",
                return_value=FakeResponse(
                    {"choices": [{"message": {"content": "已处理"}}]}
                ),
            ),
            patch.object(main.privacy_usage, "record_cloud_request") as record,
        ):
            self.assertEqual(
                main.chat_completion(
                    "屏幕上下文",
                    config,
                    usage_category="screen_context",
                ),
                "已处理",
            )

        record.assert_called_once_with("screen_context")

    def test_transport_rejection_is_not_counted_for_any_entry(self) -> None:
        config = main.LLMConfig(
            provider="custom", base_url="http://provider.invalid/v1",
            model="fixture", api_key="test-only",
        )
        for call in (
            lambda: main.chat_completion("测试问答", config),
            lambda: main.chat_from_system_prompt("测试指令", "测试上下文", config),
            lambda: main.list_llm_models(config),
        ):
            with (
                patch.object(main, "_llm_circuit_open_until", 0.0),
                patch.object(self.opener, "open") as network,
                patch.object(main.privacy_usage, "record_cloud_request") as record,
                self.assertRaisesRegex(RuntimeError, "远程服务须使用 HTTPS"),
            ):
                call()
            network.assert_not_called()
            record.assert_not_called()

    def test_dispatched_failure_retains_usage_count_and_circuit(self) -> None:
        config = main.LLMConfig(
            provider="custom", base_url="https://provider.invalid/v1",
            model="fixture", api_key="test-only",
        )
        with (
            patch.object(self.opener, "open", side_effect=URLError("not reported")) as network,
            patch.object(main.privacy_usage, "record_cloud_request") as record,
            self.assertRaisesRegex(RuntimeError, "^无法连接 LLM API$"),
        ):
            main.chat_from_system_prompt("测试指令", "测试上下文", config, usage_category="screen_context")
        network.assert_called_once()
        record.assert_called_once_with("screen_context")
        self.assertGreater(main._llm_circuit_open_until, 0.0)

    def test_cloud_timeout_env_override_and_invalid_fallback(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        cases = (
            ("2.5", 2.5),
            ("invalid", 5.0),
            ("0", 5.0),
        )
        for raw_value, expected_timeout in cases:
            with self.subTest(raw_value=raw_value):
                observed: list[float] = []

                def fake_urlopen(request: object, timeout: float) -> FakeResponse:
                    observed.append(timeout)
                    return FakeResponse(
                        {"choices": [{"message": {"content": "ok"}}]}
                    )

                with (
                    patch.dict(
                        os.environ,
                        {"DASHENG_LLM_TIMEOUT_SECONDS": raw_value},
                        clear=True,
                    ),
                    patch.object(self.opener, "open", side_effect=fake_urlopen),
                ):
                    main.chat_completion("hello", config)

                self.assertEqual(observed, [expected_timeout])

    def test_context_completion_uses_temperature_zero(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        captured_request = None

        def fake_urlopen(request: object, timeout: int) -> FakeResponse:
            nonlocal captured_request
            captured_request = request
            return FakeResponse(
                {"choices": [{"message": {"content": "2026年12月20日"}}]}
            )

        with patch.object(self.opener, "open", side_effect=fake_urlopen):
            reply = main.chat_from_system_prompt(
                "只依据屏幕文字回答。",
                "屏幕文字：截止日期 2026-12-20",
                config,
            )

        self.assertEqual(reply, "2026年12月20日")
        payload = json.loads(captured_request.data.decode("utf-8"))
        self.assertEqual(payload["temperature"], 0)
        self.assertEqual(payload["messages"][0]["content"], "只依据屏幕文字回答。")
        self.assertIn("2026-12-20", payload["messages"][1]["content"])

    def test_cloud_payload_redacts_sensitive_text_before_request(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        captured_request = None

        def fake_urlopen(request: object, timeout: float) -> FakeResponse:
            nonlocal captured_request
            captured_request = request
            return FakeResponse(
                {"choices": [{"message": {"content": "已处理"}}]}
            )

        sensitive = "密码: fake-password 银行卡: 6222021234567890123"
        with patch.object(self.opener, "open", side_effect=fake_urlopen):
            reply = main.chat_completion(
                f"请总结以下内容：{sensitive} 不要遗漏普通说明",
                config,
            )

        self.assertEqual(reply, "已处理")
        raw_payload = captured_request.data.decode("utf-8")
        self.assertNotIn("fake-password", raw_payload)
        self.assertNotIn("6222021234567890123", raw_payload)
        self.assertIn("请总结以下内容", raw_payload)
        self.assertIn("不要遗漏普通说明", raw_payload)

    def test_quoted_password_value_is_fully_redacted_before_cloud_request(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        examples = (
            ('password = "fixture-first fixture-tail" 正常正文', ("fixture-first", "fixture-tail")),
            ('{"password":"fixture-first fixture-tail","topic":"正常正文"}', ("fixture-first", "fixture-tail")),
            ('口令：“fixture-first fixture-tail” 正常正文', ("fixture-first", "fixture-tail")),
            (r'pwd: "fixture-first fixture\"tail fixture-last" 正常正文', ("fixture-first", "fixture-last")),
        )
        for source, sensitive_parts in examples:
            with self.subTest(source=source), patch.object(
                self.opener, "open",
                return_value=FakeResponse({"choices": [{"message": {"content": "已处理"}}]}),
            ) as transport:
                self.assertEqual(main.chat_from_system_prompt("只依据材料", source, config), "已处理")
                request = transport.call_args.args[0]
                content = json.loads(request.data)["messages"][-1]["content"]
                for part in sensitive_parts:
                    self.assertNotIn(part, content)
                self.assertIn("正常正文", content)
                self.assertIn("[已脱敏]", content)
                if source.startswith("{"):
                    self.assertEqual(json.loads(content)["password"], "[已脱敏]")

    def test_unterminated_quoted_password_stops_before_transport_and_accounting(self) -> None:
        config = main.LLMConfig("qwen", "https://example.invalid/v1", "qwen-plus", "test-key")
        sources = ('password = "fixture fragmented tail', '密码：“fixture\n普通下一行')
        for source in sources:
            # OCR can call the same sanitizer once before the final text request.
            for candidate in (source, main.redact_sensitive_text(source)):
                for send in (
                    lambda: main.chat_completion(candidate, config),
                    lambda: main.chat_from_system_prompt("只依据材料", candidate, config),
                ):
                    with self.subTest(candidate=candidate), patch.object(
                        self.opener, "open"
                    ) as transport, patch.object(
                        main.privacy_usage, "record_cloud_request"
                    ) as account, patch.object(main, "_mark_llm_request_failed") as fail:
                        with self.assertRaises(llm_transport.TextEgressBlocked):
                            send()
                        transport.assert_not_called()
                        account.assert_not_called()
                        fail.assert_not_called()

    def test_context_payload_redacts_system_and_user_text(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        captured_request = None

        def fake_urlopen(request: object, timeout: float) -> FakeResponse:
            nonlocal captured_request
            captured_request = request
            return FakeResponse(
                {"choices": [{"message": {"content": "已处理"}}]}
            )

        with patch.object(self.opener, "open", side_effect=fake_urlopen):
            main.chat_from_system_prompt(
                "系统说明 password: system-secret",
                "用户内容 API Key: sk-abcdefghijklmnop",
                config,
            )

        raw_payload = captured_request.data.decode("utf-8")
        self.assertNotIn("system-secret", raw_payload)
        self.assertNotIn("sk-abcdefghijklmnop", raw_payload)
        self.assertIn("系统说明", raw_payload)
        self.assertIn("用户内容", raw_payload)

    def test_list_models_returns_sorted_ids(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )

        with (
            patch.object(
                self.opener, "open",
                return_value=FakeResponse(
                    {"data": [{"id": "qwen-plus"}, {"id": "qwen-max"}]}
                ),
            ) as network,
            patch.object(main.privacy_usage, "record_cloud_request") as record,
        ):
            models = main.list_llm_models(config)

        self.assertEqual(models, ["qwen-max", "qwen-plus"])
        network.assert_called_once()
        request = network.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.full_url, "https://example.invalid/v1/models")
        record.assert_not_called()

    def test_two_configured_chat_endpoints_keep_the_same_consent_boundary(self) -> None:
        for provider, name in (("qwen", "preset"), ("custom", "custom")):
            base = f"https://{name}.example.invalid/v1"
            model = f"fixture-model-{name}"
            for allowed in (False, True):
                with (
                    self.subTest(provider=provider, allowed=allowed),
                    patch.dict(os.environ, {
                        "LLM_PROVIDER": provider, "LLM_BASE_URL": base,
                        "LLM_API_KEY": f"fixture-{name}", "LLM_MODEL": model,
                    }, clear=True),
                    patch.object(main, "load_env_file"),
                    patch.object(main, "_cloud_consent_override", allowed),
                    patch.object(self.opener, "open", return_value=FakeResponse(
                        {"choices": [{"message": {"content": "合成回复"}}]}
                    )) as transport,
                ):
                    if not allowed:
                        with self.assertRaises(llm_transport.CloudConsentRequired):
                            main.chat_completion("合成问题")
                        transport.assert_not_called()
                        continue
                    self.assertEqual(main.chat_completion("合成问题"), "合成回复")
                    self.assertEqual(transport.call_count, 1)
                    request = transport.call_args.args[0]
                    self.assertEqual(request.full_url, base + "/chat/completions")
                    self.assertEqual(request.get_header("Authorization"), f"Bearer fixture-{name}")
                    self.assertEqual(json.loads(request.data)["model"], model)

    def test_cloud_consent_disabled_blocks_network_before_request(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        main.set_cloud_consent(False)

        with (
            patch.object(self.opener, "open") as urlopen,
            self.assertRaisesRegex(main.CloudConsentRequired, "云端问答未开启"),
        ):
            main.chat_completion("你好", config)

        urlopen.assert_not_called()

    def test_consent_revoked_during_request_preparation_blocks_dispatch_and_usage(self) -> None:
        make_request = llm_transport.Request

        def revoke_while_preparing(*args, **kwargs):
            result = make_request(*args, **kwargs)
            main.set_cloud_consent(False)
            return result

        with (
            patch.object(main, "_cloud_consent_override", True),
            patch.object(llm_transport, "Request", side_effect=revoke_while_preparing),
            patch.object(self.opener, "open", return_value=FakeResponse({})) as network,
            patch.object(main.privacy_usage, "record_cloud_request") as record,
        ):
            with self.assertRaises(main.CloudConsentRequired):
                main.request_json(
                    "POST", "https://example.invalid/v1", api_key="fixture",
                    payload={"input": "本机准备的文字"}, usage_category="screen_context",
                )
        network.assert_not_called()
        record.assert_not_called()

    def test_cloud_consent_denial_does_not_trip_provider_circuit(self) -> None:
        config = main.LLMConfig(
            provider="qwen", base_url="https://example.invalid/v1",
            model="fixture", api_key="fixture",
        )
        calls = {
            "conversation": lambda: main.chat_completion("测试问答", config),
            "screen_context": lambda: main.chat_from_system_prompt(
                "测试系统提示", "测试屏幕内容", config, usage_category="screen_context",
            ),
        }
        for label, chat in calls.items():
            with self.subTest(label=label):
                with (
                    patch.object(main, "_llm_circuit_open_until", 0.0),
                    patch.object(main, "_cloud_consent_override", False),
                    patch("main.time.monotonic", return_value=100.0),
                    patch.object(self.opener, "open", return_value=FakeResponse(
                        {"choices": [{"message": {"content": "已恢复"}}]},
                    )) as network,
                ):
                    with self.assertRaises(main.CloudConsentRequired):
                        chat()
                    network.assert_not_called()

                    main.set_cloud_consent(True)
                    self.assertEqual(chat(), "已恢复")
                    network.assert_called_once()

    def test_failed_chat_opens_circuit_before_second_request(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        with (
            patch.object(self.opener, "open", side_effect=URLError("offline")),
            self.assertRaisesRegex(RuntimeError, "无法连接 LLM API"),
        ):
            main.chat_completion("第一轮", config)

        with (
            patch.object(self.opener, "open") as urlopen,
            self.assertRaisesRegex(RuntimeError, "熔断"),
        ):
            main.chat_completion("第二轮", config)

        urlopen.assert_not_called()

    def test_circuit_duration_env_override_and_invalid_fallback(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        cases = (
            ("7.5", 107.5),
            ("invalid", 130.0),
            ("-1", 130.0),
        )
        for raw_value, expected_open_until in cases:
            with self.subTest(raw_value=raw_value):
                main._llm_circuit_open_until = 0.0
                with (
                    patch.dict(
                        os.environ,
                        {"DASHENG_LLM_CIRCUIT_SECONDS": raw_value},
                        clear=True,
                    ),
                    patch("main.time.monotonic", return_value=100.0),
                    patch.object(self.opener, "open", side_effect=URLError("offline")),
                    self.assertRaises(RuntimeError),
                ):
                    main.chat_completion("hello", config)

                self.assertEqual(
                    main._llm_circuit_open_until,
                    expected_open_until,
                )

    def test_circuit_expires_and_success_resets_it(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.invalid/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        main._llm_circuit_open_until = 100.0
        with (
            patch("main.time.monotonic", return_value=90.0),
            patch.object(self.opener, "open") as blocked,
            self.assertRaisesRegex(RuntimeError, "熔断"),
        ):
            main.chat_completion("请求", config)
        blocked.assert_not_called()

        with (
            patch("main.time.monotonic", return_value=101.0),
            patch.object(
                self.opener, "open",
                return_value=FakeResponse(
                    {"choices": [{"message": {"content": "恢复"}}]}
                ),
            ),
        ):
            self.assertEqual(main.chat_completion("请求", config), "恢复")

        self.assertEqual(main._llm_circuit_open_until, 0.0)


if __name__ == "__main__":
    unittest.main()
