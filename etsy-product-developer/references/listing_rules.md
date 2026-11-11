# Listing 文案委派规则

- 文案只由 `$etsy-listing-copywriter` 生成，使用 `PD-05-v2` 和 `Listing Copy Contract: 2026-08-04-v5`。
- 所有英文拟填值紧邻中文翻译，并记录人工语义复核状态。
- 变体、Custom options、类目属性、合规与海关必须使用 v5 结构化表；不得回退到旧单一 Personalization 字段。
- 文案专项校验和中央阶段校验都通过后才允许进入下游。
- 图片和视频只引用上游交付；定价只引用独立定价技能的已确认结果。
- 发布必需字段待确认时使用 `PASSED + NEEDS_CONFIRMATION` 并列阻塞清单。
- 文件存在、旧合同或只含短文案均视为无效。
