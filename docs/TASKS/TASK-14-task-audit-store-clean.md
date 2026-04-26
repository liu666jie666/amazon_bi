# TASK-14 Task Audit Store Clean

## 依赖
- TASK-13
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
实现异步任务、审计日志、店铺全量清理。

## 本次范围
### In Scope
- job_task
- audit_log
- 导入/重算/删除/清理任务状态管理
- 查询任务接口
- 取消任务接口
- 店铺清理：
  - import_batch
  - raw_source_row/raw_source_cell
  - stg_amz_std_row
  - fact_product_month
  - fact_store_month
  - product_listing
  - store_user
  - 可选删除 store

### Out of Scope
- 前端页面
- 图表 API

## 输出要求
1. 任务框架实现
2. 审计日志实现
3. 店铺清理实现
4. integration test

## 验收标准
- 危险操作均有审计日志
- 任务状态可查询
- 店铺清理范围完整
- 其他店铺数据不受影响

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
清理必须支持配置项，不要写死。
完成后停止。