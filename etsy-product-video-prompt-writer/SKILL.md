---
name: etsy-product-video-prompt-writer
description: Use for PD-06-v2 after an Etsy listing unit's official images and v5 bilingual listing copy pass validation. Write a traceable 15-second English video-generation prompt with timing, product lock, negative prompt, source paths, and Chinese operator notes; or record an explicit machine-contract SKIPPED reason when the user declines video. Do not generate video, handoff, drafts, uploads, RPA, or publishing.
---

# Etsy 15 秒视频提示词

读取机器合同声明的图片清单和 v5 文案，只使用已确认产品事实。使用本技能模板输出 `07_视频提示词/15s_video_prompt.md`，合同为 `PD-06-v2`。

必须包含英文 15 秒提示词、`0-5s / 5-10s / 10-15s`、Product Lock、Negative Prompt、输入图片精确路径和中文操作者备注。不得承诺图片或文案没有的包装、配件、数量、变体、个性化或制作事实。

用户明确跳过时不创建伪文件；在 `listing_unit_contract.json.video` 写入 `status: SKIPPED` 和非空原因，并由后续校验传入 `--skip-video`。

完成文件、SHA256 和机器合同后运行中央 `--stage video`。本技能只写提示词文本，不生成视频、不上传、不发布。
