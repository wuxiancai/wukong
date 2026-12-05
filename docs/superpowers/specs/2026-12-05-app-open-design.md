# 安全打开应用短设计

最后更新：2026-12-05 09:55:25（Asia/Shanghai）

状态：等待产品负责人批准

## 意图与原因

增加 R1 级 `app.open` 安全子集：用户明确说出“打开/启动/运行某应用”时，先用 Spotlight 校验真实安装路径，再通过 macOS 官方 `/usr/bin/open` 打开。该能力不得使用 Accessibility、System Events、AppleScript 或模糊猜测。

## 目标

- 支持“打开 Safari”“启动 Xcode”“开个终端”“open Chrome”等明确表达。
- 支持任意已安装应用的精确名称；名称先解析为唯一 `.app` 路径再打开。
- 支持少量明确别名，例如“终端/命令行→Terminal”“代码/编辑器→Visual Studio Code”。
- 未安装、名称歧义、疑似网址或文件路径时不执行，并给出简短提示。
- Terminal 作为产品负责人指定的无风险真实验收 App。

## 非目标

- 不实现 `app.switch`、`app.quit`、窗口、菜单或标签页控制。
- 不实现“浏览器”这一默认浏览器别名；默认浏览器行为留给 `browser.search` 单独确认。
- 不运行已安装即可执行的任意脚本，不打开普通文件或文件夹；这些留给 `file.open`。
- 不做模糊匹配、拼音猜测或“最接近应用”自动执行。
- 不引入新第三方依赖。

## 方案

### A. Spotlight 精确发现 + 已解析路径打开

将应用名规范化并检查危险字符，查询 `kMDItemContentType == 'com.apple.application-bundle'` 且 `kMDItemFSName == '<name>.app'`。只接受唯一真实路径，并用固定参数调用 `/usr/bin/open <path>`。

### B. 常见 App 静态白名单

只允许 Terminal、Safari、TextEdit 等固定 bundle。简单，但无法覆盖“任意已安装的精确应用名”，不采用。

### C. 任意名称直接交给 `open -a`

实现简单但歧义和选项注入风险高，不采用。

## 已选方案

产品负责人选择 A，并授权 Terminal 作为真实验收 App。

## 命令与别名

支持锚定形式：

```text
打开 <应用>
开启 <应用>
启动 <应用>
运行 <应用>
open <应用>
launch <应用>
开个 <应用>
开一下 <应用>
来一个 <应用>
打开一下 <应用>
```

首版别名：

| 用户说法 | 解析目标 |
|---|---|
| 终端、命令行 | Terminal |
| 文本编辑 | TextEdit |
| 备忘录、笔记 | Notes |
| 访达 | Finder |
| 代码、代码编辑器、编辑器 | Visual Studio Code |
| Safari | Safari |
| Chrome、谷歌浏览器 | Google Chrome |
| Xcode | Xcode |
| 微信 | WeChat |
| 音乐 | Music |
| 邮件 | Mail |

未列入别名的精确应用名仍可由 Spotlight 解析。

## 安全处理

- 应用名使用 NFKC、去首尾空白；拒绝空值、超过 80 字符、路径分隔符、引号、反斜杠和前导 `-`。
- 拒绝 URL、普通文件后缀以及“文件夹/文件/窗口/标签页”等目标。
- Spotlight 查询只使用清洗后的单个应用名；查询失败或结果为空不执行。
- 结果去重后必须恰好一个 `.app` 路径；多个结果返回“找到多个应用，请说完整名称”。
- `/usr/bin/open` 只接收解析后的绝对路径，不接收原始用户字符串作为选项。
- 不在命令行外壳中拼接名称，使用固定 argv 列表。

## 交互

成功：

```text
用户：开个终端
终端：命中应用打开快路径
终端：助手回复：已打开 Terminal
```

未找到：

```text
终端：助手回复：没有找到 Photosop，可能未安装
```

歧义或路径类：

```text
终端：助手回复：找到多个 Terminal 应用，暂未打开
```

执行失败：

```text
终端：助手回复：打开 Terminal 失败
```

## 路由

新处理器位于现有朗读、会话控制之后，音量/状态/文件/快捷指令/LLM 之前。命令行必须是完整锚定表达；“帮我写：打开 Safari 然后搜索天气”必须继续交给口述/LLM，不能打开应用。

## 验收

自动化：

- 精确名称、别名、中英文命令和唯一路径成功。
- 未安装、多结果、非法名称、URL、文件/文件夹、负例句子不调用 `/usr/bin/open`。
- `open` 只收到解析后的绝对 `.app` 路径。
- `open` 失败返回中文提示，不崩溃。
- 朗读、会话、状态、文件、快捷指令和 LLM 分流不回归。

真实人工：

- 产品负责人运行 `python main.py`，说“开个终端”。
- 应显示“命中应用打开快路径”和“已打开 Terminal”；Terminal 位于前台或已激活。
- 产品负责人确认没有出现 Accessibility、Automation 或管理员权限弹窗。
