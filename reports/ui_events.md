# DaSheng App 执行事件、历史与设置验证

最后更新：2026-12-06 04:05:20（Asia/Shanghai）

## 事件协议

Python engine 已发送并通过 Swift 解析：

- `transcript`
- `intent`
- `assistant_reply`
- `plan`
- `action_started`
- `action_finished`
- `confirmation_required`
- `undo_available`
- `turn_completed`
- `audio_state`
- `speech_rate`

步骤事件通过包装现有执行器产生，未复制编排或风险判断。`turn_completed` 包含最终转写、回复、意图和耗时。

## 文本注入闭环

命令输入：

```json
{"id":"c1","type":"submit_text","text":"现在几点"}
```

观察到的关键事件：

```text
transcript: 现在几点
intent: sys.status.query / R025 / R0
assistant_reply: 现在是 04:04
turn_completed: duration ≈ 0.015s
```

## 历史

`HistoryStore` 使用 `Application Support/DaSheng/history.json`：

- 目录权限目标 `0700`，文件权限目标 `0600`。
- 最多保留 100 条。
- 支持复制、重跑和删除。
- 测试覆盖插入 105 条后裁剪到 100、重新加载和清空。

## 设置

- 静音、HUD 自动隐藏、系统音量和权限状态已连接开发版外壳。
- 语速偏好已发送给 engine 并显示，但当前核心 `say` 调用仍使用默认语速；T57 完成语音核心后才能宣称语速功能达标。

## 自动测试

```bash
make test
```

当前通过 Python 275 项测试及 870 个子用例、Swift 11 项测试。

## 现场缺口

执行卡片、确认按钮、撤销 Toast 和历史窗口的真实视觉布局仍需 GUI 现场检查。Computer Use 当前连续超时，不能用单元测试代替视觉验收。

