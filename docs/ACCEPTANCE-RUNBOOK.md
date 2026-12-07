# 现场验收引导器操作

引导器由 Computer Use + `scripts/owner_prompt.sh`/`owner_prompt.swift` + `scripts/acceptance_evidence.py` 配合运行。GUI 操作和截图仍必须使用 Computer Use；Shell 只创建记录、启动 App、运行只读探针和把结果写入 JSON。它不会代替麦克风实时确认、用户点击、密码输入或产品裁决。

## 创建本次记录

在项目根目录运行：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
./.venv/bin/python scripts/acceptance_evidence.py start \
  --task-id T90 \
  --app-path .build/macos-app/DaSheng.app
```

终端显示 `evidence/T90/<Asia-Shanghai时间>/record.json`。把实际路径用于本节后续命令。记录包含设备/系统、构建 commit、App bundle SHA-256 和只读状态探针结果；验收日志只允许记录状态字段，不包含转写、参数正文、token 或录音。

## 只读探针

```bash
./.venv/bin/python scripts/acceptance_evidence.py probe \
  --record evidence/T90/<时间>/record.json
```

输出当前安全输入、麦克风占用、Wi-Fi 电源和系统音量。`screen_lock.status=unknown` 表示缺少可接受的公开锁屏信号，必须保持未知；不能将其改成通过。

## 弹出单个产品节点

每个节点单独弹窗，不能在一次弹窗中合并多个裁决或现场动作。示例：

```bash
./.venv/bin/python scripts/acceptance_evidence.py prompt \
  --record evidence/T105/<时间>/record.json \
  --node-id scope-decision \
  --title 'T105 Wi-Fi 控制范围裁决' \
  --body-file docs/acceptance-prompts/T105-scope.md
```

命令阻塞到产品负责人在原生弹窗中选择按钮。按钮答复、macOS 用户名、Asia/Shanghai 时间和“其他意见”写入同目录 JSON/TXT。若意见字段要求唯一选择，空白、矛盾或跳过均不得按继续处理。弹窗没有自动同意或超时。

## 顺序引导多节点工作流

项目内工作流用 JSON 固定节点顺序、弹窗正文、Computer Use 动作及可观察预期。每次 `guide` 只弹出当前一个节点；负责人选择继续后，命令打印本节点动作。执行者用 Computer Use 完成真实界面操作和前后截图，再用 `step` 记录实际结果。只有当前步骤记录为 `pass` 后，再运行 `guide` 才会弹出下一节点；`fail`、`blocked`、帮助、跳过或中止都会停止当前工作流。选择继续只表示开始该节点，不是 R2/R3 执行授权。

```bash
./.venv/bin/python scripts/acceptance_evidence.py start --task-id T90 \
  --app-path .build/macos-app/DaSheng.app
./.venv/bin/python scripts/acceptance_evidence.py guide \
  --record evidence/T90/<时间>/record.json \
  --workflow docs/acceptance-workflows/T90.json
```

命令输出 `awaiting_action` 后，按输出中的 `action` 用 Computer Use 操作；`expected` 是通过条件。将真实观察写入步骤：

```bash
./.venv/bin/python scripts/acceptance_evidence.py step \
  --record evidence/T90/<时间>/record.json \
  --step-id ordinary-answer-interruption \
  --expected 'TTS停止且HUD进入聆听' \
  --actual '按现场实际观察填写' \
  --status pass \
  --chat-evidence 'Computer Use 附件：T90 普通回答打断后 HUD'
./.venv/bin/python scripts/acceptance_evidence.py guide \
  --record evidence/T90/<时间>/record.json \
  --workflow docs/acceptance-workflows/T90.json
```

每次 `guide` 都只处理一个节点。若实际结果失败或阻塞，按真实状态记录 `fail`/`blocked`，运行 `finish --outcome fail` 或 `finish --outcome blocked` 封存；不要继续工作流。工具会拒绝重复步骤 ID，续跑时会检查工作流 JSON 是否变化。仅当引导状态为 `running` 时，工具才检查写入的步骤是否为当前节点。若弹窗选择帮助、跳过或中止，即使记录仍可写入，也应停止写步，按实际结果封存。

封存记录时，工具会把最新记录结果、时间和 `record.json` 链接自动写回 `docs/TASKS.md` 对应任务；如果该任务仍在 `docs/WAITING_USER.md`，也会更新对应行。该回写只登记现场记录，不改变任务状态、不自动移除等待项，也不会把现场 `pass` 升格为任务完成。

## 写入步骤结果和截图引用

Computer Use 每个界面动作前后各截一张图。工具提供的截图附件无法导出成本地文件时，不得伪装为本地文件；使用截图所在的当前聊天附件描述作为引用：

```bash
./.venv/bin/python scripts/acceptance_evidence.py step \
  --record evidence/T90/<时间>/record.json \
  --step-id confirmation-card \
  --expected 'HUD 卡片显示 R3、动作锁屏和前序音量 30%' \
  --actual '按现场实际观察填写，不复制私密窗口正文' \
  --status pass \
  --chat-evidence 'Computer Use 附件：T90 确认卡片，确认操作前'
```

只有结果为 pass 时才可使用 `--status pass`，且必须有实际观察结果和本地证据文件或聊天截图引用；不满足时写 `fail` 或 `blocked`，说明具体原因。不得记录密码、密钥、录音或未脱敏私人正文。

## 封存

例如，现场验收遇到阻塞时，执行以下命令封存本轮记录：

```bash
./.venv/bin/python scripts/acceptance_evidence.py finish \
  --record evidence/T90/<时间>/record.json \
  --outcome blocked \
  --summary '按实际情况填写；仍有未知项时保持 blocked'
```

对引导式验收，最后一步写入后再运行一次 `guide`。只有看到 `complete`，并已逐项核对工作流中的每个必验步骤都有对应的 `pass`、实际观察和证据，才可使用 `--outcome pass`。当前 `finish` 只检查已记录的步骤及证据文件列表，漏掉必验节点也可能封存成功。结束后的记录不可继续改写；有后续现场验收时创建新记录。

## App 状态日志

创建记录时若指定 `--app-path`，命令会打印可由 Computer Use 在终端启动的命令。该命令通过 `DASHENG_ACCEPTANCE_LOG` 仅记录允许字段到本次证据目录。它不是风险审计日志，也不会收录对话正文。生产 R2/R3 审计写入 App Support 下的独立文件。
