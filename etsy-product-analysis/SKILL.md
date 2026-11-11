---
name: etsy-product-analysis
description: Use for PD-01-v2 of portable Etsy physical-product development. Inspect caller-supplied product facts and AGENTS.md, decide THEME or DIRECT sales mode, identify a registered extension, produce the product analysis, visual lock, status, production index, design-asset plan, listing-image role plan, and product_contract.json; block with NEEDS_INPUT when the plans cannot be determined from evidence.
---

# Etsy 产品分析

## 输出合同

使用本技能 `assets/templates` 中的四份 Markdown 模板，并在产品根目录创建 `product_contract.json`。合同为 `PD-01-v2` 和 `2026-08-03-v2`。

产品根目录由调用方传入。先读取产品原始信息、产品 `AGENTS.md`、已有事实和旧产出；不得假定固定盘符或项目目录。

## 必需决策

- 确认真实产品、材质、尺寸、数量、用途、结构、个性化、变体和证据路径。
- 判定 `THEME` 或 `DIRECT`。
- 只从扩展注册表选择 `NONE / ACRYLIC-15MM-v2 / USMJ-v2`。
- 生成设计资产计划和 Listing 图片角色计划。
- 每个计划图位记录触发条件、用途、证据来源精确路径、文件名和是否正式资产。

图片角色从主图、尺寸、个性化、变体、包含内容、材质工艺、比例、使用方式、包装和不同购买场景中按事实触发并去重。不存在统一图片数量；没有证据支持的角色不得添加。

## 状态

计划与数量确定后才把两份阶段 Artifact 标为 `PASSED`。销售模式、正式设计数量或图片角色计划未确定时使用 `NEEDS_INPUT`，同步具体阻塞项，不得进入生图。

成品直售型在本阶段初始化固定 Listing 单元，先调用总控的 `reserve_sku.py`，把主题分析和设计 Artifact 标为 `SKIPPED`。主题开发型在主题确认后由 `$etsy-theme-analysis` 预留 SKU。

完成后计算四份产品级 Artifact 的 SHA256，在 `product_contract.json` 同步每项 `stage_contract`、状态和路径，再运行中央 `--stage product` 校验。DIRECT 产品只有在固定 Listing 单元、Reservation ID 和两个 `SKIPPED` Artifact 都已初始化后才能通过 PD-01。

## 边界

不生成主题、设计、Listing 图片、文案、视频或 handoff。产品专属事实写入产品文件，不写入本技能。
