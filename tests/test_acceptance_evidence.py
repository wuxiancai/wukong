from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "acceptance_evidence.py"
SPEC = importlib.util.spec_from_file_location("acceptance_evidence", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
acceptance = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = acceptance
SPEC.loader.exec_module(acceptance)


class AcceptanceEvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.evidence_root = self.root / "evidence"
        self.record_path = self.evidence_root / "T-test" / "20261207-120000" / "record.json"
        self.record_path.parent.mkdir(parents=True)
        self.record = acceptance.new_record("T-test", None)
        self.audit_log_path = self.record_path.parent / "acceptance-events.jsonl"
        self.audit_log_path.touch(mode=0o600)
        self.resolved_audit_log_path = self.audit_log_path.resolve()
        self.record["acceptance_event_log"] = {
            "path": str(self.resolved_audit_log_path),
            "schema_version": 1,
        }
        self.record["evidence_files"].append(str(self.resolved_audit_log_path))
        acceptance.atomic_write(self.record_path, self.record)
        (self.root / "docs").mkdir()
        (self.root / "docs" / "TASKS.md").write_text(
            '<a id="t-test"></a>\n### T-test Example\n- 状态：IN_PROGRESS\n- Tag：不创建\n',
            encoding="utf-8",
        )
        (self.root / "docs" / "WAITING_USER.md").write_text(
            "| 需要你处理 | 当前限制 | 后续步骤 |\n|---|---|---|\n"
            "| T-test Example | 原始限制 | 原始步骤 |\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _step_args(
        self,
        step_id: str,
        *,
        expected: str = "Expected result",
        actual: str = "Observed result",
        status: str = "pass",
        evidence: list[str] | None = None,
        chat_evidence: list[str] | None = None,
        actor: str = "owner",
        source: str = "gui",
        event: str = "step_observed",
        risk_level: str = "none",
        params: dict[str, object] | None = None,
    ) -> types.SimpleNamespace:
        return types.SimpleNamespace(
            record=self.record_path,
            step_id=step_id,
            expected=expected,
            actual=actual,
            status=status,
            evidence=evidence or [],
            chat_evidence=chat_evidence or ["Computer Use screenshot: observed result"],
            actor=actor,
            source=source,
            event=event,
            risk_level=risk_level,
            params=params or {},
        )

    def test_load_record_rejects_paths_outside_evidence_root(self) -> None:
        with patch.object(acceptance, "EVIDENCE_ROOT", self.evidence_root):
            with self.assertRaisesRegex(ValueError, "evidence"):
                acceptance.load_record(self.root / "record.json")

    def test_pass_step_requires_actual_result_and_real_evidence(self) -> None:
        args = self._step_args(
            "step-1",
            expected="出现确认卡片",
            actual="",
            chat_evidence=[],
        )
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ):
            with self.assertRaisesRegex(ValueError, "实际结果和本地证据文件或 Computer Use 截图引用"):
                acceptance.add_step(args)

    def test_pass_step_can_reference_computer_use_chat_screenshot(self) -> None:
        args = self._step_args(
            "step-1",
            expected="卡片出现 R3 和锁屏参数",
            actual="已观察到卡片文字",
            chat_evidence=["Computer Use 截图：T90 卡片截图，确认按钮前"],
        )
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ):
            acceptance.add_step(args)
        stored = json.loads(self.record_path.read_text())
        self.assertEqual(
            stored["steps"][0]["evidence_references"],
            ["Computer Use 截图：T90 卡片截图，确认按钮前"],
        )
        expected_log = str(self.resolved_audit_log_path)
        self.assertEqual(stored["evidence_files"], [expected_log])
        self.assertEqual(stored["steps"][0]["evidence_files"], [expected_log])

    def test_record_permissions_are_restricted(self) -> None:
        self.assertEqual(self.record_path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.record_path.parent.stat().st_mode & 0o777, 0o700)

    def test_start_rejects_task_id_path_traversal(self) -> None:
        args = types.SimpleNamespace(task_id="../outside", app_path=None)
        with patch.object(acceptance, "EVIDENCE_ROOT", self.evidence_root):
            with self.assertRaisesRegex(ValueError, "task id"):
                acceptance.start(args)

    def test_start_creates_private_evidence_directories(self) -> None:
        args = types.SimpleNamespace(task_id="T-safe", app_path=None)
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(acceptance, "local_timestamp", return_value="20261207-120001"):
            acceptance.start(args)
        self.assertEqual(self.evidence_root.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.evidence_root / "T-safe").stat().st_mode & 0o777, 0o700)

    def test_finish_pass_requires_every_step_and_evidence(self) -> None:
        args = types.SimpleNamespace(
            record=self.record_path,
            outcome="pass",
            summary="现场通过",
        )
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ):
            with self.assertRaisesRegex(ValueError, "所有步骤"):
                acceptance.finish(args)

    def test_finish_writes_record_link_to_task_and_waiting_documents(self) -> None:
        args = types.SimpleNamespace(
            record=self.record_path,
            outcome="blocked",
            summary="现场条件未满足",
        )
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ):
            acceptance.finish(args)
        task_text = (self.root / "docs" / "TASKS.md").read_text(encoding="utf-8")
        waiting_text = (self.root / "docs" / "WAITING_USER.md").read_text(encoding="utf-8")
        self.assertIn("最新现场记录：结果=blocked", task_text)
        self.assertIn("evidence/T-test/20261207-120000/record.json", task_text)
        self.assertIn("最新现场记录：blocked", waiting_text)
        self.assertIn("原始步骤", waiting_text)
        self.assertIn("- 状态：IN_PROGRESS", task_text)

    def _write_two_step_workflow(self) -> Path:
        prompts = self.root / "docs" / "acceptance-prompts"
        prompts.mkdir()
        (prompts / "node-one.md").write_text("node one", encoding="utf-8")
        (prompts / "node-two.md").write_text("node two", encoding="utf-8")
        workflow_path = self.root / "docs" / "workflow.json"
        workflow_path.write_text(
            json.dumps(
                {
                    "task_id": "T-test",
                    "workflow_id": "test-two-step",
                    "nodes": [
                        {
                            "node_id": "node-one",
                            "step_id": "step-one",
                            "title": "First node",
                            "body_file": "docs/acceptance-prompts/node-one.md",
                            "action": "Perform first real action",
                            "expected": "First observable result",
                        },
                        {
                            "node_id": "node-two",
                            "step_id": "step-two",
                            "title": "Second node",
                            "body_file": "docs/acceptance-prompts/node-two.md",
                            "action": "Perform second real action",
                            "expected": "Second observable result",
                        },
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        return workflow_path

    def test_guide_advances_only_after_recorded_step_pass(self) -> None:
        workflow = self._write_two_step_workflow()
        prompt_response = {
            "outcome": "continue",
            "record_path": "prompt.json",
            "plain_log_path": "prompt.txt",
        }
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        step_args = self._step_args(
            "step-one",
            expected="First observable result",
            actual="Observed first result",
            chat_evidence=["Computer Use screenshot: first result"],
        )
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(acceptance, "collect_owner_prompt", return_value=prompt_response) as prompt:
            acceptance.guide(guide_args)
            current = json.loads(self.record_path.read_text(encoding="utf-8"))
            self.assertEqual(current["guided_workflow"]["active_step_id"], "step-one")
            acceptance.add_step(step_args)
            acceptance.guide(guide_args)
            current = json.loads(self.record_path.read_text(encoding="utf-8"))
            self.assertEqual(current["guided_workflow"]["active_step_id"], "step-two")
            self.assertEqual(prompt.call_count, 2)

            step_args.step_id = "step-two"
            step_args.expected = "Second observable result"
            step_args.actual = "Observed second result"
            acceptance.add_step(step_args)
            acceptance.guide(guide_args)
        current = json.loads(self.record_path.read_text(encoding="utf-8"))
        self.assertEqual(current["guided_workflow"]["status"], "complete")
        self.assertEqual(len(current["steps"]), 2)

    def test_guide_rejects_unexpected_step_and_stops_on_help(self) -> None:
        workflow = self._write_two_step_workflow()
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(
            acceptance,
            "collect_owner_prompt",
            return_value={"outcome": "continue", "record_path": "p.json", "plain_log_path": "p.txt"},
        ):
            acceptance.guide(guide_args)
            wrong_step = self._step_args(
                "step-two",
                expected="wrong",
                actual="wrong",
                status="blocked",
                chat_evidence=[],
            )
            with self.assertRaisesRegex(ValueError, "等待步骤 step-one"):
                acceptance.add_step(wrong_step)

        second_record = self.root / "evidence" / "T-test" / "20261207-120001" / "record.json"
        second_record.parent.mkdir(parents=True)
        second_audit_log = second_record.parent / "acceptance-events.jsonl"
        second_audit_log.touch(mode=0o600)
        second_data = acceptance.new_record("T-test", None)
        second_data["acceptance_event_log"] = {
            "path": str(second_audit_log.resolve()),
            "schema_version": 1,
        }
        second_data["evidence_files"].append(str(second_audit_log.resolve()))
        acceptance.atomic_write(second_record, second_data)
        second_args = types.SimpleNamespace(record=second_record, workflow=workflow)
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(
            acceptance,
            "collect_owner_prompt",
            return_value={"outcome": "help", "record_path": "help.json", "plain_log_path": "help.txt"},
        ):
            acceptance.guide(second_args)
        stopped = json.loads(second_record.read_text(encoding="utf-8"))
        self.assertEqual(stopped["guided_workflow"]["status"], "waiting_user")

    def test_add_step_rejects_out_of_order_and_logs_rejection(self) -> None:
        workflow = self._write_two_step_workflow()
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(
            acceptance,
            "collect_owner_prompt",
            return_value={"outcome": "continue", "record_path": "p.json", "plain_log_path": "p.txt"},
        ):
            acceptance.guide(guide_args)
            with self.assertRaisesRegex(ValueError, "等待步骤 step-one"):
                acceptance.add_step(self._step_args("step-two"))

        events = [
            json.loads(line)
            for line in self.audit_log_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual(events[-1]["event"], "step_rejected_order")
        self.assertEqual(events[-1]["step_id"], "step-two")
        self.assertEqual(events[-1]["actor"], "owner")
        self.assertEqual(events[-1]["source"], "gui")

    def test_add_step_after_help_rejects_pass_and_logs_rejection(self) -> None:
        workflow = self._write_two_step_workflow()
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(
            acceptance,
            "collect_owner_prompt",
            return_value={"outcome": "help", "record_path": "help.json", "plain_log_path": "help.txt"},
        ):
            acceptance.guide(guide_args)
            with self.assertRaisesRegex(ValueError, "引导已停止"):
                acceptance.add_step(self._step_args("step-one"))

        events = [
            json.loads(line)
            for line in self.audit_log_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual(events[-1]["event"], "step_rejected_state")
        self.assertEqual(events[-1]["step_id"], "step-one")

    def test_guide_records_owner_prompt_answer_in_audit_schema(self) -> None:
        workflow = self._write_two_step_workflow()
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        prompt_response = {
            "outcome": "continue",
            "button": "我已确认/继续",
            "other_opinions": "继续现场核对",
            "operator": "wuxiancai",
            "responded_at_asia_shanghai": "2026-12-07T12:00:01+08:00",
            "record_path": str(self.record_path.parent / "prompt.json"),
            "plain_log_path": str(self.record_path.parent / "prompt.txt"),
        }
        (self.record_path.parent / "prompt.json").touch()
        (self.record_path.parent / "prompt.txt").touch()
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(acceptance, "collect_owner_prompt", return_value=prompt_response):
            acceptance.guide(guide_args)

        events = [
            json.loads(line)
            for line in self.audit_log_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual(events[-1]["event"], "owner_prompt_continue")
        self.assertEqual(events[-1]["actor"], "owner")
        self.assertEqual(events[-1]["source"], "gui")
        self.assertEqual(events[-1]["step_id"], "step-one")
        self.assertEqual(
            events[-1]["evidence_paths"],
            [str(self.record_path.parent / "prompt.json"), str(self.record_path.parent / "prompt.txt")],
        )

    def test_collect_owner_prompt_passes_project_relative_evidence_directory(self) -> None:
        body_path = self.root / "docs" / "acceptance-prompts" / "node.md"
        body_path.parent.mkdir(parents=True)
        body_path.write_text("body", encoding="utf-8")
        completed = types.SimpleNamespace(
            stdout=json.dumps({"outcome": "continue"}),
            stderr="",
        )

        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance.subprocess, "run", return_value=completed
        ) as run:
            acceptance.collect_owner_prompt(
                self.record,
                "node-one",
                "Node One",
                body_path,
                self.record_path.parent,
            )

        command_args = run.call_args.args[0]
        evidence_index = command_args.index("--evidence-dir") + 1
        self.assertEqual(
            command_args[evidence_index],
            "evidence/T-test/20261207-120000",
        )

    def test_add_step_rejects_missing_audit_schema_fields(self) -> None:
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ):
            with self.assertRaisesRegex(ValueError, "actor"):
                acceptance.add_step(self._step_args("step-1", actor=""))

        stored = json.loads(self.record_path.read_text(encoding="utf-8"))
        self.assertEqual(stored["steps"], [])

    def test_finish_pass_requires_complete_guided_workflow(self) -> None:
        workflow = self._write_two_step_workflow()
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(
            acceptance,
            "collect_owner_prompt",
            return_value={"outcome": "continue", "record_path": "p.json", "plain_log_path": "p.txt"},
        ):
            acceptance.guide(guide_args)
            acceptance.add_step(
                self._step_args(
                    "step-one",
                    expected="First observable result",
                    actual="Observed first result",
                    chat_evidence=["Computer Use screenshot: first result"],
                )
            )
            with self.assertRaisesRegex(ValueError, "完整"):
                acceptance.finish(
                    types.SimpleNamespace(
                        record=self.record_path,
                        outcome="pass",
                        summary="premature pass",
                    )
                )

    def test_finish_pass_rejects_non_pass_terminal_workflow_state(self) -> None:
        workflow = self._write_two_step_workflow()
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        prompt_responses = [
            {"outcome": "continue", "record_path": "p1.json", "plain_log_path": "p1.txt"},
            {"outcome": "help", "record_path": "p2.json", "plain_log_path": "p2.txt"},
        ]
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(acceptance, "collect_owner_prompt", side_effect=prompt_responses):
            acceptance.guide(guide_args)
            acceptance.add_step(
                self._step_args(
                    "step-one",
                    expected="First observable result",
                    actual="Observed first result",
                    chat_evidence=["Computer Use screenshot: first result"],
                )
            )
            acceptance.guide(guide_args)
            with self.assertRaisesRegex(ValueError, "帮助|跳过|失败|终止|完整"):
                acceptance.finish(
                    types.SimpleNamespace(
                        record=self.record_path,
                        outcome="pass",
                        summary="help must not pass",
                    )
                )

    def test_finish_pass_requires_step_operator_timestamp_and_evidence(self) -> None:
        workflow = self._write_two_step_workflow()
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        prompt_responses = [
            {"outcome": "continue", "record_path": "p1.json", "plain_log_path": "p1.txt"},
            {"outcome": "continue", "record_path": "p2.json", "plain_log_path": "p2.txt"},
            {"outcome": "complete", "record_path": "p3.json", "plain_log_path": "p3.txt"},
        ]
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(acceptance, "collect_owner_prompt", side_effect=prompt_responses):
            acceptance.guide(guide_args)
            acceptance.add_step(
                self._step_args(
                    "step-one",
                    expected="First observable result",
                    actual="Observed first result",
                    chat_evidence=["Computer Use screenshot: first result"],
                )
            )
            acceptance.guide(guide_args)
            acceptance.add_step(
                self._step_args(
                    "step-two",
                    expected="Second observable result",
                    actual="Observed second result",
                    chat_evidence=["Computer Use screenshot: second result"],
                )
            )
            acceptance.guide(guide_args)
            current = json.loads(self.record_path.read_text(encoding="utf-8"))
            current["steps"][1]["operator"] = ""
            acceptance.atomic_write(self.record_path, current)
            with self.assertRaisesRegex(ValueError, "操作人|证据"):
                acceptance.finish(
                    types.SimpleNamespace(
                        record=self.record_path,
                        outcome="pass",
                        summary="missing operator",
                    )
                )

    def test_finish_pass_allows_non_guided_decision_with_audit_evidence(self) -> None:
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ):
            acceptance.add_step(
                self._step_args(
                    "owner-review",
                    expected="Owner reviews a standalone decision",
                    actual="Owner selected A with visible rationale",
                    chat_evidence=["Computer Use screenshot: owner prompt response"],
                )
            )
            with patch.object(acceptance, "writeback_finished_record"):
                acceptance.finish(
                    types.SimpleNamespace(
                        record=self.record_path,
                        outcome="pass",
                        summary="standalone owner decision recorded",
                    )
                )

        sealed = json.loads(self.record_path.read_text(encoding="utf-8"))
        self.assertEqual(sealed["outcome"], "pass")
        self.assertEqual(sealed["writeback"]["status"], "complete")

    def test_finish_pass_rejects_t92_when_screen_lock_signal_is_unknown(self) -> None:
        current = json.loads(self.record_path.read_text(encoding="utf-8"))
        current["task_id"] = "T92"
        current["probes"] = [{
            "screen_lock": {
                "status": "unknown",
                "counts_as_acceptance": False,
            },
        }]
        acceptance.atomic_write(self.record_path, current)

        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ):
            acceptance.add_step(
                self._step_args(
                    "lock-rejection",
                    expected="Locked screen rejects a new command",
                    actual="No public lock signal was available",
                    chat_evidence=["Computer Use screenshot: lock signal unknown"],
                )
            )
            with patch.object(acceptance, "writeback_finished_record"):
                with self.assertRaisesRegex(ValueError, "screen_lock|无法判定"):
                    acceptance.finish(
                        types.SimpleNamespace(
                            record=self.record_path,
                            outcome="pass",
                            summary="must not pass while lock signal is unknown",
                        )
                    )

    def test_finish_writeback_failure_pending_and_retry_preserves_conclusion(self) -> None:
        workflow = self._write_two_step_workflow()
        guide_args = types.SimpleNamespace(record=self.record_path, workflow=workflow)
        prompt_responses = [
            {"outcome": "continue", "record_path": "p1.json", "plain_log_path": "p1.txt"},
            {"outcome": "continue", "record_path": "p2.json", "plain_log_path": "p2.txt"},
            {"outcome": "complete", "record_path": "p3.json", "plain_log_path": "p3.txt"},
        ]
        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(acceptance, "collect_owner_prompt", side_effect=prompt_responses):
            acceptance.guide(guide_args)
            acceptance.add_step(
                self._step_args(
                    "step-one",
                    expected="First observable result",
                    actual="Observed first result",
                    chat_evidence=["Computer Use screenshot: first result"],
                )
            )
            acceptance.guide(guide_args)
            acceptance.add_step(
                self._step_args(
                    "step-two",
                    expected="Second observable result",
                    actual="Observed second result",
                    chat_evidence=["Computer Use screenshot: second result"],
                )
            )
            acceptance.guide(guide_args)
            with patch.object(
                acceptance,
                "writeback_finished_record",
                side_effect=OSError("document unavailable"),
            ):
                acceptance.finish(
                    types.SimpleNamespace(
                        record=self.record_path,
                        outcome="pass",
                        summary="all required nodes observed",
                    )
                )

        sealed = json.loads(self.record_path.read_text(encoding="utf-8"))
        self.assertEqual(sealed["outcome"], "pass")
        self.assertEqual(sealed["pending_writeback"]["status"], "pending")
        ended_at = sealed["ended_at_asia_shanghai"]

        with patch.object(acceptance, "ROOT", self.root), patch.object(
            acceptance, "EVIDENCE_ROOT", self.evidence_root
        ), patch.object(acceptance, "writeback_finished_record") as writeback:
            acceptance.retry_writeback(types.SimpleNamespace(record=self.record_path))
        retried = json.loads(self.record_path.read_text(encoding="utf-8"))
        writeback.assert_called_once()
        self.assertNotIn("pending_writeback", retried)
        self.assertEqual(retried["outcome"], "pass")
        self.assertEqual(retried["ended_at_asia_shanghai"], ended_at)
        self.assertEqual(retried["writeback"]["attempts"], 2)

    def test_probe_never_claims_lock_state_from_undocumented_key(self) -> None:
        helper = self.root / "helper"
        helper.touch()
        fake_fastpath = types.SimpleNamespace(
            discover_wifi_interface=lambda: "en0",
            read_wifi_power=lambda interface: "on",
            read_output_audio_state=lambda: (30, False),
        )
        with patch.object(acceptance, "HELPER", helper), patch.object(
            acceptance, "command", side_effect=[
                json.dumps({
                    "ok": True,
                    "screen_lock_status": "unknown",
                    "session_on_console": True,
                    "secure_input": False,
                }),
                json.dumps({"ok": True, "busy": False, "device_name": "Built-in"}),
            ]
        ), patch.dict(sys.modules, {"fastpath": fake_fastpath}):
            result = acceptance.run_probe(self.record)
        self.assertEqual(result["screen_lock"]["status"], "unknown")
        self.assertFalse(result["screen_lock"]["counts_as_acceptance"])
        self.assertEqual(result["secure_input"]["status"], False)
        self.assertTrue(result["session_on_console"])
        self.assertEqual(result["wifi_power"]["status"], "on")
        self.assertEqual(result["output_audio"]["volume_percent"], 30)

    def test_probe_reads_only_sanitized_app_recording_status(self) -> None:
        log_path = self.record_path.parent / "engine-events.jsonl"
        log_path.write_text('{"type":"recording","active":true}\n')
        self.record["engine_event_log"] = {"path": str(log_path)}
        fake_fastpath = types.SimpleNamespace(
            discover_wifi_interface=lambda: "en0",
            read_wifi_power=lambda interface: "on",
            read_output_audio_state=lambda: (30, False),
        )

        with patch.object(acceptance, "HELPER", self.root / "missing-helper"), patch.dict(
            sys.modules, {"fastpath": fake_fastpath}
        ):
            result = acceptance.run_probe(self.record)

        self.assertEqual(result["application_recording"]["active"], True)


if __name__ == "__main__":
    unittest.main()
