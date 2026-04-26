# DB_SCHEMA_INPUT

## 1. 文档用途
本文件不是可执行 SQL，而是数据库建模输入文档，用于指导 AI 或开发人员生成：

- `DB_SCHEMA.sql`
- Flyway / Liquibase migration
- Java Entity / DTO / Mapper

本文件必须服从 `MASTER_PRD_CONSTRAINTS.md`。

---

## 2. 全局建模约束

### 2.1 数据库
- MySQL 8.0
- 字符集：`utf8mb4`
- 排序规则：`utf8mb4_general_ci`

### 2.2 命名规范
- 表名：小写下划线
- 字段名：小写下划线
- 主键字段统一：`id`
- 时间字段统一：`created_at`、`updated_at`

### 2.3 字段类型规范
- 主键：`BIGINT`
- 状态类字段：`VARCHAR(32)`
- 金额：`DECIMAL(18,3)`
- 比例/百分比：`DECIMAL(9,6)`
- 数量：`DECIMAL(18,3)` 或 `INT`
- 文本说明：`VARCHAR(500)` / `TEXT`
- 原始 JSON：`JSON`
- 文件二进制：`LONGBLOB`
- 月份：`DATE`，存当月 1 号

### 2.4 通用字段建议
除明确不需要外，业务表建议包含：
- `id`
- `created_at`
- `updated_at`

### 2.5 逻辑约束
- 所有核心业务数据必须支持按 `store_id` 过滤
- 所有导入数据必须支持按 `batch_id` 追溯
- 所有事实表必须支持 `is_active`
- 删除批次时必须可按 `batch_id` 清理关联数据

---

## 3. 表清单

### 3.1 权限与组织
1. `sys_user`
2. `sys_role`
3. `sys_user_role`
4. `store`
5. `store_user`

### 3.2 主数据
6. `spec`
7. `spec_rule`
8. `product_listing`
9. `fx_rate_month`

### 3.3 导入与原始数据
10. `import_file`
11. `import_batch`
12. `import_sheet`
13. `raw_source_row`
14. `raw_source_cell`

### 3.4 标准化与事实表
15. `stg_amz_std_row`
16. `fact_product_month`
17. `fact_store_month`

### 3.5 任务与审计
18. `job_task`
19. `audit_log`

---

## 4. 详细表定义

---

## 4.1 `sys_user`
### 用途
系统用户表。

### 字段
- `id`：主键
- `username`：登录账号，唯一
- `password_hash`：密码哈希
- `real_name`：真实姓名
- `email`：邮箱
- `mobile`：手机号
- `status`：状态，建议值 `ENABLED` / `DISABLED`
- `created_at`
- `updated_at`

### 索引建议
- 唯一索引：`uk_sys_user_username(username)`
- 普通索引：`idx_sys_user_status(status)`

---

## 4.2 `sys_role`
### 用途
系统角色表。

### 字段
- `id`
- `role_code`：唯一，取值固定为 `ADMIN` / `EDITOR` / `OPERATOR`
- `role_name`
- `created_at`
- `updated_at`

### 索引建议
- 唯一索引：`uk_sys_role_code(role_code)`

---

## 4.3 `sys_user_role`
### 用途
用户与角色关系表。

### 字段
- `id`
- `user_id`
- `role_id`
- `created_at`

### 约束建议
- 同一用户同一角色不可重复

### 索引建议
- 唯一索引：`uk_sys_user_role(user_id, role_id)`
- 普通索引：`idx_sur_user_id(user_id)`
- 普通索引：`idx_sur_role_id(role_id)`

---

## 4.4 `store`
### 用途
店铺主表。

### 字段
- `id`
- `store_code`：店铺编码，唯一
- `store_name`
- `marketplace`：市场，如 US/UK/DE
- `country_code`
- `currency_code`
- `timezone`
- `owner_user_id`：负责人
- `status`：`ENABLED` / `DISABLED`
- `remark`
- `created_at`
- `updated_at`

### 索引建议
- 唯一索引：`uk_store_code(store_code)`
- 普通索引：`idx_store_owner_user_id(owner_user_id)`
- 普通索引：`idx_store_marketplace(marketplace)`

---

## 4.5 `store_user`
### 用途
店铺与用户授权关系。

### 字段
- `id`
- `store_id`
- `user_id`
- `role_in_store`
- `can_import`：是否可导入，0/1
- `can_view_finance`：是否可查看财务，0/1
- `status`：`ENABLED` / `DISABLED`
- `created_at`
- `updated_at`

### 约束建议
- 同一店铺同一用户不可重复

### 索引建议
- 唯一索引：`uk_store_user(store_id, user_id)`
- 普通索引：`idx_store_user_user_id(user_id)`

---

## 4.6 `spec`
### 用途
标准规格主数据。

### 字段
- `id`
- `spec_name_std`：标准规格名
- `marketplace`
- `priority`
- `unit_product_cost`：默认单件商品成本
- `unit_intl_fee`：默认单件头程运费
- `is_active`：0/1
- `remark`
- `created_at`
- `updated_at`

### 索引建议
- 普通索引：`idx_spec_marketplace(marketplace)`
- 普通索引：`idx_spec_priority(priority)`
- 普通索引：`idx_spec_active(is_active)`

---

## 4.7 `spec_rule`
### 用途
规格匹配规则表。

### 字段
- `id`
- `spec_id`
- `rule_type`：`EXACT` / `PREFIX` / `REGEX`
- `pattern_text`
- `ignore_case`：0/1
- `priority`
- `is_active`：0/1
- `remark`
- `created_at`
- `updated_at`

### 索引建议
- 普通索引：`idx_spec_rule_spec_id(spec_id)`
- 普通索引：`idx_spec_rule_priority(priority)`
- 普通索引：`idx_spec_rule_active(is_active)`

---

## 4.8 `product_listing`
### 用途
SKU / Listing 主数据表。

### 字段
- `id`
- `store_id`
- `asin`
- `sku`
- `title`
- `models_raw`
- `spec_id`
- `unit_product_cost`
- `unit_intl_fee`
- `weight`
- `match_status`：`UNMATCHED` / `AUTO_MATCHED` / `MANUAL_MATCHED` / `MANUAL_CONFIRMED` / `MATCH_FAILED`
- `status`
- `created_at`
- `updated_at`

### 约束建议
- 同一店铺下 `sku` 尽量唯一
- 如果业务允许同店铺同 sku 多版本，需要额外版本控制；当前先按唯一设计

### 索引建议
- 唯一索引：`uk_listing_store_sku(store_id, sku)`
- 普通索引：`idx_listing_store_asin(store_id, asin)`
- 普通索引：`idx_listing_spec_id(spec_id)`
- 普通索引：`idx_listing_match_status(match_status)`

---

## 4.9 `fx_rate_month`
### 用途
月汇率表。

### 字段
- `id`
- `base_currency`
- `quote_currency`
- `rate_month`
- `rate_value`
- `is_locked`：0/1
- `created_at`
- `updated_at`

### 约束建议
- 同一币种对、同一月份唯一

### 索引建议
- 唯一索引：`uk_fx_month(base_currency, quote_currency, rate_month)`

---

## 4.10 `import_file`
### 用途
上传文件信息表。

### 字段
- `id`
- `file_name`
- `file_ext`
- `file_size`
- `file_hash`
- `mime_type`
- `storage_type`
- `storage_path`
- `file_binary`
- `uploaded_by`
- `created_at`

### 索引建议
- 普通索引：`idx_import_file_hash(file_hash)`
- 普通索引：`idx_import_file_uploaded_by(uploaded_by)`

---

## 4.11 `import_batch`
### 用途
导入批次主表。

### 字段
- `id`
- `file_id`
- `store_id`
- `report_type`
- `period_month`
- `status`
- `previous_active_batch_id`
- `total_rows`
- `success_rows`
- `failed_rows`
- `unmatched_spec_rows`
- `unmapped_column_count`
- `abnormal_amount_rows`
- `error_message`
- `uploaded_by`
- `created_at`
- `updated_at`

### 状态建议
- `CREATED`
- `FILE_SAVED`
- `PARSING`
- `RAW_SAVED`
- `STANDARDIZING`
- `MATCHING`
- `CALCULATING`
- `SUCCESS`
- `FAILED`
- `COVERED`
- `DELETING`
- `DELETED`

### 索引建议
- 普通索引：`idx_batch_store_month_type(store_id, period_month, report_type)`
- 普通索引：`idx_batch_status(status)`
- 普通索引：`idx_batch_file_id(file_id)`

---

## 4.12 `import_sheet`
### 用途
导入 sheet 信息表。

### 字段
- `id`
- `batch_id`
- `sheet_no`
- `sheet_name`
- `header_row_count`
- `data_start_row_no`
- `total_rows`
- `total_cols`
- `created_at`

### 索引建议
- 普通索引：`idx_sheet_batch_id(batch_id)`

---

## 4.13 `raw_source_row`
### 用途
原始行数据表。

### 字段
- `id`
- `batch_id`
- `sheet_id`
- `row_no`
- `row_type`：`HEADER` / `DETAIL` / `SUMMARY` / `UNKNOWN`
- `raw_json`
- `raw_text`
- `created_at`

### 索引建议
- 普通索引：`idx_raw_row_batch_id(batch_id)`
- 普通索引：`idx_raw_row_sheet_row(sheet_id, row_no)`
- 普通索引：`idx_raw_row_type(row_type)`

---

## 4.14 `raw_source_cell`
### 用途
原始单元格数据表。

### 字段
- `id`
- `row_id`
- `col_index`
- `header_path`
- `original_header`
- `cell_type`
- `cell_text`
- `cell_numeric`
- `cell_date`
- `created_at`

### 索引建议
- 普通索引：`idx_raw_cell_row_id(row_id)`
- 普通索引：`idx_raw_cell_header_path(header_path(255))`

---

## 4.15 `stg_amz_std_row`
### 用途
标准化中间表，用于承接 raw 数据映射结果。

### 字段
- `id`
- `batch_id`
- `raw_row_id`
- `store_id`
- `listing_id`
- `spec_id`
- `asin`
- `sku`
- `date_m`
- `models`
- `title`
- `gmv`
- `payment`
- `payment_rate`
- `cost_platforms`
- `sales_num`
- `sales_net`
- `sales_refund`
- `fba_fee`
- `amz_fee`
- `marketing_fee`
- `ad_fee`
- `coupon_fee`
- `refund_man_fee`
- `refund_op_fee`
- `warehouse_fee_monthly`
- `disposal_fee`
- `remove_fee`
- `inventory`
- `inventory_clearance`
- `inventory_disposal`
- `inventory_remove`
- `asin_intl_fee`
- `asin_product`
- `refund_rate`
- `match_status`
- `parse_status`
- `parse_error`
- `created_at`
- `updated_at`

### 状态建议
#### `match_status`
- `UNMATCHED`
- `AUTO_MATCHED`
- `MANUAL_MATCHED`
- `MANUAL_CONFIRMED`
- `MATCH_FAILED`

#### `parse_status`
- `SUCCESS`
- `FAILED`

### 索引建议
- 普通索引：`idx_stg_batch_id(batch_id)`
- 普通索引：`idx_stg_store_month(store_id, date_m)`
- 普通索引：`idx_stg_asin_sku(asin, sku)`
- 普通索引：`idx_stg_spec_id(spec_id)`
- 普通索引：`idx_stg_listing_id(listing_id)`
- 普通索引：`idx_stg_match_status(match_status)`
- 普通索引：`idx_stg_parse_status(parse_status)`

---

## 4.16 `fact_product_month`
### 用途
产品月度事实表。

### 粒度
- `store_id + period_month + asin + sku`

### 字段
- `id`
- `batch_id`
- `store_id`
- `period_month`
- `asin`
- `sku`
- `listing_id`
- `spec_id`
- `title`
- `gmv`
- `payment`
- `cost_platforms`
- `sales_num`
- `sales_net`
- `sales_refund`
- `fba_fee`
- `amz_fee`
- `marketing_fee`
- `ad_fee`
- `inventory`
- `inventory_clearance`
- `inventory_disposal`
- `inventory_remove`
- `unit_product_cost`
- `unit_intl_fee`
- `cost_qty`
- `total_product_cost`
- `total_intl_fee`
- `total_cost`
- `gross_profit`
- `estimated_gross_profit`
- `payment_rate`
- `profit_rate`
- `refund_rate`
- `marketing_rate`
- `avg_order_price`
- `inventory_gmv_ratio`
- `turnover_months`
- `disposal_inventory_rate`
- `cost_gmv_rate`
- `ad_gmv_rate`
- `is_active`
- `is_deleted`
- `created_at`
- `updated_at`

### 索引建议
- 普通索引：`idx_fpm_store_month(store_id, period_month)`
- 普通索引：`idx_fpm_batch_id(batch_id)`
- 普通索引：`idx_fpm_asin(asin)`
- 普通索引：`idx_fpm_sku(sku)`
- 普通索引：`idx_fpm_active(is_active)`

---

## 4.17 `fact_store_month`
### 用途
店铺月度事实表。

### 粒度
- `store_id + period_month`

### 字段
- `id`
- `batch_id`
- `store_id`
- `period_month`
- `gmv`
- `payment`
- `cost_platforms`
- `sales_num`
- `inventory`
- `inventory_disposal`
- `total_product_cost`
- `total_intl_fee`
- `total_cost`
- `gross_profit`
- `estimated_gross_profit`
- `payment_rate`
- `profit_rate`
- `refund_rate`
- `marketing_rate`
- `avg_order_price`
- `inventory_gmv_ratio`
- `turnover_months`
- `disposal_inventory_rate`
- `is_active`
- `is_deleted`
- `created_at`
- `updated_at`

### 索引建议
- 普通索引：`idx_fsm_store_month(store_id, period_month)`
- 普通索引：`idx_fsm_batch_id(batch_id)`
- 普通索引：`idx_fsm_active(is_active)`

---

## 4.18 `job_task`
### 用途
异步任务表。

### 字段
- `id`
- `task_type`
- `biz_id`
- `status`
- `request_json`
- `result_json`
- `error_message`
- `created_by`
- `created_at`
- `updated_at`

### 状态建议
- `PENDING`
- `RUNNING`
- `SUCCESS`
- `FAILED`
- `CANCELLED`

### 索引建议
- 普通索引：`idx_job_task_type(task_type)`
- 普通索引：`idx_job_task_status(status)`
- 普通索引：`idx_job_task_biz(task_type, biz_id)`

---

## 4.19 `audit_log`
### 用途
审计日志表。

### 字段
- `id`
- `user_id`
- `action_type`
- `biz_type`
- `biz_id`
- `request_data`
- `result_data`
- `created_at`

### 索引建议
- 普通索引：`idx_audit_user_id(user_id)`
- 普通索引：`idx_audit_biz(biz_type, biz_id)`
- 普通索引：`idx_audit_action_type(action_type)`

---

## 5. 外键建议

说明：为了简化大批量导入性能，部分大表可以只做逻辑关联，不强制建立物理外键。

### 建议建立物理外键的表
- `sys_user_role.user_id -> sys_user.id`
- `sys_user_role.role_id -> sys_role.id`
- `store.owner_user_id -> sys_user.id`
- `store_user.store_id -> store.id`
- `store_user.user_id -> sys_user.id`
- `spec_rule.spec_id -> spec.id`
- `product_listing.store_id -> store.id`
- `product_listing.spec_id -> spec.id`
- `import_batch.file_id -> import_file.id`
- `import_batch.store_id -> store.id`
- `import_sheet.batch_id -> import_batch.id`

### 建议只做逻辑关联、不强制物理外键的表
- `raw_source_row`
- `raw_source_cell`
- `stg_amz_std_row`
- `fact_product_month`
- `fact_store_month`
- `job_task`
- `audit_log`

原因：
- 数据量大
- 删除批次和重算时需要更灵活
- 降低锁冲突与写入成本

---

## 6. 唯一性与幂等建议

### 导入文件
- 可用 `file_hash` 做重复文件识别，但不强制唯一

### 导入批次
- 同 `store_id + period_month + report_type` 可重复导入，不设唯一约束
- 通过 `status + is_active` 管理版本切换

### 产品事实表
- 若保留多版本，同维度不可做绝对唯一
- 可考虑唯一约束：
  - `(batch_id, store_id, period_month, asin, sku)`

### 店铺事实表
- 可考虑唯一约束：
  - `(batch_id, store_id, period_month)`

---

## 7. 性能与分区建议

### 7.1 查询高频索引
高频查询维度：
- `store_id`
- `period_month`
- `asin`
- `sku`
- `batch_id`
- `status`
- `is_active`

### 7.2 大表建议
以下表可能快速增长：
- `raw_source_row`
- `raw_source_cell`
- `stg_amz_std_row`
- `fact_product_month`
- `audit_log`

### 7.3 可选优化
后续若数据量增大，可考虑：
- 按月份分区
- 按 `batch_id` 分批删除
- 原始表归档

---

## 8. 生成 SQL 时必须遵守的规则

生成 `DB_SCHEMA.sql` 时必须满足：
1. 所有字段带中文注释
2. 表名字段名使用英文
3. 金额统一 `DECIMAL(18,3)`
4. 百分比统一 `DECIMAL(9,6)`
5. 时间字段默认值按 MySQL 8 规范设置
6. 状态字段使用 `VARCHAR(32)`，不要用枚举
7. 所有索引名清晰可读
8. 不允许删减本文件中的核心字段
9. 不允许修改 `MASTER_PRD_CONSTRAINTS.md` 中的状态机和公式相关字段需求

---

## 9. 后续文档关系

本文件用于生成：
- `docs/DB_SCHEMA.sql`
- `backend/src/main/resources/db/migration/V1__init.sql`

本文件引用：
- `docs/MASTER_PRD_CONSTRAINTS.md`

本文件配合：
- `docs/IMPORT_FIXTURES.md`
- `docs/TASKS/*.md`