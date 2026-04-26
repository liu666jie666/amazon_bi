-- TASK-07 raw parse and persist
-- MySQL 8.0

CREATE TABLE IF NOT EXISTS `import_sheet` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `batch_id` BIGINT NOT NULL COMMENT 'import batch id',
  `sheet_no` INT NOT NULL COMMENT 'sheet order',
  `sheet_name` VARCHAR(255) NOT NULL COMMENT 'sheet name',
  `header_row_count` INT NOT NULL DEFAULT 0 COMMENT 'header row count',
  `data_start_row_no` INT NOT NULL DEFAULT 1 COMMENT 'data start row no',
  `total_rows` INT NOT NULL DEFAULT 0 COMMENT 'total rows',
  `total_cols` INT NOT NULL DEFAULT 0 COMMENT 'total cols',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created time',
  PRIMARY KEY (`id`),
  KEY `idx_sheet_batch_id` (`batch_id`),
  CONSTRAINT `fk_sheet_batch_id` FOREIGN KEY (`batch_id`) REFERENCES `import_batch` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='import sheet metadata';

CREATE TABLE IF NOT EXISTS `raw_source_row` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `batch_id` BIGINT NOT NULL COMMENT 'batch id',
  `sheet_id` BIGINT NOT NULL COMMENT 'sheet id',
  `row_no` INT NOT NULL COMMENT 'excel row number',
  `row_type` VARCHAR(32) NOT NULL COMMENT 'HEADER/DETAIL/SUMMARY/UNKNOWN',
  `raw_json` TEXT NULL COMMENT 'row json text',
  `raw_text` TEXT NULL COMMENT 'row flattened text',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created time',
  PRIMARY KEY (`id`),
  KEY `idx_raw_row_batch_id` (`batch_id`),
  KEY `idx_raw_row_sheet_row` (`sheet_id`, `row_no`),
  KEY `idx_raw_row_type` (`row_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='raw row storage';

CREATE TABLE IF NOT EXISTS `raw_source_cell` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `row_id` BIGINT NOT NULL COMMENT 'raw row id',
  `col_index` INT NOT NULL COMMENT 'column index starts from 1',
  `header_path` VARCHAR(500) NULL COMMENT 'flattened header path',
  `original_header` VARCHAR(500) NULL COMMENT 'original header text',
  `cell_type` VARCHAR(32) NOT NULL COMMENT 'TEXT/NUMERIC/DATE/BOOLEAN/EMPTY/UNKNOWN',
  `cell_text` TEXT NULL COMMENT 'cell display text',
  `cell_numeric` DECIMAL(18,3) NULL COMMENT 'numeric value',
  `cell_date` DATE NULL COMMENT 'date value',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created time',
  PRIMARY KEY (`id`),
  KEY `idx_raw_cell_row_id` (`row_id`),
  KEY `idx_raw_cell_header_path` (`header_path`(255))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='raw cell storage';
