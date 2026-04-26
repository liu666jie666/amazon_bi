# TASK-01 Project Bootstrap

## 依赖
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
建立可运行的最小项目骨架。

## 本次范围

### In Scope
- backend 基础工程初始化
- frontend 基础工程初始化
- FastAPI / Python 3.11+ / MySQL / Redis 基础配置
- Vue3 / Element Plus / Pinia / Router 初始化
- OpenAPI 文档（由 FastAPI 自动生成）
- 全局异常处理
- 统一返回结构
- `/health` 健康检查

### Out of Scope
- 业务表
- 登录
- 导入
- 计算
- 前端业务页面

## 输出要求
1. 项目目录结构
2. 新增文件清单
3. 后端启动代码
4. 前端启动代码
5. 运行步骤
6. smoke test

## 验收标准
- 后端可启动
- 前端可启动
- `/health` 返回 success
- FastAPI 文档可访问（如 `/docs`）

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
只实现本任务，不要提前实现其他任务。
后端技术栈使用 FastAPI，不使用 Spring Boot / Java / Maven。
完成后停止，等待下一步。