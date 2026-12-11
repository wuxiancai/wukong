# 第三方本地程序

最后更新：2026-12-05 19:04:48（Asia/Shanghai）

以下是历史 MVP-1 的安装记录。当前默认转写使用项目虚拟环境中的 MLX Whisper，模型目录见 [项目 README](../README.md#运行环境)。

## 历史 whisper.cpp 环境

已通过 Homebrew 安装官方 `whisper.cpp 1.9.6`，不需要手动下载源码：

```bash
brew list --versions whisper.cpp
```

当前验证结果：

```text
whisper.cpp 1.9.6
/opt/homebrew/bin/whisper-cli
```

`whisper-cli --help` 可正常运行。

## 手动下载源码时的位置

官方源码压缩包：

<https://github.com/ggml-org/whisper.cpp/archive/refs/tags/v1.9.6.zip>

保存为：

```text
third_party/whisper.cpp-v1.9.6.zip
```

解压后应为：

```text
third_party/whisper.cpp/
```

源码压缩包和本地编译目录均已加入 `.gitignore`，不会进入 Git。
