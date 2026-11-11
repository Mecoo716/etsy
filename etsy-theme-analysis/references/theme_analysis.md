# PD-02-v2 主题分析规则

1. 确认当前产品为 `THEME`，主题已经用户确认。
2. 使用产品级起始 SKU 规则调用公共 `reserve_sku.py`，保存 Reservation ID。
3. 创建 `<SKU>_<EnglishName>` 和 `listing_unit_contract.json`。
4. 分析买家意图、场景、关键词、个性化、设计模式和风险。
5. 建立正式设计资产计划，每个条目记录触发条件、用途、证据、文件名和角色。
6. 记录 `Date Source`；不把买家日期或活动日期改成执行当天。
7. 模式或数量未确定时使用 `NEEDS_INPUT`，不得生成设计。
8. USMJ 产品在本阶段声明 Tile Map 精确路径与 SHA256，并通过扩展审计。
9. 计算 Artifact SHA256、更新机器合同并运行中央 `--stage theme`。
