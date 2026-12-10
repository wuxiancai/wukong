# 开发版语音识别网关

## 已批准的开发范围

当前分支只接语音转写，不把意图理解、任务编排、确认、执行或唤醒交给 ASR 网关。默认纯离线。使用者可在「设置 → 语音识别」选本地优先或云端优先；云端仅在主动点击同意并通过合成样句测试后启用。换模型先测新候选，失败保留当前配置。

- 本地优先：本地能未歧义地识别时不上传。首版只用确定性的命令候选条件检测可疑的转写，包括已有低置信命令校正、部分匹配的多步计划，以及查时间／锁屏的同音结构。没有命中规则的普通问答不上传录音；这不是准确率估计器。
- 云端优先：用于明确选择上云的主动录音，失败回本地。同一轮 ASR 最多一次云端请求。供应商明确报额度耗尽时切回纯离线，可更换模型重新启用。限流和网络错误不冒充额度耗尽。
- 不上传后台唤醒、语音打断产生的跟随录音、听写、待确认回复或处于锁屏／安全输入保护的音频。启用或确认测试不等于给云端问答权限。取消或切换策略会丢弃未返回的转写；已发出的请求无法撤回。
- 可用模型优先从服务商的原生目录查询；千问 AI 平台按量入口未提供原生目录时，只显示标明未验证的官方候选。两种方式都只展示当前同步 ASR 适配器支持的 `qwen-audio-3.1-asr-flash` 或 `qwen-audio-3.0-asr-flash`，不会默认选中，不自动换供应商。目录返回不等于账户有调用额度或权限。
- 首版云端只接收不超过 30 秒的 16 kHz 单声道 WAV；音频随 HTTPS 请求体传输，不生成公开文件链接。开发期间仅模拟供应商；正式试用前核对当前账户及目标服务的区域、音频处理政策、额度与计费。真实费用、隐私和带口音 ASR 验收继续归 [T217](TASKS.md#t217)。

接口依据：[阿里云同步 ASR 指南](https://www.alibabacloud.com/help/en/model-studio/non-realtime-speech-recognition-user-guide)；模型目录依据：[阿里云查询模型](https://docs.modelstudio.console.alibabacloud.com/en/model-studio/list-models)；额度与限流分类依据：[阿里云错误码](https://www.alibabacloud.com/help/en/model-studio/error-code)。

## 配置及现场验证

1. 在「设置 → 语音识别」输入 Base URL 和对应的 ASR API Key。支持：
   - **千问 AI 平台按量付费**：`https://maas.qianwenaiapi.com/compatible-mode/v1` 或同域的 `/api/v1`。对这个精确地址，大圣在同一个官方域名改用 [Qwen-Audio-ASR 原生协议](https://platform.qianwenai.com/docs/api-reference/speech-recognition/qwen-audio-asr/http-api)。[千问 AI 平台说明](https://platform.qianwenai.com/docs/developer-guides/clients-and-developer-tools/deepseek-harness)明确其 OpenAI 兼容入口没有 `GET /models`。
   - **百炼工作空间**：北京 `cn-beijing.maas.aliyuncs.com` 或新加坡 `ap-southeast-1.maas.aliyuncs.com` 的工作空间原生 HTTPS Base URL，以 `/api/v1` 结尾。

   不接受 Token Plan 域名、自定义中转或重定向。新连接不需编辑 `.env`，不复用问答凭据。已获启用的旧连接仍有兼容读取。
2. 点「获取模型列表」，只查原生目录，不打开麦克风或上传录音。如果千问原生目录返回 404 或 405，页面会明确标出「官方 ASR 候选」而不是账户可用列表；鉴权报错不降级为候选。从返回的候选中手动选一个「云端模型」，再选转写策略并点击「同意上传并测试启用」。这一步只发送本机合成样句；成功才切换，失败保留原连接。凭据存本机钥匙串，业务配置文件只保存模型、策略和钥匙串条目 ID。后续同一地址可留空密钥再查询。
3. 验收用同一组主动录下的中文、带口音英文和中英混说短指令。比较命令一次成功率、误触发和从停录到转写完成的时间；按需要另测端到端出卡时间。锁屏继续按既有方式确认。
4. 测完可点「应用纯离线」，无需退出 App。不要用真实欠费制造失败；额度／限流／超时由模拟回归覆盖。

定向检查：`./.venv/bin/python -m pytest -q tests/test_models_gateway.py`；界面协议回归：`swift test --package-path macos/DaShengApp --filter ProtocolTests/testASRSettingsEventsShowAppliedModeAndQuotaOffline`。预期全部通过且不访问云端。
