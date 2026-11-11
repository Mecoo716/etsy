# 第一阶段开案 SOP

1. 接收调用方提供的产品根目录。
2. 读取产品原始信息、产品 `AGENTS.md` 和现有事实。
3. 调用 `$etsy-product-analysis` 判定销售模式和已登记产品族。
4. 建立设计资产计划和 Listing 图片角色计划；每项记录触发条件、用途、证据路径、文件名和正式角色。
5. 计划未确定时标记 `NEEDS_INPUT`，不使用固定数量补齐。
6. 生成四份产品 Markdown 与 `product_contract.json`，计算精确路径 SHA256。
7. 成品直售型在固定 Listing 单元初始化前原子预留 SKU；主题开发型等待主题确认后由主题阶段预留。
8. 运行中央 `--stage product`，失败时停在本阶段。
