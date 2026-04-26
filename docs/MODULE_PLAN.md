# MODULE_PLAN

## 1. 开发顺序
1. TASK-01-project-bootstrap
2. TASK-02-auth-and-rbac
3. TASK-03-store-and-store-user
4. TASK-04-spec-and-spec-rule
5. TASK-05-listing-management
6. TASK-06-import-file-and-batch
7. TASK-07-raw-parse-and-persist
8. TASK-08-standardization-stg
9. TASK-09-spec-match-and-cost-fill
10. TASK-10-fact-product-month
11. TASK-11-fact-store-month
12. TASK-12-batch-cover-switch
13. TASK-13-batch-delete-rollback
14. TASK-14-task-audit-store-clean
15. TASK-15-query-api-and-regression

## 2. 依赖关系
- TASK-02 依赖 TASK-01
- TASK-03 依赖 TASK-02
- TASK-04 依赖 TASK-03
- TASK-05 依赖 TASK-04
- TASK-06 依赖 TASK-03
- TASK-07 依赖 TASK-06
- TASK-08 依赖 TASK-07
- TASK-09 依赖 TASK-04、TASK-05、TASK-08
- TASK-10 依赖 TASK-09
- TASK-11 依赖 TASK-10
- TASK-12 依赖 TASK-10、TASK-11
- TASK-13 依赖 TASK-12
- TASK-14 依赖 TASK-13
- TASK-15 依赖 TASK-14

## 3. 里程碑
### 里程碑 A：基础可运行
- TASK-01 ~ TASK-03

### 里程碑 B：主数据可维护
- TASK-04 ~ TASK-05

### 里程碑 C：导入链路打通
- TASK-06 ~ TASK-09

### 里程碑 D：计算链路打通
- TASK-10 ~ TASK-11

### 里程碑 E：版本与清理能力完成
- TASK-12 ~ TASK-14

### 里程碑 F：查询交付与回归
- TASK-15

## 4. 执行原则
- 一次只执行一个 TASK
- 每个 TASK 分三步：
  1. 先设计
  2. 再代码
  3. 再测试
- 完成当前任务后停止，等待确认
- 不允许 AI 提前实现后续任务

## 5. 建议交付节奏
- 每个 TASK 输出：
  - 设计说明
  - 文件清单
  - 代码
  - 测试
  - 运行命令
  - 已知限制

## 6. 风险点
- 导入样本结构复杂，需优先验证 raw 落库
- 标准化字段映射可能反复调整
- 覆盖导入与删除回滚必须做事务保护
- 查询 API 必须严格做 store_id 权限过滤