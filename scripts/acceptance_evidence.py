#!/usr/bin/env python3
"""建立现场验收记录；只读采集系统状态，不代替用户操作 GUI。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shlex
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_ROOT = ROOT / "evidence"
HELPER = ROOT / ".build" / "dasheng-permissions"
SHANGHAI = ZoneInfo("Asia/Shanghai")


def timestamp() -> str:
    return datetime.now(SHANGHAI).isoformat(timespec="seconds")


def local_timestamp() -> str:
    return datetime.now(SHANGHAI).strftime("%Y%m%d-%H%M%S")


def atomic_write(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path.parent, 0o700)
    temporary = path.with_suffix(path.suffix + ".tmp")
    descriptor = os.open(
        temporary,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o600,
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        output.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        output.flush()
        os.fsync(output.fileno())
    temporary.replace(path)
    os.chmod(path, 0o600)


def command(arguments: list[str]) -> str:
    result = subprocess.run(
        arguments,
        capture_output=True,
        check=True,
        text=True,
    )
    return result.stdout.strip()


def bundle_metadata(app_path: Path | None) -> dict[str, object]:
    if app_path is None:
        return {"status": "not_requested"}
    app = app_path.expanduser().resolve()
    if not app.is_dir():
        return {"status": "not_found", "path": str(app)}
    executable = app / "Contents" / "MacOS" / "DaSheng"
    info_path = app / "Contents" / "Info.plist"
    if not executable.is_file() or not info_path.is_file():
        return {"status": "invalid_bundle", "path": str(app)}

    digest = hashlib.sha256()
    for item in sorted(path for path in app.rglob("*") if path.is_file()):
        relative = item.relative_to(app).as_posix().encode("utf-8")
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        with item.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
    with info_path.open("rb") as source:
        info = plistlib.load(source)
    return {
        "status": "available",
        "path": str(app),
        "bundle_sha256": digest.hexdigest(),
        "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
        "bundle_identifier": info.get("CFBundleIdentifier"),
        "bundle_version": info.get("CFBundleVersion"),
        "bundle_short_version": info.get("CFBundleShortVersionString"),
    }


def machine_metadata() -> dict[str, object]:
    try:
        model = command(["/usr/sbin/sysctl", "-n", "hw.model"])
    except (OSError, subprocess.CalledProcessError):
        model = "unknown"
    return {
        "architecture": platform.machine(),
        "model_identifier": model,
        "macos_version": platform.mac_ver()[0] or "unknown",
    }


def new_record(task_id: str, app_path: Path | None) -> dict[str, object]:
    try:
        commit = command(["git", "-C", str(ROOT), "rev-parse", "HEAD"])
    except (OSError, subprocess.CalledProcessError):
        commit = "unknown"
    return {
        "task_id": task_id,
        "started_at_asia_shanghai": timestamp(),
        "ended_at_asia_shanghai": None,
        "device_and_system": machine_metadata(),
        "app_build": bundle_metadata(app_path),
        "source_commit": commit,
        "steps": [],
        "probes": [],
        "outcome": "blocked",
        "summary": "记录已创建，现场步骤尚未验收。",
        "evidence_files": [],
        "evidence_references": [],
        "operator": os.environ.get("USER", "unknown"),
        "prompt_responses": [],
        "screenshot_capture": {
            "method": "Computer Use screenshots attached to the active chat",
            "local_file_export": "unavailable through the current Computer Use API",
        },
    }


def load_record(path: Path) -> tuple[Path, dict[str, object]]:
    resolved = path.expanduser().resolve()
    if EVIDENCE_ROOT.resolve() not in resolved.parents or resolved.name != "record.json":
        raise ValueError("记录必须位于项目 evidence/<任务>/<时间>/record.json")
    data = json.loads(resolved.read_text())
    if not isinstance(data, dict) or not isinstance(data.get("steps"), list):
        raise ValueError("记录格式无效")
    return resolved, data


def start(args: argparse.Namespace) -> None:
    if re.fullmatch(r"[A-Za-z0-9_-]+", args.task_id) is None:
        raise ValueError("task id 只能包含字母、数字、下划线和连字符")
    EVIDENCE_ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(EVIDENCE_ROOT, 0o700)
    task_directory = EVIDENCE_ROOT / args.task_id
    task_directory.mkdir(mode=0o700, exist_ok=True)
    os.chmod(task_directory, 0o700)
    directory = EVIDENCE_ROOT / args.task_id / local_timestamp()
    suffix = 1
    while directory.exists():
        suffix += 1
        directory = EVIDENCE_ROOT / args.task_id / f"{local_timestamp()}-{suffix}"
    directory.mkdir(parents=True, mode=0o700)
    os.chmod(directory, 0o700)
    record_path = directory / "record.json"
    event_log = directory / "engine-events.jsonl"
    descriptor = os.open(event_log, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(descriptor)
    record = new_record(args.task_id, args.app_path)
    record["engine_event_log"] = {
        "path": str(event_log),
        "fields": "仅记录运行状态、安全状态、风险级别、步骤序号和执行状态；不记录转写、正文、参数值、确认 token 或录音。",
    }
    record["evidence_files"] = [str(event_log)]
    atomic_write(record_path, record)
    print(f"记录文件：{record_path.resolve().relative_to(ROOT.resolve())}")
    if args.app_path is not None:
        executable = args.app_path.expanduser().resolve() / "Contents" / "MacOS" / "DaSheng"
        print(
            "Computer Use 中可在终端启动并采集状态日志：\n"
            + "DASHENG_ACCEPTANCE_LOG="
            + shlex.quote(str(event_log))
            + " "
            + shlex.quote(str(executable))
        )


def run_probe(record: dict[str, object]) -> dict[str, object]:
    probes: dict[str, object] = {
        "captured_at_asia_shanghai": timestamp(),
        "screen_lock": {
            "status": "unverified",
            "counts_as_acceptance": False,
            "reason": "Apple 公开列出的会话属性没有锁屏键；现有 runtime-safety 字符串键不能作为公开 API 证据。",
        },
    }
    if not HELPER.is_file():
        probes["native_helper"] = {"status": "not_built"}
    else:
        try:
            safety = json.loads(command([str(HELPER), "public-runtime-status"]))
            microphone = json.loads(command([str(HELPER), "microphone-occupancy"]))
            probes["secure_input"] = {
                "status": safety.get("secure_input"),
                "source": "IsSecureEventInputEnabled",
            }
            probes["screen_lock"]["status"] = safety.get("screen_lock_status", "unknown")
            probes["session_on_console"] = safety.get("session_on_console")
            probes["microphone"] = microphone
        except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
            probes["native_helper"] = {"status": "failed", "error": str(error)}

    try:
        sys.path.insert(0, str(ROOT))
        import fastpath

        interface = fastpath.discover_wifi_interface()
        probes["wifi_power"] = {
            "interface": interface,
            "status": fastpath.read_wifi_power(interface),
            "read_only": True,
        }
        volume, muted = fastpath.read_output_audio_state()
        probes["output_audio"] = {
            "volume_percent": volume,
            "muted": muted,
            "read_only": True,
        }
    except Exception as error:
        probes["wifi_power"] = {"status": "unavailable", "error": str(error), "read_only": True}
    event_log = record.get("engine_event_log")
    log_path = event_log.get("path") if isinstance(event_log, dict) else None
    if isinstance(log_path, str) and Path(log_path).is_file():
        try:
            entries = [
                json.loads(line)
                for line in Path(log_path).read_text().splitlines()
                if line.strip()
            ]
            recording = next(
                (item for item in reversed(entries) if item.get("type") == "recording"),
                None,
            )
            probes["application_recording"] = (
                {"active": recording.get("active"), "source": "sanitized engine event log"}
                if recording is not None
                else {"status": "not_observed"}
            )
        except (OSError, json.JSONDecodeError):
            probes["application_recording"] = {"status": "log_unreadable"}
    else:
        probes["application_recording"] = {"status": "not_observed"}
    return probes


def add_step(args: argparse.Namespace) -> None:
    path, record = load_record(args.record)
    if record.get("ended_at_asia_shanghai") is not None:
        raise ValueError("记录已结束")
    steps = record["steps"]
    assert isinstance(steps, list)
    if any(item.get("step_id") == args.step_id for item in steps if isinstance(item, dict)):
        raise ValueError(f"步骤 ID 已存在：{args.step_id}")
    workflow_state = record.get("guided_workflow")
    if isinstance(workflow_state, dict) and workflow_state.get("status") == "running":
        expected_step = workflow_state.get("active_step_id")
        if not expected_step:
            raise ValueError("请先运行 guide 并完成当前弹窗节点")
        if args.step_id != expected_step:
            raise ValueError(f"当前工作流等待步骤 {expected_step}，拒绝记录其他步骤")
    evidence: list[str] = []
    references = [item.strip() for item in args.chat_evidence if item.strip()]
    for raw in args.evidence:
        evidence_path = (ROOT / raw).resolve() if not Path(raw).is_absolute() else Path(raw).resolve()
        if not evidence_path.is_file():
            raise ValueError(f"证据文件不存在：{evidence_path}")
        evidence.append(str(evidence_path))
    if args.status == "pass" and (not args.actual.strip() or not (evidence or references)):
        raise ValueError("pass 必须同时提供实际结果和本地证据文件或 Computer Use 截图引用")
    steps.append(
        {
            "step_id": args.step_id,
            "recorded_at_asia_shanghai": timestamp(),
            "expected": args.expected,
            "actual": args.actual,
            "status": args.status,
            "evidence_files": evidence,
            "evidence_references": references,
            "operator": record["operator"],
        }
    )
    files = record["evidence_files"]
    assert isinstance(files, list)
    files.extend(path for path in evidence if path not in files)
    all_references = record["evidence_references"]
    assert isinstance(all_references, list)
    all_references.extend(item for item in references if item not in all_references)
    atomic_write(path, record)
    print(path.relative_to(ROOT.resolve()))


def probe(args: argparse.Namespace) -> None:
    path, record = load_record(args.record)
    entries = record["probes"]
    assert isinstance(entries, list)
    entries.append(run_probe(record))
    atomic_write(path, record)
    print(json.dumps(entries[-1], ensure_ascii=False, indent=2))


def prompt(args: argparse.Namespace) -> None:
    path, record = load_record(args.record)
    if record.get("ended_at_asia_shanghai") is not None:
        raise ValueError("记录已结束")
    response = collect_owner_prompt(
        record,
        args.node_id,
        args.title,
        args.body_file.expanduser().resolve(),
        path.parent,
    )
    store_prompt_response(record, response)
    atomic_write(path, record)
    print(json.dumps(response, ensure_ascii=False))


def collect_owner_prompt(
    record: dict[str, object],
    node_id: str,
    title: str,
    body_path: Path,
    evidence_directory: Path,
) -> dict[str, object]:
    command_args = [
        str(ROOT / "scripts" / "owner_prompt.sh"),
        "--task-id", str(record["task_id"]),
        "--node-id", node_id,
        "--title", title,
        "--body-file", str(body_path),
        "--evidence-dir", str(evidence_directory),
    ]
    completed = subprocess.run(command_args, capture_output=True, text=True, check=True)
    response = json.loads(completed.stdout)
    sys.stderr.write(completed.stderr)
    return response


def store_prompt_response(record: dict[str, object], response: dict[str, object]) -> None:
    prompts = record["prompt_responses"]
    assert isinstance(prompts, list)
    prompts.append(response)
    evidence_files = record["evidence_files"]
    assert isinstance(evidence_files, list)
    for key in ("record_path", "plain_log_path"):
        prompt_path = response.get(key)
        if isinstance(prompt_path, str) and prompt_path not in evidence_files:
            evidence_files.append(prompt_path)


def load_workflow(path: Path, task_id: str) -> tuple[Path, dict[str, object], str]:
    resolved = path.expanduser().resolve()
    if ROOT.resolve() not in resolved.parents:
        raise ValueError("工作流文件必须位于项目目录内")
    raw = resolved.read_bytes()
    workflow = json.loads(raw)
    if not isinstance(workflow, dict) or workflow.get("task_id") != task_id:
        raise ValueError("工作流 task_id 必须与验收记录一致")
    workflow_id = workflow.get("workflow_id")
    nodes = workflow.get("nodes")
    if not isinstance(workflow_id, str) or not workflow_id.strip():
        raise ValueError("工作流缺少 workflow_id")
    if not isinstance(nodes, list) or not nodes:
        raise ValueError("工作流至少需要一个节点")
    seen_nodes: set[str] = set()
    seen_steps: set[str] = set()
    for node in nodes:
        if not isinstance(node, dict):
            raise ValueError("工作流节点格式无效")
        node_id = node.get("node_id")
        step_id = node.get("step_id")
        if not isinstance(node_id, str) or re.fullmatch(r"[A-Za-z0-9_-]+", node_id) is None:
            raise ValueError("node_id 只能包含字母、数字、下划线和连字符")
        if not isinstance(step_id, str) or re.fullmatch(r"[A-Za-z0-9_-]+", step_id) is None:
            raise ValueError("step_id 只能包含字母、数字、下划线和连字符")
        if node_id in seen_nodes or step_id in seen_steps:
            raise ValueError("工作流中的 node_id 和 step_id 必须唯一")
        seen_nodes.add(node_id)
        seen_steps.add(step_id)
        for key in ("title", "action", "expected"):
            if not isinstance(node.get(key), str) or not node[key].strip():
                raise ValueError(f"工作流节点 {node_id} 缺少 {key}")
        body_file = node.get("body_file")
        if not isinstance(body_file, str) or not body_file.strip():
            raise ValueError(f"工作流节点 {node_id} 缺少 body_file")
        body_path = (ROOT / body_file).resolve()
        if ROOT.resolve() not in body_path.parents or not body_path.is_file():
            raise ValueError(f"工作流节点 {node_id} 的弹窗正文必须是项目内现有文件")
    return resolved, workflow, hashlib.sha256(raw).hexdigest()


def guide(args: argparse.Namespace) -> None:
    path, record = load_record(args.record)
    if record.get("ended_at_asia_shanghai") is not None:
        raise ValueError("记录已结束")
    workflow_path, workflow, workflow_hash = load_workflow(args.workflow, str(record["task_id"]))
    nodes = workflow["nodes"]
    assert isinstance(nodes, list)
    state = record.get("guided_workflow")
    if state is None:
        state = {
            "workflow_id": workflow["workflow_id"],
            "workflow_path": str(workflow_path.relative_to(ROOT.resolve())),
            "workflow_sha256": workflow_hash,
            "next_node_index": 0,
            "active_node_id": None,
            "active_step_id": None,
            "status": "running",
        }
        record["guided_workflow"] = state
        atomic_write(path, record)
    if not isinstance(state, dict):
        raise ValueError("验收记录中的 guided_workflow 格式无效")
    if state.get("workflow_id") != workflow["workflow_id"] or state.get("workflow_sha256") != workflow_hash:
        raise ValueError("工作流已变化；请为新版本创建新的验收记录")
    if state.get("status") != "running":
        print(json.dumps({"status": state.get("status"), "task_id": record["task_id"]}, ensure_ascii=False))
        return

    active_step = state.get("active_step_id")
    if isinstance(active_step, str):
        steps = record["steps"]
        assert isinstance(steps, list)
        completed_step = next(
            (item for item in steps if isinstance(item, dict) and item.get("step_id") == active_step),
            None,
        )
        if completed_step is None:
            node = next(item for item in nodes if item["step_id"] == active_step)
            print(json.dumps({
                "status": "awaiting_action",
                "task_id": record["task_id"],
                "node_id": node["node_id"],
                "step_id": active_step,
                "action": node["action"],
                "expected": node["expected"],
                "next_command": "使用 Computer Use 完成该节点动作后，用 step 命令记录真实结果；再运行 guide 进入下一节点。",
            }, ensure_ascii=False))
            return
        if completed_step.get("status") != "pass":
            state["status"] = "blocked"
            state["blocked_step_status"] = completed_step.get("status")
            state["updated_at_asia_shanghai"] = timestamp()
            atomic_write(path, record)
            print(json.dumps({"status": "blocked", "step_id": active_step}, ensure_ascii=False))
            return
        state["next_node_index"] = int(state["next_node_index"]) + 1
        state["active_node_id"] = None
        state["active_step_id"] = None
        state["updated_at_asia_shanghai"] = timestamp()
        atomic_write(path, record)

    index = int(state["next_node_index"])
    if index >= len(nodes):
        state["status"] = "complete"
        state["completed_at_asia_shanghai"] = timestamp()
        atomic_write(path, record)
        print(json.dumps({"status": "complete", "task_id": record["task_id"]}, ensure_ascii=False))
        return

    node = nodes[index]
    body_path = (ROOT / str(node["body_file"])).resolve()
    response = collect_owner_prompt(
        record,
        str(node["node_id"]),
        str(node["title"]),
        body_path,
        path.parent,
    )
    store_prompt_response(record, response)
    if response.get("outcome") == "continue":
        state["active_node_id"] = node["node_id"]
        state["active_step_id"] = node["step_id"]
        state["updated_at_asia_shanghai"] = timestamp()
        atomic_write(path, record)
        print(json.dumps({
            "status": "awaiting_action",
            "node_id": node["node_id"],
            "step_id": node["step_id"],
            "action": node["action"],
            "expected": node["expected"],
        }, ensure_ascii=False))
        return
    state["active_node_id"] = None
    state["active_step_id"] = None
    state["status"] = {
        "help": "waiting_user",
        "skip": "skipped",
        "abort": "aborted",
    }.get(str(response.get("outcome")), "blocked")
    state["updated_at_asia_shanghai"] = timestamp()
    atomic_write(path, record)
    print(json.dumps({"status": state["status"], "node_id": node["node_id"]}, ensure_ascii=False))


def finish(args: argparse.Namespace) -> None:
    path, record = load_record(args.record)
    if record.get("ended_at_asia_shanghai") is not None:
        raise ValueError("记录已结束")
    steps = record["steps"]
    assert isinstance(steps, list)
    if args.outcome == "pass":
        if not steps or any(step.get("status") != "pass" for step in steps):
            raise ValueError("所有步骤均需有真实证据并标记 pass 才能结束为 pass")
        if not record["evidence_files"]:
            raise ValueError("没有证据文件，不能结束为 pass")
    record["ended_at_asia_shanghai"] = timestamp()
    record["outcome"] = args.outcome
    record["summary"] = args.summary
    atomic_write(path, record)
    writeback_finished_record(path, record)
    print(path.relative_to(ROOT.resolve()))


def replace_document(path: Path, content: str) -> None:
    mode = path.stat().st_mode & 0o777
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    os.chmod(temporary, mode)
    temporary.replace(path)


def writeback_finished_record(record_path: Path, record: dict[str, object]) -> None:
    """把现场记录链接写回权威任务台账和仍开放的等待行，不改变任务状态。"""
    task_id = str(record["task_id"])
    if re.fullmatch(r"[A-Za-z0-9_-]+", task_id) is None:
        raise ValueError("task id 无法安全写回文档")
    task_file = ROOT / "docs" / "TASKS.md"
    waiting_file = ROOT / "docs" / "WAITING_USER.md"
    task_text = task_file.read_text(encoding="utf-8")
    anchor = f'<a id="{task_id.lower()}"></a>'
    lines = task_text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if line.strip() == anchor), None)
    if start is None:
        raise ValueError(f"TASKS.md 中找不到 {task_id} 任务锚点，未能自动回写")
    end = next(
        (i for i in range(start + 1, len(lines)) if re.fullmatch(r'<a id="[^"]+"></a>\s*', lines[i])),
        len(lines),
    )
    relative_record = record_path.resolve().relative_to(ROOT.resolve()).as_posix()
    record_link = f"[record.json](../{relative_record})"
    writeback_line = (
        f"- 最新现场记录：结果={record['outcome']}；结束时间={record['ended_at_asia_shanghai']}；"
        f"证据：{record_link}。\n"
    )
    block = lines[start:end]
    existing = next(
        (i for i, line in enumerate(block) if line.startswith("- 最新现场记录：")),
        None,
    )
    if existing is not None:
        block[existing] = writeback_line
    else:
        tag_line = next((i for i, line in enumerate(block) if line.startswith("- Tag：")), len(block))
        block.insert(tag_line, writeback_line)
    lines[start:end] = block
    updated_task_text = "".join(lines)

    updated_waiting_text: str | None = None
    if waiting_file.is_file():
        waiting_lines = waiting_file.read_text(encoding="utf-8").splitlines(keepends=True)
        matching_rows = [
            i for i, line in enumerate(waiting_lines)
            if line.startswith("|") and len(line.split("|")) == 5
            and line.split("|")[1].strip().startswith(task_id + " ")
        ]
        if len(matching_rows) > 1:
            raise ValueError(f"WAITING_USER.md 中 {task_id} 有多行记录，未能自动回写")
        if matching_rows:
            index = matching_rows[0]
            cells = waiting_lines[index].rstrip("\r\n").split("|")
            description_parts = [
                part for part in cells[2].strip().split("<br>")
                if not part.strip().startswith("最新现场记录：")
            ]
            description_parts.append(
                f"最新现场记录：{record['outcome']}（{record['ended_at_asia_shanghai']}）{record_link}"
            )
            cells[2] = " " + "<br>".join(description_parts) + " "
            waiting_lines[index] = "|".join(cells) + "\n"
        updated_waiting_text = "".join(waiting_lines)

    replace_document(task_file, updated_task_text)
    if updated_waiting_text is not None:
        replace_document(waiting_file, updated_waiting_text)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    start_parser = commands.add_parser("start", help="建立任务证据目录和 JSON 记录")
    start_parser.add_argument("--task-id", required=True)
    start_parser.add_argument("--app-path", type=Path)
    start_parser.set_defaults(run=start)

    step_parser = commands.add_parser("step", help="记录一个可复核步骤")
    step_parser.add_argument("--record", type=Path, required=True)
    step_parser.add_argument("--step-id", required=True)
    step_parser.add_argument("--expected", required=True)
    step_parser.add_argument("--actual", required=True)
    step_parser.add_argument("--status", choices=["pass", "fail", "blocked"], required=True)
    step_parser.add_argument("--evidence", action="append", default=[])
    step_parser.add_argument(
        "--chat-evidence",
        action="append",
        default=[],
        help="引用 Computer Use 当前聊天中的截图，例如‘T90 卡片截图，确认按钮前’",
    )
    step_parser.set_defaults(run=add_step)

    probe_parser = commands.add_parser("probe", help="采集只读设备状态")
    probe_parser.add_argument("--record", type=Path, required=True)
    probe_parser.set_defaults(run=probe)

    prompt_parser = commands.add_parser("prompt", help="弹出单个现场节点并保存答复")
    prompt_parser.add_argument("--record", type=Path, required=True)
    prompt_parser.add_argument("--node-id", required=True)
    prompt_parser.add_argument("--title", required=True)
    prompt_parser.add_argument("--body-file", type=Path, required=True)
    prompt_parser.set_defaults(run=prompt)

    guide_parser = commands.add_parser("guide", help="按项目内工作流逐节点弹窗并引导记录")
    guide_parser.add_argument("--record", type=Path, required=True)
    guide_parser.add_argument("--workflow", type=Path, required=True)
    guide_parser.set_defaults(run=guide)

    finish_parser = commands.add_parser("finish", help="封存本次结果")
    finish_parser.add_argument("--record", type=Path, required=True)
    finish_parser.add_argument("--outcome", choices=["pass", "fail", "blocked"], required=True)
    finish_parser.add_argument("--summary", required=True)
    finish_parser.set_defaults(run=finish)
    return root


def main() -> None:
    args = parser().parse_args()
    try:
        args.run(args)
    except (OSError, ValueError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        print(f"验收记录失败：{error}", file=sys.stderr)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
