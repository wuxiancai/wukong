# 等待产品负责人处理

最后更新：2026-12-05 02:38:45（Asia/Shanghai）

以下项目需要真实听感、GUI 观察、权限配置、产品决策或安全确认。自动开发已跳过，等待明天统一处理。

| Top 50 | 能力 | 需要用户处理的事项 | 解锁条件 |
|---:|---|---|---|
| 20 | `text.read_aloud` | 确认目标内容来源、真实听感、长文本策略 | 明确支持的文本来源并现场试听 |
| 21 | `app.open` | 决策产品运行期如何执行 GUI 自动操作并人工验收 | 确认实现路线，允许实际打开测试 App |
| 23 | `app.switch` | 人工观察应用切换并确认 GUI 路线 | 明确授权与验收环境 |
| 31 | `browser.search` | 确认默认浏览器行为和人工验收方式 | 人工打开测试 URL |
| 33 | `shortcut.run` | 准备测试 Shortcut 并完成 SP-12 权限验证 | 指定 Shortcut，确认自动化权限 |
| 34 | `shortcut.list` | 准备快捷指令环境并确认隐私边界 | 同意列出本机快捷指令 |
| 35 | `custom.alias.create` | 确认别名持久化格式、冲突规则和交互 | 产品决策完成 |
| 42 | `agent.multi_action` | 确认多步风险、确认点和失败恢复 | SP-14/18 完成 |
| 44 | `agent.undo_last` | 设计撤销栈、可逆范围和跨动作语义 | 产品与技术方案确认 |
| 45 | `agent.stop` | 完成 SP-02 barge-in 和真实音频测试 | 人工验证停播延迟 |
| 46 | `session.control` | 决定连续会话、静音模式、退出和重复语义 | 连续交互方案确认 |
| 48 | `file.open` | 人工观察 Finder/目标 App 打开结果 | 确认 GUI 路线和验收方式 |
| 12a | `sys.status.query` 的 Wi-Fi SSID | 验证 Wi-Fi 名称查询是否触发 Location 权限 | 在真实网络和权限环境验证 |
| 47a | `file.find` 的时间范围、kind、HUD | 验证 Spotlight 时间/类型查询，并决定无 HUD 时的替代展示 | 完成参数与真实环境验收 |

## 明天处理建议

1. 先处理不需要安装依赖的产品决策：20、21、23、31、35、44、46、48。
2. 再处理权限和真实设备验证：12a、33、34、42、45、47a。
3. 每次只解锁一个能力，按“需求确认 → TDD → 真实验收 → 文档 → commit → annotated tag”流程执行。

## 明确排除项

私有 API、Accessibility/TCC、屏幕录制、网络/蓝牙切换、电源、Shell、批量文件写入和删除类能力不在等待清单中；详细原因见 [SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md)。
