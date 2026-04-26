CREATE TABLE IF NOT EXISTS `fx_rate_month` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `rate_month` DATE NOT NULL,
  `base_currency` VARCHAR(16) NOT NULL,
  `quote_currency` VARCHAR(16) NOT NULL DEFAULT 'USD',
  `rate_value` DECIMAL(18,6) NOT NULL,
  `status` VARCHAR(32) NOT NULL DEFAULT 'ENABLED',
  `remark` TEXT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_fx_month` (`rate_month`, `base_currency`, `quote_currency`),
  KEY `idx_fx_month_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

ALTER TABLE `stg_amz_std_row`
  ADD COLUMN IF NOT EXISTS `currency_code` VARCHAR(16) NULL,
  ADD COLUMN IF NOT EXISTS `fx_rate_to_usd` DECIMAL(18,6) NULL,
  ADD COLUMN IF NOT EXISTS `gmv_usd` DECIMAL(18,3) NULL,
  ADD COLUMN IF NOT EXISTS `payment_usd` DECIMAL(18,3) NULL,
  ADD COLUMN IF NOT EXISTS `marketing_fee_usd` DECIMAL(18,3) NULL,
  ADD COLUMN IF NOT EXISTS `cost_platforms_usd` DECIMAL(18,3) NULL,
  ADD COLUMN IF NOT EXISTS `total_cost_usd` DECIMAL(18,3) NULL,
  ADD COLUMN IF NOT EXISTS `gross_profit_usd` DECIMAL(18,3) NULL,
  ADD COLUMN IF NOT EXISTS `estimated_gross_profit_usd` DECIMAL(18,3) NULL;
