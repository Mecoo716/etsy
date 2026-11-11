# Etsy 产品开发技能

本仓库包含一套用于 Etsy 实体商品开发的 Codex 技能。总控技能按产品合同选择并校验各阶段；阶段技能分别处理分析、主题、设计、图片、文案、视频提示词和人工上架交接。

## 技能目录

| 目录 | 阶段 | 用途 |
| --- | --- | --- |
| `etsy-product-developer` | 总控 | 路由阶段并运行统一合同校验 |
| `etsy-product-analysis` | PD-01 | 确认产品事实、销售模式和资产计划 |
| `etsy-theme-analysis` | PD-02 | 分析主题并预留 SKU |
| `etsy-pattern-designer` | PD-03 | 制作主题设计资产 |
| `etsy-listing-image-maker` | PD-04 | 制作 Listing 图片 |
| `etsy-listing-copywriter` | PD-05 | 编写 Listing 文案与字段 |
| `etsy-product-video-prompt-writer` | PD-06 | 编写 15 秒视频生成提示词 |
| `etsy-listing-handoff` | PD-07 | 校验并整理人工上架资料 |

总控技能的 `SKILL.md` 说明合同版本、阶段顺序、调用条件和流程边界。每个阶段技能目录包含其模板、参考资料和校验脚本（如适用）。
