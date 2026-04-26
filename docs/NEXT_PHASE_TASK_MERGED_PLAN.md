# NEXT_PHASE_TASK_MERGED_PLAN

## 1. 目标
将原本过细的后续页面任务合并成较少的任务，降低 token 消耗、减少页面定义不一致、减少重复约束说明。

---

## 2. 合并后的任务列表

### TASK-16 Analysis Pages
范围：
- 产品业绩页面
- 店铺业绩页面
- 产品利润分析页面
- 店铺利润分析页面

依赖：
- TASK-15
- docs/FRONTEND_PAGE_PRD_UNIFIED.md

输出：
- 页面代码
- 图表配置
- 表格列定义
- 联调说明
- 页面测试清单

---

### TASK-17 Diagnosis and Personal Pages
范围：
- ASIN 诊断页面
- 店铺诊断页面
- 个人绩效页面

依赖：
- TASK-15
- TASK-16
- docs/FRONTEND_PAGE_PRD_UNIFIED.md

输出：
- 页面代码
- API 对接
- 图表配置
- 表格定义
- 页面测试清单

---

### TASK-18 Import Trace and Match Governance Pages
范围：
- 导入批次列表页面
- 导入批次详情页面
- 原始数据追溯页面
- 异常数据治理页面
- 规格匹配与成本回填页面
- 人工指定 spec
- 修正后重算入口

依赖：
- TASK-06 ~ TASK-14
- docs/FRONTEND_PAGE_PRD_UNIFIED.md

输出：
- 页面代码
- 批量人工修正能力完善
- 审计联动说明
- 重算联动说明
- 页面测试清单

---

### TASK-19 Operation Center Pages
范围：
- 任务中心页面
- 审计日志页面
- 店铺清理页面

依赖：
- TASK-14
- docs/FRONTEND_PAGE_PRD_UNIFIED.md

输出：
- 页面代码
- 危险操作交互
- 联调说明
- 页面测试清单

---

### TASK-20 Frontend Permission Route Layout
范围：
- 菜单权限
- 路由权限
- 页面布局整合
- 店铺选择器权限联动

依赖：
- TASK-02
- TASK-03
- TASK-03.1
- TASK-16 ~ TASK-19
- docs/FRONTEND_PAGE_PRD_UNIFIED.md

输出：
- 权限模型说明
- 路由守卫
- 菜单可见性控制
- 页面访问矩阵

---

### TASK-21 Orchestration and Concurrency
范围：
- 执行编排说明
- 并发与幂等规则
- 删除/重算/覆盖/清理互斥规则

依赖：
- TASK-06 ~ TASK-14
- docs/MASTER_PRD_CONSTRAINTS.md

输出：
- 技术设计文档
- 必要增强说明
- 回归测试补充

---

## 3. 顺序建议

### P0
- TASK-16
- TASK-18

### P1
- TASK-17
- TASK-19

### P2
- TASK-20
- TASK-21

---

## 4. 原则
1. 页面内容以 docs/FRONTEND_PAGE_PRD_UNIFIED.md 为准
2. 后端接口尽量复用 TASK-15
3. 不重复拆很细的小 task
4. 每个 task 完成后停止，不跨范围实现