ALTER TABLE `stg_amz_std_row`
  ADD COLUMN `aged_inv_surcharge_total` DECIMAL(18,3) NULL COMMENT '超龄库存附加费总计' AFTER `inventory_remove`,
  ADD COLUMN `aged_inv_charged_qty` DECIMAL(18,3) NULL COMMENT '超龄库存附加费已收费商品数量' AFTER `aged_inv_surcharge_total`,
  ADD COLUMN `storage_util_surcharge_total` DECIMAL(18,3) NULL COMMENT '仓储利用率附加费总计' AFTER `aged_inv_charged_qty`,
  ADD COLUMN `storage_util_charged_qty` DECIMAL(18,3) NULL COMMENT '仓储利用率附加费已收费商品数量' AFTER `storage_util_surcharge_total`,
  ADD COLUMN `sponsored_prod_charged_qty` DECIMAL(18,3) NULL COMMENT '商品推广费用已收费商品数量' AFTER `storage_util_charged_qty`;

ALTER TABLE `fact_product_month`
  ADD COLUMN `aged_inv_surcharge_total` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '超龄库存附加费总计' AFTER `inventory_remove`,
  ADD COLUMN `aged_inv_charged_qty` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '超龄库存附加费已收费商品数量' AFTER `aged_inv_surcharge_total`,
  ADD COLUMN `storage_util_surcharge_total` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '仓储利用率附加费总计' AFTER `aged_inv_charged_qty`,
  ADD COLUMN `storage_util_charged_qty` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '仓储利用率附加费已收费商品数量' AFTER `storage_util_surcharge_total`,
  ADD COLUMN `sponsored_prod_charged_qty` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '商品推广费用已收费商品数量' AFTER `storage_util_charged_qty`;

ALTER TABLE `fact_store_month`
  ADD COLUMN `aged_inv_surcharge_total` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '超龄库存附加费总计' AFTER `inventory_disposal`,
  ADD COLUMN `aged_inv_charged_qty` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '超龄库存附加费已收费商品数量' AFTER `aged_inv_surcharge_total`,
  ADD COLUMN `storage_util_surcharge_total` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '仓储利用率附加费总计' AFTER `aged_inv_charged_qty`,
  ADD COLUMN `storage_util_charged_qty` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '仓储利用率附加费已收费商品数量' AFTER `storage_util_surcharge_total`,
  ADD COLUMN `sponsored_prod_charged_qty` DECIMAL(18,3) NOT NULL DEFAULT 0 COMMENT '商品推广费用已收费商品数量' AFTER `storage_util_charged_qty`;
