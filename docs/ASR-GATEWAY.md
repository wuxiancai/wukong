# 开发版语音识别网关

## 已批准的开发范围

当前分支只接语音转写，不把意图理解、任务编排、确认、执行或唤醒交给 ASR 网关。默认纯离线。使用者可在「设置 → 语音识别」选本地优先或云端优先；云端仅在主动点击同意并通过合成样句测试后启用。换模型先测新候选，失败保留当前配置。

- 本地优先：本地能未歧义地识别时不上传。首版只用确定性的命令候选条件检测可疑的转写，包括已有低置信命令校正、部分匹配的多步计划，以及查时间／锁屏的同音结构。没有命中规则的普通问答不上传录音；这不是准确率估计器。
- 云端优先：用于明确选择上云的主动录音，失败回本地。同一轮 ASR 最多一次云端请求。供应商明确报额度耗尽时切回纯离线，可更换模型重新启用。限流和网络错误不冒充额度耗尽。
- 不上传后台唤醒、语音打断产生的跟随录音、听写、待确认回复或处于锁屏／安全输入保护的音频。启用或确认测试不等于给云端问答权限。取消或切换策略会丢弃未返回的转写；已发出的请求无法撤回。
- 模型目录查询与转写能力分开：按用户输入的 HTTPS Base URL 请求 `GET /models`，解析供应商返回的 OpenAI 或 DashScope 目录；不按厂商、模型名或模态过滤。目录失败给出明确原因，不用静态候选冒充账号结果；仅已知的千问中国按量地址查询同域原生目录。
- 首版云端只接收不超过 30 秒的 16 kHz 单声道 WAV；音频随 HTTPS 请求体传输，不生成公开文件链接。开发期间仅模拟供应商；正式试用前核对当前账户及目标服务的区域、音频处理政策、额度与计费。真实费用、隐私和带口音 ASR 验收继续归 [T217](TASKS.md#t217)。

接口依据：[阿里云同步 ASR 指南](https://www.alibabacloud.com/help/en/model-studio/non-realtime-speech-recognition-user-guide)；模型目录依据：[阿里云查询模型](https://docs.modelstudio.console.alibabacloud.com/en/model-studio/list-models)；额度与限流分类依据：[阿里云错误码](https://www.alibabacloud.com/help/en/model-studio/error-code)。

## 配置及现场验证

1. 在「设置 → 语音识别」填写供应商给出的 HTTPS Base URL 和 API Key。支持任何用户明确填入的供应商，不接受明文 HTTP、URL 中的凭据／查询参数或重定向。不会默认选模型，不会转给另一家。新连接无须编辑 `.env`。
2. 点「获取模型列表」，只请求目录，不打开麦克风或上传录音。密钥框的安全输入不阻断手动查目录，仍保护录音与合成样句上传；锁屏和显式会话暂停则阻断查询。弹窗显示供应商返回的文本、视觉、语音等所有模型，支持搜索、单选和取消。不再提供手填模型 ID。在弹窗选语音转写模型并点「确定」后才发送本机合成样句，测试成功才启用。原设置为纯离线时，弹窗明确告知确认并通过测试后会启用本地优先。通用转写走 [OpenAI 音频转写协议](https://developers.openai.com/api/reference/resources/audio/subresources/transcriptions/methods/create/)；千问的 Qwen-Audio-ASR 保持 [原生语音协议](https://platform.qianwenai.com/docs/api-reference/speech-recognition/qwen-audio-asr/http-api)。目录里出现不等于模型支持转写。
3. 验收用同一组主动录下的中文、带口音英文和中英混说短指令。比较命令一次成功率、误触发和从停录到转写完成的时间；按需要另测端到端出卡时间。锁屏继续按既有方式确认。
4. 测完可点「切回纯离线」，无需退出 App。不要用真实欠费制造失败；额度／限流／超时由模拟回归覆盖。

定向检查：`./.venv/bin/python -m pytest -q tests/test_models_gateway.py`；界面协议回归：`swift test --package-path macos/DaShengApp --filter ProtocolTests/testASRSettingsEventsShowAppliedModeAndQuotaOffline`。预期全部通过且不访问云端。
