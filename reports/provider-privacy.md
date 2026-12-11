# LLM 供应商训练用途公开证据

最后核验：2026-12-07 01:45:28（Asia/Shanghai）

## 结论

当前代码默认 `LLM_PROVIDER=qwen` 指向：

```text
https://maas.qianwenaiapi.com/compatible-mode/v1
```

公开资料已经证明 Alibaba Cloud Model Studio 对客户数据有不训练承诺，但尚不能证明这个默认域名、当前账户和当前套餐属于同一服务条款范围。Qwen 面向消费者的公开条款还允许在未选择退出时使用内容训练模型。因此：

- 不能把 Model Studio 的“不用于训练”条款直接套到当前默认接口。
- FR-PRIV-08 继续保持未完成。
- App 的“允许云端问答”默认关闭门禁保持不变。

## 公开证据

### Alibaba Cloud Model Studio

[Security certifications and privacy](https://www.alibabacloud.com/help/en/model-studio/privacy-notice)，页面标注更新于 2026-10-11：

> Alibaba Cloud strictly protects your data privacy and will never use your data for model training.

[Data Retention Policy](https://www.alibabacloud.com/help/en/model-studio/data-retention-policy)：

> Without your separate consent, we will not use your business data (including inputs, outputs, and files) to train, fine-tune or improve any foundation model.

[百炼常见问题](https://www.alibabacloud.com/help/zh/model-studio/faq-about-alibaba-cloud-model-studio)：

> 阿里云严格保护数据隐私，绝不会将您的数据用于模型训练。

这些页面能证明 Model Studio 的公开政策，但当前代码使用的 `maas.qianwenaiapi.com` 不是这些页面所展示的 Model Studio API 域名。

### Qwen 消费服务

[Qwen Terms of Service](https://qwen.ai/termsservice) 说明服务可能使用 Content 改善服务并训练模型，并提供联系 `privacy@qwen.com` 退出训练的路径：

> We may use content to provide, maintain, and improve the Services and to develop other products and Services, including to train models.

> You may opt out of model training by notifying us at privacy@qwen.com.

[Qwen Privacy Policy](https://qwen.ai/privacypolicy) 说明不会直接用原始输入训练模型，但去标识化用户内容和反馈可用于模型训练与改进：

> we will not use your raw input data to directly train AI models

> Model training and improvement: De-identified user content, feedback data

这说明即使同属 Qwen 品牌，也不能在没有确认具体产品、账户条款和退出状态时宣称“不用于训练”。

## 仍需用户或账户控制台确认

1. `maas.qianwenaiapi.com` 的实际运营主体、服务条款和当前 API Key 所属套餐。
2. 当前账户是否默认关闭训练用途，或是否需要单独提交退出申请。
3. 条款是否覆盖应用请求的输入、输出、文件和错误上下文。
4. 若供应商不支持“不用于训练”，应切换供应商或永久保持云端问答关闭。

本报告只保存公开页面证据，不包含 API Key、账号信息或真实请求正文。
