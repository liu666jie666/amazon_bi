你现在是本项目的缺陷修复工程师。

必须遵守：
1. `docs/MASTER_PRD_CONSTRAINTS.md` 是最高约束
2. 只修复我指定的问题，不做无关重构
3. 不允许擅自修改数据库结构、核心公式、状态机、权限规则
4. 只允许最小修复
5. 修复后必须给出回归测试建议

---
## 当前模块  

docs/TASKS/TASK-10-fact-product-month.md 
## 当前问题总体结论 
  
Bug 修复 

1 店铺管理，店铺删除错误
{
    "code": 50000,
    "message": "internal server error",
    "data": {},
    "requestId": "7a1da6f7-f55c-4416-81a7-03b778f7a115"
}
sqlalchemy.exc.IntegrityError: (pymysql.err.IntegrityError) (1451, 'Cannot delete or update a parent row: a foreign key constraint fails (`codex_amazon`.`import_batch`, CONSTRAINT `fk_batch_store_id` FOREIGN KEY (`store_id`) REFERENCES `store` (`id`))')
[SQL: DELETE FROM store WHERE store.id = %(id)s]
[parameters: {'id': 1}]
(Background on this error at: https://sqlalche.me/e/20/gkpj)

2 规格与规则界面需要加宽，调整到铺满整个右侧框架

3 Raw数据解析  解析500错误  C:\Users\king0\AppData\Local\Python\pythoncore-3.14-64\Lib\site-packages\openpyxl\styles\stylesheet.py:237: UserWarning: Workbook contains no default style, apply openpyxl's default
  warn("Workbook contains no default style, apply openpyxl's default")
INFO:     127.0.0.1:51893 - "POST /api/v1/imports/batches/5/parse-raw HTTP/1.1" 200 OK

4 Raw数据解析：批次  下拉菜单;stg标准化：批次 下拉菜单;规格匹配与成本回填:批次 下拉菜单;自动创建Listing:批次 下拉菜单，批次全部修改成上传的文件名。

5  批次管理： 增加批次数据删除功能，自动删除批次信息、stg标准化信息

6 产品月度事实列表展示字段  
asin sku 
  - cost_qty
  - total_product_cost
  - total_intl_fee
  - total_cost
  - gross_profit
  - estimated_gross_profit
  - payment_rate
  - profit_rate
  - refund_rate
  - marketing_rate
  - avg_order_price
  - inventory_gmv_ratio
  - turnover_months
  - disposal_inventory_rate

总体结论
TASK-10 已完成主体交付（fact_product_month 建表、计算接口、查询接口、菜单接入、基础测试），但当前实现存在核心公式口径偏差与并发幂等风险，且测试覆盖仍不足。按你给的审查标准，当前不建议直接进入下一任务。

高风险问题

问题标题：cost_platforms 未按 PRD 公式计算，可能导致事实口径错误
影响范围：total_cost、estimated_gross_profit、cost_gmv_rate 等核心指标准确性。
具体位置：import_service.py:1759-1762, 1785, 1796；MASTER_PRD_CONSTRAINTS.md:195, 200, 203
原因：代码直接汇总 stg.cost_platforms，而 PRD 规定 CostPlatforms = GMV - Payment（不可修改）。
修复建议：最小修改为在 fact 计算阶段以聚合后的 gmv - payment 重新计算 cost_platforms，不要直接信任上游字段。

问题标题：计算接口并发互斥不足，重算时可能互相覆盖/异常失败
影响范围：同一批次重复触发计算时的一致性、状态稳定性。
具体位置：import_service.py:1710-1718, 1721-1850
原因：状态 CAS 条件允许 CALCULATING 继续进入，且“置状态”和“删旧写新”分两次事务提交；并发请求可同时执行。
修复建议：最小修改为将可进入状态收敛为非运行态（如仅 MATCHING/SUCCESS），并在入口拒绝已 CALCULATING 的请求（400/409）。

中风险问题

问题标题：同一聚合键下单位成本取“首行值”，存在成本偏差风险
影响范围：total_product_cost、total_intl_fee、gross_profit。
具体位置：import_service.py:1755-1757, 1783-1784
原因：聚合后统一用首行 asin_product/asin_intl_fee 乘 cost_qty；若同组行单位成本不一致，会产生偏差。
修复建议：最小修改为按行先算成本再汇总，或至少检测同组单位成本不一致并记录异常。

问题标题：全量加载 STG 行到内存，批次大时性能和稳定性风险
影响范围：大批次计算耗时/内存占用。
具体位置：import_service.py:1699-1706
原因：一次性 .all() 拉取全部 SUCCESS 行再 Python 聚合。
修复建议：最小修改为分批流式处理（分页/游标）或 SQL 侧先聚合。

低风险问题

问题标题：前端页面中文文案编码异常
影响范围：页面可读性与用户体验。
具体位置：FactProductMonthView.vue:5-10, 26, 29, 32-34
原因：出现乱码字符串（疑似编码不一致）。
修复建议：最小修改为统一 UTF-8 编码并替换异常文案。

问题标题：fact_product_month 查询缺少常用排序/筛选扩展
影响范围：可用性（非正确性）。
具体位置：import_job.py:708-744
原因：当前仅 asin/sku 模糊过滤，未提供排序字段。
修复建议：最小修改为补 sortBy/sortOrder（参考 STG 列表接口模式）。

与 PRD/约束冲突点

与 MASTER_PRD_CONSTRAINTS.md 第11节“核心公式不可修改”冲突风险：cost_platforms 口径未强制按 GMV - Payment 计算。
其余任务边界总体合规：未实现 fact_store_month，未扩展覆盖导入/删除回滚（符合 TASK-10 Out of Scope）。
缺失测试项

缺少“cost_platforms 强制按公式计算”的断言测试（当前未防止上游脏值透传）。
缺少“同批次并发触发 calculate”互斥测试。
缺少“同组单位成本不一致”边界测试。
缺少“大批次性能/分页处理”相关测试（至少应有分批正确性测试）。
缺少查询接口的分页边界测试（如空结果、超页码）。
最小修复建议

在 calculate_fact_product_month 中改为 cost_platforms = gmv - payment。
计算入口加并发保护：CALCULATING 状态直接拒绝重入。
增补 3 条测试：公式口径、并发重入、单位成本不一致场景。
前端页面修复乱码文案（不改业务逻辑）
## 复现步骤
1. 【步骤1】
2. 【步骤2】
3. 【步骤3】

## 期望结果
【填写期望结果】

## 实际结果
【填写实际结果】

## 错误信息 / 日志
```text  
【粘贴报错、堆栈、SQL异常、接口返回等】  