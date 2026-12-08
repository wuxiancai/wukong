# Top 50 意图覆盖报告

生成时间：2026-12-09 01:57:03 +0800（Asia/Shanghai）

## 范围

- 本报告覆盖 `docs/Top 50 意图清单.md` 的全部 50 项意图，并包含 4 项冻结版补充意图。
- 实现范围是归一化、护栏、意图匹配、槽位、风险与路径识别，不因识别直接执行系统操作。
- `80 条规则` 缺失或仅有部分的意图，按 Top 50 示例补充“仅识别、不执行”规则，并在“规则来源”列标明。
- 既有音量、状态、朗读、应用和文件等执行入口保持原逻辑；未接入执行的意图只返回安全识别提示。

## 汇总

- Top 50 意图：50/50；补充意图：4；回归 fixture：54
- 正例：108
- 负例：324
- 测试样本合计：432
- 每条意图：正例 ≥2；陈述、疑问、否定负例各 ≥2。
- Top 50 文档示例：254/254 命中预期意图。

## 快路径基线

- Fixture 正例：108；fast 79；escalate 29；快路径占比 73.1%。
- Top 50 文档示例：254；fast 180；escalate 74；快路径占比 70.9%。
- Fixture 负例：324；任何意图命中 0；fast 命中 0（0.00%）。
- 该 corpus 按 Top 50 意图均衡取样并加入冻结版补充意图，不代表真实用户请求分布；0 个 fixture 误触发不等于线上误触发率为 0。
- 冻结版 `⟨F-20⟩` 快路径阈值和 `⟨F-28⟩` 负样本规模尚未回填，本报告只建立可复现测量基线。

## 明细

| 序号 | 层级 | 意图 | 名称 | 识别状态 | 执行状态 | 规则来源 | 文档示例 | 正例 | 负例 | 合计 |
| ---: | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| 01 | L1 | `sys.volume.set` | 设定音量 | COMPLETE | 已接入现有执行 | R001-R004 | 6 | 2 | 6 | 8 |
| 02 | L1 | `sys.volume.relative` | 音量增减 | COMPLETE | 已接入现有执行 | R005-R007 | 5 | 2 | 6 | 8 |
| 03 | L1 | `sys.volume.mute` | 静音 | COMPLETE | 已接入现有执行 | R008-R009 | 5 | 2 | 6 | 8 |
| 04 | L1 | `sys.brightness.set` | 屏幕亮度 | COMPLETE | 仅识别，不执行 | R010-R012 | 5 | 2 | 6 | 8 |
| 05 | L1 | `sys.appearance.toggle` | 外观模式 | COMPLETE | 已接入现有执行 | R013-R015 | 5 | 2 | 6 | 8 |
| 06 | L1 | `sys.network.wifi` | Wi-Fi 开关 | COMPLETE | 仅识别，不执行 | R016 | 5 | 2 | 6 | 8 |
| 07 | L1 | `sys.network.bluetooth` | 蓝牙开关 | COMPLETE | 仅识别，不执行 | R017 | 5 | 2 | 6 | 8 |
| 08 | L1 | `sys.focus.set` | 专注模式 | COMPLETE | 仅识别，不执行 | R018-R019 | 5 | 2 | 6 | 8 |
| 09 | L1 | `sys.screenshot` | 截图 | COMPLETE | 已接入现有执行 | R020-R021 | 5 | 2 | 6 | 8 |
| 10 | L1 | `sys.power` | 电源与锁屏 | COMPLETE | 仅识别，不执行 | R022 | 5 | 2 | 6 | 8 |
| 11 | L1 | `sys.media.control` | 媒体控制 | COMPLETE | 已接入现有执行 | R023-R024 | 5 | 2 | 6 | 8 |
| 12 | L1 | `sys.status.query` | 状态查询 | COMPLETE | 部分执行已接入 | R025-R026 | 6 | 2 | 6 | 8 |
| 13 | L2 | `text.dictate` | 口述输入 | COMPLETE | 已接入现有执行 | R027-R029,R038 | 5 | 2 | 6 | 8 |
| 14 | L2 | `text.edit.delete` | 删除文本 | COMPLETE | 已接入现有执行 | R030-R033 | 5 | 2 | 6 | 8 |
| 15 | L2 | `text.edit.undo` | 文本撤销 | COMPLETE | 已接入现有执行 | R034-R035 | 5 | 2 | 6 | 8 |
| 16 | L2 | `text.rewrite.tone` | 语气改写 | COMPLETE | 已接入现有执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 17 | L2 | `text.rewrite.length` | 缩写扩写 | COMPLETE | 已接入现有执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 18 | L2 | `text.translate` | 文本翻译 | COMPLETE | 已接入现有执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 19 | L2 | `text.format` | 文本格式化 | COMPLETE | 已接入现有执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 20 | L2 | `text.read_aloud` | 朗读文本 | COMPLETE | 部分执行已接入 | R036-R037,Top50 补充 | 5 | 2 | 6 | 8 |
| 21 | L3 | `app.open` | 打开应用 | COMPLETE | 已实现，等待 GUI 真实验收 | R039-R040 | 6 | 2 | 6 | 8 |
| 22 | L3 | `app.quit` | 退出应用 | COMPLETE | 仅识别，不执行 | R041-R042 | 5 | 2 | 6 | 8 |
| 23 | L3 | `app.switch` | 切换应用 | COMPLETE | 仅识别，不执行 | R043-R044 | 5 | 2 | 6 | 8 |
| 24 | L3 | `window.tile` | 窗口分屏 | COMPLETE | 仅识别，不执行 | R045-R046 | 5 | 2 | 6 | 8 |
| 25 | L3 | `window.size` | 窗口大小 | COMPLETE | 仅识别，不执行 | R047-R048 | 5 | 2 | 6 | 8 |
| 26 | L3 | `window.move_display` | 跨屏移动 | COMPLETE | 仅识别，不执行 | R049 | 5 | 2 | 6 | 8 |
| 27 | L3 | `window.layout_multi` | 多应用布局 | COMPLETE | 部分执行已接入 | Top50 补充 | 5 | 2 | 6 | 8 |
| 28 | L3 | `tab.manage` | 标签页管理 | COMPLETE | 部分执行已接入 | R050-R053 | 5 | 2 | 6 | 8 |
| 29 | L3 | `tab.navigate` | 标签页切换 | COMPLETE | 部分执行已接入 | R054-R055 | 5 | 2 | 6 | 8 |
| 30 | L3 | `app.menu_invoke` | 菜单调用 | COMPLETE | 仅识别，不执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 31 | L3 | `browser.search` | 浏览器搜索 | COMPLETE | 仅识别，不执行 | R059,Top50 补充 | 5 | 2 | 6 | 8 |
| 32 | L3 | `window.hide_others` | 隐藏窗口 | COMPLETE | 仅识别，不执行 | R056-R058 | 5 | 2 | 6 | 8 |
| 33 | L4 | `shortcut.run` | 运行快捷指令 | COMPLETE | 仅识别，不执行 | R063 | 5 | 2 | 6 | 8 |
| 34 | L4 | `shortcut.list` | 列出快捷指令 | COMPLETE | 已接入现有执行 | R064 | 5 | 2 | 6 | 8 |
| 35 | L4 | `custom.alias.create` | 创建语音别名 | COMPLETE | 仅识别，不执行 | R067 | 5 | 2 | 6 | 8 |
| 36 | L4 | `shell.run` | 执行白名单命令 | COMPLETE | 仅识别，不执行 | R065-R066 | 5 | 2 | 6 | 8 |
| 37 | L5 | `screen.explain` | 解释屏幕内容 | COMPLETE | 仅识别，不执行 | R071,Top50 补充 | 5 | 2 | 6 | 8 |
| 38 | L5 | `screen.summarize` | 总结屏幕内容 | COMPLETE | 仅识别，不执行 | R072,Top50 补充 | 5 | 2 | 6 | 8 |
| 39 | L5 | `screen.extract` | 提取屏幕文本 | COMPLETE | 仅识别，不执行 | R069,Top50 补充 | 5 | 2 | 6 | 8 |
| 40 | L5 | `screen.qa` | 屏幕问答 | COMPLETE | 仅识别，不执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 41 | L5 | `screen.translate` | 翻译屏幕内容 | COMPLETE | 仅识别，不执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 42 | L6 | `agent.multi_action` | 多动作编排 | COMPLETE | 仅识别，不执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 43 | L6 | `agent.cross_app_transfer` | 跨应用搬运 | COMPLETE | 仅识别，不执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 44 | L6 | `agent.undo_last` | 撤销智能体动作 | COMPLETE | 仅识别，不执行 | R076 | 5 | 2 | 6 | 8 |
| 45 | L6 | `agent.stop` | 中止任务 | COMPLETE | 仅识别，不执行 | R073-R074 | 5 | 2 | 6 | 8 |
| 46 | L6 | `session.control` | 会话控制 | COMPLETE | 部分执行已接入 | R075,R077-R078 | 6 | 2 | 6 | 8 |
| 47 | L7 | `file.find` | 查找文件 | COMPLETE | 部分执行已接入 | R079 | 5 | 2 | 6 | 8 |
| 48 | L7 | `file.open` | 打开文件 | COMPLETE | 仅识别，不执行 | R080,Top50 补充 | 5 | 2 | 6 | 8 |
| 49 | L7 | `file.organize` | 整理文件 | COMPLETE | 仅识别，不执行 | Top50 补充 | 5 | 2 | 6 | 8 |
| 50 | L7 | `file.trash` | 删除到废纸篓 | COMPLETE | 部分执行已接入 | Top50 补充 | 5 | 2 | 6 | 8 |
| 51 | L2 | `text.edit.repeat` | 重复上次口述 | COMPLETE | 已接入现有执行 | R081 | 0 | 2 | 6 | 8 |
| 52 | L1 | `sys.inputmethod.switch` | 切换输入法 | COMPLETE | 已接入现有执行 | R060 | 0 | 2 | 6 | 8 |
| 53 | L1 | `sys.nightshift.set` | 夜览 | COMPLETE | 已接入现有执行 | R061 | 0 | 2 | 6 | 8 |
| 54 | L1 | `sys.keyboard_brightness.set` | 键盘背光 | COMPLETE | 已接入现有执行 | R062 | 0 | 2 | 6 | 8 |

## 规则缺口

- 80 条规则没有完整对应项：`text.rewrite.tone`、`text.rewrite.length`、`text.translate`、`text.format`、`window.layout_multi`、`app.menu_invoke`、`screen.qa`、`screen.translate`、`agent.multi_action`、`agent.cross_app_transfer`、`file.organize`、`file.trash`。
- 仅在部分槽位上存在 80 条规则：`text.read_aloud`、`browser.search`、`screen.extract`、`file.find`、`file.open`。
- 上述缺口已按 Top 50 示例补充识别规则；未因此获得系统执行授权。

## 验证

```bash
.venv/bin/python -m pytest tests/test_intent_matcher.py -q
.venv/bin/python -m pytest tests/test_intent_coverage_report.py -q
.venv/bin/python -m pytest -q
.venv/bin/python tools/generate_intent_coverage.py
```

预期：54 项均有 2 个正例和 6 个负例；完整回归全绿；本文件由脚本重新生成且内容一致。
