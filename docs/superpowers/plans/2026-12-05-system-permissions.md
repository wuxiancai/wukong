# 系统权限分阶段实现计划

最后更新：2026-12-05 23:47:12（Asia/Shanghai）

## T38 Accessibility

1. 构建 Swift 权限适配器和项目内窗口夹具。
2. 用夹具验证窗口列表、frame 读写、选中文本读写和菜单 AXPress。
3. 输出 `reports/accessibility_spike.md`。
4. 接入窗口、选中文本和菜单三类命令。
5. 覆盖权限缺失、拒绝和执行中撤销。
6. `make test` 通过后提交并打 `task-t38-accessibility`。

## T39 AppleEvents Automation

1. 增加无弹窗预检和明确目标 App 的激活事件。
2. 用 Finder 验证首次/后续授权行为及无副作用控制。
3. 输出 `reports/appleevents_spike.md`。
4. 将 `app.switch` 接入 AppleEvents，禁止退出、发送和删除。
5. 覆盖目标未运行、权限拒绝和撤销。
6. `make test` 通过后提交并打 `task-t39-appleevents`。

## T40 ScreenCaptureKit

1. 枚举可捕获窗口，并在捕获前确定窗口名称。
2. 捕获项目内夹具窗口，验证窗口范围、尺寸、耗时和临时文件清理。
3. 输出 `reports/screencapturekit_spike.md`。
4. 接入当前窗口截图与当前窗口内容读取。
5. 每次捕获前打印“正在读取 X”；覆盖缺失、撤销和捕获失败。
6. `make test` 通过后提交并打 `task-t40-screencapturekit`。

## T41 Vision OCR 与权限矩阵

1. 生成本地中英文图片并验证 Vision OCR 准确率与耗时。
2. 对真实 ScreenCaptureKit 窗口截图做 OCR，验证图片不落盘保存。
3. 输出 `reports/vision_ocr_spike.md`。
4. 接入窗口 OCR，所有结果进入终端或 LLM 前先脱敏。
5. 输出 `reports/permission_matrix.md`，覆盖功能、权限、降级行为和测试。
6. `make test` 通过后提交并打 `task-t41-vision-ocr`。
