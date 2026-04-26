# TASK-12 Batch Cover Switch

## 依赖
- TASK-10
- TASK-11
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
实现覆盖导入与 active 切换。

## 本次范围
### In Scope
- import_batch 状态流转补全
- 同 store_id + period_month + report_type 的新旧批次切换
- 新批次 SUCCESS 后：
  - 新批次 fact is_active = 1
  - 旧批次 fact is_active = 0
  - 旧批次状态 = COVERED
- 查询默认只取 active 数据

### Out of Scope
- 删除批次
- 回滚恢复
- 店铺清理

## 输出要求
1. 状态流转说明
2. 切换服务
3. 查询默认 active 方案
4. integration test

## 验收标准
- 重复导入后只有最新批次 active
- 旧批次变为 COVERED
- 查询接口不返回 inactive 数据

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
不要删除旧数据。
完成后停止。