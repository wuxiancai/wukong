import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main


class FakeResponse:
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.payload


class LLMTest(unittest.TestCase):
    def setUp(self) -> None:
        main._llm_circuit_open_until = 0.0
        main.set_cloud_consent(True)
        privacy_directory = tempfile.TemporaryDirectory()
        self.addCleanup(privacy_directory.cleanup)
        privacy_path_patcher = patch(
            "main.privacy_usage._usage_path",
            return_value=Path(privacy_directory.name) / "usage.json",
        )
        privacy_path_patcher.start()
        self.addCleanup(privacy_path_patcher.stop)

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
            base_url="https://example.com/v1",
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
        ), patch("main.urlopen", side_effect=fake_urlopen):
            reply = main.chat_completion("你好", config)

        self.assertEqual(reply, "你好，我是大圣。")
        self.assertIsNotNone(captured_request)
        request = captured_request
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], "qwen-plus")
        self.assertEqual(payload["messages"][0]["content"], "请简洁回答。")
        self.assertEqual(payload["messages"][1]["content"], "你好")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")

    def test_chat_completion_records_declared_usage_category(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.com/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        with (
            patch(
                "main.urlopen",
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

    def test_cloud_timeout_env_override_and_invalid_fallback(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.com/v1",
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
                    patch("main.urlopen", side_effect=fake_urlopen),
                ):
                    main.chat_completion("hello", config)

                self.assertEqual(observed, [expected_timeout])

    def test_context_completion_uses_temperature_zero(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.com/v1",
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

        with patch("main.urlopen", side_effect=fake_urlopen):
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
            base_url="https://example.com/v1",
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
        with patch("main.urlopen", side_effect=fake_urlopen):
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

    def test_context_payload_redacts_system_and_user_text(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.com/v1",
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

        with patch("main.urlopen", side_effect=fake_urlopen):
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
            base_url="https://example.com/v1",
            model="qwen-plus",
            api_key="test-key",
        )

        with patch(
            "main.urlopen",
            return_value=FakeResponse(
                {"data": [{"id": "qwen-plus"}, {"id": "qwen-max"}]}
            ),
        ):
            models = main.list_llm_models(config)

        self.assertEqual(models, ["qwen-max", "qwen-plus"])

    def test_cloud_consent_disabled_blocks_network_before_request(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.com/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        main.set_cloud_consent(False)

        with (
            patch("main.urlopen") as urlopen,
            self.assertRaisesRegex(main.CloudConsentRequired, "云端问答未开启"),
        ):
            main.chat_completion("你好", config)

        urlopen.assert_not_called()

    def test_consent_revoked_during_request_preparation_blocks_dispatch_and_usage(self) -> None:
        make_request = main.Request

        def revoke_while_preparing(*args, **kwargs):
            result = make_request(*args, **kwargs)
            main.set_cloud_consent(False)
            return result

        with (
            patch.object(main, "_cloud_consent_override", True),
            patch.object(main, "Request", side_effect=revoke_while_preparing),
            patch.object(main, "urlopen", return_value=FakeResponse({})) as network,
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
                    patch("main.urlopen", return_value=FakeResponse(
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
            base_url="https://example.com/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        with (
            patch("main.urlopen", side_effect=main.URLError("offline")),
            self.assertRaisesRegex(RuntimeError, "无法连接 LLM API"),
        ):
            main.chat_completion("第一轮", config)

        with (
            patch("main.urlopen") as urlopen,
            self.assertRaisesRegex(RuntimeError, "熔断"),
        ):
            main.chat_completion("第二轮", config)

        urlopen.assert_not_called()

    def test_circuit_duration_env_override_and_invalid_fallback(self) -> None:
        config = main.LLMConfig(
            provider="qwen",
            base_url="https://example.com/v1",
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
                    patch("main.urlopen", side_effect=main.URLError("offline")),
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
            base_url="https://example.com/v1",
            model="qwen-plus",
            api_key="test-key",
        )
        main._llm_circuit_open_until = 100.0
        with (
            patch("main.time.monotonic", return_value=90.0),
            patch("main.urlopen") as blocked,
            self.assertRaisesRegex(RuntimeError, "熔断"),
        ):
            main.chat_completion("请求", config)
        blocked.assert_not_called()

        with (
            patch("main.time.monotonic", return_value=101.0),
            patch(
                "main.urlopen",
                return_value=FakeResponse(
                    {"choices": [{"message": {"content": "恢复"}}]}
                ),
            ),
        ):
            self.assertEqual(main.chat_completion("请求", config), "恢复")

        self.assertEqual(main._llm_circuit_open_until, 0.0)


if __name__ == "__main__":
    unittest.main()
