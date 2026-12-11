# T157 输入法公开接口可行性记录

## 环境与结果

- 本机 macOS 26.5.1、SDK 26.5，Apple Silicon。最新输入法验收状态只查 [T157](../docs/TASKS.md#t157)。
- Carbon / HIToolbox 的公开头文件 `TextInputSources.h` 声明 `TISCreateInputSourceList`、`TISCopyCurrentKeyboardInputSource`、`TISSelectInputSource`。发布目标 macOS 14、arm64 的最小程序编译、链接通过，`nm -u` 可见 `_TISSelectInputSource`。
- 只读探针筛选键盘类别、已启用、可选择的输入源，本机共 3 个；当前源的 ID 有 1 个精确匹配。未记录输入源名称、ID 或输入内容。
- 未调用切换函数；不把可编译和只读枚举算作真实切换成功。
- 键盘背光不由这些输入源接口控制。当前动作库未找到对应内置动作，保持独立待查；不以私有 API、模拟快捷键或冒用屏幕亮度替代。

## 下一步的验证边界

若批准新增公开原生路径，现有显式 Shortcut 保留；原生验证仅在非敏感测试文本框中针对已经启用、可选择且唯一匹配的源，切换后复查源 ID，再恢复原值。目标缺失、重名、焦点变化或安全输入时停止；不自动启用其他输入法，不安装依赖。先证明真实切换与回滚，再定是否接入产品和验收无目标循环。
