CREATE TABLE IF NOT EXISTS `audit_log` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `user_id` BIGINT NOT NULL COMMENT 'operator user id',
  `action_type` VARCHAR(64) NOT NULL COMMENT 'action type',
  `biz_type` VARCHAR(64) NOT NULL COMMENT 'business type',
  `biz_id` BIGINT NOT NULL COMMENT 'business id',
  `request_data` TEXT NULL COMMENT 'request json',
  `result_data` TEXT NULL COMMENT 'result json',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created at',
  PRIMARY KEY (`id`),
  KEY `idx_audit_user_id` (`user_id`),
  KEY `idx_audit_biz` (`biz_type`, `biz_id`),
  KEY `idx_audit_action_type` (`action_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='audit log';
