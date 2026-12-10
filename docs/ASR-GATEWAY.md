# 开发版语音识别网关

## 已批准的开发范围

当前分支只接语音转写，不把意图理解、任务编排、确认、执行或唤醒交给 ASR 网关。默认纯离线。使用者可在「设置 → 语音识别」选本地优先或云端优先；云端仅在主动点击同意并通过合成样句测试后启用。换模型先测新候选，失败保留当前配置。

- 本地优先：本地能未歧义地识别时不上传。首版只用确定性的命令候选条件检测可疑的转写，包括已有低置信命令校正、部分匹配的多步计划，以及查时间／锁屏的同音结构。没有命中规则的普通问答不上传录音；这不是准确率估计器。
- 云端优先：用于明确选择上云的主动录音，失败回本地。同一轮 ASR 最多一次云端请求。供应商明确报额度耗尽时切回纯离线，可更换模型重新启用。限流和网络错误不冒充额度耗尽。
- 不上传后台唤醒、语音打断产生的跟随录音、听写、待确认回复或处于锁屏／安全输入保护的音频。启用或确认测试不等于给云端问答权限。取消或切换策略会丢弃未返回的转写；已发出的请求无法撤回。
- 首版目录：同一家阿里云百炼的 `qwen-audio-3.1-asr-flash` 和 `qwen-audio-3.0-asr-flash`，一次只选一个。不开自动换供应商、不做通用模型平台。
- 首版云端只接收不超过 30 秒的 16 kHz 单声道 WAV；音频随 HTTPS 请求体传输，不生成公开文件链接。开发期间仅模拟供应商；正式试用前核对当前账户及目标服务的区域、音频处理政策、额度与计费。真实费用、隐私和带口音 ASR 验收继续归 [T217](TASKS.md#t217)。

接口依据：[阿里云同步 ASR 指南](https://www.alibabacloud.com/help/en/model-studio/non-realtime-speech-recognition-user-guide)；额度与限流分类依据：[阿里云错误码](https://www.alibabacloud.com/help/en/model-studio/error-code)。

## 配置及现场验证

1. 从你的百炼工作空间取得对应的区域地址和 ASR API Key；不要发到聊天中。打包 App 通常读 `~/Library/Application Support/DaSheng/.env`；隔离验收版使用启动目录下的 `test-data/.env`。只将下面的占位符换成你自己的值；不复用云端问答密钥项，不提交文件。

   ```dotenv
   DASHENG_ASR_BASE_URL=https://你的工作空间ID.cn-beijing.maas.aliyuncs.com/api/v1
   DASHENG_ASR_API_KEY=填写你自己的ASR密钥
   ```

   新加坡工作空间使用供应商给出的 `ap-southeast-1.maas.aliyuncs.com` 地址。只接受这两种工作空间 HTTPS 地址，不跟随重定向。

2. 打开「设置 → 语音识别」，选一种云端策略和一个模型。点「同意上传并测试启用」会发送本机合成的固定短句，不打开麦克风。成功才会显示「已应用设置」；失败保留原设置。配置缺失时，不发送请求。
3. 验收用同一组主动录下的中文、带口音英文和中英混说短指令。比较命令一次成功率、误触发和从停录到转写完成的时间；按需要另测端到端出卡时间。锁屏继续按既有方式确认。
4. 测完可点「应用纯离线」，无需退出 App。不要用真实欠费制造失败；额度／限流／超时由模拟回归覆盖。

定向检查：`./.venv/bin/python -m pytest -q tests/test_models_gateway.py`；界面协议回归：`swift test --package-path macos/DaShengApp --filter ProtocolTests/testASRSettingsEventsShowAppliedModeAndQuotaOffline`。预期全部通过且不访问云端。
