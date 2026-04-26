<template>
  <section class="module-page module-page--table">
    <el-card class="module-card">
      <div class="module-header">
        <h2>导入中心</h2>
      </div>

      <el-form inline>
        <el-form-item label="文件">
          <input ref="fileInputRef" type="file" accept=".xlsx,.csv" @change="onFileSelected" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="uploading" @click="submitUpload">上传文件</el-button>
        </el-form-item>
        <el-form-item>
          <span v-if="uploadedFileId">已上传文件ID: {{ uploadedFileId }}</span>
        </el-form-item>
      </el-form>

      <el-form inline>
        <el-form-item label="文件ID">
          <el-input-number v-model="batchForm.file_id" :min="1" :controls="false" />
        </el-form-item>
        <el-form-item label="店铺ID">
          <el-select v-model="batchForm.store_id" filterable placeholder="选择店铺" style="width: 240px">
            <el-option
              v-for="store in storeOptions"
              :key="store.id"
              :label="`${store.store_name} (${store.id})`"
              :value="store.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="报表类型">
          <el-input v-model="batchForm.report_type" placeholder="如 FINANCE" />
        </el-form-item>
        <el-form-item label="月份">
          <el-date-picker
            v-model="batchForm.period_month"
            type="month"
            value-format="YYYY-MM-01"
            placeholder="选择月份"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="creatingBatch" @click="submitCreateBatch">创建导入批次</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card class="module-card module-card--table">
      <el-form inline>
        <el-form-item label="店铺ID">
          <el-select v-model="filters.storeId" clearable filterable placeholder="全部店铺" style="width: 240px">
            <el-option
              v-for="store in storeOptions"
              :key="store.id"
              :label="`${store.store_name} (${store.id})`"
              :value="store.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="报表类型">
          <el-input v-model="filters.reportType" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filters.status" clearable style="width: 180px">
            <el-option label="CREATED" value="CREATED" />
            <el-option label="FILE_SAVED" value="FILE_SAVED" />
            <el-option label="PARSING" value="PARSING" />
            <el-option label="RAW_SAVED" value="RAW_SAVED" />
            <el-option label="STANDARDIZING" value="STANDARDIZING" />
            <el-option label="STANDARDIZED" value="STANDARDIZED" />
            <el-option label="MATCHING" value="MATCHING" />
            <el-option label="CALCULATING" value="CALCULATING" />
            <el-option label="SUCCESS" value="SUCCESS" />
            <el-option label="FAILED" value="FAILED" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <div class="table-scroll-wrap">
        <el-table v-loading="loading" :data="rows" style="width: 100%" table-layout="fixed" :height="'100%'">
          <el-table-column prop="id" label="批次ID" width="88" />
          <el-table-column prop="file_id" label="文件ID" width="88" />
          <el-table-column prop="file_name" label="文件名" min-width="180" show-overflow-tooltip />
          <el-table-column prop="store_id" label="店铺ID" width="88" />
          <el-table-column prop="report_type" label="报表类型" width="120" />
          <el-table-column prop="period_month" label="月份" width="120" />
          <el-table-column prop="status" label="状态" width="120" />
          <el-table-column label="操作" width="180">
            <template #default="scope">
              <el-button link type="primary" @click="openDetail(scope.row.id)">详情</el-button>
              <el-button link type="danger" @click="removeBatch(scope.row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="table-footer">
        <el-pagination
          background
          layout="total, prev, pager, next, sizes"
          :total="pagination.total"
          :current-page="pagination.pageNo"
          :page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          @current-change="onPageNoChange"
          @size-change="onPageSizeChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="detailVisible" title="导入批次详情" width="720px">
      <el-descriptions :column="2" border v-if="detail">
        <el-descriptions-item label="批次ID">{{ detail.id }}</el-descriptions-item>
        <el-descriptions-item label="文件ID">{{ detail.file_id }}</el-descriptions-item>
        <el-descriptions-item label="文件名">{{ detail.file_name || "-" }}</el-descriptions-item>
        <el-descriptions-item label="店铺ID">{{ detail.store_id }}</el-descriptions-item>
        <el-descriptions-item label="报表类型">{{ detail.report_type }}</el-descriptions-item>
        <el-descriptions-item label="月份">{{ detail.period_month }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ detail.status }}</el-descriptions-item>
        <el-descriptions-item label="上一激活批次">{{ detail.previous_active_batch_id ?? "-" }}</el-descriptions-item>
        <el-descriptions-item label="总行数">{{ detail.total_rows }}</el-descriptions-item>
        <el-descriptions-item label="成功行">{{ detail.success_rows }}</el-descriptions-item>
        <el-descriptions-item label="失败行">{{ detail.failed_rows }}</el-descriptions-item>
        <el-descriptions-item label="未匹配规格">{{ detail.unmatched_spec_rows }}</el-descriptions-item>
        <el-descriptions-item label="未映射列">{{ detail.unmapped_column_count }}</el-descriptions-item>
        <el-descriptions-item label="异常金额行">{{ detail.abnormal_amount_rows }}</el-descriptions-item>
        <el-descriptions-item label="错误信息">{{ detail.error_message || "-" }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import {
  createImportBatch,
  deleteImportBatch,
  getImportBatchDetail,
  listImportBatches,
  type ImportBatchDetail,
  type ImportBatchItem,
  uploadImportFile,
} from "@/api/import-center";
import { listStores, type StoreItem } from "@/api/store";

const fileInputRef = ref<HTMLInputElement | null>(null);
const selectedFile = ref<File | null>(null);
const uploadedFileId = ref<number | null>(null);
const uploading = ref(false);
const creatingBatch = ref(false);

const loading = ref(false);
const rows = ref<ImportBatchItem[]>([]);
const detail = ref<ImportBatchDetail | null>(null);
const detailVisible = ref(false);
const storeOptions = ref<StoreItem[]>([]);

const getCurrentMonthStart = (): string => {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  return `${year}-${month}-01`;
};

const batchForm = reactive({
  file_id: 0,
  store_id: 1,
  report_type: "FINANCE",
  period_month: getCurrentMonthStart(),
});

const filters = reactive({
  storeId: undefined as number | undefined,
  reportType: "",
  status: "",
});

const pagination = reactive({
  pageNo: 1,
  pageSize: 20,
  total: 0,
});

const onFileSelected = (event: Event) => {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0] || null;
  selectedFile.value = file;
};

const submitUpload = async () => {
  if (!selectedFile.value) {
    ElMessage.warning("请先选择文件");
    return;
  }
  uploading.value = true;
  try {
    const data = await uploadImportFile(selectedFile.value);
    uploadedFileId.value = data.id;
    batchForm.file_id = data.id;
    ElMessage.success("文件上传成功");
    if (fileInputRef.value) {
      fileInputRef.value.value = "";
    }
    selectedFile.value = null;
    await loadData();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "文件上传失败");
  } finally {
    uploading.value = false;
  }
};

const submitCreateBatch = async () => {
  if (!batchForm.file_id || !batchForm.store_id || !batchForm.report_type || !batchForm.period_month) {
    ElMessage.warning("请填写完整批次信息");
    return;
  }
  creatingBatch.value = true;
  try {
    await createImportBatch({
      file_id: batchForm.file_id,
      store_id: batchForm.store_id,
      report_type: batchForm.report_type,
      period_month: batchForm.period_month,
    });
    ElMessage.success("导入批次创建成功");
    await loadData();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "创建批次失败");
  } finally {
    creatingBatch.value = false;
  }
};

const loadData = async () => {
  loading.value = true;
  try {
    const data = await listImportBatches({
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize,
      storeId: filters.storeId,
      reportType: filters.reportType || undefined,
      status: filters.status || undefined,
    });
    rows.value = data.list;
    pagination.total = data.total;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载批次失败");
  } finally {
    loading.value = false;
  }
};

const loadStores = async () => {
  try {
    storeOptions.value = await listStores();
    if (!batchForm.store_id && storeOptions.value.length > 0) {
      batchForm.store_id = storeOptions.value[0].id;
    }
  } catch {
    storeOptions.value = [];
  }
};

const openDetail = async (batchId: number) => {
  try {
    detail.value = await getImportBatchDetail(batchId);
    detailVisible.value = true;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载详情失败");
  }
};

const removeBatch = async (batchId: number) => {
  try {
    await ElMessageBox.confirm("确认删除该批次？将同时清理该批次的 RAW/STG/FACT 数据。", "提示", { type: "warning" });
    await deleteImportBatch(batchId);
    ElMessage.success("批次删除成功");
    if (detailVisible.value && detail.value?.id === batchId) {
      detailVisible.value = false;
      detail.value = null;
    }
    await loadData();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除批次失败");
    }
  }
};

const search = async () => {
  pagination.pageNo = 1;
  await loadData();
};

const resetFilters = async () => {
  filters.storeId = undefined;
  filters.reportType = "";
  filters.status = "";
  pagination.pageNo = 1;
  await loadData();
};

const onPageNoChange = async (pageNo: number) => {
  pagination.pageNo = pageNo;
  await loadData();
};

const onPageSizeChange = async (pageSize: number) => {
  pagination.pageNo = 1;
  pagination.pageSize = pageSize;
  await loadData();
};

onMounted(async () => {
  await loadStores();
  await loadData();
});
</script>
