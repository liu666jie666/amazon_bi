-- TASK-09.2 auto create listing from import
-- Persist latest execution statistics per batch.

CREATE TABLE IF NOT EXISTS `import_batch_auto_listing_result` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `batch_id` BIGINT NOT NULL COMMENT 'import batch id',
  `scanned_rows` INT NOT NULL DEFAULT 0 COMMENT 'scanned stg rows',
  `candidate_rows` INT NOT NULL DEFAULT 0 COMMENT 'valid candidate rows',
  `hit_existing_rows` INT NOT NULL DEFAULT 0 COMMENT 'rows matched existing listing',
  `created_rows` INT NOT NULL DEFAULT 0 COMMENT 'new created listing rows',
  `updated_rows` INT NOT NULL DEFAULT 0 COMMENT 'existing listings updated by fill-empty',
  `skipped_rows` INT NOT NULL DEFAULT 0 COMMENT 'skipped rows',
  `error_rows` INT NOT NULL DEFAULT 0 COMMENT 'error rows',
  `executed_by` BIGINT NOT NULL COMMENT 'operator user id',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created time',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'updated time',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_ibalr_batch_id` (`batch_id`),
  KEY `idx_ibalr_executed_by` (`executed_by`),
  CONSTRAINT `fk_ibalr_batch_id` FOREIGN KEY (`batch_id`) REFERENCES `import_batch` (`id`),
  CONSTRAINT `fk_ibalr_executed_by` FOREIGN KEY (`executed_by`) REFERENCES `sys_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='auto create listing execution result';
