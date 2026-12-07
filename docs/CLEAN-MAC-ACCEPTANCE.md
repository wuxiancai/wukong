# 方案 B 外部干净 Mac 验收

本清单只供产品负责人在受信任的 Apple Silicon Mac 或新的 macOS 用户账户上执行。当前分发包未公证，系统可能拦截首次打开。锁屏、权限重置和安装替换等现场动作须先通过对应弹窗节点；本清单不把命令运行或截图缺失计作通过。

## 0. 验收前准备

1. 在当前开发 Mac 完成最新构建、App 验证和 ZIP 校验；从 `reports/distribution.md` 与证据记录取得 App 版本、SHA-256、构建 commit 和构建时间。
2. 准备一台你信任的 Apple Silicon Mac，或该 Mac 上一个新的非管理员测试账户；记录 `sw_vers -productVersion` 与 `uname -m`。目标系统至少为 macOS 14，架构应为 `arm64`。
3. 先保存目标账户中的工作。不要把账号密码交给验收引导器；遇到系统密码框时由你本人输入。
4. 通过可信渠道把 ZIP 复制到目标 Mac，并核对：

   ```bash
   shasum -a 256 DaSheng-local.zip
   ```

   输出必须逐字匹配随包发布的 SHA-256。无匹配值或校验不一致即停止。

## 1. 解压与首次启动

1. 在 Finder 双击 ZIP 解压，确认包含 `DaSheng.app`。
2. 将 App 拖入“应用程序”文件夹。
3. 首次双击。如果 Gatekeeper 阻止，打开“系统设置 → 隐私与安全性”，只对这份你刚核验过哈希的自用包选择“仍要打开”。不要关闭 Gatekeeper，也不要对来源不明的包放行。
4. 看到菜单栏波形图标和 HUD 后，记录 App 版本、菜单栏状态与截图。

预期：App 能启动，首次运行时只在使用相应能力时请求对应权限；不会一次性请求全部权限。

## 2. 渐进权限与基础行为

1. 首次点击 HUD 麦克风按钮，系统出现麦克风授权；由你选择允许，然后说“现在几点了”，停止录音并核对得到本地时间回答。
2. 按 [安装说明](安装大圣（自用版）.md) 逐项触发辅助功能、目标 App 的 Automation、屏幕录制和语音识别；每次只授权当前能力所需项，并记录系统提示、App 内状态和重启要求。
3. 复测拒绝或未授权时的明确降级；不要用关闭 TCC、绕开权限提示或修改系统数据库的方法。
4. 在真实麦克风环境说一条无风险命令，再对一条多步骤口令确认识别和执行步骤分离。高风险项只进入单独的已批准现场节点。

预期：权限按需出现；拒绝后 App 明确提示且不执行该权限所保护的动作；麦克风操作可以开始、停止和恢复。

## 3. 权限撤销与重新授权

只在新的测试账户或专用测试 Mac 执行；不要在正在工作的主账户清空 TCC 授权。每条命令都会撤销该服务对 DaSheng 的现有授权，运行前必须有该权限对应的明确弹窗同意。下列命令是给产品负责人本人现场输入的，不由验收脚本代跑：

```bash
tccutil reset Microphone com.dasheng.voice-agent
tccutil reset Accessibility com.dasheng.voice-agent
tccutil reset ScreenCapture com.dasheng.voice-agent
tccutil reset AppleEvents com.dasheng.voice-agent
tccutil reset SpeechRecognition com.dasheng.voice-agent
```

每次只运行一条；重新打开 App 并触发对应能力。预期系统重新询问授权，拒绝后安全降级，允许后恢复。保留命令前后设置页截图与时间。不要运行 `tccutil reset All`。

## 4. 结果回传

每条检查写明目标 Mac 型号、macOS 版本、App 版本、实际操作、期望与实际结果、时间和截图。密码、密钥、私人窗口正文和录音不得放入证据。压缩证据前由你检查内容；回传后由开发者逐项核对清单、哈希、日志与截图并归档，未提供的材料保持 `blocked`。

## 当前限制

- 本机 Computer Use 能截图并把截图附在当前聊天，但当前工具不能将截图导出到仓库证据目录；证据 JSON 将保存截图引用，任务台账记录附件位置，不会把引用伪装成本地文件。
- 屏幕锁定状态的公开 API 探针目前返回 `unknown`。在找到可支持的公开证据源前，T90/T92 不得单靠该探针判通过。
