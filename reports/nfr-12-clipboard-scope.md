# NFR-12：剪贴板范围核对（7b6ee05）

冻结 PRD 的剪贴板完整恢复率 100% 对应 SP-09 文本插入。SP-09 的 Plan B 允许禁用剪贴板兜底；终版现有一般口述、重复文本的路径是上下文 AX 替换或 AXSelectedText，不临时保存、清空、粘贴或恢复剪贴板。标准控件不可写或上下文失效时就停止；不扩大工具和权限范围。

- 自动证据：使用已有 AX 边界和合成回复，覆盖 AXSelectedText 写失败、AX 上下文替换失败、写前令牌已变。断言仅尝试预期 AX 请求，而且不会启动剪贴板或键盘命令。另复用已有朗读取消与静音不读测试：只丢弃待朗读的副本，不执行写入。
- 这不是多格式恢复率实测。当前生产文本路径的 **恢复触发次数为 0**；不得写成 0/0 = 100%。若正式发布采用禁用兜底的 Plan B，应确认验收口径是否改为“不触碰剪贴板”，再用预置的普通文本、富文本、图像和文件 URL 按类型及原始值比较受支持操作失败/中止前后（使用合成剪贴板，不用用户现有内容）。

## 与 SP-09 分开：明确的截图／历史复制

- 这是用户主动请求的新内容覆盖，不是插入时的临时粘贴。选区取消或会话保护在发布前拒绝时，已用替身确认不会调用复制。
- 截图发布返回 `CLIPBOARD_WRITE_FAILED` 时的替身测试证明：不报告成功、不重试写入、清理临时截图。现在提示可改存文件。
- **尚未证明系统拒绝最终写入时原内容仍在。** `native/permission_helper.swift` 在原生复制时先 `clearContents()`，再 `writeObjects`；若后者失败，前者可能已清空原内容。历史复制同样先清空再 `setString`，未做底层失败注入。仅静态确认风险，不接触真实剪贴板，不以替身假定系统可回滚。
- 现有无需读原剪贴板的替代路径：截图明确保存到支持的目录。若将底层发布也纳入完整恢复，先确定是否有可验证的原子替换语义；不为了恢复而默认读取或缓存用户的全部剪贴板内容，也不能用“先备份再覆盖”假定跨进程并发安全。

验证（隔离树、禁网、无新增权限）：`pytest -q tests/test_permissions.py tests/test_pipeline.py -k 'failed_or_stale_ax_dictation_does_not_fall_back_to_clipboard or screenshot_clipboard_publication_failure or test_selection_cancel_returns_cancelled_without_copy or test_screenshot_is_not_published_if_session_changes_during_capture or test_cancel_discards_pending_clipboard or test_silent_mode_does_not_read_clipboard'`，6 passed，5 subtests passed。
