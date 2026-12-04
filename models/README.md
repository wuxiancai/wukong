# 本地语音模型

最后更新：2026-12-04 22:53:46（Asia/Shanghai）

## 需要下载的文件

MVP-1 推荐使用 Whisper `small` 多语言模型：

- 文件名：`ggml-small.bin`
- 官方仓库：<https://huggingface.co/ggerganov/whisper.cpp>
- 下载地址：<https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin?download=true>
- 文件大小：487,601,967 字节，约 465 MiB
- SHA-256：`1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b`

下载后直接放在本目录，最终路径应为：

```text
/Users/wuxiancai/Documents/ChatGPT/wukong/models/ggml-small.bin
```

不要解压这个文件。

## 验证下载

```bash
ls -lh models/ggml-small.bin
shasum -a 256 models/ggml-small.bin
```

大小应约为 `465M`，SHA-256 应与上面的值完全一致。

`models/*.bin` 已加入 `.gitignore`，模型文件不会进入 Git。
