# 第三方本地程序

最后更新：2026-12-04 22:53:46（Asia/Shanghai）

## whisper.cpp

推荐通过 Homebrew 安装官方 `whisper.cpp 1.9.6`，不需要手动下载源码：

```bash
brew install whisper.cpp
```

本机已有 Homebrew 7.0.16，但 `whisper.cpp` 尚未安装。安装前需要产品负责人确认。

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
