-- TASK-04 spec and spec_rule
-- MySQL 8.0

CREATE TABLE IF NOT EXISTS `spec` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `spec_name_std` VARCHAR(128) NOT NULL COMMENT '标准规格名',
  `marketplace` VARCHAR(32) NOT NULL COMMENT '市场',
  `priority` INT NOT NULL DEFAULT 0 COMMENT '优先级',
  `unit_product_cost` DECIMAL(18,3) NULL COMMENT '默认单件产品成本',
  `unit_intl_fee` DECIMAL(18,3) NULL COMMENT '默认单件头程费',
  `is_active` INT NOT NULL DEFAULT 1 COMMENT '是否启用 0/1',
  `remark` TEXT NULL COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_spec_marketplace` (`marketplace`),
  KEY `idx_spec_priority` (`priority`),
  KEY `idx_spec_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='规格主数据';

CREATE TABLE IF NOT EXISTS `spec_rule` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `spec_id` BIGINT NOT NULL COMMENT '规格ID',
  `rule_type` VARCHAR(32) NOT NULL COMMENT '规则类型 EXACT/PREFIX/REGEX',
  `pattern_text` VARCHAR(500) NOT NULL COMMENT '匹配文本',
  `ignore_case` INT NOT NULL DEFAULT 1 COMMENT '是否忽略大小写 0/1',
  `priority` INT NOT NULL DEFAULT 0 COMMENT '优先级',
  `is_active` INT NOT NULL DEFAULT 1 COMMENT '是否启用 0/1',
  `remark` TEXT NULL COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_spec_rule_unique` (`spec_id`, `priority`, `pattern_text`),
  KEY `idx_spec_rule_spec_id` (`spec_id`),
  KEY `idx_spec_rule_priority` (`priority`),
  KEY `idx_spec_rule_active` (`is_active`),
  CONSTRAINT `fk_spec_rule_spec` FOREIGN KEY (`spec_id`) REFERENCES `spec` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='规格匹配规则';
