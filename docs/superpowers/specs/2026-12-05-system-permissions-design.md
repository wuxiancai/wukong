# 系统权限能力短设计

最后更新：2026-12-05 23:47:12（Asia/Shanghai）

## 目标

按风险从低到高接入 Accessibility、AppleEvents Automation、ScreenCaptureKit 和 Vision OCR。每类权限先由独立探针验证，通过后再接入终端语音主流程。

## 边界

- 不修改 `intent_matcher.py` 的规则、槽位或风险分类。
- 不在启动时申请权限。只有用户明确调用需要该权限的功能时才检查或申请。
- 权限缺失、拒绝或运行中被撤销时返回可朗读的中文提示，不抛未处理异常。
- 屏幕内容进入终端、日志或 LLM 前先脱敏密码、银行卡号、身份证号和密钥样式字符串。
- AppleEvents 只控制用户明确指定且正在运行的 App；不发送、删除、付款、退出或关机。
- 首轮不实现任意坐标点击、键盘注入或不可逆菜单操作。

## 架构

新增一个项目内 Swift 命令行适配器：

```text
Python 语音主流程
-> permissions.py
-> .build/dasheng-permissions
-> Accessibility / AppleEvents / ScreenCaptureKit / Vision
```

Swift 适配器输出单行 JSON，所有错误带稳定 `code`。Python 层负责：

1. 将错误转换为用户可读的降级提示。
2. 每次执行前重新检查权限，不长期缓存授予状态。
3. 屏幕读取前打印“正在读取 X”。
4. 上云前统一脱敏。
5. 对测试注入固定的命令运行器，不依赖真实 TCC 做单元回归。

编译产物写入被 Git 忽略的 `.build/`，固定路径避免权限归属随着临时路径变化。`make build-permissions` 负责构建，`make test` 运行完整 Python 回归。

## 权限策略

| 能力 | 无权限时 | 申请时机 |
|---|---|---|
| Accessibility | 返回“需要辅助功能权限”，附系统设置路径；不崩溃 | 首次执行窗口、选中文本或菜单操作 |
| AppleEvents | 返回目标 App 需要自动化权限；不崩溃 | 首次控制该 App |
| ScreenCaptureKit | 返回“需要屏幕录制权限”；不崩溃 | 首次读取当前窗口 |
| Vision OCR | 无独立 TCC；图片源权限由调用方决定 | 不申请 |

每次操作先做无弹窗预检；明确执行时才允许适配器触发系统授权。预检与执行之间的撤销由执行错误再次识别，保证失败可恢复。

## 主流程接入

新增 `handle_permission_command(text, intent_match, state)`，在会话控制之后、旧应用和状态快路径之前调用。它只接管：

- `window.tile`、`window.size`：当前前台窗口读写。
- `app.menu_invoke`：安全菜单路径调用。
- 选中文本读取/写回。
- `app.switch`：通过 AppleEvents 激活明确目标 App。
- `sys.screenshot`：当前窗口截图。
- `screen.extract`：当前窗口截图后 OCR，先打印读取对象，再脱敏。

现有音量、状态、文件、快捷指令、应用打开和 LLM 路由保持原顺序与行为。

## 测试策略

- 单元测试用假命令运行器覆盖 granted、missing、revoked、超时和无效 JSON。
- Accessibility 使用项目内固定窗口夹具，验证窗口 frame 读写、选中文本读写和菜单 AXPress。
- AppleEvents 使用 Finder 的无副作用激活事件验证。
- ScreenCaptureKit 捕获项目内夹具窗口，验证只捕获指定窗口且临时文件清理。
- Vision OCR 对项目内生成的中英文图片验证准确率；OCR 不申请 TCC。
- 脱敏用密码、卡号、身份证、API Key、私钥和普通文本正反例。
- 所有任务执行 `make test`、`git diff --check` 和 USS `check-state.py`。

## 停止条件

遇到以下任一情况立即停止并询问产品负责人：

- Swift 官方 API 在当前 macOS 无法完成目标能力。
- 需要修改现有模块的对外函数签名或返回契约。
- 需要发送、删除、付款、退出 App 或其他不可逆操作才能验证。
