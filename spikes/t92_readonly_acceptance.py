"""用空白测试资料验收锁屏，不触发系统锁屏，也不访问麦克风或真实资料。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import app_engine
from orchestration import (StepOutcome, TaskPlan, TaskStep, continue_plan_session,
                           resume_locked_plan, start_plan_session)
from permissions import NativePermissionRunner, PermissionUnavailable, RuntimeSafetyState, runtime_safety_state


def run(helper: Path | None, output: Path, *, checkpoint: bool = False, wait_seconds: int = 600) -> None:
    mock_state = RuntimeSafetyState(False, False)
    runner = NativePermissionRunner(helper, timeout=2) if helper else None

    def probe():
        return runtime_safety_state(runner) if runner else mock_state

    def log(event, **fields):
        with output.open("a", encoding="utf-8") as journal:
            entry = {"event": event, "utc": datetime.now(timezone.utc).isoformat(), **fields}
            journal.write(json.dumps(entry) + "\n")

    def wait_for_lock(locked: bool):
        nonlocal mock_state
        if runner is None:
            mock_state = RuntimeSafetyState(locked, False)
            return
        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            try:
                state = probe()
            except PermissionUnavailable:
                time.sleep(0.25)
                continue
            if state.screen_locked is locked and (locked or not state.secure_input):
                return
            time.sleep(0.25)
        log("fixture_wait_timed_out", expecting_lock=locked, seconds=wait_seconds)
        raise RuntimeError("未检测到锁定提示或返回本机桌面；本轮不能标为通过。")

    if not probe().safe:
        raise RuntimeError("请先解锁并退出密码输入框，然后重新运行。")
    # 只接管本测试进程的探针和输出；调度、编排和录音入口保持原样。
    app_engine.permissions.runtime_safety_state = probe
    app_engine.main.runtime_safety_state = lambda: engine._probe_runtime_safety()
    app_engine.emit_event = lambda event, **kw: (
        log(event, reason=kw.get("reason")) if event in {"safety_blocked", "safety_resumed"} else None
    )
    engine = app_engine.HeadlessEngine(speech_enabled=False)
    if checkpoint:
        app_engine.main.locked_plan_can_run_locally = engine._locked_plan_can_run_locally
    log("start", mode="macos-fixture" if runner else "simulated")

    with tempfile.TemporaryDirectory(prefix="dasheng-t92-fixture-") as workspace:
        sample = Path(workspace) / "fixture.txt"
        contents = b"readonly fixture\n" * 64
        sample.write_bytes(contents)

        calls = []

        def work(step, _):
            calls.append(step.index)
            if checkpoint and step.index == 2:
                if probe().screen_locked is not True:
                    raise AssertionError("第二项未在锁屏期间执行")
                log("second_local_step_finished_while_locked")
                return StepOutcome.success("测试用本地状态查询完成")
            if checkpoint and step.index == 3 and probe().safe:
                log("confirmed_desktop_step_simulated_after_unlock")
                return StepOutcome.success("测试确认已通过，不打开真实应用")
            if step.index != 1:
                raise AssertionError("锁屏时不应调用后续桌面动作，测试不会实际执行该动作。")
            with sample.open("rb") as stream:
                digest = hashlib.sha256(stream.read(16))
                log("fixture_read_started")
                if runner is not None:
                    print(f"就绪：请在 {wait_seconds} 秒内点左上角  → 锁定屏幕。", flush=True)
                wait_for_lock(True)
                log("lock_hint_observed")
                digest.update(stream.read())
                if not probe().screen_locked or digest.digest() != hashlib.sha256(contents).digest():
                    raise AssertionError("未能证明测试文件在锁屏期间完整读取。")
                log("fixture_read_finished_while_locked")
            return StepOutcome.success("测试文件读取完成")

        extra = (TaskStep(2, "sys.status.query", {"target": "time"}, "本地测试查询", "R0"),) if checkpoint else ()
        steps = TaskPlan((
            TaskStep(1, "file.find", {"query": "测试资料"}, "只读测试", "R0"),
            *extra,
            TaskStep(3 if checkpoint else 2, "app.open", {"app": "TextEdit"}, "测试桌面动作", "R1"),
        ))
        engine._dispatch(app_engine.EngineCommand("submit_text", "old", {"text": "旧测试指令"}))
        if engine.commands.empty():
            raise AssertionError("没有成功建立待清除的旧指令。")
        # 本人需要时间点菜单。只延长隔离测试计划，不更改 App 的正常任务时限。
        progress = start_plan_session(steps, app_engine.main.runtime_guarded_executor(work),
                                      timeout_seconds=wait_seconds + 30, max_retries=0)
        if progress.success or progress.safety_block_reason != "screen_locked":
            log("unexpected_plan_result", reason=progress.safety_block_reason)
            raise AssertionError(progress.message)
        if checkpoint and (calls != [1, 2] or progress.session is None or progress.session.cursor != 2):
            raise AssertionError("锁屏没有正确保留计划进度")
        engine._present_orchestration(progress, engine._session_state, label="锁屏测试")
        if not engine.commands.empty() or engine._pending_text is not None:
            raise AssertionError("锁屏后旧指令未清理。")
        engine._dispatch(app_engine.EngineCommand("submit_text", "locked", {"text": "锁屏期间指令"}))
        if not engine.commands.empty() or engine._pending_text is not None:
            raise AssertionError("锁屏期间的新指令被错误接收。")
        log("old_and_locked_commands_discarded")
        wait_for_lock(False)
        engine._dispatch(app_engine.EngineCommand("submit_text", "fresh", {"text": "解锁后的新测试指令"}))
        path = engine._record_audio(Path(workspace) / "must-not-record.wav")
        if path.exists() or engine._transcribe_audio(path) != "解锁后的新测试指令" or not engine.commands.empty():
            raise AssertionError("解锁后没有只接收新的测试指令。")
        log("only_fresh_command_accepted", pid_same=engine.running)
        if checkpoint:
            saved = engine._session_state.deferred_orchestration
            guarded = app_engine.main.runtime_guarded_executor(work)
            waiting = resume_locked_plan(saved, guarded)
            if calls != [1, 2] or not waiting.session.confirmation_token:
                raise AssertionError("未出现新的桌面步骤确认")
            final = continue_plan_session(waiting.session, "确认执行", guarded,
                                          confirmation_source="gui",
                                          confirmation_token=waiting.session.confirmation_token)
            if not final.success or calls != [1, 2, 3]:
                raise AssertionError("计划未从暂停点恢复")
            log("checkpoint_flow_passed")
        prefix = "通过" if runner else "模拟通过"
        print(f"{prefix}：锁屏时只读测试完成，旧指令未重放，解锁后只接收了新指令。", flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--helper", type=Path)
    modes.add_argument("--simulate", action="store_true")
    parser.add_argument("--checkpoint", action="store_true", help="验证保留计划的新版行为")
    parser.add_argument("--wait-seconds", type=int, default=600, help="每一阶段等待秒数（30–1800）")
    options = parser.parse_args()
    if not 30 <= options.wait_seconds <= 1800:
        parser.error("--wait-seconds 必须在 30–1800 之间")
    output_dir = Path(tempfile.mkdtemp(prefix="t92-readonly-", dir=ROOT / ".build"))
    os.environ["DASHENG_ACTION_AUDIT_PATH"] = str(output_dir / "fixture-actions.jsonl")
    output = output_dir / "events.jsonl"
    print(f"本轮证据：{output.relative_to(ROOT)}", flush=True)
    try:
        run(options.helper, output, checkpoint=options.checkpoint, wait_seconds=options.wait_seconds)
    except Exception as exc:
        print(f"本轮未通过：{exc}", file=sys.stderr, flush=True)
        sys.exit(1)
