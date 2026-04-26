# TASK-05 Listing Management

## 依赖
- TASK-04
- docs/MASTER_PRD_CONSTRAINTS.md
- docs/DB_SCHEMA_INPUT.md
## 本次目标
实现 product_listing 管理。

## 本次范围
### In Scope
- product_listing
- 列表查询
- 新增/编辑/删除
- 批量编辑
- 批量删除

### Out of Scope
- 手动匹配按钮
- 导入自动创建 listing
- fact 计算

## 输出要求
1. 数据库迁移脚本
2. CRUD + batch API
3. 分页查询
4. integration test

## 验收标准
- 支持按 storeId/asin/sku/specId/matchStatus 查询
- 批量编辑成功
- 批量删除成功
- 店铺权限过滤生效

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
只做 listing 管理，不实现匹配逻辑。
完成后停止。