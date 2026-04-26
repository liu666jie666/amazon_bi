# TEST_FIXTURES

## 1. 测试样本文件
### fixtures/source.xlsx
用途：
- 上传测试
- 批次创建测试
- xlsx 解析测试
- 多级表头折叠测试
- raw 行/单元格落库测试
- stg 标准化测试
- spec 匹配测试
- fact 生成测试

已知特点：
- 存在 sheet：Report
- 列数很多
- 前两行为多级表头
- 适合验证 header_path 折叠
- 适合验证 raw 全量入库

### fixtures/source.csv
用途：
- csv 上传测试
- csv 编码识别测试
- csv 原始数据入库测试
- 标准化兼容性测试

编码要求：
- UTF-8
- UTF-8-SIG
- GBK
- GB18030

## 2. 各任务推荐验收样本
### TASK-06
- 2026.02-BT.xlsx
- 2026.03-Dongna-UK.xlsx

### TASK-07
- 2026.03-Dongna-UK.xlsx
- source.csv

### TASK-08
- source.xlsx

### TASK-09
- source.xlsx + 规格规则测试数据 + listing 测试数据

### TASK-10
- source.xlsx 标准化后的 stg 数据

### TASK-11
- TASK-10 生成的 fact_product_month

### TASK-12 / TASK-13
- 同一 store_id + period_month + report_type 的两批导入样本

## 3. 最小 smoke 检查
### 上传
- 能上传 xlsx/csv
- 文件元数据入库成功
- 批次状态正确

### 解析
- sheet 写入成功
- row 写入成功
- cell 写入成功
- header_path 非空

### 标准化
- stg 有数据
- parse_status 正确
- parse_error 可记录

### 匹配
- 有 AUTO_MATCHED
- 有 UNMATCHED
- 成本回填逻辑生效

### 计算
- fact_product_month 有数据
- fact_store_month 有数据
- 关键公式结果正确

### 覆盖/删除
- 新批次覆盖旧批次
- 删除 active 批次可恢复旧版本

## 4. 测试数据补充建议
除 source 文件外，建议补充：
- `fixtures/minimal-spec-rules.json`
- `fixtures/minimal-listings.json`
- `fixtures/minimal-users.sql`
- `fixtures/minimal-stores.sql`

## 5. 注意事项
- `fixtures/列名.csv` 仅可辅助理解字段，不应作为系统运行依赖
- 所有未识别字段不能丢失，至少保留在 raw 表
- source.xlsx 是导入链路的主验收样本