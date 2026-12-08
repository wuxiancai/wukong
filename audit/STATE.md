# 当前审计状态

- 已修：系统 Shortcut、超时配置、历史保留、隐私统计、Esc 状态矩阵、动作审计、文本改写、朗读/会话/停止审计、停止/退出与朗读 no-op 语义。
- 验证：Python 613/1033、Swift 45；T210 App 签名通过；T209 ZIP `e0b5031…bbaaf` 为上一版产物。
- 已提交：T153–T207 中已完成的任务均有本地 commit 和 annotated tag；T183 等现场等待项不创建完成 tag。
- 待办：T183 隐私仪表盘现场；T148/T154/T157/T160/T165；Top 20 AX、输入设备、T135、T111、外部 Mac、冻结签字。
- 阻塞/排除：T35 流式门槛 blocked；T92 锁屏信号 unknown blocked；T105 按决定 excluded。
- 下一步：刷新 T210 后的本机 ZIP，再复核剩余会话 no-op。
- 未查范围：真实设备/浏览器矩阵、供应商合同区域、干净 Mac、NFR/S 与六方签字。
