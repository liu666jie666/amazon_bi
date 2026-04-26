\# TASK-16 Analysis Pages



\## 依赖

\- TASK-15

\- TASK-11

\- TASK-10

\- TASK-09.1

\- TASK-03

\- TASK-03.1

\- docs/MASTER\_PRD\_CONSTRAINTS.md

\- docs/DB\_SCHEMA\_INPUT.md



\## 本次目标

实现分析类前端页面，统一产品业绩、店铺业绩、产品利润分析、店铺利润分析四类页面的页面结构、查询条件、图表口径、表格列定义、权限联动与展示规则，避免页面之间字段、公式、币种和交互不一致。



\## 本次范围



\### In Scope

\- 产品业绩页面

\- 店铺业绩页面

\- 产品利润分析页面

\- 店铺利润分析页面

\- 页面路由接入

\- 查询条件区

\- summary 卡片

\- trends / pies / bars 图表区

\- 明细表格

\- 分页

\- 排序

\- 空状态 / 错误态 / 加载态

\- store\_id 权限联动

\- 对接 TASK-15 已有分析查询 API

\- 与 TASK-09.1 币种显示口径保持一致



\### Out of Scope

\- 诊断类页面

\- 个人绩效页面

\- 导入追溯页面

\- 任务中心 / 审计日志页面

\- 新增数据库结构

\- 重做 TASK-15 查询 API

\- 新增图表后端接口（除非现有接口无法支撑且必须增量补充并说明原因）

\- UI 美化超出业务实现范围的部分



\---



\## 页面统一约束



\### 1. 角色与权限

严格遵守 `docs/MASTER\_PRD\_CONSTRAINTS.md`：



\- ADMIN：可查看全部分析页面与全部店铺数据

\- OPERATOR：仅可查看被授权店铺的数据，可访问分析类页面

\- EDITOR：是否可访问分析类页面以现有 RBAC 配置为准，本任务不额外扩权

\- 所有页面查询都必须做 `store\_id` 权限过滤

\- 前端店铺选择器仅展示当前用户有权限的店铺



\### 2. 页面路由建议

\- `/analysis/performance/product`

\- `/analysis/performance/store`

\- `/analysis/profit/product`

\- `/analysis/profit/store`



\### 3. 页面统一布局

所有分析页面统一采用以下结构：



1\. 查询条件区

2\. summary 指标卡区

3\. 图表区

&#x20;  - trends

&#x20;  - pies

&#x20;  - bars

4\. 表格区

5\. 分页区



\### 4. 查询条件统一规则

页面按实际类型组合使用以下条件：



\- `periodMonth`

\- `monthRange`（可选）

\- `storeId`

\- `asin`（产品页可用）

\- `sku`（产品页可用）

\- `keyword`（可选）

\- `sortField`

\- `sortOrder`



默认规则：

\- 默认查询 active 数据

\- 默认月份为最近一个可用月份

\- 默认店铺范围为当前用户全部可见店铺

\- 默认排序：

&#x20; - 业绩页按 `gmv desc`

&#x20; - 利润页按 `grossProfit desc`



\### 5. 金额与百分比显示规则

严格遵守 `docs/MASTER\_PRD\_CONSTRAINTS.md` 与 `TASK-09.1`：



\#### 5.1 金额精度

\- 金额统一保留 3 位小数

\- 空值显示 `--`



\#### 5.2 百分比字段

\- 后端存储范围为 `0\~1`

\- 前端统一格式化为 `%`

\- 空值显示 `--`



\#### 5.3 分母为 0

\- 后端返回 `null`

\- 前端统一显示 `--`



\### 6. 币种口径统一规则

严格遵守 `TASK-09.1-currency-conversion-and-display.md`：



\#### 默认原始币种显示

\- `GMV`

\- `Payment`

\- `MarketingFee`



\#### 默认 USD 显示

\- `ASINProduct`

\- `ASINIntlFee`

\- `TotalCost`

\- `GrossProfit`

\- `EstimatedGrossProfit`



\#### 页面展示要求

\- 页面上必须明确区分收入侧原币种与成本/利润侧 USD

\- 若接口已返回：

&#x20; - `originalCurrency`

&#x20; - `costCurrency`

&#x20; 则前端必须展示

\- `costCurrency` 默认固定显示 `USD`



\#### 跨店铺多币种约束

\- 若同一次查询包含多个原始币种：

&#x20; - 原币种金额的跨店铺汇总卡与图表不可直接混合求和展示

&#x20; - 若后端已提供 USD 口径汇总，则优先展示 USD 汇总

&#x20; - 若后端未提供统一 USD 汇总，则前端应提示“当前查询包含多币种，请缩小范围到单币种店铺后查看原币种汇总”

\- 明细表允许逐行展示各自原币种金额



\### 7. 图表统一规则

图表数据结构复用 `TASK-15` 已定义统一结构：



\- `summary`

\- `trends`

\- `pies`

\- `bars`



要求：

\- 图表接口可直接被前端消费

\- 图表刷新必须跟随筛选条件变化

\- 图表无数据时显示空态而不是报错



\### 8. 表格统一规则

\- 支持分页

\- 支持排序

\- 支持列宽合理显示

\- 金额 / 百分比格式统一

\- 空值统一显示 `--`

\- 产品页支持 ASIN 点击跳转（若诊断页尚未完成，可先保留入口/禁用态）

\- 店铺页支持店铺名点击联动（若明细页未完成，可先保留入口/禁用态）



\### 9. 状态展示统一规则

每个页面必须支持：

\- 加载态

\- 空状态

\- 错误态

\- 无权限态（如路由已进入但接口被拒绝）



\---



\## 页面详细定义



\# 1. 产品业绩页面



\## 页面目标

按 `store\_id + period\_month + asin + sku` 维度展示产品经营结果，帮助查看不同产品的销售规模、回款表现、营销与库存情况。



\## 页面定位

该页面是“经营表现页”，重点展示规模与运营表现，不以利润为主。



\## 查询条件

\- `periodMonth`

\- `monthRange`（可选）

\- `storeId`

\- `asin`（可选）

\- `sku`（可选）

\- `keyword`（可选）

\- `sortField`

\- `sortOrder`



\## summary 指标卡

至少包括：

\- `GMV`

\- `Payment`

\- `SalesNum`

\- `MarketingFee`

\- `Inventory`

\- `InventoryDisposal`



说明：

\- `GMV / Payment / MarketingFee` 默认原币种显示

\- 若当前查询结果包含多原始币种，则按统一币种规则处理



\## trends 图表

至少包括：

\- `GMV` 趋势

\- `Payment` 趋势

\- `SalesNum` 趋势



\## pies 图表

至少包括：

\- ASIN GMV 占比

\- 店铺 GMV 占比（如接口支持）



\## bars 图表

至少包括：

\- Top ASIN by GMV

\- Top SKU by SalesNum



\## 表格列

至少包括：

\- `storeName`

\- `periodMonth`

\- `asin`

\- `sku`

\- `title`

\- `salesNum`

\- `salesNet`

\- `salesRefund`

\- `gmv`

\- `payment`

\- `paymentRate`

\- `marketingFee`

\- `refundRate`

\- `avgOrderPrice`

\- `inventory`

\- `inventoryDisposal`

\- `inventoryGmvRatio`

\- `turnoverMonths`

\- `disposalInventoryRate`



\## 默认排序

\- `gmv desc`



\## 交互要求

\- 支持查询、重置

\- 支持分页、排序

\- 点击 `asin` 可跳转 ASIN 诊断入口

\- 改变查询条件时，summary、图表、表格同步刷新



\## 页面验收标准

\- 查询结果与产品业绩 API 一致

\- 店铺权限过滤生效

\- 金额、百分比展示规则正确

\- 图表与表格联动刷新正常

\- 空状态、错误态、加载态正常



\---



\# 2. 店铺业绩页面



\## 页面目标

按 `store\_id + period\_month` 维度展示店铺经营规模与基础运营结果，用于快速比较不同店铺表现。



\## 页面定位

该页面是“店铺经营总览页”，重点展示店铺规模、回款、营销与库存，不以利润为主。



\## 查询条件

\- `periodMonth`

\- `monthRange`（可选）

\- `storeId`（单选或多选）

\- `keyword`（可选）

\- `sortField`

\- `sortOrder`



\## summary 指标卡

至少包括：

\- `GMV`

\- `Payment`

\- `SalesNum`

\- `MarketingFee`

\- `Inventory`

\- `InventoryDisposal`



\## trends 图表

至少包括：

\- 店铺 `GMV` 趋势

\- 店铺 `Payment` 趋势

\- 店铺 `SalesNum` 趋势



\## pies 图表

至少包括：

\- 店铺 GMV 占比

\- 店铺 Payment 占比（如接口支持）



\## bars 图表

至少包括：

\- 店铺 GMV 排名

\- 店铺 SalesNum 排名



\## 表格列

至少包括：

\- `storeName`

\- `periodMonth`

\- `salesNum`

\- `gmv`

\- `payment`

\- `paymentRate`

\- `marketingFee`

\- `refundRate`

\- `avgOrderPrice`

\- `inventory`

\- `inventoryDisposal`

\- `inventoryGmvRatio`

\- `turnoverMonths`

\- `disposalInventoryRate`



\## 默认排序

\- `gmv desc`



\## 跨币种要求

店铺业绩页面允许多店铺查询，但必须遵守币种规则：

\- 明细表逐行展示原币种金额

\- 若 summary / 图表涉及跨币种汇总，必须使用后端统一 USD 口径或明确限制单币种查询



\## 交互要求

\- 支持查询、重置

\- 支持分页、排序

\- 支持按店铺名进一步查看产品维度数据（如已有联动）

\- 改变查询条件时，summary、图表、表格同步刷新



\## 页面验收标准

\- 查询结果与店铺业绩 API 一致

\- 权限过滤正确

\- 跨币种场景处理正确，不允许错误混算

\- 图表与表格联动正常

\- 空状态、错误态、加载态正常



\---



\# 3. 产品利润分析页面



\## 页面目标

按产品维度展示利润结果，识别高利润、低利润、低回款率、高库存、低周转产品。



\## 页面定位

该页面是“产品利润核心分析页”。



\## 查询条件

\- `periodMonth`

\- `monthRange`（可选）

\- `storeId`

\- `asin`（可选）

\- `sku`（可选）

\- `keyword`（可选）

\- `sortField`

\- `sortOrder`



\## summary 指标卡

至少包括：

\- `GMV`

\- `Payment`

\- `TotalCost`

\- `EstimatedGrossProfit`

\- `GrossProfit`

\- `PaymentRate`

\- `ProfitRate`

\- `MarketingRate`



说明：

\- `GMV / Payment` 默认原币种显示

\- `TotalCost / EstimatedGrossProfit / GrossProfit` 默认 USD 显示

\- 页面必须明确展示币种口径



\## trends 图表

至少包括：

\- `GMV` 趋势

\- `GrossProfit` 趋势

\- `ProfitRate` 趋势



\## pies 图表

至少包括：

\- ASIN 利润占比

\- 成本结构占比（如接口支持）



\## bars 图表

至少包括：

\- Top 利润 ASIN

\- Bottom 利润 ASIN

\- Top 利润率 ASIN（如接口支持）



\## 表格列

至少包括：

\- `storeName`

\- `periodMonth`

\- `asin`

\- `sku`

\- `title`

\- `salesNum`

\- `gmv`

\- `payment`

\- `costPlatforms`

\- `totalProductCost`

\- `totalIntlFee`

\- `totalCost`

\- `estimatedGrossProfit`

\- `grossProfit`

\- `paymentRate`

\- `profitRate`

\- `marketingRate`

\- `refundRate`

\- `avgOrderPrice`

\- `inventory`

\- `inventoryDisposal`

\- `inventoryGmvRatio`

\- `turnoverMonths`

\- `disposalInventoryRate`



\## 默认排序

\- `grossProfit desc`



\## 公式口径要求

前端展示必须与 `docs/MASTER\_PRD\_CONSTRAINTS.md` 保持一致，不得自行改公式：



\- `CostPlatforms = GMV - Payment`

\- `CostQty = SalesNum + InventoryClearance + InventoryDisposal + InventoryRemove`

\- `UnitCost = ASINProduct + ASINIntlFee`

\- `TotalCost = CostPlatforms + CostQty \* UnitCost`

\- `EstimatedGrossProfit = GMV - TotalCost`

\- `GrossProfit = Payment - CostQty \* UnitCost`

\- `PaymentRate = Payment / GMV`

\- `ProfitRate = (GMV - TotalCost) / GMV`

\- `MarketingRate = MarketingFee / GMV`

\- `AvgOrderPrice = GMV / SalesNum`

\- `InventoryGmvRatio = GMV / Inventory`

\- `TurnoverMonths = Inventory / SalesNum`

\- `DisposalInventoryRate = InventoryDisposal / Inventory`



说明：

\- 页面只负责展示，不得重新计算核心公式

\- 若需前端显示说明，仅做 tooltip 文案，不做二次计算替代后端结果



\## 交互要求

\- 支持查询、重置

\- 支持分页、排序

\- 点击 `asin` 可跳转 ASIN 诊断入口

\- 图表与表格联动刷新

\- 支持条件变化后重新请求 summary / trends / pies / bars / list



\## 页面验收标准

\- 字段口径与产品利润分析 API 一致

\- 利润相关字段默认 USD 展示

\- 分母为 0 时显示 `--`

\- 权限过滤正确

\- 图表与表格数据语义一致

\- 空状态、错误态、加载态正常



\---



\# 4. 店铺利润分析页面



\## 页面目标

按店铺维度展示利润结果，帮助判断不同店铺的整体利润表现、利润率、回款率、库存周转与风险点。



\## 页面定位

该页面是“店铺利润核心总览页”。



\## 查询条件

\- `periodMonth`

\- `monthRange`（可选）

\- `storeId`（单选或多选）

\- `sortField`

\- `sortOrder`



\## summary 指标卡

至少包括：

\- `GMV`

\- `Payment`

\- `TotalCost`

\- `EstimatedGrossProfit`

\- `GrossProfit`

\- `PaymentRate`

\- `ProfitRate`

\- `MarketingRate`



\## trends 图表

至少包括：

\- `GMV` 趋势

\- `GrossProfit` 趋势

\- `ProfitRate` 趋势



\## pies 图表

至少包括：

\- 店铺 GMV 占比

\- 店铺利润占比



\## bars 图表

至少包括：

\- 店铺利润排名

\- 店铺利润率排名



\## 表格列

至少包括：

\- `storeName`

\- `periodMonth`

\- `salesNum`

\- `gmv`

\- `payment`

\- `costPlatforms`

\- `totalProductCost`

\- `totalIntlFee`

\- `totalCost`

\- `estimatedGrossProfit`

\- `grossProfit`

\- `paymentRate`

\- `profitRate`

\- `marketingRate`

\- `refundRate`

\- `avgOrderPrice`

\- `inventory`

\- `inventoryDisposal`

\- `inventoryGmvRatio`

\- `turnoverMonths`

\- `disposalInventoryRate`



\## 默认排序

\- `grossProfit desc`



\## 跨币种要求

店铺利润页若支持多店铺同时查询，必须遵守以下规则：

\- 成本与利润字段默认 USD，可直接做跨店聚合

\- `GMV / Payment / MarketingFee` 若按原币种返回，则不能在多币种下直接混合汇总

\- 若后端已提供 USD 口径收入字段，则前端优先用 USD 口径做 summary / trends / pies / bars

\- 若后端未提供，则前端必须限制为单币种范围或给出明确提示



\## 交互要求

\- 支持查询、重置

\- 支持分页、排序

\- 支持点击店铺进一步联动产品维度页面（如已有路由）

\- 图表与表格联动刷新



\## 页面验收标准

\- 页面字段与店铺利润分析 API 一致

\- 店铺权限过滤正确

\- 多币种场景处理正确

\- 分母为 0 时显示 `--`

\- 图表与表格一致

\- 空状态、错误态、加载态正常



\---



\## 页面通用组件要求



\### 1. 查询区组件

至少支持：

\- 月份选择器

\- 店铺选择器

\- ASIN / SKU 输入框（产品页）

\- 关键字输入框

\- 查询按钮

\- 重置按钮



\### 2. summary 卡组件

\- 支持标题

\- 支持主值

\- 支持币种标识

\- 支持 tooltip

\- 支持空值展示



\### 3. 图表组件

\- 折线图：趋势

\- 饼图：占比

\- 柱状图：排名

\- 支持无数据态

\- 支持窗口变化自适应



\### 4. 表格组件

\- 支持分页

\- 支持排序

\- 支持金额/百分比格式化

\- 支持列空值处理

\- 支持点击跳转行为



\---



\## 输出要求

1\. 四个页面的页面代码

2\. 路由接入代码

3\. API 对接代码

4\. 查询参数定义

5\. summary / trends / pies / bars 适配代码

6\. 四个页面的表格列定义

7\. 页面公共格式化工具：

&#x20;  - 金额格式化

&#x20;  - 百分比格式化

&#x20;  - 空值格式化

&#x20;  - 币种展示工具

8\. 页面测试清单

9\. 联调说明

10\. 新增/修改文件清单

11\. 启动步骤

12\. 测试步骤

13\. 已知限制



\---



\## 验收标准



\### 通用验收

\- 四个页面均可正常访问

\- 未登录访问受保护页面被拦截

\- 越权访问返回 403 或前端受限提示

\- 所有查询均按 `store\_id` 做权限过滤

\- 所有金额精度保留 3 位小数

\- 所有百分比按 `%` 展示

\- 分母为 0 时显示 `--`

\- 页面支持加载态、空态、错误态

\- API 返回结构符合 `docs/MASTER\_PRD\_CONSTRAINTS.md`



\### 产品业绩页验收

\- 可按店铺、月份、asin、sku 查询

\- 列表与图表正确展示经营表现

\- 点击 ASIN 可进入诊断入口或保留可用跳转位



\### 店铺业绩页验收

\- 可按店铺、月份查询

\- 跨店铺查询下多币种不出现错误混算

\- 列表、图表、汇总卡语义一致



\### 产品利润分析页验收

\- 利润相关字段展示口径正确

\- 排序、分页、筛选正确

\- 图表与表格联动刷新

\- 公式口径不被前端篡改



\### 店铺利润分析页验收

\- 店铺级利润结果正确

\- 权限过滤正确

\- 多币种场景处理正确

\- 支持按店铺查看结果并联动到细粒度页面（如已有）



\---



\## 测试要求

至少覆盖以下内容：



1\. ADMIN 访问四个页面成功

2\. OPERATOR 仅看到授权店铺数据

3\. 未登录访问被拦截

4\. 越权店铺数据不可见

5\. 产品页查询条件生效

6\. 店铺页查询条件生效

7\. 利润页金额与百分比格式正确

8\. 分母为 0 时显示 `--`

9\. 无数据时正常显示空状态

10\. 接口异常时正常显示错误态

11\. 多币种场景不发生错误汇总

12\. 图表与表格联动刷新正常



\---



\## 执行要求

严格遵守 `docs/MASTER\_PRD\_CONSTRAINTS.md`。  

严格复用 `TASK-15` 已有查询 API，不要重复发明后端结构。  

严格遵守 `TASK-09.1` 的币种与 USD 显示口径。  

不得擅自修改核心公式、状态机、数据库字段名。  

若发现现有 API 字段无法支撑页面展示，必须先明确列出缺失点，再做最小增量补充。  

完成后停止。

