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

终端显示 `evidence/T90/<Asia-Shanghai时间>/record.json`。把实际路径用于本节后续命令。记录包含设备/系统、构建 commit、App bundle SHA-256 和只读状态探针结果；同时创建 `engine-events.jsonl` 和统一 schema 的 `acceptance-events.jsonl`，均使用 `0600`。验收日志不记录转写、token、录音或未脱敏私密正文。

## 校对终版残余清单

从项目根目录运行 `./.venv/bin/python -m tools.check_release_gap_references`，预期显示“终版残余清单引用检查通过”。如果有错误，命令会列出在任务台账找不到的锚点或在冻结参数表未登记的编号。它不判断真实验收是否通过，不要求补填冻结值。

## 只读探针

```bash
./.venv/bin/python scripts/acceptance_evidence.py probe \
  --record evidence/T90/<时间>/record.json
```

输出当前安全输入、麦克风占用、Wi-Fi 电源和系统音量。`screen_lock.status=unknown` 表示缺少可接受的公开锁屏信号，必须保持未知；不能将其改成通过。

## 汇总回合阶段耗时

从项目根目录运行下面的命令，把路径替换为已存在的 `engine-events.jsonl`：

```bash
./.venv/bin/python -m tools.summarize_turn_timing evidence/<任务>/<时间>/engine-events.jsonl
```

输出有效回合数，以及录音、转写、回复就绪各阶段的样本数、缺失数、P50 和 P95（毫秒）。P50 取中位数，P95 取向上取整排名；没有样本显示 `null`，不按 0 算。回复就绪不是扬声器首声。命令只读指定文件，不输出正文，不执行真实录音。

## 弹出单个产品节点

每个节点单独弹窗，不能在一次弹窗中合并多个裁决或现场动作。示例：

```bash
./.venv/bin/python scripts/acceptance_evidence.py prompt \
  --record evidence/T105/<时间>/record.json \
  --node-id scope-decision \
  --title 'T105 Wi-Fi 控制范围裁决' \
  --body-file docs/acceptance-prompts/T105-scope.md
```

命令阻塞到产品负责人在原生弹窗中选择按钮。按钮答复、macOS 用户名、Asia/Shanghai 时间和“其他意见”写入同目录 JSON/TXT，并同步追加到 `acceptance-events.jsonl`。若意见字段要求唯一选择，空白、矛盾或跳过均不得按继续处理。弹窗没有自动同意或超时。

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
  --actor owner \
  --source realtime_voice \
  --event ordinary_answer_interrupted \
  --risk-level none \
  --params '{"utterance":"停"}' \
  --chat-evidence 'Computer Use 附件：T90 普通回答打断后 HUD'
./.venv/bin/python scripts/acceptance_evidence.py guide \
  --record evidence/T90/<时间>/record.json \
  --workflow docs/acceptance-workflows/T90.json
```

每次 `guide` 都只处理一个节点。若实际结果失败或阻塞，按真实状态记录 `fail`/`blocked`，运行 `finish --outcome fail` 或 `finish --outcome blocked` 封存；不要继续工作流。工具会拒绝重复步骤 ID，续跑时会检查工作流 JSON 是否变化。只有 `running` 状态下的当前步骤可写；越序、回写非当前步骤，以及帮助、跳过、失败或中止后继续写步都会被拒绝并记日志。任何终止状态都只能封存为 `blocked` 或 `fail`。

封存记录时，工具会把最新记录结果、时间和 `record.json` 链接自动写回 `docs/TASKS.md` 对应任务；如果该任务仍在 `docs/WAITING_USER.md`，也会更新对应行。该回写只登记现场记录，不改变任务状态、不自动移除等待项，也不会把现场 `pass` 升格为任务完成。回写失败不会改变已封存结论，会在记录中写入 `pending_writeback` 和可见的重试命令。

## 写入步骤结果和截图引用

Computer Use 每个界面动作前后各截一张图。工具提供的截图附件无法导出成本地文件时，不得伪装为本地文件；使用截图所在的当前聊天附件描述作为引用：

```bash
./.venv/bin/python scripts/acceptance_evidence.py step \
  --record evidence/T90/<时间>/record.json \
  --step-id confirmation-card \
  --expected 'HUD 卡片显示 R3、动作锁屏和前序音量 30%' \
  --actual '按现场实际观察填写，不复制私密窗口正文' \
  --status pass \
  --actor owner \
  --source gui \
  --event confirmation_card_observed \
  --risk-level R3 \
  --params '{"action":"lock","previous_volume_percent":30}' \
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

对引导式验收，最后一步写入后再运行一次 `guide`。只有看到 `complete`，才可使用 `--outcome pass`。`finish` 会再次核对工作流哈希、全部必验节点、每个节点的 `pass`、实际观察、截图引用或本地截图、统一审计日志、Asia/Shanghai 时间戳和操作人；缺一项即拒绝。封存后的记录只读，后续结论必须创建新轮次。

若封存输出 `pending_writeback`，按记录中的 `retry_command` 运行：

```bash
./.venv/bin/python scripts/acceptance_evidence.py retry-writeback \
  --record evidence/T90/<时间>/record.json
```

重试只补写台账，不改变 `outcome`、结束时间或步骤结论；重复执行不会制造第二份当前结论。

## 统一验收日志

`acceptance-events.jsonl` 的每条记录必须包含：`task_id`、`step_id`、`timestamp_asia_shanghai`、`actor`（`owner`/`model`）、`source`（`realtime_voice`/`gui`/`script`）、`event`、`risk_level`（`none`/`R0`/`R1`/`R2`/`R3`）、`params` JSON 对象、`evidence_paths`、`app_build`、`device_os`、`operator`。缺字段拒收；越序、状态不允许和 schema 拒绝事件也必须落日志。

## 本人确认优先

真实设备动作若产品负责人已在当前会话明确确认实际结果，而 Computer Use 因系统锁屏、权限或截图接口故障无法保存画面，以产品负责人的明确文字确认为准。记录原话、时间、相关终端/日志证据和截图失败原因后可按实际结果验收；不得为了补截图再次执行有副作用的动作。

## App 状态日志

创建记录时若指定 `--app-path`，命令会打印可由 Computer Use 在终端启动的命令。该命令通过 `DASHENG_ACCEPTANCE_LOG` 仅记录允许字段到本次证据目录。它不是风险审计日志，也不会收录对话正文。生产 R2/R3 审计写入 App Support 下的独立文件。
