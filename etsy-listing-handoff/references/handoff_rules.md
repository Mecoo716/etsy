# PD-07-v2 人工上架交接规则

## SKU

只接受 `listing_unit_contract.json` 中已有的 SKU 与 Reservation ID。核对原子预留记录、主题目录、项目状态和产品索引一致；不得在 handoff 计算或分配新 SKU。

## 动态图片

从机器合同 `assets.images` 按数组顺序生成上传表，只写 `role: official`。行数、路径和 SHA256 必须一致，非正式资产不进入上传顺序。

## 七页签字段

人工上架表必须包含图片与视频、类目、商品详情、商品选项、价格与配送、制作方式、设置七页签，并逐项承接文案七页签映射，覆盖 Title、Description、13 Tags、Category、Taxonomy ID、Attributes、Price、Quantity、SKU、Who made、What is it、When made、Shipping、Processing、Production partners、Renewal、Return policy、GPSR、重量尺寸与海关信息。

所有英文拟填值保留中文翻译或内部说明；Description 的 Hook / Identity / Value / Specs / CTA 在人工表中也必须中英成对。字段为空、使用占位符、缺制作方式、缺正式图片角色、缺 `asset_counts` 或缺生产源文件时失败。

## Readiness

字段待人工确认时使用 `PASSED + NEEDS_CONFIRMATION`，并在 Markdown 与机器合同同步阻塞项。无阻塞时才是 `READY`。

## 完成

更新 manifest、人工上架表、产品索引、项目状态和机器合同 SHA256，运行专项 handoff 校验及中央全链路校验。流程停止在人工上架前。
