---
name: etsy-listing-image-maker
description: Use for PD-04-v2 of portable Etsy physical-product development. Build the evidence-triggered listing-image role plan one image at a time for THEME or DIRECT units, record only official assets with exact relative paths, order, SHA256, real PNG dimensions, date provenance, and counts, enforce the current policy maximum, and stop before copy, video, handoff, upload, or publishing.
---

# Etsy Listing 图片制作

## 决策来源

读取产品 `AGENTS.md`、产品事实、视觉锁定、`listing_unit_contract.json` 和当前图片角色计划。主题开发型还必须读取已通过的设计清单；成品直售型只使用真实产品素材。

不存在固定图片数量。按主图、尺寸、个性化、变体、包含内容、材质工艺、比例、使用方式、包装和不同购买场景的触发条件去重。计划未确认时写 `NEEDS_INPUT`，不得开始生图。

## 执行

- 使用本技能 `03_listing_image_manifest.md`，合同为 `PD-04-v2`。
- 一次只生成、检查和接受一张。
- 正式图必须为真实 `2000 x 2000 px` PNG，不拉伸产品、不裁断有效信息。
- 正式资产写入 `assets.images`，包含 `role: official`、顺序、图片角色、相对路径、SHA256、width 和 height。
- 同步更新 `asset_counts.images_expected` 与 `asset_counts.images_accepted`；通过时两者必须与正式图片条目数一致。
- preview、overview、原始生成图、审计图和版本存档不得标为 official。
- 正式图片不得超过 `etsy_policy.json` 当前上限；数量可以是 1、7、8、13、14、20 或其他由事实得出的合法数量。
- 日期使用 `NONE / SAMPLE_CURRENT / BUYER_PROVIDED / EVENT_CONFIRMED`。
- 使用部署环境提供的 image2 CLI；私有凭证不进入技能包或产品交付。

`Expected Asset Count`、`Accepted Asset Count`、视觉锁定数量和机器合同正式图片数一致后，运行产品族图片阶段审计及中央 `--stage images` 校验。

## 边界

不写文案、不生成视频提示词、不做 handoff、不上传、不发布。
