# TASK-03 Store and Store User

## 依赖
- TASK-02
- docs/MASTER_PRD_CONSTRAINTS.md
- docs/DB_SCHEMA_INPUT.md
## 本次目标
实现店铺管理与店铺授权。

## 本次范围
### In Scope
- store
- store_user
- 店铺 CRUD
- 店铺授权
- 基于 store_id 的数据权限过滤基础能力

### Out of Scope
- 店铺清理
- 导入
- 规格
- SKU

## 输出要求
1. 数据库迁移脚本
2. CRUD 接口
3. 授权接口
4. store_id 权限过滤方案
5. integration test

## 验收标准
- Admin 可维护店铺
- 可分配用户到店铺
- Operator/Editor 只能访问授权店铺
- 越权返回 403

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
仅实现店铺与授权，不实现清理逻辑。
完成后停止。