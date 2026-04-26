# TASK-13 Batch Delete Rollback

## 依赖
- TASK-12
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
实现删除批次与回滚恢复。

## 本次范围
### In Scope
- 删除 import_batch 关联 raw/stg/fact 数据
- 若删除的是 active 批次，恢复上一 SUCCESS 批次 active
- 批次状态：DELETING -> DELETED
- 审计日志写入

### Out of Scope
- 店铺清理
- 异步任务框架重构

## 输出要求
1. 删除事务方案
2. 恢复逻辑
3. 审计日志代码
4. integration test

## 验收标准
- 删除非 active 批次不影响当前 active
- 删除 active 批次后恢复上一有效批次
- 数据一致
- 审计日志存在

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
必须事务安全。
完成后停止。