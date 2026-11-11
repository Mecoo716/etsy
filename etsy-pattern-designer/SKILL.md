---
name: etsy-pattern-designer
description: Use for PD-03-v2 only on THEME Etsy products with a passed theme analysis. Produce the exact planned official stage-02 assets, record role, portable path, SHA256, counts, dimensions where relevant, and date provenance in the design manifest and listing-unit machine contract, then run registered product-family design gates. Do not use for DIRECT products.
---

# Etsy 02 阶段设计

## 输入与输出

读取产品 `AGENTS.md`、视觉锁定、`listing_unit_contract.json` 和已通过的主题分析。使用本技能 `02_stage_design_manifest.md` 模板，执行 `PD-03-v2`。

只生成主题计划中列出的正式资产。每个正式资产在机器合同 `assets.design` 中记录：

- `role: official`
- Listing 单元相对路径
- SHA256
- 用途和顺序

同步更新 `asset_counts.design_expected` 与 `asset_counts.design_accepted`；通过时两者必须与正式设计资产条目数一致。

preview、overview、原始生成图、审计图和版本存档使用非正式 role，不计入正式数量。

## 硬规则

- 方案数量未知时保持 `NEEDS_INPUT`，不得生成。
- `Expected Asset Count`、`Accepted Asset Count` 和机器合同正式条目数必须一致。
- 日期使用 `Date Source`；不得把买家日期或活动日期强制改成当天。
- 可见买家文字默认英文，产品结构和生产区域服从产品事实。
- 正式视觉生成使用当前部署环境提供的 image2 CLI；不得把私有凭证写入技能或产品交付。
- 成品直售型本阶段为 `SKIPPED`。

产品族扩展在本阶段运行对应验证器。全部公共与扩展门禁通过后才标记 `PASSED` 并进入图片阶段。

## 边界

不生成 Listing 图片、文案、视频或 handoff。
