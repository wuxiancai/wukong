# Vision OCR 权限 Spike 报告

- 验证时间：2026-12-06 00:28:05（Asia/Shanghai）
- 环境：macOS 26.5.1、arm64、Swift 6.3.3、Python 3.12.14
- 结论：Vision OCR 可以识别当前窗口截图中的中英文文字，夹具要求的 3 行正确率 100%；`screen.extract` 已接入主流程，并在终端展示前统一脱敏。

## 验证方法

固定 AppKit 窗口包含：

```text
DaSheng OCR 2026
屏幕文字识别测试
Accessibility fixture selected text
```

执行三轮“捕获当前窗口 + Vision OCR”：

```bash
.venv/bin/python spikes/permission_spike.py vision-ocr
```

流程：

1. 只枚举固定夹具 PID 的当前活动窗口。
2. 捕获前打印 `正在读取 DaSheng AX Fixture`。
3. ScreenCaptureKit 写入 `0600` 临时 PNG。
4. Vision 使用 accurate 等级和中英文识别语言提取文字。
5. Python 删除临时目录。

## 结果

识别文本：

```text
• Dasheng AX Fixture
DaSheng OCR 2026
屏幕文字识别测试
Accessibility fixture selected text
```

| 指标 | 结果 |
|---|---:|
| 要求行数 | 3 |
| 正确匹配行数 | 3/3 |
| 内容准确率 | `100%` |
| 原生窗口捕获 | `677.03–821.85 ms` |
| 原生 Vision OCR | `745.71–1229.54 ms` |
| Python 到 helper 完整往返 P50 | `2118.22 ms` |
| Python 到 helper 完整往返 P95 | `2483.81 ms` |
| 临时图片删除 | 通过 |

窗口标题行多识别出一个项目符号，大小写出现 `DaSheng → Dasheng`，但不影响三条要求内容。

## 主流程接入

- `screen.extract` 的 `scope=window`、`type=text` 已接入。
- 终端先显示“正在读取 X”，然后执行捕获和 OCR。
- 原始 OCR 文本只存在于 helper 返回值和 Python 内存中；终端与 `speech_text` 使用脱敏后的文本。
- 密码、银行卡号、身份证号、API Key 和私钥规则在展示前执行。
- 超过 2000 个字符时展示前 2000 字并标注截断；语音只朗读“已提取…共 N 个字符”，避免长时间朗读。
- 当前不接管表格、代码、链接等非纯文本类型，也不调用 LLM。
- 临时 PNG 在 OCR 完成或失败后都会删除。

## 脱敏验证

- 自动回归使用包含密码、银行卡号、身份证号和 API Key 的 OCR 结果。
- 终端结果和消息中不包含原值，只包含对应脱敏标记。
- 正常中文和数字内容保持不变。
- 当前脱敏规则覆盖用户指定的密码、卡号、身份证号和密钥；复杂格式、图片验证码和未知密钥格式不能保证 100% 识别。

## 性能与限制

- Vision `.fast` 探索配置会漏掉中文行，因此产品使用 `.accurate`。
- 完整 OCR 往返 P95 `2483.81 ms`，明显高于 SP-13 的 `≤800 ms` OCR 目标。功能可行，但当前进程级实现不满足性能目标。
- 性能损失主要来自独立 helper 冷启动、ScreenCaptureKit 捕获和 accurate Vision 识别；本轮没有改成常驻进程或降低识别精度。
- 只验证了一个固定尺寸、清晰背景、中文+英文印刷体夹具，不代表真实网页、PDF、图片背景、低分辨率、Retina 多屏的准确率。
- Vision OCR 本身没有独立 TCC 权限；图片源权限仍由 ScreenCaptureKit 调用方承担。
