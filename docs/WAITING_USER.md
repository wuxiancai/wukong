# 等待产品负责人处理

最后更新：2026-12-05 09:55:25（Asia/Shanghai）

以下剩余 9 项需要真实听感、GUI 观察、权限配置、产品决策或安全确认。自动开发已跳过，必须逐项取得授权。

| Top 50 | 能力 | 需要用户处理的事项 | 解锁条件 |
|---:|---|---|---|
| 21 | `app.open` | 已选方案 A，Terminal 为授权测试 App；需批准 Spotlight 精确解析与固定路径打开短设计 | 批准 `docs/superpowers/specs/2026-12-05-app-open-design.md` |
| 23 | `app.switch` | 人工观察应用切换并确认 GUI 路线 | 明确授权与验收环境 |
| 31 | `browser.search` | 确认默认浏览器行为和人工验收方式 | 人工打开测试 URL |
| 33 | `shortcut.run` | 准备测试 Shortcut 并完成 SP-12 权限验证 | 指定 Shortcut，确认自动化权限 |
| 35 | `custom.alias.create` | 确认别名持久化格式、冲突规则和交互 | 产品决策完成 |
| 42 | `agent.multi_action` | 确认多步风险、确认点和失败恢复 | SP-14/18 完成 |
| 44 | `agent.undo_last` | 设计撤销栈、可逆范围和跨动作语义 | 产品与技术方案确认 |
| 45 | `agent.stop` | 完成 SP-02 barge-in 和真实音频测试 | 人工验证停播延迟 |
| 48 | `file.open` | 人工观察 Finder/目标 App 打开结果 | 确认 GUI 路线和验收方式 |

## 已完成

| Top 50 | 能力 | 结果 |
|---:|---|---|
| 46 | `session.control` | T28 已完成连续会话、静音/恢复朗读、上一回复重播和退出安全子集；语速、详细程度和朗读中打断仍未授权 |
| 20 | `text.read_aloud` | T29 已完成剪贴板、上一条回复和长文本确认，并通过复审后的普通与选项样式短文本复验；选中文本、barge-in 和语速调整仍未授权 |

## 后续处理建议

1. 先处理不需要安装依赖的产品决策：21、23、31、35、44、48。
2. 再处理权限和真实设备验证：33、42、45。
3. 每次只解锁一个能力，按“需求确认 → TDD → 真实验收 → 文档 → commit → annotated tag”流程执行。

## 明确排除项

私有 API、Accessibility/TCC、屏幕录制、网络/蓝牙切换、电源、Shell、批量文件写入和删除类能力不在等待清单中；详细原因见 [SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md)。
