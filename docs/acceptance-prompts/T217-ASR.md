# T217 真人 ASR 对照

1. 从菜单退出现有候选，在项目目录运行 `bash .build/asr-live-dev.QkQ2R7/launch-asr-test.sh`。测试目录独立；打开设置，确认「当前方式：纯离线」「允许云端问答」关闭。
2. 按 Option + 空格开始，说完再次按键结束，每句一次：
   - “现在几点？”
   - “查询 Wi-Fi 状态。”
   - “Open TextEdit.”
   第三句评估英文转写，不要求支持英文执行；不做锁屏，不读隐私内容。
3. 只有账户负责人确认本次真实音频发送与按量费率，才在设置选「云端优先」并填写其已有 HTTPS 地址与 Key。选模后点击确定会对该隔离配置发一条合成样句。随后只重读这三句，各一次；如失败不要连试。结束后保持原验收版的配置不变。不要分享密钥、密码或音频。
4. 验收日志只记录 `asr_route` 固定枚举和原有 `turn_timing`，不含录音或转写。本地回退不计为云端成功。三句只是首轮对照，不代表达成正式发布准确率。

千问官方 [模型价格](https://platform.qianwenai.com/docs/models/qwen-audio-3-1-asr-flash) 列输入 0.8 元、输出 2.7 元 / 百万 Token，实际计费以账户为准。[API 行为及计费单位](https://platform.qianwenai.com/docs/api-reference/speech-recognition/qwen-audio-asr/http-api)；[平台数据处理说明](https://platform.qianwenai.com/docs/developer-guides/run-and-scale/safety)。平台公开政策不能代替特定账户、地区合同或另一项 T111 的批准。
