CREATE TABLE IF NOT EXISTS `job_task` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `task_type` VARCHAR(64) NOT NULL COMMENT 'task type',
  `biz_id` BIGINT NOT NULL COMMENT 'business id',
  `status` VARCHAR(32) NOT NULL DEFAULT 'PENDING' COMMENT 'task status',
  `request_json` TEXT NULL COMMENT 'request json',
  `result_json` TEXT NULL COMMENT 'result json',
  `error_message` TEXT NULL COMMENT 'error message',
  `created_by` BIGINT NOT NULL COMMENT 'creator user id',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created at',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'updated at',
  PRIMARY KEY (`id`),
  KEY `idx_job_task_type` (`task_type`),
  KEY `idx_job_task_status` (`status`),
  KEY `idx_job_task_biz` (`task_type`, `biz_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='job task';
