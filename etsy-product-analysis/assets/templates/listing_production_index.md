# 上架生产索引

Product Development Contract: 2026-08-03-v2
Artifact: production-index
Workflow Contract: PD-WORKFLOW-v2
Artifact Status: ACTIVE

## 使用规则

- 本文件是产品级 SKU、Listing 单元、生产源文件和 Etsy 回填索引。
- SKU 必须先由 `reserve_sku.py` 原子预留；handoff 禁止重新计算或分配。
- Etsy Listing ID 与 URL 仅在人工上架后回填。

## 索引

| SKU | Reservation ID | Listing 单元精确相对路径 | 生产源文件精确相对路径 | Listing Readiness | Etsy Listing ID | Etsy URL | 状态 | 最后更新 |
|---|---|---|---|---|---|---|---|---|
|  |  |  |  | BLOCKED |  |  | 待初始化 |  |
