# 开发经验

## 2026-12-05 02:01:46：完成状态必须同步到所有当前状态文档

**真实问题**

音量控制已经完成并写入 `docs/TASKS.md` 与 `docs/GOAL.md` 当前状态，但 `docs/GOAL.md` 的开发原则仍写着“不提前实现系统控制”，形成文档漂移。

**根因**

同一事实分散在多个文档中，但没有明确唯一事实来源、任务完成同步顺序和完成前一致性检查。任务记录更新了局部状态，却没有审计所有受影响页面。

**修复**

建立 `docs/DOCUMENTATION.md`，规定 GOAL 是当前状态唯一入口、TASKS 保存任务证据、README/HANDOFF/TEST-REPORT 必须同步，历史文档必须标注历史。每个任务完成前执行一致性检查，commit 后创建不可移动的 annotated tag。

**防复发**

任务没有完成文档同步、验证、commit 和 tag 四步时，不得视为最终交付。发现漂移时暂停进入下一任务，并在当前任务中修复。

## 2026-12-05 01:42:11：ASR 同音误识会让精确快路径漏命中

**真实失败**

用户说“音量调到30%”后看到了助手回复，但系统音量没有变化。真实转写文件内容为：

```text
请把应量调到30%
```

**根因**

Whisper 将“音量”误识别为“应量”。快路径只接受“音量/声音/volume”，所以返回未命中，主链路随后进入 LLM。LLM 生成的确认文字不代表系统命令已经执行。

**修复**

在音量快路径归一化阶段把已观察到的 ASR 别名“应量”转成“音量”，没有放宽成通用模糊匹配，也没有扩大到其他意图。

**防复发**

用真实转录“请把应量调到30%”建立回归测试。判断快路径是否执行时，以 `osascript` 的回读和应用路由为准，不能只依据助手文字回复。

## 2026-12-04 22:53:17：macOS 系统 Python 与项目虚拟环境隔离

**真实失败**

在项目目录直接运行 `python main.py` 时，系统 Python 在导入 `numpy` 阶段抛出：

```text
ModuleNotFoundError: No module named 'numpy'
```

**根因**

macOS 的 `python` 与项目 `.venv/bin/python` 是不同的解释器环境。依赖只安装在项目 `.venv` 中时，系统 Python 看不到 `numpy` 和 `sounddevice`。

**修复**

`main.py` 检测到当前不是项目虚拟环境时，会在导入第三方依赖前自动切换到 `.venv/bin/python`。同时增加 `--version`，用于不启动麦克风地验证启动环境。

**防复发**

固定回归入口为：

```bash
.venv/bin/python -m unittest discover -s tests -v
```

测试用系统 Python 启动 `main.py --version`，必须成功输出版本，且不得出现 `ModuleNotFoundError`。
