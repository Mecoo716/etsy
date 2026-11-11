# PD-01-v2 产品分析规则

## 事实证据

每项材质、尺寸、数量、结构、用途、个性化和变体都要记录精确来源路径。推断不能升级为事实；冲突时使用 `BLOCKED`。

## 销售模式

- `THEME`：需要主题策略和正式设计资产。
- `DIRECT`：成品已经确定，主题与设计阶段标为 `SKIPPED`。

## 资产计划

设计资产计划和 Listing 图片角色计划都是 PD-01 必需交付。角色按事实触发，去重后得到最终数量；没有统一 14 图或其他兜底。

每个条目记录触发条件、用途、证据来源、计划文件名和正式角色。preview、overview、原始生成图、审计图和版本存档不是正式资产。

方案未确定时把对应 Artifact 设为 `NEEDS_INPUT` 并列出所需输入，不得继续生图。

## 日期

使用 `NONE / SAMPLE_CURRENT / BUYER_PROVIDED / EVENT_CONFIRMED`。只有示例当前日期强制为执行当天；买家输入和已确认活动日期保留其真实值。

## SKU

产品分析记录 SKU 格式规则。DIRECT 初始化固定 Listing 单元前原子预留；THEME 等主题确认后由 PD-02 预留。PD-07 不负责分配。

## 完成

生成四份产品 Markdown、写 `product_contract.json` 的精确路径和 SHA256，并通过中央 `--stage product`。
