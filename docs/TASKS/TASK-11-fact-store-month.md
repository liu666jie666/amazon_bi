# TASK-11 Fact Store Month

## 依赖
- TASK-10
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
从 fact_product_month 聚合 fact_store_month。

## 本次范围
### In Scope
- fact_store_month
- 按 store_id + period_month 聚合
- 生成店铺指标
- 提供“重算某店铺某月份”的接口

### Out of Scope
- 覆盖导入
- 删除回滚
- 图表 API

## 输出要求
1. 聚合实现
2. 重算接口
3. 校验测试

## 验收标准
- 店铺结果与产品事实汇总一致
- 可按店铺月份重算
- 查询结果正确

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
不要修改产品事实计算口径。
完成后停止。