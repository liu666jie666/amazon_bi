\# TASK-09.2 Auto Create Listing From Import



\## 依赖

\- TASK-05

\- TASK-08

\- TASK-09

\- docs/MASTER\_PRD\_CONSTRAINTS.md

\- docs/DB\_SCHEMA\_INPUT.md



\## 本次目标

基于已导入并标准化的 stg 数据，自动创建缺失的 `product\_listing`。



目的：

\- 减少 listing 的纯手工维护成本

\- 让导入过程中出现的新 `asin/sku` 能及时进入 listing 主数据

\- 为后续的规格维护、成本维护、查询分析提供更完整的 listing 基础数据



本任务是对 `TASK-05` 和 `TASK-09` 的增量补充，

不是重复实现 listing CRUD，也不是重做规格匹配与成本回填。



\## 本次范围



\### In Scope

\- 基于 `stg\_amz\_std\_row` 自动识别 listing 候选数据

\- 按既有规则识别已有 listing，避免重复创建

\- 自动创建缺失的 `product\_listing`

\- 对已有 listing 做有限、非破坏性的基础信息补全

\- 批次级自动创建执行入口

\- 执行结果统计

\- integration test



\### Out of Scope

\- 不重复实现 `TASK-05` 的 listing CRUD / batch API

\- 不重复实现 `TASK-09` 的 spec 匹配与成本回填

\- 不实现 fact 生成

\- 不实现前端页面

\- 不实现手动匹配按钮

\- 不实现店铺清理、覆盖导入、删除回滚



\## 与已有任务的边界



\### 与 TASK-05 的边界

`TASK-05` 已完成：

\- `product\_listing` 管理

\- 列表查询

\- 新增/编辑/删除

\- 批量编辑

\- 批量删除



本任务不重复实现以上能力，

只新增“从导入数据自动创建 listing”的批次级能力。



\### 与 TASK-09 的边界

`TASK-09` 已完成：

\- `stg\_amz\_std\_row.spec\_id` 匹配

\- `stg\_amz\_std\_row.listing\_id` 匹配

\- 成本回填

\- 未匹配查询



本任务不重做上述逻辑，

只补充“导入过程中自动沉淀 listing 主数据”的能力。

如需与 `TASK-09` 执行链路串联，只允许做最小增量集成。



\## 业务规则



\### 1. 数据来源

自动创建 listing 的数据来源为目标批次下的 `stg\_amz\_std\_row`。



仅处理满足以下条件的标准化数据：

\- 属于指定 `batch\_id`

\- 标准化成功

\- `store\_id` 有效

\- `asin` 或 `sku` 至少有一个非空



不允许直接从 raw 表创建 listing。



\### 2. 已有 listing 识别规则

为保持与 `TASK-09` 一致，识别已有 listing 的优先级为：



1\. `store\_id + sku`

2\. 若未命中，则 `store\_id + asin`



要求：

\- 若已命中 existing listing，则不得重复创建

\- 若同一批次内多行命中同一个候选 listing，只创建一次

\- 识别逻辑必须幂等，同一批次重复执行不能产生重复数据



\### 3. 自动创建规则

当目标行未命中 existing listing 时，创建新的 `product\_listing`。



创建时至少应写入已存在结构中的基础字段（按现有表结构最小映射）：

\- `store\_id`

\- `asin`

\- `sku`

\- `title`

\- `models`



若现有 `product\_listing` 还包含以下字段，则按最小必要原则处理：

\- `spec\_id`：默认空

\- 成本相关字段：默认空，不在本任务中自动填值

\- 匹配状态字段：按现有状态机和默认值处理，不擅自新增状态



如当前表结构缺少支撑“来源追溯”的最小字段，可在本任务中补最小增量字段，

但不得新增一组与 `product\_listing` 语义重复的表。



\### 4. 已有 listing 的补全规则

若已命中 existing listing，可对其做有限、非破坏性的基础信息补全。



允许补全：

\- 原本为空的 `asin`

\- 原本为空的 `sku`

\- 原本为空的 `title`

\- 原本为空的 `models`



不允许覆盖：

\- 已有人为维护的 `spec\_id`

\- 已有人为维护的成本字段

\- 已有人为确认的关键匹配结果

\- 其他已明确由手工管理的业务字段



原则：

\- 只补空，不覆盖非空

\- 不破坏 `TASK-05` 的手工维护结果

\- 不破坏 `TASK-09` 已产出的匹配/回填结果



\### 5. 去重要求

自动创建时必须防止以下重复：

\- 同一批次内重复创建同一个 listing

\- 多次执行同一批次时重复创建

\- 已存在 listing 时再次创建等价记录



若现有库表唯一约束不足，本任务可补充最小必要唯一约束或索引，

但必须说明原因，且不得破坏已有数据兼容性。



\### 6. 执行方式

本任务必须提供批次级执行入口。



建议接口：

\- `POST /api/v1/import-batches/{batchId}/auto-create-listings`

\- `GET /api/v1/import-batches/{batchId}/auto-create-listings/result`



要求：

\- 支持对指定批次执行

\- 支持返回执行统计

\- 支持重复执行但结果幂等

\- 不新增 import\_batch 状态机状态

\- 若接入既有导入处理链路，只能复用现有阶段，不得修改主状态机



\### 7. 返回统计

执行结果至少应包含：

\- 扫描 stg 行数

\- 有效候选行数

\- 命中已有 listing 数

\- 新创建 listing 数

\- 补全更新 listing 数

\- 跳过数

\- 异常数



\### 8. 权限要求

遵守 `docs/MASTER\_PRD\_CONSTRAINTS.md`。



建议权限：

\- `ADMIN`：可执行全部批次

\- `EDITOR`：可执行其有权限店铺对应批次

\- `OPERATOR`：不可执行



要求：

\- 未登录返回 401

\- 越权返回 403

\- 查询接口必须遵守 `store\_id` 权限过滤



\## 输出要求

1\. 数据库迁移脚本（如有结构变更）

2\. auto-create listing 设计说明

3\. 批次执行 service / router

4\. 去重与补全策略实现

5\. 执行结果统计返回

6\. integration test

7\. 启动与测试命令

8\. 与 `TASK-05` / `TASK-09` 的边界说明



\## 验收标准

\- 指定批次可从 `stg\_amz\_std\_row` 自动创建缺失 listing

\- 已存在 listing 时不会重复创建

\- 同一批次内重复行只创建一条 listing

\- 同一批次重复执行结果幂等

\- 已存在 listing 仅补空，不覆盖已维护业务字段

\- 自动创建后的 listing 可被 `TASK-05` 既有查询接口查询到

\- 未登录访问返回 401

\- 越权访问返回 403

\- 不新增主状态机状态

\- 不重复实现 `TASK-05` 和 `TASK-09` 已完成能力



\## 测试要求

至少覆盖以下集成测试：



1\. 批次存在新 `asin/sku` 时自动创建 listing 成功

2\. 已存在 `store\_id + sku` 时不重复创建

3\. 已存在 `store\_id + asin` 时不重复创建

4\. 同批次重复数据仅创建一条

5\. 已有 listing 为空字段可被补全

6\. 已有非空业务字段不会被覆盖

7\. 同一批次重复执行保持幂等

8\. 非法批次或无权限批次返回正确错误

9\. 未登录返回 401

10\. 非授权角色返回 403



\## 执行要求

严格遵守 docs/MASTER\_PRD\_CONSTRAINTS.md。

严格基于 `TASK-05`、`TASK-08`、`TASK-09` 已完成结构增量实现。

不要重复实现 listing 管理 CRUD。

不要重做规格匹配与成本回填。

如发现现有 `product\_listing` 结构不足以支持最小实现，先说明缺失点，再做最小增量修改。

完成后停止。

