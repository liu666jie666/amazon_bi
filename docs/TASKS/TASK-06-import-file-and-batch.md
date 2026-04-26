# TASK-06 Import File and Batch

## 依赖
- TASK-03
- docs/MASTER_PRD_CONSTRAINTS.md
- docs/DB_SCHEMA_INPUT.md
## 本次目标
实现上传文件、创建批次、查询批次。

## 本次范围
### In Scope
- import_file
- import_batch
- 上传 xlsx/csv
- 文件元数据入库
- 文件二进制入库
- 创建导入批次
- 查询批次列表/详情
- 批次状态初始流转：CREATED -> FILE_SAVED

### Out of Scope
- 文件解析
- raw 表写入
- stg / fact
- 覆盖导入

## 输出要求
1. 数据库迁移脚本
2. 上传接口
3. 创建批次接口
4. 批次查询接口
5. 使用 fixtures/source.xlsx 做测试
6. integration test

## 验收标准
- 可上传 source.xlsx/source.csv
- import_file 写入成功
- import_batch 写入成功
- 初始状态正确
- 错误文件返回可读错误信息

## 执行要求
严格遵守 docs/MASTER_PRD_CONSTRAINTS.md。
不要实现解析器。
完成后停止。