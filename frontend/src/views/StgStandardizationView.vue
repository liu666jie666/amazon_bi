<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>STG标准化</h2>
        <el-space>
          <el-button type="primary" :disabled="!selectedBatchId" :loading="running" @click="runStandardize">
            执行标准化
          </el-button>
          <el-button @click="loadBatches">刷新批次</el-button>
        </el-space>
      </div>

      <el-form inline>
        <el-form-item label="批次">
          <el-select v-model="selectedBatchId" filterable placeholder="选择批次" style="width: 420px" @change="onBatchChange">
            <el-option
              v-for="item in batches"
              :key="item.id"
              :label="buildBatchDisplayLabel(item)"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="解析状态">
          <el-select v-model="parseStatus" clearable placeholder="全部" style="width: 160px">
            <el-option label="SUCCESS" value="SUCCESS" />
            <el-option label="FAILED" value="FAILED" />
          </el-select>
        </el-form-item>
        <el-form-item label="ASIN">
          <el-input v-model="asinKeyword" clearable placeholder="输入ASIN关键字" style="width: 220px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :disabled="!selectedBatchId" @click="search">查询</el-button>
        </el-form-item>
      </el-form>

      <div class="table-scroll-wrap">
        <el-table
          v-loading="loading"
          :data="rows"
          style="width: 100%"
          table-layout="fixed"
          :height="'100%'"
          @sort-change="onSortChange"
        >
          <el-table-column prop="id" label="STG ID" width="90" sortable="custom" />
          <el-table-column prop="raw_row_id" label="RawRowID" width="100" sortable="custom" />
          <el-table-column prop="spec_name" label="SpecName" width="160" show-overflow-tooltip />
          <el-table-column prop="asin" label="ASIN" width="140" sortable="custom" />
          <el-table-column prop="sku" label="SKU" width="140" sortable="custom" />
          <el-table-column prop="date_m" label="DateM" width="120" sortable="custom" />
          <el-table-column prop="models" label="Models" width="140" sortable="custom" />
          <el-table-column prop="title" label="Title" min-width="240" show-overflow-tooltip sortable="custom" />
          <el-table-column prop="gmv" label="GMV" width="120" sortable="custom" />
          <el-table-column prop="payment" label="Payment" width="120" sortable="custom" />
          <el-table-column prop="payment_rate" label="PaymentRate" width="120" sortable="custom" />
          <el-table-column prop="cost_platforms" label="CostPlatforms" width="130" sortable="custom" />
          <el-table-column prop="sales_num" label="SalesNum" width="110" sortable="custom" />
          <el-table-column prop="sales_net" label="SalesNet" width="120" sortable="custom" />
          <el-table-column prop="sales_refund" label="SalesRefund" width="130" sortable="custom" />
          <el-table-column prop="fba_fee" label="FBAFee" width="120" sortable="custom" />
          <el-table-column prop="amz_fee" label="AmzFee" width="120" sortable="custom" />
          <el-table-column prop="marketing_fee" label="MarketingFee" width="130" sortable="custom" />
          <el-table-column prop="ad_fee" label="AdFee" width="120" sortable="custom" />
          <el-table-column prop="inventory" label="Inventory" width="120" sortable="custom" />
          <el-table-column prop="inventory_clearance" label="InventoryClearance" width="160" sortable="custom" />
          <el-table-column prop="inventory_disposal" label="InventoryDisposal" width="150" sortable="custom" />
          <el-table-column prop="inventory_remove" label="InventoryRemove" width="140" sortable="custom" />
          <el-table-column prop="aged_inv_surcharge_total" label="AgedInvSurchargeTotal" width="190" sortable="custom" />
          <el-table-column prop="aged_inv_charged_qty" label="AgedInvChargedQty" width="170" sortable="custom" />
          <el-table-column prop="storage_util_surcharge_total" label="StorageUtilSurchargeTotal" width="210" sortable="custom" />
          <el-table-column prop="storage_util_charged_qty" label="StorageUtilChargedQty" width="190" sortable="custom" />
          <el-table-column prop="sponsored_prod_charged_qty" label="SponsoredProdChargedQty" width="210" sortable="custom" />
          <el-table-column prop="asin_product" label="AsinProduct" width="130" sortable="custom" />
          <el-table-column prop="asin_intl_fee" label="AsinIntlFee" width="130" sortable="custom" />
          <el-table-column prop="refund_rate" label="RefundRate" width="120" sortable="custom" />
          <el-table-column prop="parse_status" label="ParseStatus" width="120" sortable="custom" />
          <el-table-column prop="parse_error" label="ParseError" min-width="260" show-overflow-tooltip sortable="custom" />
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
  type ImportBatchItem,
  listImportBatches,
  listStgRows,
  standardizeImportBatch,
  type StgRowItem,
} from "@/api/import-center";

const loading = ref(false);
const running = ref(false);
const batches = ref<ImportBatchItem[]>([]);
const rows = ref<StgRowItem[]>([]);
const selectedBatchId = ref<number>();
const parseStatus = ref("");
const asinKeyword = ref("");
const sortBy = ref("id");
const sortOrder = ref<"asc" | "desc">("asc");

const pagination = reactive({
  pageNo: 1,
  pageSize: 20,
  total: 0,
});

const loadBatches = async () => {
  try {
    const page = await listImportBatches({ pageNo: 1, pageSize: 200 });
    batches.value = page.list;
    if (!selectedBatchId.value && batches.value.length > 0) {
      selectedBatchId.value = batches.value[0].id;
      await onBatchChange();
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载批次失败");
  }
};

const loadRows = async () => {
  if (!selectedBatchId.value) return;
  loading.value = true;
  try {
    const data = await listStgRows(selectedBatchId.value, {
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize,
      parseStatus: parseStatus.value || undefined,
      asin: asinKeyword.value || undefined,
      sortBy: sortBy.value,
      sortOrder: sortOrder.value,
    });
    rows.value = data.list;
    pagination.total = data.total;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载STG数据失败");
  } finally {
    loading.value = false;
  }
};

const runStandardize = async () => {
  if (!selectedBatchId.value) return;
  running.value = true;
  try {
    const result = await standardizeImportBatch(selectedBatchId.value);
    ElMessage.success(`标准化完成: success=${result.success_rows}, failed=${result.failed_rows}`);
    await loadBatches();
    await loadRows();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "执行标准化失败");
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

const onPageNoChange = async (pageNo: number) => {
  pagination.pageNo = pageNo;
  await loadRows();
};

const onPageSizeChange = async (pageSize: number) => {
  pagination.pageNo = 1;
  pagination.pageSize = pageSize;
  await loadRows();
};

const onSortChange = async (params: { prop: string; order: "ascending" | "descending" | null }) => {
  if (!params.prop || !params.order) {
    sortBy.value = "id";
    sortOrder.value = "asc";
  } else {
    sortBy.value = params.prop;
    sortOrder.value = params.order === "descending" ? "desc" : "asc";
  }
  pagination.pageNo = 1;
  await loadRows();
};

onMounted(async () => {
  await loadBatches();
});
</script>
