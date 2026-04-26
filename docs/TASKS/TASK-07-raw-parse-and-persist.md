# TASK-07 Raw Parse and Persist

## 依赖
- TASK-06
- docs/MASTER_PRD_CONSTRAINTS.md
- docs/DB_SCHEMA_INPUT.md
## 本次目标
实现 xlsx/csv 解析，并保存 sheet/row/cell。

## 本次范围
### In Scope
- import_sheet
- raw_source_row
- raw_source_cell
- xlsx 多 sheet 解析
- csv 编码识别：UTF-8 / UTF-8-SIG / GBK / GB18030
- 多级表头折叠为 header_path
- 行类型识别：HEADER / DETAIL / SUMMARY / UNKNOWN
- 批次状态：PARSING -> RAW_SAVED / FAILED

### Out of Scope
- stg 标准化
- spec 匹配
- fact 计算

## 输入样本
- fixtures/source.xlsx
- fixtures/source.csv
- fixtures/2026.02-RN-FR.xlsx
- fixtures/2026.03-Dongna-UK.xlsx
- fixtures/2026.02-BT.xlsx
## 输出要求
1. 解析器设计
2. 解析服务代码
3. 原始表落库代码
4. 查询 raw rows / raw cells 的接口
5. integration test

## 验收标准
- source.xlsx 可解析
- sheet/row/cell 完整写库
- header_path 正常生成
- 导入失败时 batch=FAILED 且有 error_message
- docs/PROMPTS/TEST_PROMPT.md
## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
必须保证“所有原始内容可追溯”。
完成后停止。