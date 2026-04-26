\# FRONTEND\_PAGE\_PRD\_UNIFIED



\## 1. 文档目标

本文件用于统一亚马逊多店铺财务与运营分析系统的前端页面内容、展示口径、权限行为、交互方式与验收标准，避免不同页面在字段、图表、空态、权限、金额/百分比显示等方面出现不一致。



本文件基于：

\- docs/MASTER\_PRD\_CONSTRAINTS.md

\- TASK-15-query-api-and-regression.md



本文件优先约束前端页面，不重做后端主链路。



\---



\## 2. 页面范围



本文件覆盖以下页面：



\### 分析类页面

1\. 产品业绩页面

2\. 店铺业绩页面

3\. 产品利润分析页面

4\. 店铺利润分析页面

5\. ASIN 诊断页面

6\. 店铺诊断页面

7\. 个人绩效页面



\### 导入与治理类页面

8\. 导入批次列表页面

9\. 导入批次详情页面

10\. 原始数据追溯页面

11\. 异常数据治理页面

12\. 规格匹配与成本回填页面（含人工指定 spec）

13\. 重算操作入口页面



\### 运维治理类页面

14\. 任务中心页面

15\. 审计日志页面

16\. 店铺清理页面



\---



\## 3. 全局统一规则



\### 3.1 权限规则

依据 MASTER\_PRD\_CONSTRAINTS.md：



\#### ADMIN

\- 拥有全部权限

\- 可访问全部页面

\- 可执行危险操作：删除批次、店铺清理、人工修正、重算



\#### EDITOR

\- 可导入数据

\- 可查看导入记录、原始数据、异常数据

\- 可进入规格匹配与成本回填页面

\- 可执行人工指定 spec

\- 不可管理用户、店铺、规格、汇率

\- 不可清理店铺



\#### OPERATOR

\- 只能查看被授权店铺的数据

\- 可查看分析类页面：

&#x20; - 产品业绩

&#x20; - 店铺业绩

&#x20; - 利润分析

&#x20; - 诊断

&#x20; - 个人绩效

\- 不可进入导入治理页面

\- 不可删除批次

\- 不可清理店铺

\- 不可人工修正匹配



\### 3.2 店铺权限过滤

\- 所有查询页面都必须按 `store\_id` 做权限过滤

\- ADMIN 可看全部

\- 其他角色仅可看授权店铺

\- 前端所有店铺选择器必须只展示用户有权限的店铺



\### 3.3 金额展示规则

\- 金额字段使用后端返回值直接展示

\- 前端统一保留 3 位小数

\- 空值显示 `--`



\### 3.4 百分比展示规则

\- 后端存储范围为 0\~1

\- 前端统一乘以 100 后显示 `%`

\- 例如：`0.256000 -> 25.600%`

\- 空值显示 `--`



\### 3.5 分母为 0 的规则

\- 后端应返回 `null`

\- 前端统一显示 `--`



\### 3.6 默认数据范围

\- 默认仅查询 active 数据

\- 默认月份为最近一个可用月份

\- 默认店铺为“全部可见店铺”



\### 3.7 图表统一

TASK-15 已定义图表统一返回结构，前端图表统一分为：

\- summary

\- trends

\- pies

\- bars



\### 3.8 页面通用状态

每个页面必须支持：

\- 加载态

\- 空状态

\- 错误态

\- 无权限态（如适用）



\### 3.9 页面通用结构

分析类页面统一使用以下布局：

1\. 查询区

2\. 汇总卡区

3\. 图表区

4\. 表格区

5\. 分页区



治理类页面统一使用以下布局：

1\. 查询区

2\. 状态/统计区

3\. 明细表区

4\. 操作区

5\. 弹窗/抽屉详情区



\---



\## 4. 菜单与路由建议



\### 4.1 分析

\- `/analysis/performance/product`

\- `/analysis/performance/store`

\- `/analysis/profit/product`

\- `/analysis/profit/store`

\- `/analysis/diagnosis/asin`

\- `/analysis/diagnosis/store`

\- `/analysis/personal`



\### 4.2 导入治理

\- `/import/batches`

\- `/import/batches/:id`

\- `/import/raw-trace/:batchId`

\- `/import/exceptions/:batchId`

\- `/import/spec-match-governance/:batchId`



\### 4.3 运维中心

\- `/ops/tasks`

\- `/ops/audit`

\- `/ops/store-clean`



\---



\## 5. 页面详细定义



\# 5.1 产品业绩页面



\## 页面目标

按产品维度展示核心经营结果，便于运营查看店铺内不同 ASIN / SKU 的业绩表现。



\## 目标角色

\- ADMIN

\- OPERATOR



\## 查询条件

\- periodMonth

\- monthRange（可选）

\- storeId

\- asin（可选）

\- sku（可选）

\- keyword（可选）

\- sortField

\- sortOrder



\## 汇总卡

至少包括：

\- GMV

\- Payment

\- SalesNum

\- MarketingFee

\- Inventory

\- InventoryDisposal



\## 图表

\- trends：GMV 趋势、Payment 趋势、SalesNum 趋势

\- pies：按店铺 / ASIN 的 GMV 占比

\- bars：Top ASIN / SKU 排名



\## 表格列

至少包括：

\- storeName

\- periodMonth

\- asin

\- sku

\- title（如有）

\- salesNum

\- gmv

\- payment

\- marketingFee

\- inventory

\- inventoryDisposal

\- updatedAt（如有）



\## 交互

\- 点击 ASIN 可跳转到 ASIN 诊断页面

\- 支持分页

\- 支持排序

\- 支持条件重置



\## 展示规则

\- 金额保留 3 位小数

\- 百分比字段如无则不显示

\- 空值显示 `--`



\## 验收标准

\- 查询结果正确

\- 店铺权限过滤生效

\- 分页排序正常

\- 图表和表格联动刷新

\- 空状态和错误态正常



\---



\# 5.2 店铺业绩页面



\## 页面目标

按店铺维度展示经营规模与基础运营结果，帮助快速比较不同店铺业绩。



\## 目标角色

\- ADMIN

\- OPERATOR



\## 查询条件

\- periodMonth

\- monthRange（可选）

\- storeId（单选/多选）

\- keyword（可选）

\- sortField

\- sortOrder



\## 汇总卡

至少包括：

\- GMV

\- Payment

\- SalesNum

\- MarketingFee

\- Inventory

\- InventoryDisposal



\## 图表

\- trends：店铺 GMV 趋势、Payment 趋势

\- pies：店铺 GMV 占比

\- bars：店铺排名



\## 表格列

至少包括：

\- storeName

\- periodMonth

\- salesNum

\- gmv

\- payment

\- marketingFee

\- inventory

\- inventoryDisposal



\## 验收标准

\- 查询结果正确

\- 店铺权限过滤正确

\- 图表可被直接消费

\- 支持分页与排序



\---



\# 5.3 产品利润分析页面



\## 页面目标

按产品维度展示利润结果，帮助定位具体 ASIN / SKU 的利润贡献和问题点。



\## 目标角色

\- ADMIN

\- OPERATOR



\## 查询条件

\- periodMonth

\- monthRange（可选）

\- storeId

\- asin（可选）

\- sku（可选）

\- keyword（可选）

\- currencyView（原币种 / USD，如后端支持）

\- sortField

\- sortOrder



\## 汇总卡

至少包括：

\- GMV

\- Payment

\- TotalCost

\- EstimatedGrossProfit

\- GrossProfit

\- PaymentRate

\- ProfitRate

\- MarketingRate



\## 图表

\- trends：

&#x20; - GMV 趋势

&#x20; - GrossProfit 趋势

&#x20; - ProfitRate 趋势

\- pies：

&#x20; - ASIN 利润占比

&#x20; - 成本结构占比（如后端支持）

\- bars：

&#x20; - Top 利润 ASIN

&#x20; - Bottom 利润 ASIN



\## 表格列

至少包括：

\- storeName

\- periodMonth

\- asin

\- sku

\- salesNum

\- gmv

\- payment

\- totalCost

\- estimatedGrossProfit

\- grossProfit

\- paymentRate

\- profitRate

\- marketingRate

\- avgOrderPrice

\- inventoryGmvRatio

\- turnoverMonths

\- disposalInventoryRate



\## 交互

\- 点击 ASIN 进入 ASIN 诊断页面

\- 支持分页、排序、筛选

\- 支持刷新



\## 展示规则

依据 MASTER\_PRD\_CONSTRAINTS.md：

\- TotalCost = CostPlatforms + CostQty \* UnitCost

\- EstimatedGrossProfit = GMV - TotalCost

\- GrossProfit = Payment - CostQty \* UnitCost

\- PaymentRate = Payment / GMV

\- ProfitRate = (GMV - TotalCost) / GMV

\- MarketingRate = MarketingFee / GMV

\- AvgOrderPrice = GMV / SalesNum

\- InventoryGmvRatio = GMV / Inventory

\- TurnoverMonths = Inventory / SalesNum

\- DisposalInventoryRate = InventoryDisposal / Inventory



分母为 0 时显示 `--`。



\## 验收标准

\- 页面字段口径与 PRD 一致

\- 图表和表格数据一致

\- 跳转诊断页面正常

\- 权限过滤正确



\---



\# 5.4 店铺利润分析页面



\## 页面目标

按店铺维度展示利润结果，是核心经营分析页面之一。



\## 目标角色

\- ADMIN

\- OPERATOR



\## 查询条件

\- periodMonth

\- monthRange（可选）

\- storeId（单选/多选）

\- currencyView（原币种 / USD，如后端支持）

\- sortField

\- sortOrder



\## 汇总卡

至少包括：

\- GMV

\- Payment

\- TotalCost

\- EstimatedGrossProfit

\- GrossProfit

\- PaymentRate

\- ProfitRate

\- MarketingRate



\## 图表

\- trends：

&#x20; - GMV 趋势

&#x20; - GrossProfit 趋势

&#x20; - ProfitRate 趋势

\- pies：

&#x20; - 店铺 GMV 占比

&#x20; - 店铺利润占比

\- bars：

&#x20; - 店铺利润排名

&#x20; - 店铺利润率排名



\## 表格列

至少包括：

\- storeName

\- periodMonth

\- gmv

\- payment

\- totalCost

\- estimatedGrossProfit

\- grossProfit

\- paymentRate

\- profitRate

\- marketingRate

\- avgOrderPrice

\- inventoryGmvRatio

\- turnoverMonths

\- disposalInventoryRate



\## 交互

\- 支持分页

\- 支持排序

\- 支持点击店铺查看更细粒度产品数据（如已有联动）

\- 支持筛选后刷新



\## 验收标准

\- 页面为授权店铺范围内数据

\- 指标展示与 fact\_store\_month 一致

\- 分母为 0 时显示 `--`

\- 图表与列表一致



\---



\# 5.5 ASIN 诊断页面



\## 页面目标

围绕单个 ASIN 做更细粒度诊断，定位低利润、低回款率、高库存等问题。



\## 目标角色

\- ADMIN

\- OPERATOR



\## 查询条件

\- storeId

\- periodMonth

\- asin（必填或从上一页带入）

\- sku（可选）



\## 汇总卡

至少包括：

\- GMV

\- Payment

\- GrossProfit

\- ProfitRate

\- SalesNum

\- Inventory



\## 图表

\- trends：ASIN 月度表现趋势

\- pies：成本或利润构成

\- bars：SKU 对比（如后端支持）



\## 表格列

至少包括：

\- sku

\- salesNum

\- gmv

\- payment

\- totalCost

\- grossProfit

\- profitRate

\- inventory

\- turnoverMonths

\- disposalInventoryRate



\## 验收标准

\- 支持 ASIN 搜索和跳转进入

\- 页面显示口径一致

\- 仅可查看授权店铺的 ASIN 数据



\---



\# 5.6 店铺诊断页面



\## 页面目标

围绕单个店铺输出诊断信息，识别问题店铺和风险指标。



\## 目标角色

\- ADMIN

\- OPERATOR



\## 查询条件

\- storeId

\- periodMonth



\## 汇总卡

至少包括：

\- GMV

\- Payment

\- GrossProfit

\- ProfitRate

\- Inventory

\- TurnoverMonths



\## 图表

\- trends：店铺月度趋势

\- pies：成本结构/利润结构

\- bars：问题指标排名



\## 表格列

至少包括：

\- 指标名称

\- 指标值

\- 同比/环比（如后端支持）

\- 风险提示（如后端支持）



\## 验收标准

\- 支持按店铺/月查询

\- 授权范围正确

\- 图表和表格可直接用于诊断



\---



\# 5.7 个人绩效页面



\## 页面目标

查看个人绩效及排名结果。



\## 目标角色

\- ADMIN

\- OPERATOR



\## 查询条件

\- periodMonth

\- monthRange（可选）

\- storeId（按权限范围）

\- userId / keyword（如后端支持）



\## 汇总卡

至少包括：

\- 个人总 GMV

\- 个人总 Payment

\- 个人总 GrossProfit

\- 个人利润率

\- 当前排名



\## 表格列

至少包括：

\- rank

\- userName

\- storeName（如适用）

\- gmv

\- payment

\- grossProfit

\- profitRate



\## 验收标准

\- 排名展示正确

\- 授权范围正确

\- 排序分页正常



\---



\# 5.8 导入批次列表页面



\## 页面目标

查看所有导入批次状态、结果、异常情况与可执行操作。



\## 目标角色

\- ADMIN

\- EDITOR



\## 查询条件

\- storeId

\- periodMonth

\- reportType

\- batchStatus

\- createdBy

\- createdAtRange



\## 统计区

至少包括：

\- 批次数

\- SUCCESS 数

\- FAILED 数

\- COVERED 数

\- DELETING / DELETED 数



\## 表格列

至少包括：

\- batchId

\- storeName

\- periodMonth

\- reportType

\- status

\- isActive

\- fileName

\- createdBy

\- createdAt

\- updatedAt

\- parsedRowCount（如有）

\- stdRowCount（如有）

\- unmatchedCount（如有）

\- errorCount（如有）



\## 操作

\- 查看详情

\- 查看原始数据

\- 查看异常

\- 查看匹配治理

\- 删除批次（ADMIN）

\- 重算（如开放）

\- 刷新状态



\## 验收标准

\- 状态机展示正确

\- 权限控制正确

\- 危险操作需确认

\- 列表可用于治理入口



\---



\# 5.9 导入批次详情页面



\## 页面目标

查看单个批次全链路状态与统计。



\## 目标角色

\- ADMIN

\- EDITOR



\## 页面内容

\- 基础信息卡

\- 状态流转信息

\- 文件信息

\- 原始解析统计

\- 标准化统计

\- 匹配统计

\- fact 统计

\- active/covered 信息

\- 错误信息

\- 审计信息（如适用）



\## 操作

\- 查看原始数据

\- 查看异常

\- 查看规格匹配与成本回填

\- 删除批次

\- 重算



\## 验收标准

\- 可追踪到 raw/stg/fact

\- 状态信息完整

\- 可直达治理页面



\---



\# 5.10 原始数据追溯页面



\## 页面目标

查看导入原始数据，确保任何未识别字段不丢失。



\## 目标角色

\- ADMIN

\- EDITOR



\## 页面内容

\- sheet 列表

\- row 列表

\- cell 详情

\- 原始表头展示

\- 编码/分隔符信息（csv 如适用）

\- 原始值与位置索引



\## 查询条件

\- batchId

\- sheetName

\- rowNo

\- keyword



\## 表格列

至少包括：

\- sheetName

\- rowNo

\- colNo

\- headerText（如有）

\- rawValue

\- normalizedHint（如有）



\## 验收标准

\- 原始数据可完整查看

\- 未识别字段不丢失

\- 支持按 sheet / row 检索



\---



\# 5.11 异常数据治理页面



\## 页面目标

集中查看导入异常、解析异常、标准化异常、匹配异常。



\## 目标角色

\- ADMIN

\- EDITOR



\## 异常类型

\- parse\_error

\- 标准化字段缺失

\- 数字解析失败

\- 汇率缺失

\- 成本缺失

\- 未匹配

\- MATCH\_FAILED



\## 查询条件

\- batchId

\- storeId

\- errorType

\- matchStatus

\- keyword



\## 表格列

至少包括：

\- batchId

\- storeName

\- rowNo / stdRowId

\- asin

\- sku

\- errorType

\- errorMessage

\- matchStatus

\- createdAt



\## 操作

\- 查看原始数据

\- 跳转规格匹配与成本回填页面

\- 触发修正后重算（按权限）



\## 验收标准

\- 异常分类清晰

\- 可追溯到原始数据

\- 可进入人工治理流程



\---



\# 5.12 规格匹配与成本回填页面



\## 页面目标

对 stg 数据进行匹配结果查看、成本回填查看与人工规格修正。



\## 目标角色

\- ADMIN

\- EDITOR



\## 当前已知能力

系统已支持：

\- 批量编辑

\- 手动指定 spec

\- 自动更新对应产品运费

\- 自动更新对应产品成本

\- 在本页面表格中反映结果



\## 页面内容

\- 匹配统计卡

\- 未匹配统计

\- 自动匹配统计

\- 人工修正统计

\- 表格明细

\- 批量编辑入口

\- spec 选择弹窗

\- 重算入口



\## 查询条件

\- batchId

\- storeId

\- matchStatus

\- asin

\- sku

\- keyword



\## 表格列

至少包括：

\- stdRowId

\- storeName

\- periodMonth

\- asin

\- sku

\- title / models（如有）

\- specId

\- specName（如有）

\- listingId

\- matchStatus

\- unitProductCost

\- unitIntlFee

\- costSource（listing/spec/default/empty，如有）

\- updatedBy（如有）

\- updatedAt（如有）



\## 人工修正规则

\- 支持批量选中多行

\- 支持手动指定 `spec\_id`

\- 指定后自动更新：

&#x20; - 产品成本

&#x20; - 产品运费

\- 更新后应反映到表格

\- `match\_status` 应符合 PRD 状态机：

&#x20; - `UNMATCHED -> MANUAL\_MATCHED`

&#x20; - 必要时可再进入 `MANUAL\_CONFIRMED`

\- 应写审计日志

\- 应支持修正后重算



\## 操作

\- 批量指定 spec

\- 查看原始行

\- 查看匹配依据

\- 重算产品月事实

\- 重算店铺月事实



\## 验收标准

\- 批量指定 spec 成功

\- 成本/运费自动刷新

\- match\_status 更新正确

\- 审计可追踪

\- 重算后分析页面结果同步反映修正结果



\---



\# 5.13 重算操作入口页面/能力



\## 页面目标

在导入治理或匹配治理场景下，对指定批次执行重算。



\## 目标角色

\- ADMIN

\- EDITOR（按实际权限控制）



\## 范围

\- 重算 fact\_product\_month

\- 重算 fact\_store\_month



\## 约束

\- 必须有确认弹窗

\- 必须显示影响范围

\- 应通过任务中心查看执行状态

\- 应避免并发重复执行



\## 验收标准

\- 可提交重算

\- 可在任务中心查看状态

\- 成功后页面数据可刷新



\---



\# 5.14 任务中心页面



\## 页面目标

查看异步任务状态、结果并执行取消操作。



\## 目标角色

\- ADMIN

\- EDITOR（如后端允许查看）



\## 查询条件

\- taskType

\- taskStatus

\- storeId

\- batchId

\- createdBy

\- createdAtRange



\## 表格列

至少包括：

\- taskId

\- taskType

\- relatedBatchId

\- relatedStoreId

\- status

\- progress（如有）

\- message

\- createdBy

\- createdAt

\- updatedAt



\## 操作

\- 查看详情

\- 取消任务（允许取消时）



\## 验收标准

\- 状态机展示正确

\- 取消任务行为正确

\- 错误信息可查看



\---



\# 5.15 审计日志页面



\## 页面目标

查看危险操作与关键治理操作的审计记录。



\## 目标角色

\- ADMIN



\## 查询条件

\- operator

\- actionType

\- resourceType

\- resourceId

\- createdAtRange



\## 表格列

至少包括：

\- auditId

\- operator

\- actionType

\- resourceType

\- resourceId

\- beforeValue（如有）

\- afterValue（如有）

\- createdAt



\## 应覆盖的操作

\- 删除批次

\- 店铺清理

\- 人工指定 spec

\- 关键重算

\- 权限变更（如后端已写）



\## 验收标准

\- 危险操作可审计

\- 查询检索正常

\- 仅 ADMIN 可见



\---



\# 5.16 店铺清理页面



\## 页面目标

对指定店铺执行全量清理操作。



\## 目标角色

\- ADMIN



\## 查询条件

\- storeId



\## 页面内容

\- 清理影响范围说明

\- 可配置清理项

\- 二次确认弹窗

\- 任务提交结果

\- 跳转任务中心查看进度



\## 清理项说明

依据 PRD，可包括：

\- 导入批次

\- 原始数据

\- 标准化数据

\- 产品月事实

\- 店铺月事实

\- SKU / Listing

\- 授权关系

\- 可选删除店铺本身



\## 约束

\- 必须异步执行

\- 必须写审计日志

\- 必须有强确认



\## 验收标准

\- 仅 ADMIN 可操作

\- 可查看清理范围

\- 可提交任务并追踪状态

\- 不影响其他店铺数据



\---



\## 6. 前端统一组件建议



\### 6.1 通用查询栏

\- 月份选择器

\- 店铺选择器

\- 关键字输入框

\- 重置按钮

\- 查询按钮



\### 6.2 通用汇总卡组件

\- 支持标题

\- 支持主值

\- 支持同比/环比（如后端支持）

\- 支持 tooltip



\### 6.3 通用图表组件

\- trend line chart

\- pie chart

\- bar chart



\### 6.4 通用表格组件

\- 分页

\- 排序

\- 列显示控制（可选）

\- 空状态

\- 加载态



\### 6.5 通用危险操作弹窗

适用于：

\- 删除批次

\- 店铺清理

\- 批量人工修正

\- 重算



\---



\## 7. 页面验收统一清单



所有页面都必须满足：

1\. 页面权限正确

2\. 店铺权限过滤正确

3\. 加载态正常

4\. 空状态正常

5\. 接口异常提示正常

6\. 金额格式统一

7\. 百分比格式统一

8\. `null` 显示 `--`

9\. 筛选、分页、排序工作正常

10\. 与 TASK-15 的接口结构兼容



\---



\## 8. 实施顺序建议



\### 第一优先级

1\. 店铺利润分析页面

2\. 产品利润分析页面

3\. 导入批次列表/详情页面

4\. 规格匹配与成本回填页面补齐人工规格修正闭环



\### 第二优先级

5\. 产品业绩页面

6\. 店铺业绩页面

7\. 异常治理页面

8\. 任务中心页面

9\. 审计日志页面



\### 第三优先级

10\. ASIN 诊断页面

11\. 店铺诊断页面

12\. 个人绩效页面

13\. 店铺清理页面



\---



\## 9. 说明

若后端接口字段与本文件略有差异，应优先：

1\. 保持 PRD 指标口径不变

2\. 保持 TASK-15 接口语义不变

3\. 仅在必要时做最小增量适配

4\. 不允许随意更改核心公式和状态机

