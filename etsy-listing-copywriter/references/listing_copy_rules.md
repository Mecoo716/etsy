# Etsy Listing 文案 v5 规则

## 来源

只使用机器合同精确声明的产品分析、视觉锁定、主题、设计和正式图片。发现材质、尺寸、数量、SKU、个性化、变体或制作事实冲突时使用 `BLOCKED`，不得选择更有营销力但证据较弱的说法。

## 英中逐项

Title、13 Tags、Description 五段、Variations、Custom options、Category Attributes、Manual Listing Fields 和七页签每个英文拟填值都紧邻中文翻译。中文只供内部核对，不复制到 Etsy 英文栏位。

确定性校验比较数字、单位、SKU、尺寸、数量和选项值；语义是否忠实由 `Bilingual Review Status` 单独记录。只有含汉字不代表翻译正确。

## Title 与 Tags

- Title 最长 140 字符，前 40 字符清楚表达产品和购买意图。
- Tags 正好 13 个，每个不超过 20 字符。
- 禁止完全重复和只有单复数差异的低价值重复。
- 字符数按英文实际值计算。

## Description

按 Hook、Identity、Value、Specs、CTA 输出。中文保留英文中的尺寸、数量、材质、选项、限制和 CTA，不新增事实或承诺。

## Variations

- 当前通用上架最多使用 2 个变体轴；第 3 轴只有在目标账号和上架工具明确启用 Etsy 三轴能力时才允许。
- 每个变体轴记录 Property ID、英文名称、中文翻译、Scale ID、英文选项、中文翻译、是否关联图片，以及价格、数量、SKU、处理模板是否随该轴变化。
- 每个可销售组合记录父 SKU、子 SKU、各轴值、价格、数量、处理模板、启用状态和关联图片序号。
- 价格是组合总价，不是加价；未知价格、库存或处理模板必须阻塞，不得继承或均分猜测。

## Custom options

- 使用 Etsy 新 `personalization_questions`，不得输出旧版 `personalization_is_required`、`personalization_char_count_max` 或 `personalization_instructions`。
- 每个 Listing 最多 5 项；类型只允许 `text_input`、`dropdown`、`unlabeled_upload`、`labeled_upload`。
- 标题 1–45 字符；Instructions 最多 120 字符。`text_input` 字符上限为 1–1024。
- `dropdown` 提供 1–30 个唯一选项，每个英文标签 1–20 字符。
- 每个 Listing 最多 1 个上传问题；允许 1–10 个文件。`labeled_upload` 至少 2 个文件，标签数量必须等于文件数，每个标签 1–45 字符。
- Add-on price 只允许在 `required = No` 的 `text_input` 使用；数值为 0.20–500.00 USD 等值。价格未知时保持待确认。
- 不支持定制时写 `Custom Options Status: Not available`，不得虚构买家输入字段。

## 类目属性与完整字段

- 类目属性逐行记录 property/value/scale 的名称与 ID；ID 未核验时阻塞，不得用营销词替代。
- 完整字段同时覆盖店铺币种、履约模板名称与 ID、生产伙伴名称与 ID、重量尺寸、海关、GPSR、税务、店铺分区、置顶和是否接受定制订单。
- 店铺绑定字段未知时由 handoff 或目标店铺确认，文案可 PASSED，但 Listing Readiness 必须为 NEEDS_CONFIRMATION。

## 七页签

覆盖图片与视频、类目、商品详情、商品选项、价格与配送、制作方式、设置。图片与视频页只引用上游；价格只引用独立定价技能的确认结果。

必需字段待确认时英文写 `Pending manual confirmation`、中文写 `待人工确认`，状态写 `待人工确认`，并同步 `Blocking Fields`。

## Readiness

- 无阻塞：`READY`
- 内容通过但发布字段待确认：`NEEDS_CONFIRMATION`
- 事实冲突或上游失败：`BLOCKED`

文案可以 `PASSED + NEEDS_CONFIRMATION`，但不得写成可发布。完成后必须同时通过文案 Python v5 校验和中央 PD-05 校验。

## 禁止

不得虚构授权、品牌关系、材质、工艺、环保、安全、包装、折扣、库存、配送承诺、生产伙伴或 GPSR 信息。不得生成或修改图片、视频、handoff、草稿、上传或发布产物。
