---
name: etsy-listing-copywriter
description: Use for PD-05-v2 Etsy physical-product copy after official listing images pass validation, or to revise an existing listing_copy.md from confirmed facts. Produce Listing Copy Contract 2026-08-04-v5 with English buyer-facing values and adjacent Chinese translations for title, exactly 13 tags, description, structured variations, up to five typed Custom options, category attributes, complete physical-listing fields, and all seven Etsy backend pages; enforce current Etsy API constraints, bilingual consistency, and readiness blockers while leaving media, pricing calculation, handoff, drafts, upload, RPA, and publishing to their owners.
---

# Etsy Listing 文案写作

## 合同

使用 `assets/templates/listing_copy.md`，输出到 Listing 单元 `04_Listing文案/listing_copy.md`：

- `Product Development Contract: 2026-08-03-v2`
- `Stage Contract: PD-05-v2`
- `Listing Copy Contract: 2026-08-04-v5`

只读取机器合同声明的产品、主题、设计和正式图片 Artifact。图片与视频页只引用其他技能交付，本技能不生成、修改、排序或上传媒体。

## 输出要求

- 英文 Title 不超过 140 字符，并提供忠实中文翻译。
- 正好 13 个英文 Tags，每个不超过 20 字符，每项提供中文翻译。
- Description 使用 Hook、Identity、Value、Specs、CTA 五段，每段英中相邻。
- 使用 `references/etsy_listing_fields.md` 的统一字段合同，覆盖 Materials、Styles、Attributes、Occasion、Recipient、Category、Taxonomy ID、Price、Currency、Quantity、Shipping、Processing、Variations、Custom options、SKU、制作方式、生产伙伴、续订、税务、店铺分区、物流尺寸、海关和 GPSR。
- Variations 必须输出变体轴和可销售组合；当前默认最多 2 轴。只有目标 Etsy 账号及上架工具明确支持三轴时，才允许填写第 3 轴。
- Custom options 使用 Etsy 新 `personalization_questions` 结构，最多 5 项，类型只使用 `text_input / dropdown / unlabeled_upload / labeled_upload`；不得再生成旧版单一 personalization 字段。
- 完整覆盖 Etsy 七个后台页签，明确必填性质、事实来源、状态和责任方。
- 数字、单位、SKU、尺寸、数量和选项值在中英文之间保持一致。
- `Bilingual Review Status` 单独记录人工语义复核，不用“包含汉字”代替翻译正确。

价格及变体价格只引用独立定价技能的已确认结果；没有结果时填写 `Pending manual confirmation / 待人工确认` 并进入阻塞清单。

SKU 只能读取已预留机器合同值；不得写“由 handoff 分配”。数字和单位校验必须覆盖 `15mm`、`3in` 等数字与单位相连的写法。

## 状态

发布必需字段未确认时允许 `Stage Status: PASSED`，但必须：

- `Listing Readiness: NEEDS_CONFIRMATION`
- `Blocking Fields` 列出每个待确认字段
- 文案状态不得表述为可发布

事实冲突时使用 `BLOCKED`；无阻塞时才使用 `READY`。完成后运行 `scripts/validate_listing_copy.py`，再运行中央 `--stage copy`。两个校验都通过才允许进入下一阶段。旧 v4 文案必须返工，不得混用已废弃 personalization 字段。

## 边界

不做图片、视频、定价计算、handoff、Etsy 草稿、上传、RPA 或发布。
