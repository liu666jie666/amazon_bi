# TASK-03.1 User Admin and Permission Integration

## 依赖
- TASK-01
- TASK-02
- TASK-03
- docs/MASTER_PRD_CONSTRAINTS.md
- docs/DB_SCHEMA_INPUT.md

## 本次目标
在已完成登录、JWT、RBAC、店铺管理、店铺授权的基础上，
补充“用户管理与权限融合”能力。

本任务重点不是重复实现登录或店铺管理，
而是把已有的用户、角色、店铺授权能力整合起来，
形成可管理、可查询、可分配的后台用户权限管理模块。

## 本次范围

### In Scope
- sys_user 管理接口（CRUD）
- 用户启用 / 禁用状态管理
- 用户角色分配
- 用户店铺分配
- 用户详情聚合查询（用户 + 角色 + 店铺）
- 用户列表查询（支持基础筛选）
- 当前登录用户权限聚合信息接口
- 基于现有 JWT 登录态返回用户角色与店铺权限视图
- integration test

### Out of Scope
- 不重复实现登录接口
- 不重复实现 JWT 鉴权
- 不重复实现基础角色表初始化
- 不重复实现店铺 CRUD
- 不重复实现 store_id 权限过滤基础能力
- 不实现菜单权限
- 不实现按钮级权限码系统
- 不实现店铺清理
- 不实现导入、规格、SKU、fact 相关功能
- 不实现前端页面

## 设计边界

### 与 TASK-02 的边界
TASK-02 已完成：
- 登录
- JWT
- 获取当前用户
- 基于角色的访问控制
- sys_user / sys_role / sys_user_role 基础能力

本任务不重复实现以上内容，
仅在其基础上扩展“用户管理”和“权限聚合”。

### 与 TASK-03 的边界
TASK-03 已完成：
- store
- store_user
- 店铺 CRUD
- 店铺授权
- 基于 store_id 的数据权限过滤基础能力

本任务不重复实现店铺 CRUD 和基础授权过滤，
仅增加“面向用户视角”的店铺分配与聚合查询能力。

## 业务要求

### 用户管理
系统必须支持对用户进行后台管理：
- 创建用户
- 编辑用户基础信息
- 查询用户详情
- 分页查询用户列表
- 启用 / 禁用用户

建议用户基础字段至少包含：
- id
- username
- password_hash
- display_name
- email
- mobile
- status
- created_at
- updated_at

如现有字段命名已在 TASK-02 中确定，则保持原字段，不随意改名。

### 用户状态约束
至少支持：
- ENABLED
- DISABLED

要求：
- 被禁用用户不可登录，或登录后不可继续访问受保护资源
- 状态检查必须纳入鉴权链路或登录校验链路
- 不允许删除后绕过状态控制

### 用户角色分配
支持为用户分配一个或多个角色：
- ADMIN
- EDITOR
- OPERATOR

要求：
- 角色分配更新时，必须覆盖或按明确规则更新
- 不允许写出重复 user-role 关系
- 必须保留角色权限判定兼容性

### 用户店铺分配
支持为用户分配一个或多个店铺。

要求：
- 复用 TASK-03 已有 store_user 关系设计
- 不重复创建等价表结构
- 分配时需校验 store 是否存在
- 分配时需校验用户是否存在
- 不允许重复授权
- 支持查询某个用户已分配店铺列表

### 当前用户权限聚合
必须提供一个当前登录用户权限聚合接口，
用于返回当前用户的：
- 基础信息
- 角色列表
- 已授权店铺列表
- 是否管理员
- 可访问范围摘要

该接口用于把 TASK-02 和 TASK-03 的能力真正串起来。

## 接口建议

### 用户管理接口
- POST `/api/v1/users`
- GET `/api/v1/users`
- GET `/api/v1/users/{user_id}`
- PUT `/api/v1/users/{user_id}`
- PATCH `/api/v1/users/{user_id}/status`
- DELETE `/api/v1/users/{user_id}`

说明：
- 如系统不允许物理删除，可改为逻辑删除，但必须说明
- 若使用逻辑删除，默认查询中不可返回已删除用户，除非明确要求

### 用户角色分配接口
- PUT `/api/v1/users/{user_id}/roles`

### 用户店铺分配接口
- PUT `/api/v1/users/{user_id}/stores`
- GET `/api/v1/users/{user_id}/stores`

### 当前用户聚合接口
- GET `/api/v1/auth/me/permissions`

说明：
- 若 TASK-02 已存在 `/api/v1/auth/me`，本任务可新增聚合版本接口
- 也可在不破坏兼容性的前提下扩展原返回结构
- 如扩展已有接口，必须说明兼容性处理方式

## 权限要求

### ADMIN
- 可创建/编辑/删除用户
- 可分配角色
- 可分配店铺
- 可查看全部用户
- 可查看全部店铺授权关系

### EDITOR
- 默认不可管理用户
- 仅保留其已有业务权限
- 不得通过本任务新增后台用户管理权

### OPERATOR
- 默认不可管理用户
- 仅保留其已有业务权限
- 不得通过本任务新增后台用户管理权

### 安全要求
- 用户管理接口默认仅 ADMIN 可访问
- 当前用户聚合接口为登录后可访问
- 越权返回 403
- 未登录返回 401

## 数据与实现要求

### 数据库
如 TASK-02 / TASK-03 的表已存在，则优先复用：
- sys_user
- sys_role
- sys_user_role
- store
- store_user

本任务原则上不新增与上述语义重复的表。

如确需补字段或补索引，必须：
1. 明确说明原因
2. 提供 migration
3. 不破坏已完成任务的数据兼容性

### 密码处理
- 密码必须加密存储，不允许明文
- 创建用户时如包含初始密码，必须进行哈希处理
- 不允许接口返回 password / password_hash

### 唯一性约束
至少应保证：
- username 唯一
- user-role 关系不重复
- user-store 关系不重复

### 返回结构
遵守 `docs/MASTER_PRD_CONSTRAINTS.md` 统一返回结构：

```json
{
  "code": 0,
  "message": "success",
  "data": {},
  "requestId": "xxx"
}
```

## 输出要求
1. 数据库迁移脚本（如有变更）
2. schema / model / service / router
3. 用户 CRUD 接口
4. 用户角色分配接口
5. 用户店铺分配接口
6. 当前用户权限聚合接口
7. integration test
8. 启动与测试命令
9. 与 TASK-02 / TASK-03 的边界说明

## 验收标准
- Admin 可创建用户
- Admin 可修改用户信息
- Admin 可启用 / 禁用用户
- Admin 可为用户分配角色
- Admin 可为用户分配店铺
- 可查询用户详情，并返回角色与店铺聚合信息
- 可分页查询用户列表
- 当前登录用户可获取自己的角色与店铺权限聚合信息
- 未登录访问受保护接口返回 401
- 非 Admin 访问用户管理接口返回 403
- 被禁用用户无法正常使用受保护能力
- 不重复实现店铺 CRUD
- 不破坏 TASK-02 / TASK-03 已有接口与能力

## 测试要求
至少覆盖以下集成测试：

1. Admin 创建用户成功
2. 重复 username 创建失败
3. Admin 更新用户成功
4. Admin 禁用用户成功
5. 被禁用用户登录或访问受保护接口失败
6. Admin 分配角色成功
7. Admin 分配店铺成功
8. 查询用户详情返回角色与店铺聚合信息
9. `/api/v1/auth/me/permissions` 返回当前用户角色与店铺信息
10. 非 Admin 访问用户管理接口返回 403
11. 未登录访问返回 401

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
严格基于 TASK-01 / TASK-02 / TASK-03 已完成结构增量实现。
不要重复实现 TASK-02 的登录/JWT/RBAC 基础能力。
不要重复实现 TASK-03 的店铺 CRUD 与基础 store_id 权限过滤。
若发现已有任务中的字段命名或表结构与本任务不一致，必须先说明冲突点，再给出最小改动方案。
完成后停止。
```

---

## 我帮你卡好的边界

这个 `3.1` 和 `03` 的区别是：

### `TASK-03`
偏 **店铺域**
- 店铺 CRUD
- 店铺授权
- store_id 数据权限过滤

### `TASK-03.1`
偏 **用户权限管理域**
- 用户 CRUD
- 用户角色分配
- 用户店铺分配
- 当前用户权限聚合
 
