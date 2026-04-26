# TASK-08 Standardization STG

## 依赖
- TASK-07
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
实现 raw -> stg_amz_std_row 标准化。

## 本次范围
### In Scope
- stg_amz_std_row
- 从 raw_source_row/raw_source_cell 提取标准字段
- 金额解析
- 百分比解析
- 括号负数解析
- 欧洲数字格式解析
- parse_status / parse_error
- 批次状态：STANDARDIZING

### 最少必须支持字段
- asin
- sku
- date_m
- models
- title
- gmv
- payment
- payment_rate
- cost_platforms
- sales_num
- sales_net
- sales_refund
- fba_fee
- amz_fee
- marketing_fee
- ad_fee
- inventory
- inventory_clearance
- inventory_disposal
- inventory_remove
- asin_product
- asin_intl_fee
- refund_rate

### Out of Scope
- spec 匹配
- 成本回填
- fact 计算

## 输出要求
1. 映射设计
2. 工具类
3. 标准化服务
4. stg 写入代码
5. unit test + integration test

## 验收标准
- raw 明细可转 stg
- 解析错误不影响其他行
- raw_row_id 可追溯
- 百分比统一到 0~1
- 金额保留 3 位小数

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
不允许简化字段。
完成后停止。