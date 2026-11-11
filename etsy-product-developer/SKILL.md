---
name: etsy-product-developer
description: Use as the portable coordinator for Etsy physical-product development from a caller-supplied product root. Route theme-development, ready-to-sell direct-sale, and registered product-family extensions through PD-01-v2 to PD-07-v2; enforce exact JSON manifests, atomic SKU reservation, deterministic validation, conditional skips, and manual handoff while stopping before Etsy drafts, uploads, RPA, video generation, or publishing.
---

# Etsy 产品开发协调器

## 权威合同

执行前读取 `references/stage_contracts.md`。新建或返工产出统一使用：

- `Product Development Contract: 2026-08-03-v2`
- `PD-01-v2` 至 `PD-07-v2`
- 文案 `Listing Copy Contract: 2026-08-04-v5`
- 扩展 `USMJ-v2`、`ACRYLIC-15MM-v2`

产品根目录必须由调用方传入，不假定盘符、用户名或工作区。技能资源通过当前技能目录的相对路径定位。

## 单一职责

总控只负责读取状态、选择唯一下一阶段、调用阶段技能和运行校验。阶段模板只保存在对应阶段技能中；总控只保留：

- `assets/templates/product_contract.json`
- `assets/templates/listing_unit_contract.json`
- 平台策略和扩展注册表
- 中央校验、SKU 预留与迁移脚本

不得在总控复制产品分析、图片、文案或 handoff 模板。

## 必读顺序

1. 调用方传入的产品根目录与当前 Listing 单元。
2. 产品 `AGENTS.md` / `AGENTS.MD`。
3. `product_contract.json`。
4. `01_产品分析报告.md`、`01B_产品视觉锁定规范.md`、`项目状态.md`、`上架生产索引.md`。
5. 当前 Listing 单元的 `listing_unit_contract.json` 及其中声明的精确 Artifact 路径、`stage_contract`、`asset_counts`。
6. 当前用户指令。

不得递归选择“第一个匹配 Markdown”。机器校验只接受 JSON 中的精确相对路径和 SHA256。

## 七阶段路由

1. `$etsy-product-analysis`：产品事实、销售模式、产品族、设计资产计划、图片角色计划和产品机器合同。
2. `$etsy-theme-analysis`：仅主题开发型；先原子预留 SKU，再建立主题分析与 Listing 单元合同。
3. `$etsy-pattern-designer`：仅主题开发型；生成正式设计资产并记录 role、路径、SHA256、数量和日期来源。
4. `$etsy-listing-image-maker`：按事实触发的图片角色计划逐张完成正式图片。
5. `$etsy-listing-copywriter`：生成 v5 中英逐项文案、变体、Custom options、类目属性、合规海关和七页签字段映射。
6. `$etsy-product-video-prompt-writer`：生成 15 秒提示词文本；用户明确跳过时在机器合同记录 `SKIPPED` 和原因。
7. `$etsy-listing-handoff`：动态生成图片顺序和人工上架字段，只校验并同步已预留 SKU。

成品直售型固定把主题和设计 Artifact 标记为 `SKIPPED`，在初始化 `00_成品直售/DirectSale` 前预留 SKU，然后直接进入图片阶段。

## 状态规则

- `Stage Status`：`PENDING / RUNNING / PASSED / NEEDS_INPUT / BLOCKED / REWORK / SKIPPED`
- `Listing Readiness`：`READY / NEEDS_CONFIRMATION / BLOCKED`
- 阶段内容可以 `PASSED`，同时因价格、库存、配送或店铺设置等待确认而保持 `NEEDS_CONFIRMATION`。
- `READY` 不允许存在阻塞项；其他 readiness 必须列出具体 `blocking_fields`。
- 旧合同、缺少机器清单、缺少正式资产角色或校验失败的阶段一律视为 `REWORK`。

## SKU

创建 Listing 单元前运行 `scripts/reserve_sku.py`。该脚本扫描目录、索引、状态、manifest 和既有预留，使用原子锁写入 `RESERVED` 记录。主题分析或成品直售初始化负责预留；handoff 禁止重新计算或分配。

## 校验门禁

每次只推进一个阶段。阶段完成后运行 Python 权威校验器：

```text
python scripts/validate_product_stage.py --stage <product|theme|design|images|copy|video|handoff|all> --product-root <产品根目录> [--listing-unit <Listing单元>] [--mode theme|direct] [--skip-video]
```

仅退出码 `0` 且输出 `PRODUCT_STAGE_VALID` 时允许进入下一阶段。扩展从 `references/extensions.json` 加载；扩展只能加严，不能覆盖公共失败。

## 迁移

- 默认扫描：`scripts/migrate_product_contract.py --product-root <目录> --scan`
- 按需应用：增加 `--apply`
- `--scan` 只生成中文报告。
- `--apply` 备份被标记的 Markdown、生成 v2 JSON 和资产 SHA256，不复制图片或设计大文件。

## 边界

不设计平台调用接口，不创建 Etsy 草稿、不上传、不执行 RPA、不生成视频文件、不发布。私有 API Key、平台凭证和本机 `config/image_env.local.ps1` 不属于可移植核心，也不得进入打包结果。
