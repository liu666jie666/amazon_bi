\# TASK-18 Import Trace and Match Governance Pages



\## 依赖

\- TASK-06

\- TASK-07

\- TASK-08

\- TASK-09

\- TASK-10

\- TASK-11

\- TASK-12

\- TASK-13

\- TASK-14

\- TASK-15

\- TASK-02

\- docs/MASTER\_PRD\_CONSTRAINTS.md

\- docs/DB\_SCHEMA\_INPUT.md



\## 本次目标

实现导入追溯与匹配治理类前端页面，统一导入批次查看、原始数据追溯、标准化结果查看、异常治理、规格匹配与成本回填、人工规格修正、修正后重算的页面结构、字段口径、权限联动与危险操作交互，形成完整的数据导入治理工作台。



\## 本次范围



\### In Scope

\- 导入批次列表页面

\- 导入批次详情页面

\- 原始数据追溯页面

\- 异常数据治理页面

\- 规格匹配与成本回填页面

\- 批量人工指定 `spec\_id`

\- 指定 spec 后自动更新产品成本 / 产品运费展示

\- 修正后重算入口

\- 删除批次入口

\- 审计 / 异步任务联动

\- 页面路由接入

\- 权限控制

\- 对接已有导入、追溯、匹配、删除、任务、审计相关 API

\- 必要范围内补充前端所需最小接口适配说明



\### Out of Scope

\- 重写导入解析器

\- 重写标准化引擎

\- 重写自动匹配引擎

\- 重写 fact 计算核心逻辑

\- 任务中心完整页面

\- 审计日志完整页面

\- 店铺清理页面

\- UI 美化超出业务实现范围的部分

\- 未经说明的大范围数据库结构修改



\---



\## 页面统一约束



\### 1. 角色与权限

严格遵守 `docs/MASTER\_PRD\_CONSTRAINTS.md` 与 TASK-02：



\- ADMIN

&#x20; - 可查看全部导入治理页面

&#x20; - 可查看全部授权范围内批次及原始数据

&#x20; - 可执行删除批次

&#x20; - 可执行人工修正

&#x20; - 可触发重算

\- EDITOR

&#x20; - 可查看导入批次、原始数据、异常数据

&#x20; - 可进入规格匹配与成本回填页面

&#x20; - 可执行人工指定 spec

&#x20; - 是否可执行重算以现有后端权限为准，本任务不擅自扩权；若允许则必须明确受控

&#x20; - 不可执行店铺清理

\- OPERATOR

&#x20; - 不可访问导入治理页面

&#x20; - 不可查看原始数据

&#x20; - 不可执行人工修正、删除、重算



\### 2. 店铺权限过滤

\- 所有页面查询都必须按 `store\_id` 做权限过滤

\- ADMIN 可看全部

\- 非 ADMIN 仅可看授权店铺

\- 前端店铺选择器仅展示当前用户有权限的店铺



\### 3. 页面路由建议

\- `/import/batches`

\- `/import/batches/:id`

\- `/import/raw-trace/:batchId`

\- `/import/exceptions/:batchId`

\- `/import/spec-match-governance/:batchId`



\### 4. 页面统一布局

治理类页面统一采用以下结构：



1\. 查询条件区

2\. 状态 / 统计卡区

3\. 明细表区

4\. 操作区

5\. 详情弹窗 / 抽屉



\### 5. 金额与百分比显示规则

严格遵守已有任务口径：



\- 金额字段统一保留 3 位小数

\- 百分比字段统一按 `%` 展示

\- 百分比原始值范围为 `0\~1`

\- 空值统一显示 `--`

\- 分母为 0 时显示 `--`



\### 6. 状态展示统一规则



\#### 6.1 import\_batch.status

依据 `DB\_SCHEMA\_INPUT.md`：

\- `CREATED`

\- `FILE\_SAVED`

\- `PARSING`

\- `RAW\_SAVED`

\- `STANDARDIZING`

\- `MATCHING`

\- `CALCULATING`

\- `SUCCESS`

\- `FAILED`

\- `COVERED`

\- `DELETING`

\- `DELETED`



前端要求：

\- 状态必须有统一标签色

\- 危险状态 / 失败状态必须突出显示

\- 详情页必须展示状态流转说明



\#### 6.2 stg\_amz\_std\_row.match\_status

依据 `DB\_SCHEMA\_INPUT.md`：

\- `UNMATCHED`

\- `AUTO\_MATCHED`

\- `MANUAL\_MATCHED`

\- `MANUAL\_CONFIRMED`

\- `MATCH\_FAILED`



前端要求：

\- 必须区分自动匹配与人工修正

\- 批量人工指定 spec 后，状态显示必须同步刷新



\#### 6.3 stg\_amz\_std\_row.parse\_status

\- `SUCCESS`

\- `FAILED`



\### 7. 危险操作统一规则

以下操作必须二次确认：

\- 删除批次

\- 批量人工修正

\- 修正后重算



要求：

\- 明确展示影响范围

\- 明确展示当前批次

\- 成功后展示结果提示

\- 失败时展示可读错误信息

\- 如为异步任务，需展示任务编号或跳转任务中心入口



\### 8. 追溯统一规则

严格遵守 TASK-07、TASK-08：

\- 所有原始内容必须可追溯

\- raw 行、raw cell、stg 行必须能建立链路

\- stg 页面需支持查看对应原始行

\- 异常页面需支持查看 raw / stg 双向跳转



\### 9. 统计统一规则

页面可复用已有接口或组合接口，但至少要展示：



\- 批次维度统计

\- 解析错误数

\- 未匹配数

\- 人工修正数（如接口支持；若暂无则需补最小统计口径）

\- 异常类型分布



\---



\## 页面详细定义



\# 1. 导入批次列表页面



\## 页面目标

集中查看导入批次状态、结果、异常与治理入口，是导入治理的总入口页面。



\## 页面定位

该页面是“导入治理总览页”。



\## 查询条件

\- `storeId`

\- `periodMonth`

\- `reportType`

\- `status`

\- `createdBy`

\- `createdAtRange`



\## 统计卡

至少包括：

\- `totalBatchCount`

\- `successBatchCount`

\- `failedBatchCount`

\- `coveredBatchCount`

\- `deletingBatchCount`



如已有接口支持，可补充：

\- `activeBatchCount`

\- `unmatchedSpecRowsTotal`

\- `abnormalAmountRowsTotal`



\## 表格列

至少包括：

\- `batchId`

\- `storeName`

\- `periodMonth`

\- `reportType`

\- `status`

\- `previousActiveBatchId`

\- `totalRows`

\- `successRows`

\- `failedRows`

\- `unmatchedSpecRows`

\- `unmappedColumnCount`

\- `abnormalAmountRows`

\- `errorMessage`

\- `uploadedBy`

\- `createdAt`

\- `updatedAt`



如已有接口支持，可补充：

\- `fileName`

\- `isCurrentActive`（或通过状态 / 详情推导）



\## 操作

\- 查看详情

\- 查看原始数据

\- 查看异常

\- 查看规格匹配与成本回填

\- 删除批次（ADMIN）

\- 刷新状态



\## 默认排序

\- `createdAt desc`



\## 页面验收标准

\- 可按店铺 / 月份 / 状态查询

\- 仅显示有权限店铺批次

\- 状态标签正确

\- 可从列表直接进入详情、追溯、异常、匹配治理页

\- 删除按钮仅 ADMIN 可见

\- 删除操作必须二次确认

\- 空状态、错误态、加载态正常



\---



\# 2. 导入批次详情页面



\## 页面目标

查看单个批次从上传到解析、标准化、匹配、计算、覆盖、删除的全链路状态与统计结果。



\## 页面定位

该页面是“批次全链路详情页”。



\## 页面内容



\### 2.1 基础信息卡

至少包括：

\- `batchId`

\- `storeName`

\- `periodMonth`

\- `reportType`

\- `status`

\- `uploadedBy`

\- `createdAt`

\- `updatedAt`

\- `previousActiveBatchId`



\### 2.2 文件信息

至少包括：

\- `fileId`

\- `fileName`

\- `fileExt`

\- `fileSize`

\- `mimeType`



\### 2.3 处理统计

至少包括：

\- `totalRows`

\- `successRows`

\- `failedRows`

\- `unmatchedSpecRows`

\- `unmappedColumnCount`

\- `abnormalAmountRows`



\### 2.4 错误信息

至少包括：

\- `errorMessage`



\### 2.5 状态流转

前端以时间线或步骤条展示：

\- `CREATED`

\- `FILE\_SAVED`

\- `PARSING`

\- `RAW\_SAVED`

\- `STANDARDIZING`

\- `MATCHING`

\- `CALCULATING`

\- `SUCCESS`

\- `FAILED`

\- `COVERED`

\- `DELETING`

\- `DELETED`



要求：

\- 已走过状态高亮

\- 当前状态突出

\- 失败状态可查看错误信息



\## 操作

\- 查看原始数据

\- 查看异常数据

\- 查看规格匹配与成本回填

\- 删除批次（ADMIN）

\- 重算入口（按权限）

\- 刷新详情



\## 页面验收标准

\- 批次基础信息正确

\- 处理统计与后端一致

\- 状态流转展示清晰

\- 可跳转到 raw / exceptions / spec governance 页面

\- 删除 / 重算操作权限正确

\- 空状态、错误态、加载态正常



\---



\# 3. 原始数据追溯页面



\## 页面目标

查看导入文件解析后的原始 sheet / row / cell，确保所有原始内容可追溯。



\## 页面定位

该页面是“raw 追溯页”。



\## 依据

严格遵守 TASK-07：

\- `import\_sheet`

\- `raw\_source\_row`

\- `raw\_source\_cell`

\- 所有原始内容可追溯

\- 支持 raw rows / raw cells 查询



\## 查询条件

\- `batchId`

\- `sheetId` / `sheetName`

\- `rowType`

\- `rowNo`

\- `keyword`



\## 页面结构



\### 3.1 sheet 列表区

至少展示：

\- `sheetNo`

\- `sheetName`

\- `headerRowCount`

\- `dataStartRowNo`

\- `totalRows`

\- `totalCols`



\### 3.2 raw row 列表区

至少展示：

\- `rowId`

\- `rowNo`

\- `rowType`

\- `rawText`

\- `createdAt`



\### 3.3 raw cell 明细区

至少展示：

\- `colIndex`

\- `headerPath`

\- `originalHeader`

\- `cellType`

\- `cellText`

\- `cellNumeric`

\- `cellDate`



\### 3.4 追溯联动

\- 从 stg 行可跳到对应 raw row

\- 从异常行可跳到对应 raw row / raw cell



\## 表格列



\### sheet 列

\- `sheetNo`

\- `sheetName`

\- `headerRowCount`

\- `dataStartRowNo`

\- `totalRows`

\- `totalCols`



\### raw row 列

\- `rowId`

\- `rowNo`

\- `rowType`

\- `rawText`



\### raw cell 列

\- `colIndex`

\- `headerPath`

\- `originalHeader`

\- `cellType`

\- `cellText`

\- `cellNumeric`

\- `cellDate`



\## 页面验收标准

\- 可按批次查看 sheet

\- 可按 sheet 查看 raw rows

\- 可按 row 查看 raw cells

\- 原始内容不丢失

\- 支持从治理页面回溯到原始行

\- 空状态、错误态、加载态正常



\---



\# 4. 异常数据治理页面



\## 页面目标

集中查看解析异常、标准化异常、匹配异常及待治理数据，形成异常工作台。



\## 页面定位

该页面是“异常治理工作台”。



\## 依据

结合 TASK-08、TASK-09：

\- parse\_error

\- parse\_status

\- match\_status

\- 未匹配查询接口

\- raw -> stg 追溯



\## 异常类型

至少支持以下视角：

\- `parse\_status = FAILED`

\- `parse\_error is not null`

\- `match\_status = UNMATCHED`

\- `match\_status = MATCH\_FAILED`

\- 成本为空 / 运费为空（如接口可支持）

\- 标准字段缺失（如接口可支持）

\- 金额异常（结合 `abnormalAmountRows`）



\## 查询条件

\- `batchId`

\- `storeId`

\- `errorType`

\- `parseStatus`

\- `matchStatus`

\- `asin`

\- `sku`

\- `keyword`



\## 统计卡

至少包括：

\- `parseFailedCount`

\- `unmatchedCount`

\- `matchFailedCount`

\- `abnormalAmountCount`



如已有接口支持，可补充：

\- `costMissingCount`

\- `fxMissingCount`

\- `manualMatchedCount`



\## 表格列

至少包括：

\- `stdRowId`

\- `rawRowId`

\- `storeName`

\- `asin`

\- `sku`

\- `title`

\- `models`

\- `parseStatus`

\- `parseError`

\- `matchStatus`

\- `specId`

\- `listingId`

\- `asinProduct`

\- `asinIntlFee`

\- `createdAt`

\- `updatedAt`



\## 操作

\- 查看原始数据

\- 跳转规格匹配与成本回填页面

\- 筛选只看未匹配 / 失败数据

\- 批量选择后进入人工修正流程（如在同页集成则可直接打开弹窗）

\- 重算入口（按权限）



\## 页面验收标准

\- 异常分类可用

\- 可筛选 parse failed / unmatched / match failed

\- 可追溯到 raw 行

\- 可跳转到匹配治理页

\- 批次 / 店铺权限正确

\- 空状态、错误态、加载态正常



\---



\# 5. 规格匹配与成本回填页面



\## 页面目标

查看 stg 层匹配结果、成本回填结果，并对未匹配或错误匹配数据执行人工规格修正。



\## 页面定位

该页面是“匹配治理核心页面”。



\## 依据

严格遵守 TASK-09：

\- `stg\_amz\_std\_row.spec\_id` 匹配

\- `stg\_amz\_std\_row.listing\_id` 匹配

\- 匹配字段优先级：`models > title > sku`

\- 成本回填优先级：

&#x20; 1. `store\_id + sku -> product\_listing`

&#x20; 2. `store\_id + asin -> product\_listing`

&#x20; 3. `spec` 默认成本兜底

\- `match\_status` 更新

\- 未匹配查询接口



\## 当前已知能力

系统当前已支持：

\- 批量编辑

\- 手动指定 spec

\- 自动更新对应产品运费

\- 自动更新对应产品成本

\- 在该页面表格中反映结果



本任务目标不是重复定义该能力，而是将其正式纳入治理工作台。



\## 查询条件

\- `batchId`

\- `storeId`

\- `matchStatus`

\- `asin`

\- `sku`

\- `keyword`



\## 统计卡

至少包括：

\- `totalStdRows`

\- `autoMatchedCount`

\- `manualMatchedCount`

\- `unmatchedCount`

\- `matchFailedCount`



如已有接口支持，可补充：

\- `listingMatchedCount`

\- `specFallbackCount`



\## 表格列

至少包括：

\- `stdRowId`

\- `rawRowId`

\- `storeName`

\- `periodMonth`

\- `asin`

\- `sku`

\- `title`

\- `models`

\- `listingId`

\- `specId`

\- `matchStatus`

\- `asinProduct`

\- `asinIntlFee`

\- `costPlatforms`

\- `salesNum`

\- `updatedAt`



如已有接口支持，可补充：

\- `specName`

\- `listingMatchSource`

\- `costSource`

\- `updatedBy`



\## 页面行为要求



\### 5.1 查看匹配结果

必须可清晰看出：

\- 是否命中 listing

\- 是否命中 spec

\- 当前 `match\_status`

\- 当前成本 / 运费值



\### 5.2 批量人工指定 spec

必须支持：

\- 多选 stg 行

\- 打开 spec 选择弹窗

\- 选择单个 `spec\_id` 批量应用到多条记录

\- 提交前二次确认



\### 5.3 人工指定后的结果

指定后必须：

\- 更新对应 `spec\_id`

\- 自动更新：

&#x20; - `asin\_product`

&#x20; - `asin\_intl\_fee`

\- 表格立即刷新

\- `match\_status` 发生对应变化



\### 5.4 match\_status 规则

本任务要求前后端协同保证以下展示语义：

\- 自动匹配结果显示 `AUTO\_MATCHED`

\- 人工指定 spec 后显示 `MANUAL\_MATCHED`

\- 若已有“人工确认”能力，则显示 `MANUAL\_CONFIRMED`

\- 明确失败时显示 `MATCH\_FAILED`



\### 5.5 审计要求

人工修正必须写审计日志，至少记录：

\- 操作人

\- 批次 ID

\- 受影响 `stdRowId` 列表

\- 原 `spec\_id`

\- 新 `spec\_id`

\- 操作时间



\### 5.6 主数据策略要求

默认策略：

\- 优先修正当前批次 `stg` 数据

\- 不允许前端隐式修改 `product\_listing.spec\_id`

\- 若后端支持“同步沉淀到 listing 主数据”，必须为显式开关，并明确提示影响范围



\## 页面验收标准

\- 可查看自动匹配 / 未匹配 / 失败数据

\- 可批量人工指定 `spec\_id`

\- 指定后产品成本 / 运费自动刷新

\- `match\_status` 展示正确

\- 审计日志写入成功

\- 权限控制正确

\- 空状态、错误态、加载态正常



\---



\# 6. 人工规格修正弹窗 / 批量操作能力



\## 页面目标

为规格匹配与成本回填页面提供标准化批量人工修正能力。



\## 交互要求

\- 必须展示已选中条数

\- 必须支持关键字搜索 spec

\- 必须显示 spec 关键字段：

&#x20; - `specId`

&#x20; - `specNameStd`

&#x20; - `marketplace`

&#x20; - `unitProductCost`

&#x20; - `unitIntlFee`

\- 提交前必须二次确认

\- 必须明确提示会更新当前批次的 stg 成本字段

\- 若后端支持同步 listing，则必须显式勾选，默认不勾选



\## 验收标准

\- 可对多条记录一次性应用同一 spec

\- 成本字段更新成功

\- 状态更新成功

\- 失败时提示可读错误信息

\- 结果可在表格中刷新可见



\---



\# 7. 修正后重算入口



\## 页面目标

在导入治理场景下，对指定批次执行修正后重算，确保 fact 层反映最新治理结果。



\## 页面定位

该能力是“治理闭环入口”，不是独立分析页面。



\## 依据

结合 TASK-10、TASK-11、TASK-14：

\- 产品月事实表

\- 店铺月事实表

\- 导入 / 重算 / 删除 / 清理任务状态管理

\- 查询任务接口



\## 范围

\- 重算 `fact\_product\_month`

\- 重算 `fact\_store\_month`



\## 页面要求

\- 可从批次详情页面触发

\- 可从规格匹配与成本回填页面触发

\- 必须有确认弹窗

\- 必须说明影响范围：

&#x20; - 当前 `batch\_id`

&#x20; - 当前 `store\_id`

&#x20; - 当前 `period\_month`

\- 如为异步执行，必须展示任务编号或跳转任务中心入口



\## 权限要求

\- ADMIN 可执行

\- EDITOR 是否可执行以现有权限配置为准

\- OPERATOR 不可执行



\## 验收标准

\- 可成功提交重算任务

\- 任务状态可查询

\- 重算完成后分析结果可反映修正数据

\- 不得造成重复执行导致的数据错乱



\---



\# 8. 删除批次入口



\## 页面目标

在导入治理页面中提供删除批次能力，并保证删除回滚逻辑符合既有规则。



\## 依据

严格遵守 TASK-13：

\- 删除 `import\_batch` 关联 raw / stg / fact 数据

\- 若删除的是 active 批次，恢复上一 `SUCCESS` 批次 active

\- 批次状态：`DELETING -> DELETED`

\- 审计日志写入

\- 必须事务安全



\## 权限要求

\- 仅 ADMIN 可执行



\## 交互要求

\- 二次确认弹窗

\- 明确提示：

&#x20; - 将删除当前批次关联 raw / stg / fact

&#x20; - 若当前批次为 active，系统将尝试恢复上一有效批次

\- 删除成功后返回列表并刷新

\- 删除失败时展示可读错误信息



\## 验收标准

\- 非 active 批次删除不影响当前 active

\- active 批次删除后可恢复上一有效批次

\- 审计日志存在

\- 前端交互可读、可追踪



\---



\## 页面通用组件要求



\### 1. 通用查询栏

至少支持：

\- 店铺选择器

\- 月份选择器

\- 状态筛选

\- 关键字输入

\- 查询按钮

\- 重置按钮



\### 2. 通用统计卡组件

支持：

\- 标题

\- 主值

\- tooltip

\- 状态色区分



\### 3. 通用表格组件

支持：

\- 分页

\- 排序

\- 多选

\- 空状态

\- 加载态

\- 行操作区



\### 4. 通用详情抽屉 / 弹窗

适用于：

\- raw row / cell 查看

\- 批次详情

\- spec 选择

\- 重算确认

\- 删除确认



\### 5. 通用危险操作弹窗

适用于：

\- 删除批次

\- 批量人工指定 spec

\- 重算



\---



\## API 对接与最小补充要求



\### 1. 优先复用已有能力

优先复用以下既有后端能力：

\- TASK-06：批次列表 / 详情

\- TASK-07：raw rows / raw cells 查询

\- TASK-08：stg 数据查询基础

\- TASK-09：未匹配查询、匹配与成本回填结果

\- TASK-13：删除批次

\- TASK-14：任务查询 / 审计联动

\- TASK-15：必要的查询回归保障



\### 2. 允许的最小补充

若前端完成治理工作台必须补充最小接口，可补但必须说明理由，例如：

\- 批次级统计接口补充

\- 异常类型聚合统计补充

\- 人工修正批量接口补充

\- 修正后重算触发接口补充



\### 3. 不允许的行为

\- 不得为了页面方便重做整套后端导入链路

\- 不得擅自更改数据库核心字段

\- 不得更改状态机语义

\- 不得绕过审计日志



\---



\## 输出要求

1\. 导入批次列表页面代码

2\. 导入批次详情页面代码

3\. 原始数据追溯页面代码

4\. 异常数据治理页面代码

5\. 规格匹配与成本回填页面代码

6\. 批量人工指定 spec 交互与代码

7\. 修正后重算交互与代码

8\. 删除批次交互与代码

9\. 路由接入代码

10\. API 对接代码

11\. 查询参数定义

12\. 页面公共格式化工具

13\. 页面测试清单

14\. 联调说明

15\. 新增/修改文件清单

16\. 启动步骤

17\. 测试步骤

18\. 已知限制说明



\---



\## 验收标准



\### 通用验收

\- 所有页面均受权限保护

\- 非授权用户不可查看无权限店铺批次

\- OPERATOR 不可进入导入治理页面

\- 页面均支持加载态、空态、错误态

\- 金额、百分比、空值展示统一

\- raw -> stg -> fact 链路可追溯

\- 危险操作均有二次确认



\### 导入批次页验收

\- 可查看批次列表与详情

\- 状态、统计展示正确

\- 可跳转到 raw / exceptions / spec governance 页面



\### 原始追溯页验收

\- 可查看 sheet / row / cell

\- 原始数据不丢失

\- 可从异常/匹配页回溯到 raw



\### 异常治理页验收

\- 可筛选 parse failed / unmatched / match failed

\- 异常分类清晰

\- 可跳转人工治理



\### 规格匹配页验收

\- 可查看匹配状态与成本回填结果

\- 可批量人工指定 spec

\- 指定后产品成本 / 运费自动更新

\- `match\_status` 更新正确

\- 审计日志写入成功



\### 重算验收

\- 可触发当前批次重算

\- 重算任务状态可查询

\- 重算后分析结果同步反映修正值



\### 删除批次验收

\- 删除逻辑符合 TASK-13

\- 删除 active 批次后可恢复上一有效批次

\- 审计日志存在

\- 页面提示清晰



\---



\## 测试要求

至少覆盖以下内容：



1\. ADMIN 可访问全部导入治理页面

2\. EDITOR 可访问批次、raw、异常、匹配治理页面

3\. OPERATOR 被拦截

4\. 店铺权限过滤正确

5\. 批次列表筛选正常

6\. 批次详情状态流转展示正常

7\. raw sheet / row / cell 查看正常

8\. 异常分类筛选正常

9\. 未匹配数据查询正常

10\. 批量人工指定 spec 正常

11\. 指定后产品成本 / 运费刷新正常

12\. `match\_status` 刷新正常

13\. 审计日志记录正常

14\. 重算任务提交与状态查询正常

15\. 删除批次确认、执行、结果提示正常

16\. 删除 active 批次恢复逻辑联调通过

17\. 空状态、错误态、加载态正常



\---



\## 执行要求

严格遵守 `docs/MASTER\_PRD\_CONSTRAINTS.md`。  

严格复用 TASK-06 \~ TASK-15 已有能力，不要重复发明后端主链路。  

严格保证“所有原始内容可追溯”。  

严格保证人工修正能力进入正式治理闭环，而不是停留在临时页面补丁。  

默认只修正当前批次 `stg` 数据，不允许前端隐式修改 `product\_listing` 主数据。  

若现有接口无法支撑页面，必须先列出缺失点，再做最小增量补充。  

完成后停止。

