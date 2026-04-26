-- TASK-02 auth and rbac
-- MySQL 8.0

CREATE TABLE IF NOT EXISTS `sys_user` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `username` VARCHAR(64) NOT NULL COMMENT '登录账号',
  `password_hash` VARCHAR(255) NOT NULL COMMENT '密码哈希',
  `real_name` VARCHAR(128) NULL COMMENT '真实姓名',
  `email` VARCHAR(128) NULL COMMENT '邮箱',
  `mobile` VARCHAR(32) NULL COMMENT '手机号',
  `status` VARCHAR(32) NOT NULL DEFAULT 'ENABLED' COMMENT '状态 ENABLED/DISABLED',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_sys_user_username` (`username`),
  KEY `idx_sys_user_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='系统用户表';

CREATE TABLE IF NOT EXISTS `sys_role` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `role_code` VARCHAR(32) NOT NULL COMMENT '角色编码 ADMIN/EDITOR/OPERATOR',
  `role_name` VARCHAR(64) NOT NULL COMMENT '角色名称',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_sys_role_code` (`role_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='系统角色表';

CREATE TABLE IF NOT EXISTS `sys_user_role` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `user_id` BIGINT NOT NULL COMMENT '用户ID',
  `role_id` BIGINT NOT NULL COMMENT '角色ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_sys_user_role` (`user_id`, `role_id`),
  KEY `idx_sur_user_id` (`user_id`),
  KEY `idx_sur_role_id` (`role_id`),
  CONSTRAINT `fk_sur_user` FOREIGN KEY (`user_id`) REFERENCES `sys_user`(`id`),
  CONSTRAINT `fk_sur_role` FOREIGN KEY (`role_id`) REFERENCES `sys_role`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='用户角色关系表';

INSERT INTO `sys_role` (`role_code`, `role_name`)
VALUES ('ADMIN', 'ADMIN'), ('EDITOR', 'EDITOR'), ('OPERATOR', 'OPERATOR')
ON DUPLICATE KEY UPDATE
`role_name` = VALUES(`role_name`),
`updated_at` = CURRENT_TIMESTAMP;

-- 默认管理员账号（首次登录后必须立即修改密码）
-- username: admin
-- password: Admin@123456
INSERT INTO `sys_user` (`username`, `password_hash`, `real_name`, `status`)
VALUES ('admin', '$2b$12$sYaY5pqXo9XW9FqNjqOdnuxuspMx89cM384LcIYmWGgwCG0V/Yzyu', 'System Admin', 'ENABLED')
ON DUPLICATE KEY UPDATE
`updated_at` = CURRENT_TIMESTAMP;

INSERT INTO `sys_user_role` (`user_id`, `role_id`)
SELECT u.id, r.id
FROM `sys_user` u
JOIN `sys_role` r ON r.role_code = 'ADMIN'
WHERE u.username = 'admin'
  AND NOT EXISTS (
    SELECT 1
    FROM `sys_user_role` ur
    WHERE ur.user_id = u.id AND ur.role_id = r.id
  );
