# DaSheng 系统权限矩阵

最后更新：2026-12-06 00:28:05（Asia/Shanghai）

## 总览

| 功能 / 意图 | 系统权限或框架 | 申请时机 | 权限缺失 | 权限撤销 | 其他降级 | 自动证据 |
|---|---|---|---|---|---|---|
| 读取窗口列表与 frame | Accessibility | 首次窗口命令 | 提示系统设置中的“辅助功能”，不崩溃 | 每次操作重新检查；`AX_*` 错误转中文提示 | 无窗口提示“当前 App 没有可操作窗口” | `tests/test_permissions.py`、`accessibility_spike.md` |
| 移动/缩放/最大化/全屏窗口 | Accessibility | 首次窗口命令 | 同上 | 同上 | 不支持的全屏或不安全写入明确失败 | Accessibility 夹具、主链路测试 |
| 读取选中文本 | Accessibility | 首次选中文本命令 | 同上 | 同上 | 无选中、安全输入框、无焦点元素均拒绝 | 选中文本夹具、`SECURE_FIELD` 测试 |
| 写入选中文本 | Accessibility | 首次口述写入 | 同上 | 同上 | 安全输入框拒绝；失败不覆盖整个控件值；正文走 stdin | stdin 参数与隐私回归 |
| 调用菜单项 | Accessibility | 首次菜单命令 | 同上 | 同上 | 菜单不存在、不可用或含删除/清空/发送/付款等词时拒绝 | 菜单 `AXPress` 夹具 |
| `app.switch` 明确且已运行 App | Automation / AppleEvents | 首次控制该 App | 提示“隐私与安全性 → 自动化”；不发送事件 | 下一次激活返回拒绝并中文降级；不缓存 | 目标未运行时提示先打开，不自动启动；方向切换不接管 | Finder 首次授权、后续 `183.47 ms` 激活、撤销回归 |
| `sys.screenshot` 当前窗口到剪贴板 | Screen Recording / ScreenCaptureKit | 首次当前窗口截图 | 提示“屏幕与系统音频录制”权限 | 捕获错误后再次预检，撤销时返回权限错误 | 全屏、区域和永久保存不接管；每次先打印“正在读取 X” | 5 次有效 PNG、临时文件删除、测试剪贴板 |
| `screen.extract` 当前窗口纯文本 | Screen Recording + Vision OCR | 首次当前窗口读取 | 屏幕权限缺失时停止，不进入 OCR | 捕获或 OCR 失败均中文降级 | 无文字明确提示；非纯文本类型不扩展；原始 OCR 先脱敏 | 3 轮 OCR 准确率 100%、临时文件删除、脱敏回归 |
| 本地图片 OCR | Vision，无独立 TCC | 图片已由调用方取得 | 无独立授权步骤 | 不适合独立撤销 | 图片缺失或识别失败中文提示 | `ocr-image` helper 回归路径 |

## 渐进式申请规则

1. 程序启动、`--version`、普通聊天和本地 ASR 不申请上述权限。
2. 先做无弹窗预检；只有用户明确执行对应命令时才允许触发系统授权。
3. 每次操作都重新检查权限，不长期缓存授权结果。
4. 未授权、已拒绝、目标未运行、超时和原生错误都转换为可朗读的中文提示。
5. 权限被撤销后，下一次同一操作立即重新检查并降级，不需要重启程序。

## 屏幕内容与上云边界

- 任何窗口截图或 OCR 前，终端必须先显示 `正在读取 X`。
- ScreenCaptureKit 只选择明确 PID 的活动窗口，不默认全屏、不后台录屏。
- 临时 PNG 使用 `0600` 权限，在捕获或 OCR 完成后删除。
- 原始 OCR 文本不得直接进入终端、日志或 LLM；先执行统一脱敏。
- 当前 `screen.extract` 只返回本地结果，不调用 LLM。
- 密码、银行卡号、身份证号、API Key 和私钥已有回归覆盖。
- 脱敏不是形式化证明；复杂验证码、未知密钥格式和非标准排版仍可能漏检，因此后续接入 LLM 时必须继续使用白名单或更严格的上云策略。

## 明确排除

- 任意坐标点击、键盘注入和不可逆菜单调用。
- 自动启动未运行的目标 App、退出/发送/删除/付款类 AppleEvents。
- 全屏截图、区域截图、后台录屏和永久保存截图。
- 屏幕表格、图片、代码结构识别，以及未脱敏内容上云。
- 真实 TCC 撤销的自动化操作；本轮以“首次成功后下一次拒绝”的回归验证实时感知，实际设置变更仍由用户在系统设置中完成。

## 验收命令

```bash
make build-permissions
.venv/bin/python spikes/permission_spike.py accessibility
.venv/bin/python spikes/permission_spike.py automation
.venv/bin/python spikes/permission_spike.py screen-capture
.venv/bin/python spikes/permission_spike.py vision-ocr
make test
python3 /Users/wuxiancai/.agents/skills/uss/scripts/check-state.py docs
```

## 证据索引

- [Accessibility](accessibility_spike.md)
- [AppleEvents](appleevents_spike.md)
- [ScreenCaptureKit](screencapturekit_spike.md)
- [Vision OCR](vision_ocr_spike.md)
