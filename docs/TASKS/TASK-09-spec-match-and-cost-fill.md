# TASK-09 Spec Match and Cost Fill

## 依赖
- TASK-04
- TASK-05
- TASK-08
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
实现 stg 层规格匹配与成本回填。

## 本次范围
### In Scope
- stg_amz_std_row.spec_id 匹配
- stg_amz_std_row.listing_id 匹配
- 匹配字段优先级：models > title > sku
- 成本回填优先级：
  1. store_id + sku -> product_listing
  2. store_id + asin -> product_listing
  3. spec 默认成本兜底
- match_status 更新
- 未匹配查询接口

### Out of Scope
- fact 生成
- 前端页面
- SKU 管理中的手动匹配按钮

## 输出要求
1. 匹配引擎实现
2. 成本回填实现
3. 统计接口
4. unit test + integration test

## 验收标准
- 命中 listing 时优先用 listing 成本
- listing 空时回退 spec 默认成本
- 匹配失败标记正确
- 未匹配数据可查询

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
仅处理 stg 数据，不生成 fact。
完成后停止。