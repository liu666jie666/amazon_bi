-- TASK-06 import file and batch
-- MySQL 8.0

CREATE TABLE IF NOT EXISTS `import_file` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `file_name` VARCHAR(255) NOT NULL COMMENT 'original file name',
  `file_ext` VARCHAR(16) NOT NULL COMMENT 'file extension',
  `file_size` BIGINT NOT NULL COMMENT 'file size in bytes',
  `file_hash` VARCHAR(64) NOT NULL COMMENT 'sha256 hash',
  `mime_type` VARCHAR(128) NULL COMMENT 'mime type',
  `storage_type` VARCHAR(32) NOT NULL DEFAULT 'DB' COMMENT 'storage type',
  `storage_path` VARCHAR(500) NULL COMMENT 'storage path',
  `file_binary` LONGBLOB NOT NULL COMMENT 'file bytes',
  `uploaded_by` BIGINT NOT NULL COMMENT 'uploaded user id',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created time',
  PRIMARY KEY (`id`),
  KEY `idx_import_file_hash` (`file_hash`),
  KEY `idx_import_file_uploaded_by` (`uploaded_by`),
  CONSTRAINT `fk_import_file_uploaded_by` FOREIGN KEY (`uploaded_by`) REFERENCES `sys_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='uploaded files';

CREATE TABLE IF NOT EXISTS `import_batch` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `file_id` BIGINT NOT NULL COMMENT 'import file id',
  `store_id` BIGINT NOT NULL COMMENT 'store id',
  `report_type` VARCHAR(64) NOT NULL COMMENT 'report type',
  `period_month` DATE NOT NULL COMMENT 'month first day',
  `status` VARCHAR(32) NOT NULL DEFAULT 'CREATED' COMMENT 'batch status',
  `previous_active_batch_id` BIGINT NULL COMMENT 'previous active batch id',
  `total_rows` INT NOT NULL DEFAULT 0 COMMENT 'total rows',
  `success_rows` INT NOT NULL DEFAULT 0 COMMENT 'success rows',
  `failed_rows` INT NOT NULL DEFAULT 0 COMMENT 'failed rows',
  `unmatched_spec_rows` INT NOT NULL DEFAULT 0 COMMENT 'unmatched spec rows',
  `unmapped_column_count` INT NOT NULL DEFAULT 0 COMMENT 'unmapped column count',
  `abnormal_amount_rows` INT NOT NULL DEFAULT 0 COMMENT 'abnormal amount rows',
  `error_message` TEXT NULL COMMENT 'error message',
  `uploaded_by` BIGINT NOT NULL COMMENT 'uploaded user id',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created time',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'updated time',
  PRIMARY KEY (`id`),
  KEY `idx_batch_store_month_type` (`store_id`, `period_month`, `report_type`),
  KEY `idx_batch_status` (`status`),
  KEY `idx_batch_file_id` (`file_id`),
  CONSTRAINT `fk_batch_file_id` FOREIGN KEY (`file_id`) REFERENCES `import_file` (`id`),
  CONSTRAINT `fk_batch_store_id` FOREIGN KEY (`store_id`) REFERENCES `store` (`id`),
  CONSTRAINT `fk_batch_uploaded_by` FOREIGN KEY (`uploaded_by`) REFERENCES `sys_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='import batch';
