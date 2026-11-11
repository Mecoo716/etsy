# 图片阶段委派规则

- 02 阶段正式设计由 `$etsy-pattern-designer` 负责。
- Listing 正式图片由 `$etsy-listing-image-maker` 负责。
- 总控只读取机器清单和校验结果，不保存图片模板、固定数量或构图细则。
- 正式视觉生成使用部署环境提供的 image2 CLI；可执行路径由平台环境或参数提供。
- 私有 API Key、本机配置和平台凭证不进入可移植核心。
- 图片方案不明确时使用 `NEEDS_INPUT`，不得由总控补一个默认数量。
