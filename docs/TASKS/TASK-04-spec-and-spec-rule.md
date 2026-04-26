# TASK-04 Spec and Spec Rule

## 依赖
- TASK-03
- docs/MASTER_PRD_CONSTRAINTS.md
- docs/DB_SCHEMA_INPUT.md
## 本次目标
实现规格管理与匹配规则管理。

## 本次范围
### In Scope
- spec
- spec_rule
- 规格 CRUD
- 规则 CRUD
- 规则优先级调整
- 启用/禁用

### Out of Scope
- 实际匹配逻辑
- 导入
- 成本回填

## 输出要求
1. 数据库迁移脚本
2. 管理接口
3. 排序接口
4. DTO/VO
5. integration test

## 验收标准
- 规格可新增/编辑/删除
- 规则可新增/编辑/删除
- 规则优先级可调整
- 禁用规则不参与后续任务

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
只做主数据管理，不做匹配引擎。
完成后停止。