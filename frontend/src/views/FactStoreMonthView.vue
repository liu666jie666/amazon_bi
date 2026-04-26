<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>店铺月度事实</h2>
        <el-space>
          <el-button type="primary" :disabled="!selectedBatchId" :loading="running" @click="runCalculate">
            生成事实
          </el-button>
          <el-button @click="loadBatches">刷新批次</el-button>
        </el-space>
      </div>

      <el-form inline>
        <el-form-item label="批次">
          <el-select v-model="selectedBatchId" filterable placeholder="选择批次" style="width: 420px" @change="onBatchChange">
            <el-option v-for="item in batches" :key="item.id" :label="buildBatchDisplayLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="店铺ID">
          <el-input-number v-model="filters.storeId" :min="1" :controls="false" placeholder="店铺ID" style="width: 140px" />
        </el-form-item>
        <el-form-item label="月份">
          <el-date-picker
            v-model="filters.periodMonth"
            type="month"
            value-format="YYYY-MM-01"
            placeholder="选择月份"
            style="width: 160px"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <div class="table-scroll-wrap">
        <el-table v-loading="loading" :data="rows" style="width: 100%" table-layout="fixed" :height="'100%'" @sort-change="onSortChange">
          <el-table-column prop="id" label="ID" width="90" sortable="custom" />
          <el-table-column prop="batch_id" label="BatchId" width="100" sortable="custom" />
          <el-table-column prop="store_id" label="StoreId" width="100" sortable="custom" />
          <el-table-column prop="period_month" label="PeriodMonth" width="120" sortable="custom" />
          <el-table-column prop="gmv" label="GMV" width="120" sortable="custom" />
          <el-table-column prop="payment" label="Payment" width="120" sortable="custom" />
          <el-table-column prop="cost_platforms" label="CostPlatforms" width="130" sortable="custom" />
          <el-table-column prop="sales_num" label="SalesNum" width="120" sortable="custom" />
          <el-table-column prop="inventory" label="Inventory" width="120" sortable="custom" />
          <el-table-column prop="inventory_disposal" label="InventoryDisposal" width="140" sortable="custom" />
          <el-table-column prop="aged_inv_surcharge_total" label="AgedInvSurchargeTotal" width="190" sortable="custom" />
          <el-table-column prop="aged_inv_charged_qty" label="AgedInvChargedQty" width="170" sortable="custom" />
          <el-table-column prop="storage_util_surcharge_total" label="StorageUtilSurchargeTotal" width="210" sortable="custom" />
          <el-table-column prop="storage_util_charged_qty" label="StorageUtilChargedQty" width="190" sortable="custom" />
          <el-table-column prop="sponsored_prod_charged_qty" label="SponsoredProdChargedQty" width="210" sortable="custom" />
          <el-table-column prop="total_product_cost" label="TotalProductCost" width="150" sortable="custom" />
          <el-table-column prop="total_intl_fee" label="TotalIntlFee" width="130" sortable="custom" />
          <el-table-column prop="total_cost" label="TotalCost" width="120" sortable="custom" />
          <el-table-column prop="gross_profit" label="GrossProfit" width="120" sortable="custom" />
          <el-table-column prop="estimated_gross_profit" label="EstimatedGrossProfit" width="170" sortable="custom" />
          <el-table-column prop="payment_rate" label="PaymentRate" width="120" sortable="custom" />
          <el-table-column prop="profit_rate" label="ProfitRate" width="120" sortable="custom" />
          <el-table-column prop="refund_rate" label="RefundRate" width="120" sortable="custom" />
          <el-table-column prop="marketing_rate" label="MarketingRate" width="130" sortable="custom" />
          <el-table-column prop="avg_order_price" label="AvgOrderPrice" width="130" sortable="custom" />
          <el-table-column prop="inventory_gmv_ratio" label="InventoryGmvRatio" width="160" sortable="custom" />
          <el-table-column prop="turnover_months" label="TurnoverMonths" width="140" sortable="custom" />
          <el-table-column prop="disposal_inventory_rate" label="DisposalInventoryRate" width="170" sortable="custom" />
          <el-table-column prop="is_active" label="IsActive" width="100" sortable="custom" />
          <el-table-column prop="is_deleted" label="IsDeleted" width="100" sortable="custom" />
          <el-table-column prop="created_at" label="CreatedAt" width="180" sortable="custom" />
          <el-table-column prop="updated_at" label="UpdatedAt" width="180" sortable="custom" />
        </el-table>
      </div>

      <div class="table-footer">
        <el-pagination
          background
          layout="total, prev, pager, next, sizes"
          :total="pagination.total"
          :current-page="pagination.pageNo"
          :page-size="pagination.pageSize"
          :page-sizes="[20, 50, 100]"
          @current-change="onPageNoChange"
          @size-change="onPageSizeChange"
        />
      </div>
    </el-card>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import {
  buildBatchDisplayLabel,
  calculateFactStoreMonth,
  type FactStoreMonthRow,
  type ImportBatchItem,
  listFactStoreMonth,
  listImportBatches,
} from "@/api/import-center";

const loading = ref(false);
const running = ref(false);
const batches = ref<ImportBatchItem[]>([]);
const rows = ref<FactStoreMonthRow[]>([]);
const selectedBatchId = ref<number>();

const filters = reactive({
  storeId: undefined as number | undefined,
  periodMonth: undefined as string | undefined,
});

const pagination = reactive({
  pageNo: 1,
  pageSize: 20,
  total: 0,
});
const sortState = reactive({
  sortBy: "id",
  sortOrder: "asc" as "asc" | "desc",
});

const loadBatches = async () => {
  try {
    const page = await listImportBatches({ pageNo: 1, pageSize: 200 });
    batches.value = page.list;
    if (!selectedBatchId.value && batches.value.length > 0) {
      selectedBatchId.value = batches.value[0].id;
      await loadRows();
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载批次失败");
  }
};

const loadRows = async () => {
  if (!selectedBatchId.value) return;
  loading.value = true;
  try {
    const data = await listFactStoreMonth(selectedBatchId.value, {
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize,
      storeId: filters.storeId,
      periodMonth: filters.periodMonth,
      sortBy: sortState.sortBy,
      sortOrder: sortState.sortOrder,
    });
    rows.value = data.list;
    pagination.total = data.total;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载店铺事实失败");
  } finally {
    loading.value = false;
  }
};

const runCalculate = async () => {
  if (!selectedBatchId.value) return;
  running.value = true;
  try {
    const result = await calculateFactStoreMonth(selectedBatchId.value, {
      storeId: filters.storeId,
      periodMonth: filters.periodMonth,
    });
    ElMessage.success(`生成完成，${result.fact_rows} 行，状态 ${result.status}`);
    await loadRows();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "生成失败");
  } finally {
    running.value = false;
  }
};

const onBatchChange = async () => {
  pagination.pageNo = 1;
  await loadRows();
};

const search = async () => {
  pagination.pageNo = 1;
  await loadRows();
};

const resetFilters = async () => {
  filters.storeId = undefined;
  filters.periodMonth = undefined;
  pagination.pageNo = 1;
  await loadRows();
};

const onPageNoChange = async (pageNo: number) => {
  pagination.pageNo = pageNo;
  await loadRows();
};

const onPageSizeChange = async (pageSize: number) => {
  pagination.pageNo = 1;
  pagination.pageSize = pageSize;
  await loadRows();
};

const onSortChange = async (payload: { prop?: string; order?: "ascending" | "descending" | null }) => {
  sortState.sortBy = payload.prop || "id";
  sortState.sortOrder = payload.order === "descending" ? "desc" : "asc";
  pagination.pageNo = 1;
  await loadRows();
};

onMounted(async () => {
  await loadBatches();
});
</script>
