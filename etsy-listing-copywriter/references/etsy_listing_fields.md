# Etsy 实体商品上架字段映射

> 最后核验：2026-08-04
> 适用范围：Etsy.com 实体商品 Listing。数字商品、特定类目、销售地区和店铺设置可能出现不同字段。

## 目录

- [判断口径](#判断口径)
- [后台七个页签](#后台七个页签)
- [硬性必填字段](#硬性必填字段)
- [条件必填字段](#条件必填字段)
- [可选和运营建议字段](#可选和运营建议字段)
- [统一字段合同](#统一字段合同)
- [输出与阻塞规则](#输出与阻塞规则)
- [官方来源](#官方来源)

## 判断口径

- **硬性必填**：官方创建实体商品草稿 API 标为 required，或实体商品类型明确要求。
- **发布必需**：创建草稿时可以暂缺，但完成 Etsy 后台七个页签并发布实体商品时必须有可用值或关联资料。
- **条件必填**：只在选定类目、功能、生产方式、销售地区或店铺政策触发时必须填写。
- **可选 / 建议**：Etsy 不要求才能创建草稿，但可能影响搜索、转化、库存管理或履约。
- Etsy 后台可能从店铺默认设置、图片识别、处理模板或配送模板预填字段。预填不等于可以跳过核对。

## 后台七个页签

### 1. Photo & video / 图片与视频

| 字段 | 性质 | 输出要求 |
|---|---|---|
| Listing photos | 发布必需 / 上游交付 | 只引用 `etsy-listing-image-maker` 已完成的图片目录、图片生产清单、图片数量和既定顺序；本技能不得生成、修改、重命名、排序或上传图片。实体商品至少准备 1 张，当前官方上限为 20 张。 |
| Listing image alt text | 可选 / 建议 | 根据正式图片逐张输出简洁英文替代文本和中文内部翻译；不改变图片顺序，最终写入由 handoff/lifecycle 负责。 |
| Listing video | 可选 / 外部资产 | 只记录已有视频文件、视频提示词路径或 `不提供`。`etsy-product-video-prompt-writer` 只负责提示词，实际视频生成不属于本技能；当前官方允许最多 2 个、每个 5–15 秒。 |

图片/视频上传由 `etsy-listing-lifecycle` 执行。本技能仅核验文案是否与上游资产一致，并在字段映射中记录引用和责任方。

### 2. Category / 类目

| 字段 | 性质 | 输出要求 |
|---|---|---|
| Category / taxonomy | 硬性必填 | 输出官方英文类目名称、对应中文翻译和 taxonomy ID；ID 未核验时标记 `待后台核验`，不得猜测。 |
| Item type | 发布必需 | 英文写 `Physical item`，中文对照写 `实体商品`。 |
| When was it made? | 硬性必填 | 输出 Etsy 英文枚举或后台选项，并提供中文翻译。 |

### 3. Item details / 商品详情

| 字段 | 性质 | 输出要求 |
|---|---|---|
| Title | 硬性必填 | 英文标题最长 140 字符；同时输出完整中文翻译、英文字符数和英文前 40 字符检查。 |
| Description | 硬性必填 | 英文描述按 Hook / Identity / Value / Specs / CTA 输出，每段紧邻对应中文翻译，覆盖买家会收到什么、材质、尺寸、数量、个性化和必要预期管理。 |
| Materials | 可选 / 建议 | 输出经产品事实确认的材料列表；不得把工艺、颜色或营销词伪装成材料。 |
| Styles | 可选 / 建议 | 最多 2 个风格值；只在产品事实和类目语境支持时填写。 |
| Digital files | 不适用 | 实体商品英文固定写 `Not applicable`，中文对照写 `不适用`。 |

### 4. Item options / 商品选项

| 字段 | 性质 | 输出要求 |
|---|---|---|
| Variations | 条件必填 | 输出变体轴、property/value/scale ID、选项值、可销售组合，以及价格、数量、SKU、处理模板和图片是否随轴变化。当前默认最多 2 轴；三轴属于 Etsy 2026-08-17 起的开发者预览能力，使用前必须确认账号和上架工具已支持。 |
| Custom options / personalization_questions | 条件必填 | Etsy 已用最多 5 个 typed questions 取代旧单一 personalization。支持 `text_input`、`dropdown`、`unlabeled_upload`、`labeled_upload`；逐项输出标题、说明、必填、限制、选项/标签和可选加价。 |
| Attributes | 类目条件 | 输出类目显示的英文颜色、材质、尺寸等属性及逐项中文翻译；后台出现必填属性时必须补齐。 |
| Tags | 可选 / 内部质量要求 | Etsy 最多允许 13 个；本技能最终文案仍输出正好 13 个英文 Tag，每个不超过 20 字符，并逐项提供中文翻译。 |

### 5. Pricing & shipping / 价格与配送

| 字段 | 性质 | 输出要求 |
|---|---|---|
| Price | 硬性必填 | 输出实际售价和店铺币种；未确认时写 `待人工确认` 并阻塞上架就绪。 |
| Quantity | 硬性必填 | 输出可售数量；未确认时写 `待人工确认` 并阻塞上架就绪。 |
| SKU | 可选 / 内部硬性 | 只输出 `listing_unit_contract.json` 中已原子预留的 SKU；若尚未预留，文案阶段必须阻塞并退回主题分析或成品直售初始化，handoff 不得分配。 |
| Processing profile / processing time | 发布必需 | 分别输出模板名称/时间和 `readiness_state_id`；未确认时阻塞上架就绪。 |
| Shipping profile | 实体商品硬性必填 | 分别输出配送模板名称和 `shipping_profile_id`；文案阶段未知时标记 `待目标店铺后台选择` 并阻塞上架就绪。 |
| Return policy | 店铺/地区条件 | 分别输出退货政策名称和 `return_policy_id`，或由目标店铺后台确认；后台要求时必须补齐。 |
| Item weight and dimensions | 配送条件 | 配送模板、计算运费或海关资料需要时输出重量、长宽高和单位。 |
| Customs information | 条件/可选 | 购买国际运单或跨境发货需要时输出海关资料；不得从文案猜测。 |
| GPSR manufacturer and safety information | 地区条件 | 商家向 EEA 或北爱尔兰销售且规则适用时，输出制造商、责任人和安全信息状态。 |

### 6. How it's made / 制作方式

| 字段 | 性质 | 输出要求 |
|---|---|---|
| Who made it? | 硬性必填 | 输出 `I did / A member of my shop / Another company or person` 对应后台选择及 API 枚举。 |
| What is it? / Is supply | 硬性关联字段 | 输出成品或 craft supply，对应 `is_supply`。 |
| When was it made? | 硬性必填 | 与类目页签保持一致。 |
| Production partners | 条件必填 | 有第三方参与生产时必须列出已登记生产伙伴；没有时写 `None`。 |
| Production partner IDs | 条件必填 | 有生产伙伴时同时记录目标店铺中的 `production_partner_ids`；名称确认但 ID 未确认时仍阻塞自动导入。 |
| Production method and tools | 发布说明 | 输出店铺如何设计/制作以及使用的工具，只能来自产品事实。 |

### 7. Settings / 设置

| 字段 | 性质 | 输出要求 |
|---|---|---|
| Renewal option | 发布设置 | 输出 `Automatic` 或 `Manual`；无项目规则时写 `待目标店铺确认`。 |
| Shop section | 可选 | 输出现有店铺分区或 `None`；不得凭空创建分区名称。 |
| Feature this listing | 可选 | 输出 `Yes / No`，默认建议 `No`，最终由运营确认。 |
| Is taxable | 店铺条件 | 输出 `Yes / No`；继承目标店铺税务规则，不由文案推测。 |
| Is customizable | 店铺条件 | 表示是否允许买家联系店铺请求定制订单，与 Custom options 字段不是同一个功能。 |

## 硬性必填字段

根据 Etsy Open API v3 的 `createDraftListing`，实体商品草稿核心必填字段为：

- `quantity`
- `title`
- `description`
- `price`
- `who_made`
- `when_made`
- `taxonomy_id`
- `shipping_profile_id`：实体商品必填
- `is_supply`：与 `who_made`、`when_made` 共同构成制作/商品类型关系，输出时不得缺失

后台发布还必须有可用图片，并完成处理与配送相关设置。API 能保存草稿不代表已经达到可发布状态。

## 条件必填字段

- `variations`：提供买家选项时。
- `personalization_questions`：启用 Custom options 时，必须通过独立 personalization endpoint 在 Listing 创建后写入，不得再发送旧 personalization 字段。
- `attributes`：选定 taxonomy 后后台要求的类目属性。
- `production_partner_ids`：第三方参与生产时。
- `return_policy_id`：目标店铺或销售地区要求时。
- GPSR 制造商、责任人和安全信息：商家向 EEA 或北爱尔兰销售且法规适用时。
- 重量、尺寸和海关信息：配送模板、计算运费、跨境标签或目标市场要求时。

## 可选和运营建议字段

- Tags：平台最多 13 个；本技能为完整 SEO 覆盖固定输出 13 个。
- Materials、styles、shop section、SKU、listing video、feature listing。
- `should_auto_renew`、`is_taxable`、`is_customizable` 和其他店铺设置，应继承目标店铺规则或由操作者确认。

## 统一字段合同

统一合同同时服务 `listing_copy.md`、Excel 导入模板、handoff 和上架工具。Excel 保留原 `商品导入` 前 50 列不变，并使用下列结构化工作表，所有表通过父 SKU 关联。

### 商品导入

除现有图片、视频、类目路径、标题、描述、价格、库存、履约名称、制作方式、续订和 13 Tags 外，补充以下标量字段：

- 目标店铺名称、Shop ID、目标状态、店铺币种。
- Taxonomy ID、Item type、Materials、Style 1、Style 2。
- Processing profile ID、Shipping profile ID、Return policy ID。
- Production partner IDs、Shop section name / ID。
- Feature this listing、Is taxable、Is customizable。
- 重量、重量单位、长、宽、高、尺寸单位。
- Customs 状态、GPSR 状态、Variations 状态、Custom options 状态。

### 变体配置

每行一个变体轴：父 SKU、轴序号、Property ID、英文名称、中文翻译、Scale ID、英文选项值、中文选项值、是否关联图片、是否影响价格、数量、SKU、处理模板、状态和事实来源。

当前默认最多 2 轴。第 3 轴只有在 `Third Variation Capability = Confirmed` 时允许；上架工具写入时必须显式使用 Etsy 要求的能力参数。

### 变体明细

每行一个可销售组合：父 SKU、子 SKU、轴 1/2/3 值、总价、数量、Processing profile name / ID、Enabled、关联图片序号、状态和事实来源。不得把变体价格写成加价。

### 定制选项

每行一个问题，最多 5 行：父 SKU、序号、Question ID、Question Type、英文标题、中文翻译、Required、英文说明、中文说明、Max Characters、Max Files、Add-on Price、状态和事实来源。

- `question_text`：1–45 字符。
- `instructions`：最多 120 字符；dropdown 必须为空。
- `text_input`：`max_allowed_characters` 为 1–1024。
- 每个 Listing 最多一个 upload 问题；`max_allowed_files` 为 1–10，`labeled_upload` 至少 2。
- Add-on price 只允许 optional `text_input`，范围为 0.20–500.00 USD 等值。

### 定制选项值

dropdown 和 labeled upload 每个选项/标签独占一行：父 SKU、问题序号、值序号、英文标签、中文翻译。Dropdown 为 1–30 项且英文标签 1–20 字符；labeled upload 标签数必须等于 Max Files，英文标签 1–45 字符。

### 类目属性

每行一个 taxonomy property/value：父 SKU、Property ID、英文属性名、中文翻译、Scale ID、Value IDs、英文值、中文值、是否作为变体、状态和事实来源。

### 合规与海关

每个父 SKU 一行，记录原产国、HS/关税编码、海关描述、GPSR 适用性、制造商、EEA/NI 责任人、安全信息以及事实来源。未知值必须保持待确认，不得猜测。

## 输出与阻塞规则

`listing_copy.md` 必须增加“Etsy 后台字段责任映射”并按七个页签排列。第 1 页只登记上游资产引用和就绪状态，不作为 copywriter 的生产输出。每一项至少包含：

- 后台字段名称。
- 必填性质。
- 拟填写值或引用路径。
- 中文翻译或中文内部说明；英文拟填值必须逐项翻译，纯路径必须说明用途。
- 事实来源。
- 状态：`已确认 / 条件不适用 / 待人工确认`。
- 责任方：`copywriter / handoff / lifecycle / 店铺后台人工确认`。

最终同时输出两种状态：

- `文案状态`：文案本身是否完成。
- `上架必填字段状态`：`完整 / 待补充`。

任何硬性必填、发布必需或已触发的条件必填字段为 `待人工确认` 时，`上架必填字段状态` 必须为 `待补充`，并列出阻塞项。不得为追求表格完整而猜测 taxonomy ID、配送模板、退货政策、价格、库存、生产伙伴或 GPSR 信息。

英文买家字段与中文翻译必须一一对应。中文只用于内部核对，不上传到 Etsy 英文栏位，也不得加入英文原文没有的事实或承诺。

## 官方来源

- Etsy Help，How to Create a Listing：<https://help.etsy.com/hc/en-us/articles/115015628707-How-to-Create-a-Listing?segment=selling>
- Etsy Help，How to Add Variations for Your Listings：<https://help.etsy.com/hc/en-us/articles/115015664047-How-to-Add-Variations-for-Your-Listings?segment=selling>
- Etsy Help，How to Offer Personalized Listings：<https://help.etsy.com/hc/en-us/articles/360000344528-How-to-Offer-Personalized-Listings?segment=selling>
- Etsy Open API v3，createDraftListing：<https://developers.etsy.com/documentation/reference/#operation/createDraftListing>
- Etsy Open API，Personalization Migration Guide：<https://developers.etsy.com/documentation/tutorials/personalization-migration>
- Etsy Open API，Personalization Add-On Pricing：<https://developers.etsy.com/documentation/tutorials/personalization-addon-pricing>
- Etsy Open API，Third Variation Tutorial：<https://developers.etsy.com/documentation/tutorials/third-variation>
