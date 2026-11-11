---
name: etsy-listing-handoff
description: Use for PD-07-v2 after all applicable Etsy product-development stages pass. Dynamically generate listing_manifest.md and a bilingual manual Etsy handoff from exact machine-contract artifacts and official image rows; validate and synchronize the already-reserved SKU, production sources, v5 title, description, 13 tags, variations, typed Custom options, category attributes, complete listing fields, compliance, readiness, and blockers. Never allocate a new SKU or create drafts, uploads, RPA, videos, or published listings.
---

# Etsy Listing 人工上架交接

## 前置门槛

先运行中央校验到视频阶段；用户明确跳过视频时使用 `--skip-video`。不得根据文件存在判断完成。

SKU 必须已经由主题分析或成品直售初始化原子预留，并在机器合同保存 `sku_reservation_id`。本技能只校验、同步和在完成后将预留状态更新为 `COMMITTED`；禁止计算或分配下一个 SKU。

## 输出

使用本技能模板创建：

- `06_上架追踪/listing_manifest.md`
- `06_上架追踪/人工上架表.md`

更新产品分析技能拥有的 `上架生产索引.md` 和 `项目状态.md`，然后重新计算相关 SHA256 并写回两个机器合同。

人工上架表必须从 `assets.images` 动态生成图片行，只写 `role: official`，数量不固定；顺序、路径和 SHA256 必须一致。

同时核对 `asset_counts`、每个 Artifact 的 `stage_contract`、Listing manifest 的 Artifact 哈希表与正式图片顺序表。Title、Description 五段、Tags、Variations、Custom options、Category Attributes、Compliance and Customs 和七页签字段必须与 v5 文案逐项一致，空壳 manifest 不能通过。

## 必需内容

PD-07 校验 Title、Description 五段、13 Tags、图片顺序、类目、价格、数量、SKU、变体、typed Custom options、类目属性、Who made、What is it、When made、生产伙伴、续订、配送、处理时间、退货、海关、GPSR、生产源文件和状态一致性。旧单一 Personalization、空表、占位符、缺制作方式或缺生产源文件都失败。

价格、库存、配送或店铺配置未确认时，阶段可以 `PASSED`，但 `Listing Readiness` 必须为 `NEEDS_CONFIRMATION` 且 `blocking_fields` 完整。只有无阻塞时才为 `READY`。

完成后先运行 `scripts/validate_handoff.py`，再运行中央 `--stage handoff`。产品族 handoff 审计会由扩展注册表自动执行。

## 边界

仅供人工复制和追溯。不创建 Etsy 草稿、不上传、不执行 RPA、不生成视频、不发布。
