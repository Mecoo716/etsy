# Etsy 产品开发公共阶段合同 v2

## 目录

1. 合同标识
2. 机器清单
3. 状态语义
4. 七阶段合同
5. 数量、日期与策略
6. 扩展和返工

## 1. 合同标识

所有新建或返工 Artifact 使用：

```text
Product Development Contract: 2026-08-03-v2
Artifact: <artifact-name>
Stage Contract: PD-0X-v2
Stage Status: <status>
```

文件存在不代表完成。Artifact 必须由机器合同精确声明路径与 SHA256，并通过中央校验。

## 2. 机器清单

产品根目录 `product_contract.json` 是产品级权威，声明：

- `sales_mode`: `THEME / DIRECT`
- `product_family_extension`
- SKU 规则
- 产品分析、视觉锁定、项目状态和生产索引的精确相对路径、状态与 SHA256

Listing 单元 `listing_unit_contract.json` 是单元级权威，声明：

- SKU 与 `sku_reservation_id`
- Artifact 精确相对路径、`stage_contract`、合同状态与 SHA256
- `assets.design`、`assets.images` 的 role、顺序、路径、SHA256 和像素
- `asset_counts` 中设计与图片的 expected / accepted 数量
- `production_sources`
- 视频状态、Listing Readiness、阻塞字段和扩展数据

路径必须相对所属根目录，不能越界。中央校验不得递归选择第一个匹配文件。

## 3. 状态语义

- `PENDING`：尚未开始
- `RUNNING`：执行中
- `PASSED`：阶段内容与交接完整
- `NEEDS_INPUT`：缺少会改变方案的输入
- `BLOCKED`：上游失败或事实冲突
- `REWORK`：旧合同或现有产出不符合当前合同
- `SKIPPED`：销售模式明确跳过

Listing Readiness：

- `READY`：无发布阻塞字段
- `NEEDS_CONFIRMATION`：内容阶段已通过，但价格、库存、配送或设置等待人工确认
- `BLOCKED`：事实冲突或硬门槛失败

`PASSED + NEEDS_CONFIRMATION` 是合法组合，不等于可发布。

## 4. 七阶段合同

| 阶段 | 合同 | Artifact | 核心交付 | 停止边界 |
|---|---|---|---|---|
| 产品分析 | `PD-01-v2` | product-analysis、visual-lock | 产品事实、两类资产计划、产品机器合同 | 不生产资产 |
| 主题分析 | `PD-02-v2` | theme-analysis | SKU 预留、主题决策、设计资产计划 | DIRECT 必须 SKIPPED |
| 设计 | `PD-03-v2` | design-manifest | 正式设计资产、SHA256、数量、日期来源 | 不制作 Listing 图片 |
| 图片 | `PD-04-v2` | image-manifest | 正式图片、顺序、SHA256、真实像素 | 不写文案 |
| 文案 | `PD-05-v2` | listing-copy | v5 英中逐项文案、结构化选项、完整字段和七页签映射 | 不生产媒体或交接 |
| 视频提示词 | `PD-06-v2` | video-prompt | 15 秒提示词文本，或机器 SKIPPED | 不生成视频 |
| 上架交接 | `PD-07-v2` | listing-manifest、manual-handoff | 动态图片行、完整人工字段和追溯 | 不建草稿、不上传、不发布 |

## 5. 数量、日期与策略

- 正式资产只计算 `role: official`。
- preview、overview、原始生成图、审计图和版本存档不计数。
- 图片数量由事实触发角色去重得出，不存在统一兜底。
- 平台策略从 `etsy_policy.json` 读取；当前上限为 20 张图、2 个视频、13 Tags、Title 140 字符。
- 日期来源只使用 `NONE / SAMPLE_CURRENT / BUYER_PROVIDED / EVENT_CONFIRMED`。
- 只有 `SAMPLE_CURRENT` 强制等于执行当天。

## 6. 扩展和返工

产品族扩展从 `extensions.json` 读取适用阶段和验证器，不在中央脚本硬编码产品族。

上游事实、文件或 SHA256 变化时，将受影响的最早阶段标为 `REWORK`，并使依赖它的下游重新校验。旧合同按需迁移，不批量重写历史项目。
