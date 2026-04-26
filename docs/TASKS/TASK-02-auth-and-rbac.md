# TASK-02 Auth and RBAC

## 依赖
- TASK-01
- docs/MASTER_PRD_CONSTRAINTS.md
- docs/DB_SCHEMA_INPUT.md
## 本次目标
实现登录、JWT、角色权限控制。

## 本次范围
### In Scope
- sys_user
- sys_role
- sys_user_role
- 登录接口
- 获取当前用户接口
- JWT 鉴权
- 基于角色的访问控制
- 初始化角色数据：ADMIN / EDITOR / OPERATOR

### Out of Scope
- store_user 店铺授权
- 店铺数据权限过滤
- 业务页面

## 输出要求
1. 数据库迁移脚本
2. entity / mapper / service / controller
3. JWT 配置
4. 权限配置
5. integration test
6. 启动与测试命令

## 验收标准
- 登录成功返回 token
- token 鉴权生效
- 角色权限生效
- 未登录访问返回 401
- 越权访问返回 403

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
不要改动 TASK-01 已完成结构，除非确有必要并说明原因。
完成后停止。