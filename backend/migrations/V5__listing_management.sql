-- TASK-05 listing management
-- MySQL 8.0

CREATE TABLE IF NOT EXISTS `product_listing` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'primary key',
  `store_id` BIGINT NOT NULL COMMENT 'store id',
  `asin` VARCHAR(64) NOT NULL COMMENT 'asin',
  `sku` VARCHAR(128) NOT NULL COMMENT 'sku',
  `title` VARCHAR(500) NOT NULL COMMENT 'title',
  `models_raw` TEXT NULL COMMENT 'models raw text',
  `spec_id` BIGINT NULL COMMENT 'spec id',
  `unit_product_cost` DECIMAL(18,3) NULL COMMENT 'unit product cost',
  `unit_intl_fee` DECIMAL(18,3) NULL COMMENT 'unit intl fee',
  `weight` DECIMAL(18,3) NULL COMMENT 'weight',
  `match_status` VARCHAR(32) NOT NULL DEFAULT 'UNMATCHED' COMMENT 'match status',
  `status` VARCHAR(32) NOT NULL DEFAULT 'ENABLED' COMMENT 'status ENABLED/DISABLED',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'created time',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'updated time',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_listing_store_sku` (`store_id`, `sku`),
  KEY `idx_listing_store_asin` (`store_id`, `asin`),
  KEY `idx_listing_spec_id` (`spec_id`),
  KEY `idx_listing_match_status` (`match_status`),
  CONSTRAINT `fk_listing_store` FOREIGN KEY (`store_id`) REFERENCES `store` (`id`),
  CONSTRAINT `fk_listing_spec` FOREIGN KEY (`spec_id`) REFERENCES `spec` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='product listing master';
