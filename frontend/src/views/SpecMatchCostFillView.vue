<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>规格匹配与成本回填</h2>
        <el-space>
          <el-button type="primary" :disabled="!selectedBatchId" :loading="running" @click="runMatch">
            执行匹配
          </el-button>
          <el-button :disabled="selectedRowIds.length === 0" @click="openBulkSpecDialog">
            批量编辑规格
          </el-button>
          <el-button @click="loadBatches">刷新批次</el-button>
        </el-space>
      </div>

      <el-form inline>
        <el-form-item label="店铺">
          <el-select v-model="filters.storeId" clearable filterable placeholder="全部店铺" style="width: 240px">
            <el-option
              v-for="store in storeOptions"
              :key="store.id"
              :label="`${store.store_name} (${store.id})`"
              :value="store.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="月份">
          <el-date-picker
            v-model="filters.periodMonth"
            type="month"
            value-format="YYYY-MM-01"
            placeholder="全部月份"
            clearable
          />
        </el-form-item>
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
        <el-form-item label="匹配状态">
          <el-select v-model="filters.matchStatus" clearable placeholder="全部" style="width: 180px">
            <el-option v-for="item in matchStatusOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="SKU">
          <el-input v-model="filters.sku" clearable placeholder="支持模糊搜索" style="width: 200px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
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
          @selection-change="onSelectionChange"
        >
          <el-table-column type="selection" width="44" />
          <el-table-column prop="id" label="STG ID" width="90" sortable="custom" />
          <el-table-column prop="asin" label="ASIN" width="150" sortable="custom" />
          <el-table-column prop="sku" label="SKU" width="180" sortable="custom" />
          <el-table-column prop="models" label="Models" width="150" sortable="custom" />
          <el-table-column prop="title" label="Title" min-width="260" show-overflow-tooltip sortable="custom" />
          <el-table-column prop="listing_id" label="ListingID" width="100" sortable="custom" />
          <el-table-column prop="spec_id" label="SpecID" width="100" sortable="custom" />
          <el-table-column prop="spec_name" label="SpecName" width="160" show-overflow-tooltip sortable="custom" />
          <el-table-column prop="asin_product" label="ASINProduct" width="130" sortable="custom" />
          <el-table-column prop="asin_intl_fee" label="ASINIntlFee" width="130" sortable="custom" />
          <el-table-column prop="match_status" label="MatchStatus" width="130" sortable="custom" />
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

    <el-dialog v-model="bulkSpecDialog.visible" title="批量编辑规格" width="520px">
      <el-form label-width="110px">
        <el-form-item label="已选行数">
          <span>{{ selectedRowIds.length }}</span>
        </el-form-item>
        <el-form-item label="目标规格">
          <el-select v-model="bulkSpecDialog.specId" filterable placeholder="选择规格" style="width: 100%">
            <el-option
              v-for="spec in specOptions"
              :key="spec.id"
              :label="`${spec.spec_name_std} (${spec.marketplace})`"
              :value="spec.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="bulkSpecDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="bulkSpecDialog.submitting" @click="submitBulkSpec">保存</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import {
  buildBatchDisplayLabel,
  bulkAssignSpecForStgRows,
  type ImportBatchItem,
  listImportBatches,
  listStgRows,
  matchSpecAndFillCost,
  type StgRowItem,
} from "@/api/import-center";
import { listSpecs, type SpecItem } from "@/api/spec";
import { listStores, type StoreItem } from "@/api/store";

const loading = ref(false);
const running = ref(false);
const batches = ref<ImportBatchItem[]>([]);
const rows = ref<StgRowItem[]>([]);
const selectedBatchId = ref<number>();
const storeOptions = ref<StoreItem[]>([]);
const specOptions = ref<SpecItem[]>([]);
const selectedRowIds = ref<number[]>([]);
const matchStatusOptions = ["UNMATCHED", "AUTO_MATCHED", "MANUAL_MATCHED", "MANUAL_CONFIRMED", "MATCH_FAILED"];

const filters = reactive({
  storeId: undefined as number | undefined,
  periodMonth: "",
  matchStatus: "",
  sku: "",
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
const bulkSpecDialog = reactive({
  visible: false,
  specId: undefined as number | undefined,
  submitting: false,
});

const loadBatches = async () => {
  try {
    const page = await listImportBatches({
      pageNo: 1,
      pageSize: 200,
      storeId: filters.storeId,
      periodMonth: filters.periodMonth || undefined,
    });
    batches.value = page.list;
    if (selectedBatchId.value && !batches.value.some((item) => item.id === selectedBatchId.value)) {
      selectedBatchId.value = undefined;
    }
    if (!selectedBatchId.value && batches.value.length > 0) {
      selectedBatchId.value = batches.value[0].id;
      await loadRows();
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载批次失败");
  }
};

const loadStores = async () => {
  try {
    storeOptions.value = await listStores();
  } catch {
    storeOptions.value = [];
  }
};

const loadSpecs = async () => {
  try {
    specOptions.value = await listSpecs();
  } catch {
    specOptions.value = [];
  }
};

const loadRows = async () => {
  if (!selectedBatchId.value) return;
  loading.value = true;
  try {
    const data = await listStgRows(selectedBatchId.value, {
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize,
      parseStatus: "SUCCESS",
      matchStatus: filters.matchStatus || undefined,
      sku: filters.sku.trim() || undefined,
      sortBy: sortState.sortBy,
      sortOrder: sortState.sortOrder,
    });
    rows.value = data.list;
    pagination.total = data.total;
    selectedRowIds.value = [];
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载匹配数据失败");
  } finally {
    loading.value = false;
  }
};

const runMatch = async () => {
  if (!selectedBatchId.value) return;
  running.value = true;
  try {
    const result = await matchSpecAndFillCost(selectedBatchId.value);
    ElMessage.success(`匹配完成: matched=${result.matched_rows}, unmatched=${result.unmatched_rows}`);
    await loadBatches();
    await loadRows();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "执行匹配失败");
  } finally {
    running.value = false;
  }
};

const onSelectionChange = (list: StgRowItem[]) => {
  selectedRowIds.value = list.map((item) => item.id);
};

const openBulkSpecDialog = async () => {
  if (selectedRowIds.value.length === 0) {
    ElMessage.warning("请先选择需要编辑的行");
    return;
  }
  if (specOptions.value.length === 0) {
    await loadSpecs();
  }
  bulkSpecDialog.specId = undefined;
  bulkSpecDialog.visible = true;
};

const submitBulkSpec = async () => {
  if (!selectedBatchId.value) return;
  if (!bulkSpecDialog.specId) {
    ElMessage.warning("请选择规格");
    return;
  }
  bulkSpecDialog.submitting = true;
  try {
    const result = await bulkAssignSpecForStgRows(selectedBatchId.value, {
      row_ids: selectedRowIds.value,
      spec_id: bulkSpecDialog.specId,
    });
    ElMessage.success(`批量更新完成，共 ${result.updated_rows} 行`);
    bulkSpecDialog.visible = false;
    await loadRows();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "批量更新失败");
  } finally {
    bulkSpecDialog.submitting = false;
  }
};

const onBatchChange = async () => {
  pagination.pageNo = 1;
  await loadRows();
};

const search = async () => {
  pagination.pageNo = 1;
  await loadBatches();
  await loadRows();
};

const resetFilters = async () => {
  filters.storeId = undefined;
  filters.periodMonth = "";
  filters.matchStatus = "";
  filters.sku = "";
  pagination.pageNo = 1;
  await loadBatches();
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
  const prop = payload.prop || "id";
  sortState.sortBy = prop === "spec_name" ? "spec_id" : prop;
  sortState.sortOrder = payload.order === "descending" ? "desc" : "asc";
  pagination.pageNo = 1;
  await loadRows();
};

onMounted(async () => {
  await loadStores();
  await loadSpecs();
  await loadBatches();
});
</script>
