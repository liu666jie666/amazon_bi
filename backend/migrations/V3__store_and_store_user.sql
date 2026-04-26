-- TASK-03 store and store_user
-- MySQL 8.0

CREATE TABLE IF NOT EXISTS `store` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `store_code` VARCHAR(64) NOT NULL COMMENT '店铺编码',
  `store_name` VARCHAR(128) NOT NULL COMMENT '店铺名称',
  `marketplace` VARCHAR(32) NOT NULL COMMENT '市场',
  `country_code` VARCHAR(16) NULL COMMENT '国家编码',
  `currency_code` VARCHAR(16) NULL COMMENT '币种编码',
  `timezone` VARCHAR(64) NULL COMMENT '时区',
  `owner_user_id` BIGINT NULL COMMENT '负责人用户ID',
  `status` VARCHAR(32) NOT NULL DEFAULT 'ENABLED' COMMENT '状态 ENABLED/DISABLED',
  `remark` TEXT NULL COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_store_code` (`store_code`),
  KEY `idx_store_owner_user_id` (`owner_user_id`),
  KEY `idx_store_marketplace` (`marketplace`),
  CONSTRAINT `fk_store_owner_user` FOREIGN KEY (`owner_user_id`) REFERENCES `sys_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='店铺主表';

CREATE TABLE IF NOT EXISTS `store_user` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `store_id` BIGINT NOT NULL COMMENT '店铺ID',
  `user_id` BIGINT NOT NULL COMMENT '用户ID',
  `role_in_store` VARCHAR(64) NULL COMMENT '店铺内角色',
  `can_import` INT NOT NULL DEFAULT 0 COMMENT '是否可导入 0/1',
  `can_view_finance` INT NOT NULL DEFAULT 1 COMMENT '是否可查看财务 0/1',
  `status` VARCHAR(32) NOT NULL DEFAULT 'ENABLED' COMMENT '状态 ENABLED/DISABLED',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_store_user` (`store_id`, `user_id`),
  KEY `idx_store_user_user_id` (`user_id`),
  CONSTRAINT `fk_store_user_store` FOREIGN KEY (`store_id`) REFERENCES `store` (`id`),
  CONSTRAINT `fk_store_user_user` FOREIGN KEY (`user_id`) REFERENCES `sys_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='店铺与用户授权关系表';
