# ScreenCaptureKit 权限 Spike 报告

- 验证时间：2026-12-06 00:23:58（Asia/Shanghai）
- 环境：macOS 26.5.1、arm64、Swift 6.3.3、Python 3.12.14
- 结论：ScreenCaptureKit 可以只捕获明确 PID 的前台窗口，PNG 编码有效，临时图片可清理，图像可写入隔离的测试剪贴板。

## 验证方法

构建固定窗口夹具和权限 helper：

```bash
make build-permissions
```

执行捕获探针：

```bash
.venv/bin/python spikes/permission_spike.py screen-capture
```

探针流程：

1. 启动项目内 AppKit 固定窗口。
2. 用 `CGPreflightScreenCaptureAccess()` 检查已有权限，不主动弹窗。
3. 用 `SCShareableContent` 只枚举当前夹具 PID 的屏幕内窗口。
4. 捕获前在 stderr 打印 `正在读取 DaSheng AX Fixture`。
5. 连续捕获 5 次，每次写入临时 PNG。
6. 校验 PNG 文件头，并把最后一帧写入独立命名的测试剪贴板。
7. 清理临时目录并核对删除结果。

## 结果

| 指标 | 结果 |
|---|---:|
| 目标窗口 | `DaSheng AX Fixture` |
| Window ID | `1714` |
| 逻辑尺寸 | `520 × 272` |
| 窗口信息枚举 | `289.81 ms` |
| 原生截图 P50 | `448.79 ms` |
| Python 到 helper 往返 P50 | `711.60 ms` |
| Python 到 helper 往返 P95 | `1017.64 ms` |
| PNG 大小 | `15,258 bytes` |
| PNG 文件头 | 有效 |
| 临时图片删除 | 通过 |
| 测试剪贴板写入 | 1 个图像项 |

当前机器已预授权屏幕录制，所以本轮没有触发新的系统授权弹窗。

## 主流程接入

- `sys.screenshot` 的 `scope=window` 已接入：先读取目标窗口名称，打印“正在读取 X”，再捕获并复制到剪贴板。
- 全屏和区域截图不接管，仍返回“仅完成识别”提示。
- 如果用户明确要求保存到桌面、下载或文稿，本轮降级为“当前只支持截取当前窗口并复制到剪贴板”，不创建永久文件。
- 临时 PNG 使用完毕后立即删除，不写入项目报告或 Git。
- 自动回归覆盖权限缺失、读取中撤销、全屏不接管、预先提示、临时文件清理和主链路分流。

## 限制

- 本轮只捕获当前前台 App 的明确窗口，不捕获整个显示器，也不提供后台录屏。
- Python 到 helper 的完整往返 P95 为 `1017.64 ms`，高于 SP-13 的 OCR P95 目标；当前还未叠加 Vision OCR，T41 必须继续测量总耗时。
- 固定夹具只验证 API 路径和图像有效性，不代表 Chrome、Safari、微信等真实 App 的捕获/OCR 覆盖率。
- 窗口内容尚未做 OCR 和敏感信息脱敏，这部分属于 T41。
