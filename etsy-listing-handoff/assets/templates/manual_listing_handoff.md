# Etsy 人工上架表

Product Development Contract: 2026-08-03-v2
Artifact: manual-handoff
Stage Contract: PD-07-v2
Stage Status: PENDING
SKU:
Listing Readiness: BLOCKED
Blocking Fields: 待生成交接
Listing Unit Path:
Listing Manifest Path:
Image Manifest Path:
Listing Copy Path:
Video Prompt Path:
Source Listing Copy Contract: 2026-08-04-v5

## Etsy Title

- English Title:
- Chinese Translation:

## Description

### Hook - English


### Hook - Chinese Translation


### Identity - English


### Identity - Chinese Translation


### Value - English


### Value - Chinese Translation


### Specs - English


### Specs - Chinese Translation


### CTA - English


### CTA - Chinese Translation


## 13 Etsy Tags

| 序号 | English Tag | Chinese Translation | 字符数 | 状态 |
|---|---|---|---|---|

## 图片上传顺序

> 执行时从 `listing_unit_contract.json` 的 `assets.images` 中按顺序动态生成，只写 `role: official` 的正式资产，不保留固定行数。

| 顺序 | 文件路径 | 图片角色 | SHA256 | 状态 |
|---|---|---|---|---|

## Variations / 变体

- Variation Status:
- Variation Status Chinese:
- Supported Axis Count:
- Third Variation Capability:

### Variation Axes / 变体轴

| Axis | Property ID | English Property Name | Chinese Translation | Scale ID | English Option Values | Chinese Option Values | Link Photos | Varies Price | Varies Quantity | Varies SKU | Varies Processing | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

### Variant Offerings / 变体组合

| Parent SKU | Child SKU | Axis 1 Value | Axis 2 Value | Axis 3 Value | Price | Quantity | Processing Profile | Readiness State ID | Enabled | Image Index | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|

## Custom Options / 定制选项

- Custom Options Status:
- Custom Options Status Chinese:

| Sequence | Question ID | Question Type | English Question Title | Chinese Translation | Required | English Instructions | Chinese Instructions | Max Characters | Max Files | English Options / Upload Labels | Chinese Options / Upload Labels | Add-on Price | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## Category Attributes / 类目属性

| Property ID | English Property Name | Chinese Translation | Scale ID | Value IDs | English Values | Chinese Values | Used as Variation | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|

## Compliance and Customs / 合规与海关

| Field | English Value | Chinese Translation / Internal Note | 状态 / 事实来源 |
|---|---|---|---|
| Country of origin |  |  |  |
| HS / tariff code |  |  |  |
| Customs description |  |  |  |
| GPSR applicability |  |  |  |
| GPSR manufacturer |  |  |  |
| GPSR responsible person |  |  |  |
| GPSR safety information |  |  |  |

## Etsy 七页签人工字段

### 1. 图片与视频

| Backend Field | English Value | Chinese Translation / Internal Note | 状态 | 来源 |
|---|---|---|---|---|
| Listing photos |  |  |  | 图片机器清单 |
| Listing image alt text |  |  |  | 文案与图片机器清单 |
| Listing video prompt |  |  |  | 视频状态 |
| Listing video file |  |  |  | 外部视频流程 |

### 2. 类目

| Backend Field | English Value | Chinese Translation / Internal Note | 状态 | 来源 |
|---|---|---|---|---|
| Category / taxonomy name |  |  |  | 文案字段 |
| Taxonomy ID |  |  |  | 人工确认 |
| Item type |  |  |  | 销售模式 |
| When was it made? |  |  |  | 制作事实 |

### 3. 商品详情

| Backend Field | English Value | Chinese Translation / Internal Note | 状态 | 来源 |
|---|---|---|---|---|
| Title |  |  |  | 文案 |
| Description |  |  |  | 文案 |
| Materials |  |  |  | 产品事实 |
| Styles |  |  |  | 产品事实 |
| Digital files |  |  |  | 实体商品 |

### 4. 商品选项

| Backend Field | English Value | Chinese Translation / Internal Note | 状态 | 来源 |
|---|---|---|---|---|
| Variations |  |  |  | 文案 |
| Custom options / personalization_questions |  |  |  | 文案 |
| Attributes |  |  |  | 文案 |
| Tags |  |  |  | 文案 |

### 5. 价格与配送

| Backend Field | English Value | Chinese Translation / Internal Note | 状态 | 来源 |
|---|---|---|---|---|
| Price + currency |  |  |  | 定价结果 |
| Quantity |  |  |  | 库存事实 |
| SKU |  |  |  | SKU 预留 |
| Processing profile name / time |  |  |  | 履约事实 |
| Processing profile ID / readiness_state_id |  |  |  | 目标店铺配置 |
| Shipping profile name |  |  |  | 店铺配置 |
| Shipping profile ID |  |  |  | 目标店铺配置 |
| Return policy name |  |  |  | 店铺配置 |
| Return policy ID |  |  |  | 目标店铺配置 |
| Weight + dimensions |  |  |  | 产品事实 |
| Customs information |  |  |  | 产品事实 |
| GPSR information |  |  |  | 合规事实 |

### 6. 制作方式

| Backend Field | English Value | Chinese Translation / Internal Note | 状态 | 来源 |
|---|---|---|---|---|
| Who made it? |  |  |  | 制作事实 |
| What is it? / Is supply |  |  |  | 产品事实 |
| When was it made? |  |  |  | 制作事实 |
| Production partners |  |  |  | 生产关系 |
| Production partner IDs |  |  |  | 目标店铺配置 |
| Production method |  |  |  | 产品事实 |
| Tools used |  |  |  | 产品事实 |

### 7. 设置

| Backend Field | English Value | Chinese Translation / Internal Note | 状态 | 来源 |
|---|---|---|---|---|
| Renewal option |  |  |  | 店铺设置 |
| Shop section |  |  |  | 店铺设置 |
| Shop section ID |  |  |  | 目标店铺设置 |
| Feature this listing |  |  |  | 店铺设置 |
| Is taxable |  |  |  | 店铺设置 |
| Is customizable |  |  |  | 店铺设置 |

## 上架前状态

- 当前阻塞：
- 唯一下一步动作：补齐阻塞字段 / 人工上架
- 边界：不创建草稿、不上传、不执行 RPA、不发布
