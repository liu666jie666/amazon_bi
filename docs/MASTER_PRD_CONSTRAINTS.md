# MASTER_PRD_CONSTRAINTS

## 1. 项目名称
亚马逊多店铺财务与运营分析系统

## 2. 项目目标
构建一个支持多店铺、多产品、多月份的数据分析系统，覆盖：
- 财务分析
- 利润分析
- 产品业绩
- 店铺业绩
- ASIN 诊断
- 店铺诊断
- 个人绩效
- 导入追溯
- 批次回滚
- 店铺清理

目标不是 demo，而是：
- 功能完整
- 可运行
- 可维护
- 可测试
- 可回滚
- 数据可追溯

## 3. 技术栈约束（不可随意更改）

### 后端
- Python 3.11+
- FastAPI
- FastAPI Security / JWT
- SQLAlchemy 2.x
- MySQL 8
- Redis
- Python 依赖管理（requirements.txt / pyproject.toml）

### 前端
- Vue 3
- Element Plus
- Pinia
- Vue Router
- Axios
- ECharts

### 文件解析
- xlsx：openpyxl / pandas
- csv：Python csv / pandas

### 部署
- Nginx
- API 服务
- Worker 异步任务
- MySQL
- Redis

## 4. 系统角色与权限

### ADMIN
- 拥有全部权限
- 可管理用户、店铺、规格、规则、汇率、导入、删除批次、清理店铺

### EDITOR
- 可导入数据
- 可查看导入记录、原始数据、异常数据
- 不可修改店铺、用户、规格、汇率

### OPERATOR
- 只能查看被授权店铺的数据
- 可查看产品业绩、店铺业绩、利润分析、诊断、个人绩效
- 不可导入，不可删除批次，不可清理店铺

### 数据权限
- 所有查询接口必须做 store_id 权限过滤
- Admin 看全部
- 其他角色仅看被授权店铺

## 5. 核心业务模块
1. 登录与权限
2. 店铺管理
3. 店铺授权
4. SKU / Listing 管理
5. 规格管理
6. 规格匹配规则管理
7. 文件上传
8. 导入批次管理
9. 原始数据全量存储
10. 标准化中间表
11. 规格匹配与成本回填
12. 产品月度事实表
13. 店铺月度事实表
14. 覆盖导入
15. 删除批次回滚
16. 店铺清理
17. 产品业绩
18. 店铺业绩
19. 产品利润分析
20. 店铺利润分析
21. ASIN 诊断
22. 店铺诊断
23. 个人绩效
24. 异步任务中心
25. 审计日志

## 6. 数据库设计约束

### 金额字段
- 使用 DECIMAL(18,3)

### 百分比字段
- 使用 DECIMAL(9,6)
- 存储范围 0~1

### 月份字段
- 使用 DATE
- 存储为当月 1 号，如 2026-03-01

### 审计与追溯
必须保留：
- 原始文件
- 原始 sheet
- 原始行
- 原始单元格
- 标准化行
- 事实表
- 批次状态
- 操作审计

## 7. 导入格式要求
必须支持：
- .xlsx
- .csv

### xlsx 要求
- 支持多 sheet
- 支持多级表头
- 支持单元格类型识别
- 所有单元格内容必须可落库

### csv 要求
- 支持 UTF-8
- 支持 UTF-8-SIG
- 支持 GBK
- 支持 GB18030
- 支持逗号与分号分隔
- 所有字段必须可落库

### 数字解析要求
必须支持：
- 1,234.567
- 1.234,567
- (1,234.567)
- $1,234.567
- €1.234,567
- 25.6%
- 0.256

## 8. 原始数据全量存储要求
必须至少包含：
- import_file
- import_batch
- import_sheet
- raw_source_row
- raw_source_cell
- stg_amz_std_row

任何未识别字段都不能丢失，必须至少保留在 raw 表中。

## 9. 规格匹配规则
匹配输入优先级：
1. models
2. title
3. sku

匹配顺序：
1. NxM 精确匹配
2. NxMFT-Vinyl 精确匹配（忽略大小写）
3. NxM% 前缀匹配
4. NXM 精确匹配
5. N*M 精确匹配

支持规则类型：
- EXACT
- PREFIX
- REGEX

## 10. 成本回填优先级
1. store_id + sku 命中 product_listing
2. 若失败，则 store_id + asin
3. 若 listing 成本为空，则回退到 spec 默认成本
4. 若仍为空，则标记异常

## 11. 核心公式（不可修改）
设：
- CostPlatforms = GMV - Payment
- CostQty = SalesNum + InventoryClearance + InventoryDisposal + InventoryRemove
- UnitCost = ASINProduct + ASINIntlFee

### 总成本
TotalCost = CostPlatforms + CostQty * UnitCost

### 预估毛利润
EstimatedGrossProfit = GMV - TotalCost

### 毛利润
GrossProfit = Payment - CostQty * UnitCost

### 回款率
PaymentRate = Payment / GMV

### 综合利润率
ProfitRate = (GMV - TotalCost) / GMV

### 营销费用占比
MarketingRate = MarketingFee / GMV

### 客单价
AvgOrderPrice = GMV / SalesNum

### GMV/总库存
InventoryGmvRatio = GMV / Inventory

### 周转率（月）
TurnoverMonths = Inventory / SalesNum

### 废弃库存率
DisposalInventoryRate = InventoryDisposal / Inventory

### 通用规则
- 分母为 0，返回 NULL
- 前端显示 --
- 金额保留 3 位小数

## 12. 导入批次状态机（不可修改）
CREATED
→ FILE_SAVED
→ PARSING
→ RAW_SAVED
→ STANDARDIZING
→ MATCHING
→ CALCULATING
→ SUCCESS

异常：
- 任意阶段 → FAILED
- SUCCESS 被新批次覆盖 → COVERED
- SUCCESS / FAILED / COVERED → DELETING → DELETED

## 13. 任务状态机
PENDING
→ RUNNING
→ SUCCESS

异常：
- RUNNING → FAILED
- PENDING / RUNNING → CANCELLED

## 14. SKU 匹配状态机
UNMATCHED
→ AUTO_MATCHED
→ MANUAL_CONFIRMED

其他：
- UNMATCHED → MANUAL_MATCHED
- UNMATCHED / AUTO_MATCHED → MATCH_FAILED

## 15. 覆盖导入规则
同一：
- store_id
- period_month
- report_type

再次导入时：
1. 新批次成功后成为 active
2. 旧批次状态变为 COVERED
3. 旧 fact 数据 is_active = 0
4. 新 fact 数据 is_active = 1

## 16. 删除批次规则
删除批次时：
1. 删除该批次 raw/stg/fact 数据
2. 如果该批次是 active：
   - 恢复上一 SUCCESS 批次的 fact 为 active
3. 写审计日志
4. 必须事务安全

## 17. 店铺清理规则
清理店铺时可删除：
- 导入批次
- 原始数据
- 标准化数据
- 产品月度事实
- 店铺月度事实
- SKU
- 授权关系
- 可选删除店铺本身

要求：
- 仅 ADMIN
- 必须写审计日志
- 必须异步执行
- 必须事务安全或分阶段幂等执行

## 18. API 统一规范

### Base URL
/api/v1

### 认证方式
Authorization: Bearer <token>

### 返回结构
{
  "code": 0,
  "message": "success",
  "data": {},
  "requestId": "xxx"
}

### 分页结构
{
  "list": [],
  "total": 0,
  "pageNo": 1,
  "pageSize": 20
}

## 19. 编码与实现约束
1. 不允许随意改数据库字段名
2. 不允许擅自更改核心公式
3. 不允许删除原始数据追溯能力
4. 每个任务只修改本任务范围内代码
5. 必须提供：
   - 新增/修改文件清单
   - 启动步骤
   - 测试步骤
   - 已知限制
6. 默认输出 diff 或增量文件，不要重写整个项目

## 20. 测试约束
每个任务必须包含至少以下之一：
- 单元测试
- 集成测试

关键模块必须有集成测试：
- 登录权限
- 导入
- 原始数据落库
- 标准化
- 匹配
- fact 生成
- 覆盖导入
- 删除批次回滚
- 店铺清理

## 21. 现有样例文件
测试样例：
- source.xlsx
- source.csv

已知：
- source.xlsx 含多级表头、超多列
- source.csv 与 xlsx 结构相似
- 列名.csv 不作为系统运行依赖

## 22. 开发目标
目标是：
- 可运行
- 可测试
- 可联调
- 健壮
- 尽量减少返工

不是：
- 一次性输出看似完整但无法运行的大段代码
