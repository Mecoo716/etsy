---
name: etsy-theme-analysis
description: Use for PD-02-v2 only on confirmed theme-development Etsy products. Atomically reserve the SKU before creating the listing unit, analyze buyer intent and design decisions, define exact official design assets and date provenance, initialize listing_unit_contract.json, and block rather than generating when the design mode or count lacks evidence. Do not use for DIRECT products.
---

# Etsy 主题分析

## 前置门槛

仅处理用户确认或项目状态选中的单一主题。先读取产品机器合同、产品事实、视觉锁定和产品 `AGENTS.md`。

创建主题目录前调用总控 `scripts/reserve_sku.py`，记录 `SKU` 和 `reservation_id`，再创建 `<SKU>_<EnglishName>`。已有旧命名目录可以保留，但机器合同必须标记 `legacy_directory: true`。

成品直售型不得创建主题分析，机器合同中本 Artifact 必须为 `SKIPPED`。

## 输出

- `01_主题分析/主题分析.md`，使用本技能模板和 `PD-02-v2`。
- Listing 单元根目录 `listing_unit_contract.json`。

机器合同必须预置七个标准 Artifact 的 `stage_contract`，并初始化 `asset_counts`；主题阶段写入正式设计计划数量，但 `design_accepted` 只有设计验收后才能增加。
- 项目状态与产品索引中的 SKU 预留记录。

主题分析必须确认买家意图、场景、关键词方向、个性化、设计模式、正式设计数量、资产文件名、证据来源和日期来源。

日期只使用 `NONE / SAMPLE_CURRENT / BUYER_PROVIDED / EVENT_CONFIRMED`。只有 `SAMPLE_CURRENT` 必须等于执行当天；买家日期和已确认活动日期记录在 `Confirmed Date`。

设计模式或正式数量无法从证据确定时写 `Stage Status: NEEDS_INPUT`，不得进入设计生成。确认后计算 SHA256、更新机器合同并运行中央 `--stage theme --mode theme`。

## 扩展

若产品族为 `USMJ-v2`，主题阶段还必须在机器合同声明 Tile Map 的精确相对路径和 SHA256，并通过麻将主题阶段审计。

## 边界

不生成正式设计、Listing 图片、文案、视频或 handoff。
