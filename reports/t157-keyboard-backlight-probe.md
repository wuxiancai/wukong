# T157 键盘背光可行性记录

- 环境：MacBook Air，macOS 26.5.1。
- Apple 文档：[Mac 键盘背光的系统设置入口](https://support.apple.com/zh-cn/guide/mac-help/mchlp2265/mac)；[公开辅助功能接口的可设置属性检查](https://developer.apple.com/documentation/applicationservices/1459972-axuielementisattributesettable)。
- 本机只读检查「系统设置 → 键盘」：存在可读取当前值的「键盘亮度」滑块，公开辅助功能树没有把滑块值标为可写；滑块暴露 `Increment`、`Decrement`，同组也有调高、降低按钮。未执行这些动作，尚未证明动作后的真实背光或回滚。
- 内置快捷指令动作库未找到实际键盘背光动作；搜索「背光」只返回屏幕的「设定亮度」，不能冒用。
- 可能的受限方案：使用公开辅助功能操作该页面已核实的相对动作，只做调亮／调暗，不能据此承诺设置任意百分比，系统页面结构变化也可能导致方案失效。未采用、未修改亮度、自动调节或闲置设置；T157 状态只查任务台账。
