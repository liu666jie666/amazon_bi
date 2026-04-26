# TASK-10 Exchange Rate and Currency Conversion

## 依赖
- TASK-09
- docs/MASTER_PRD_CONSTRAINTS.md
- docs/DB_SCHEMA_INPUT.md

## 本次目标
在已完成前序任务的基础上，补充“汇率管理 + 币种换算口径”能力。

本任务重点不是重复实现 TASK-09 已完成内容，
而是在现有标准化 / 匹配 / 成本 / 事实计算链路之上，增加：

1. 汇率主数据管理
2. 原始币种到 USD 的换算能力
3. 金额字段的双口径存储 / 输出约定
4. 为后续财务分析、利润分析、店铺业绩提供统一币种基础

## 本次范围

### In Scope
- exchange_rate 汇率主数据表
- 汇率管理接口（至少包含 CUD，同时提供查询能力）
- 汇率唯一性与有效性校验
- 原始币种识别与 USD 汇率换算
- 对现有 stg / fact 相关金额字段进行增量补充
- 金额双口径规则：
  - 原始币种金额保留
  - USD 金额用于成本 / 利润相关计算与展示
- 与 TASK-09 已有计算链路集成
- integration test

### Out of Scope
- 第三方汇率服务接入
- 自动抓取外部汇率
- 多目标币种换算（本任务仅要求支持换算到 USD）
- 前端页面实现
- 重新实现 TASK-09 已完成的匹配 / 成本回填 / fact 生成主流程
- 历史批量导入汇率文件

## 业务规则

### 1. 汇率管理对象
系统必须支持按月份维护汇率。

建议最少字段：
- id
- period_month
- source_currency
- target_currency
- rate_value
- status
- remark
- created_at
- updated_at

约束：
- target_currency 本任务固定为 `USD`
- `period_month` 使用当月 1 号，如 `2026-03-01`
- `(period_month, source_currency, target_currency)` 必须唯一
- `rate_value` 必须大于 0
- 金额 / 汇率精度遵守主约束文档

### 2. 角色权限
遵守 `docs/MASTER_PRD_CONSTRAINTS.md`：

- ADMIN：可管理汇率
- EDITOR：不可修改汇率
- OPERATOR：不可修改汇率

要求：
- 汇率管理接口默认仅 ADMIN 可访问
- 未登录访问返回 401
- 越权访问返回 403

### 3. 汇率管理接口
至少提供以下接口：

- POST `/api/v1/exchange-rates`
- GET `/api/v1/exchange-rates`
- GET `/api/v1/exchange-rates/{id}`
- PUT `/api/v1/exchange-rates/{id}`
- DELETE `/api/v1/exchange-rates/{id}`

说明：
- 用户明确要求包含汇率 CUD，本任务同时补齐查询能力，便于维护和校验
- 删除规则可为逻辑删除或物理删除，但必须明确且测试覆盖
- 不允许出现重复月汇率记录

### 4. 原始币种来源
系统必须明确每条业务数据的原始币种来源。

优先原则：
1. 优先复用现有已存在的币种字段
2. 若现有结构中没有稳定币种来源，则本任务必须补齐最小必要字段
3. 若店铺天然对应单一币种，可使用 store 级币种作为默认原始币种
4. 若后续存在行级币种，则行级币种优先于店铺默认币种

本任务不得模糊处理币种来源，不得默认所有店铺都是 USD。

### 5. USD 换算规则
本任务统一建立“原始币种 + USD”双口径。

最少要求：
- 非 USD 币种按 `period_month + source_currency + USD` 查汇率
- USD -> USD 视为 `1`
- 找不到汇率时，不允许静默按 1 处理
- 找不到汇率时，必须返回明确错误或将相关计算标记失败，且错误可追踪

### 6. 金额口径规则
按你的要求，默认展示口径必须固定为：

#### 原始币种显示
- GMV
- Payment
- MarketingFee

#### USD 显示
- 产品成本（ASINProduct）
- 国际运费（ASINIntlFee）
- 总成本（TotalCost）
- 毛利润（GrossProfit）
- 预估毛利润（EstimatedGrossProfit）

### 7. 计算口径要求
为了保证公式一致性，本任务必须补齐用于 USD 计算的基础字段。

至少需要保证以下能力：
- 保留原始币种金额：
  - gmv
  - payment
  - marketing_fee
- 生成 USD 金额：
  - gmv_usd
  - payment_usd
  - marketing_fee_usd

并基于 USD 口径参与成本 / 利润相关计算：
- cost_platforms_usd = gmv_usd - payment_usd
- total_cost_usd
- gross_profit_usd
- estimated_gross_profit_usd

说明：
- 主约束中的核心公式不可修改
- 本任务允许在“不改变公式语义”的前提下，将涉及利润/成本的金额统一到 USD 口径执行
- 若 TASK-09 已生成相关 fact 表，则应以增量方式补充 USD 字段和计算逻辑，不重做原有流程

### 8. 数据模型增量要求
本任务需根据当前实现现状，补齐最小必要字段。

至少应覆盖以下两类之一：
1. 在 `stg_amz_std_row` 增量补充币种 / 汇率 / USD 金额字段
2. 若 TASK-09 已有 fact 表，则在相关 fact 表中补充原始币种字段与 USD 字段

最少应具备的字段能力：
- currency_code
- fx_rate_to_usd
- gmv_usd
- payment_usd
- marketing_fee_usd

若已进入 fact 层，还需具备：
- total_cost_usd
- gross_profit_usd
- estimated_gross_profit_usd

如现有表名、字段名已在前序任务中确定，应尽量复用，不随意改名。

### 9. 接口返回要求
后续分析接口或本任务涉及的查询接口，在金额输出时必须遵守以下默认口径：

- `gmv`：原始币种
- `payment`：原始币种
- `marketingFee`：原始币种
- `asinProduct`：USD
- `asinIntlFee`：USD
- `totalCost`：USD
- `grossProfit`：USD
- `estimatedGrossProfit`：USD

建议同时返回：
- `originalCurrency`
- `costCurrency` = `USD`

若本任务暂未涉及最终分析接口，则至少要在 schema / VO / fact 字段设计中为此保留明确能力。

## 输出要求
1. 数据库迁移脚本
2. 汇率表 model / schema / service / router
3. 汇率管理接口
4. 币种识别与 USD 换算服务
5. 对现有 stg / fact 的增量修改说明
6. 与 TASK-09 的边界说明
7. integration test
8. 启动与测试命令

## 验收标准
- Admin 可新增汇率
- Admin 可编辑汇率
- Admin 可删除汇率
- 可按月份 / source_currency 查询汇率
- 重复 `(period_month, source_currency, target_currency)` 不允许写入
- 非 USD 币种可正确换算为 USD
- USD 本币种可按 1 处理
- 缺失汇率时返回明确错误，不能静默成功
- 相关金额字段按双口径保留：
  - GMV / Payment / MarketingFee 默认原始币种
  - 产品成本 / 国际运费 / 总成本 / 毛利润 / 预估毛利润 默认 USD
- 不重复实现 TASK-09 已完成主流程
- 不破坏既有登录、RBAC、店铺授权能力

## 测试要求
至少覆盖以下集成测试：

1. Admin 创建汇率成功
2. Admin 更新汇率成功
3. Admin 删除汇率成功
4. 重复月汇率创建失败
5. 非 Admin 访问汇率管理接口返回 403
6. 未登录访问返回 401
7. 非 USD 金额换算 USD 成功
8. USD -> USD 按 1 处理成功
9. 缺失汇率时返回明确错误
10. 输出字段口径符合要求：
   - GMV / Payment / MarketingFee 为原始币种
   - ASINProduct / ASINIntlFee / TotalCost / GrossProfit / EstimatedGrossProfit 为 USD

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
严格基于 TASK-09 已完成结构做增量实现。
不要重复实现 TASK-09 已完成的主业务流程。
不要擅自修改核心公式，只允许补充币种与 USD 口径支撑字段。
若现有表结构中缺少币种来源字段，必须先说明缺失点，再做最小增量补齐。
完成后停止。