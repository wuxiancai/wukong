#!/bin/bash
# 从仓库任何位置执行 scripts/test_offline_background.sh；不安装依赖、不启动 App。
set -eu
cd "$(dirname "$0")/.."
[[ $# == 0 ]] || { echo '此入口不接受参数（不允许追加未审查的测试）。' >&2; exit 2; }
[[ $(uname -s) == Darwin && -x /usr/bin/sandbox-exec ]] || {
  echo '未运行：需要 macOS 的 sandbox-exec 网络隔离。' >&2; exit 1;
}
[[ -x .venv/bin/python ]] || { echo '未运行：需要本项目已有的 .venv（worktree 请在用户主目录内，复制而非软链 .venv）。' >&2; exit 1; }

[[ ! -e .env && ! -L .env ]] || {
  echo '未运行：请使用不含 .env 的本机隔离工作目录；不要复制真实配置。' >&2; exit 1;
}

# 仅调度已审查模块；新增测试文件不会自动进入后台入口。
modules=(
  acceptance_evidence action_audit alias_store app_engine asr_normalize audio_input
  barge_in brightness_shortcut cli_alias_config cli_audio_devices cli_options cross_app
  distribution_scripts fastpath file_find_routing file_trash focus_shortcut frozen_parameter_prompt frozen_prd_check
  intent_coverage_report intent_matcher launcher llm local_asr_evaluation lock_plan_checkpoint offline_voice_routing
  long_dictation models_gateway offline_asr_prewarm orchestration permissions pipeline plan_preview
  portaudio_dependency privacy_usage profile_local_asr release_backfill release_gap_references recording_indicator_lifecycle asr_privacy_usage llm_transport hud_offline_resources
  release_latency_samples risk_audit screen_context speech streaming_asr system_shortcuts
  t92_session_probe tab_control text_editing text_rewriting top20_probe transcription
  turn_timing_summary undo unavailable_app_routing waiting_user_inventory wifi_status_routing window_layout
)
files=()
for m in "${modules[@]}"; do files+=("tests/test_$m.py"); done
grid=tests/test_native_text_edit.py::NativeGridFrameProbeTest::test_grid_readback_and_single_retry_without_desktop
echo '后台 Python 回归（系统禁网）：只运行白名单和无窗口 grid_readback。'
echo '排除：native_tabs 全部、native_text_edit 其余桌面夹具及未经审查的新模块。此结果不替代 make test、Swift 全量或真人验收。'
unset PYTEST_ADDOPTS PYTEST_PLUGINS PYTHONPATH
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONNOUSERSITE=1
private=$(mktemp -d)
trap 'rm -rf "$private"' EXIT
export DASHENG_DATA_ROOT="$private/data"
export DASHENG_PRIVACY_USAGE_PATH="$private/privacy/usage.json"
export DASHENG_ACTION_AUDIT_PATH="$private/audit/action-events.jsonl"
export DASHENG_RISK_AUDIT_PATH="$private/audit/risk-events.jsonl"
sandbox=(/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)(deny process-exec (regex #"/(dasheng-ax-fixture|DaSheng)$"))')
# 仅准备原生 helper，不执行它的录音功能，也不构建桌面夹具。
"${sandbox[@]}" /usr/bin/make build-barge-in
if [[ -z ${DASHENG_T92_TEST_HELPER:-} ]]; then
  "${sandbox[@]}" /usr/bin/make .build/dasheng-permissions
  export DASHENG_T92_TEST_HELPER="$PWD/.build/dasheng-permissions"
fi
[[ -x "$DASHENG_T92_TEST_HELPER" ]] || { echo '未运行：原生 helper 不可执行。' >&2; exit 1; }
"${sandbox[@]}" .venv/bin/python -m pytest -q -rs "${files[@]}" "$grid"
