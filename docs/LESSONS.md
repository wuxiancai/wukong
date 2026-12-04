# 开发经验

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
