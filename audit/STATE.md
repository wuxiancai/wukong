# 当前审计状态

- 已完成：T134–T152，包括安全废纸篓、三 App 布局、别名配置、Top 20 矩阵、只读 AX 探针、输入设备名称/索引选择、亮度 Shortcut 适配器和最新本机 ZIP。
- 最近验证：Python 548 项、976 子用例；Swift 37 项；T152 ZIP 的签名、SHA、执行文件和 HUD 哈希均通过。
- 已提交：T139 `task-t139-top20-app-matrix`；T140 `task-t140-sp08-readonly-probe`；T142 `task-t142-ax-capability-probe`；T144 `task-t144-input-device-selection`；T146 `task-t146-input-device-list`；T149 `task-t149-input-device-index`；T151 `task-t151-brightness-shortcut`；T141/T143/T145/T147/T150/T152 包刷新。
- 待办：真实亮度 Shortcut、Top 20 真实 C2/C3/C4/C5、输入设备矩阵、T135 Automation 授权已登记 `WAITING_USER`；T111、外部干净 Mac、F-00–F-36/NFR/S 签字仍留正式发布阶段。
- 阻塞/排除：T92 公开锁屏信号 unknown 继续 blocked；T105 按决定 excluded。
- 下一步：当前无就绪独立切片，等待 `WAITING_USER` 的真实亮度 Shortcut、真实设备、授权、供应商材料和冻结签字；Goal 保持 active。
- 未查范围：真实设备组合、完整 Top 20 AX 写回、干净 Mac、供应商合同/区域、六方签字。
