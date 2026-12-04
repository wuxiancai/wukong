# 安全 macOS 语音功能 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在不使用私有 API、Accessibility/TCC、屏幕权限或高风险操作的前提下，完成 PRD/Top 50 中可安全自动化的系统状态查询与只读文件查找。

**Architecture:** 在 `fastpath.py` 中按能力族提供顺序处理器：音量、音量漏命中澄清、系统状态、只读文件查找；`main.py` 按固定顺序短路，首次命中后返回，全部未命中才进入 LLM。状态查询使用 Python 标准库和只读 macOS CLI；文件查找使用只读 `mdfind`。

**Tech Stack:** Python 3.12、`pytest`、macOS `pmset`、`route`、`ipconfig`、`top`、Spotlight `mdfind`。

**Spec:** `docs/SAFE-FEATURE-BACKLOG.md`、`docs/macOS 语音智能体 PRD.md`、`docs/Top 50 意图清单.md`、`docs/快路径 80 条规则.md`、`docs/M0 技术验证 spike 清单.md`

## Global Constraints

- 不实现私有 API、Accessibility/TCC、屏幕录制、Automation、Shortcuts 或高风险 R2/R3 能力。
- 每个任务先写失败测试、观察 RED、最小实现、观察 GREEN，再更新文档、commit 和 annotated tag。
- 状态查询必须来自真实系统 API/命令，不得由 LLM 编造。
- 文件查找必须只读，不移动、重命名、删除或覆盖文件。
- 所有需要人工确认或真实听感/GUI 观察的项目保持 `WAITING_USER`。

## Review Focus

- 普通聊天不能被状态/文件规则误拦截。
- 过去陈述、询问说法和否定句不得触发只读命令。
- 系统命令失败必须给用户中文错误，而不是回退到 LLM 编造答案。
- 文件查找必须限制返回数量，避免长列表和路径泄露到语音输出。
- 路由提示必须与真实执行结果一致，不能只依据 LLM 文本。

---

### Task 1: 固化安全范围矩阵

**Files:**
- Create: `docs/SAFE-FEATURE-BACKLOG.md`
- Create: `docs/superpowers/plans/2026-12-05-safe-macos-features.md`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`

**Interfaces:**
- Consumes: PRD、Top 50、80 条规则、M0 Spike。
- Produces: 后续任务唯一的安全范围与 `WAITING_USER` 分类。

- [x] **Step 1: 保存 50 项分类和 Spike 依赖**
- [x] **Step 2: 运行 `python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs`**
- [x] **Step 3: 运行 `git diff --check`**
- [x] **Step 4: 提交并创建 `task-t20-safe-scope` annotated tag**

### Task 2: 通用快路径路由与系统状态查询

**Files:**
- Modify: `fastpath.py`
- Modify: `main.py`
- Modify: `tests/test_fastpath.py`
- Modify: `tests/test_pipeline.py`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`

**Interfaces:**
- Consumes: `handle_volume_command(text: str) -> str | None`、`is_probable_volume_command(text: str) -> bool`
- Produces: `handle_status_query(text: str) -> str | None`

- [x] **Step 1: 写状态查询与路由失败测试**
- [x] **Step 2: 运行 `python -m pytest tests/test_fastpath.py tests/test_pipeline.py -q`，确认按预期失败**
- [x] **Step 3: 实现时间、日期、电量、磁盘、IP、音量、CPU 查询和顺序路由**
- [x] **Step 4: 运行聚焦测试与完整 `python -m pytest -q`**
- [x] **Step 5: 真实运行只读查询命令并记录结果**
- [x] **Step 6: 更新文档、commit、创建 `task-t21-status-query` tag**

### Task 3: 只读文件查找

**Files:**
- Modify: `fastpath.py`
- Modify: `tests/test_fastpath.py`
- Modify: `tests/test_pipeline.py`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`

**Interfaces:**
- Consumes: 现有顺序处理器和 `handle_status_query`
- Produces: `handle_file_find(text: str) -> str | None`

- [x] **Step 1: 写文件查找正例、无结果、错误、普通搜索不误触发的失败测试**
- [x] **Step 2: 运行聚焦测试，确认 RED**
- [x] **Step 3: 用只读 `mdfind` 实现文件和桌面/下载/文稿提示识别**
- [x] **Step 4: 运行聚焦测试与完整回归**
- [x] **Step 5: 用真实无害查询验证并记录**
- [x] **Step 6: 更新文档、commit、创建 `task-t22-file-find` tag**

### Task 4: 安全范围最终审计

**Files:**
- Modify: `docs/SAFE-FEATURE-BACKLOG.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`

**Interfaces:**
- Consumes: T20–T22 的实现和测试证据。
- Produces: 安全功能完成清单与 `WAITING_USER` 汇总。

- [x] **Step 1: 逐项核对 R025、R026、R079 状态**
- [x] **Step 2: 运行完整回归、`check-state.py`、`git diff --check`**
- [x] **Step 3: 更新 GOAL/HANDOFF 和 WAITING_USER 汇总**
- [x] **Step 4: 提交并创建 `task-t23-safe-scope-audit` tag**

### Task 5: Wi-Fi SSID 只读查询

**Files:**
- Modify: `fastpath.py`
- Modify: `tests/test_fastpath.py`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`
- Modify: `docs/SAFE-FEATURE-BACKLOG.md`
- Modify: `docs/WAITING_USER.md`

**Interfaces:**
- Consumes: `handle_status_query(text: str) -> str | None`
- Produces: `query_wifi_ssid() -> str`

- [x] **Step 1: 写已连接、未连接、Wi-Fi 关闭和命令失败测试**
- [x] **Step 2: 运行聚焦测试并确认 RED**
- [x] **Step 3: 实现 Wi-Fi 设备发现与 SSID 只读查询**
- [x] **Step 4: 运行完整回归并真实执行查询**
- [x] **Step 5: 更新文档、commit、创建 `task-t24-wifi-ssid` tag**

### Task 6: 文件查找 kind 与时间过滤

**Files:**
- Modify: `fastpath.py`
- Modify: `tests/test_fastpath.py`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`
- Modify: `docs/SAFE-FEATURE-BACKLOG.md`
- Modify: `docs/WAITING_USER.md`

**Interfaces:**
- Consumes: `handle_file_find(text: str) -> str | None`
- Produces: `FileSearch` 参数对象和带 kind/时间过滤的 Spotlight 查询

- [x] **Step 1: 写 PDF/图片/文档/代码以及今天/昨天/最近 N 天/上周测试**
- [x] **Step 2: 运行聚焦测试并确认 RED**
- [x] **Step 3: 构造 Spotlight 查询表达式并保持只读**
- [x] **Step 4: 运行完整回归与真实查询**
- [x] **Step 5: 更新文档、commit、创建 `task-t25-file-filters` tag**

### Task 7: 快捷指令只读列表

**Files:**
- Modify: `fastpath.py`
- Modify: `main.py`
- Modify: `tests/test_fastpath.py`
- Modify: `tests/test_pipeline.py`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`
- Modify: `docs/SAFE-FEATURE-BACKLOG.md`
- Modify: `docs/WAITING_USER.md`

**Interfaces:**
- Consumes: 现有顺序路由
- Produces: `handle_shortcut_list(text: str) -> str | None`

- [x] **Step 1: 写列表、过滤、空列表和失败测试**
- [x] **Step 2: 运行聚焦测试并确认 RED**
- [x] **Step 3: 用 `shortcuts list` 实现只读查询和最多五项摘要**
- [x] **Step 4: 运行完整回归并真实执行**
- [x] **Step 5: 更新文档、commit、创建 `task-t26-shortcut-list` tag**

### Task 8: 第二轮安全扩展复审

**Files:**
- Modify: `fastpath.py`
- Modify: `tests/test_fastpath.py`
- Modify: `docs/TASKS.md`
- Modify: `docs/GOAL.md`
- Modify: `docs/HANDOFF.md`
- Modify: `docs/TEST-REPORT.md`
- Modify: `docs/REVIEW.md`
- Modify: `docs/SAFE-FEATURE-BACKLOG.md`
- Modify: `docs/WAITING_USER.md`

**Interfaces:**
- Consumes: T24–T26 的实现与测试证据。
- Produces: 修复后的 Wi-Fi、日期、自然周和正式短语回归。

- [x] **Step 1: 运行第二轮独立审查**
- [x] **Step 2: 修复全部 Important findings 并补 RED→GREEN 测试**
- [x] **Step 3: 修复关键 Minor 路由和文档漂移**
- [x] **Step 4: 运行完整回归并核对 50 项计数**
- [x] **Step 5: 更新文档、commit、创建 `task-t27-safe-extension-audit` tag**
