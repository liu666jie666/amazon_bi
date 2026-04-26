# TASK-15 Query API and Regression

## 依赖
- TASK-14
- docs/MASTER_PRD_CONSTRAINTS.md

## 本次目标
实现核心查询 API，并完成回归测试。

## 本次范围
### In Scope
- 产品业绩列表 API
- 店铺业绩列表 API
- 产品利润分析 summary/trends/pies/bars
- 店铺利润分析 summary/trends/pies/bars
- ASIN 搜索
- ASIN 诊断
- 店铺诊断
- 个人绩效与排名
- 回归测试报告

### Out of Scope
- 前端完整页面开发
- UI 美化

## 输出要求
1. API 清单
2. DTO / VO
3. 查询实现
4. 图表统一返回结构
5. 回归测试用例
6. 测试报告模板

## 验收标准
- 查询结果正确
- 店铺权限过滤生效
- 图表接口可直接被前端消费
- 导入 -> 标准化 -> 匹配 -> 计算 -> 覆盖 -> 删除回滚 主链路回归通过

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
不要再修改数据库结构，除非必须并明确说明。
完成后停止。