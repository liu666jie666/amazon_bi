# TASK-10 Fact Product Month

## 依赖
- TASK-09
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
生成 fact_product_month。

## 本次范围
### In Scope
- fact_product_month
- 按 store_id + period_month + asin + sku 聚合
- 计算：
  - cost_qty
  - total_product_cost
  - total_intl_fee
  - total_cost
  - gross_profit
  - estimated_gross_profit
  - payment_rate
  - profit_rate
  - refund_rate
  - marketing_rate
  - avg_order_price
  - inventory_gmv_ratio
  - turnover_months
  - disposal_inventory_rate
- 分母为 0 返回 null
- 批次状态：CALCULATING

### Out of Scope
- fact_store_month
- 覆盖导入
- 删除回滚

## 输出要求
1. 聚合方案
2. service 代码
3. SQL/Mapper
4. 重算接口
5. 测试用例

## 验收标准
- 公式与 MASTER_PRD_CONSTRAINTS.md 一致
- 金额精度正确
- 可重复重算
- 结果可追溯到 batch_id

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
不要实现店铺事实表。
完成后停止。