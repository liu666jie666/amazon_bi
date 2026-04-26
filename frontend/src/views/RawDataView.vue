<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>Raw数据解析</h2>
        <el-space>
          <el-button type="primary" :disabled="!selectedBatchId" :loading="parsing" @click="runParse">
            执行解析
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
        <el-form-item label="Sheet">
          <el-select v-model="filters.sheetId" clearable filterable placeholder="全部" style="width: 220px">
            <el-option
              v-for="item in sheets"
              :key="item.id"
              :label="`${item.sheet_no}. ${item.sheet_name}`"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="行类型">
          <el-select v-model="filters.rowType" clearable placeholder="全部" style="width: 160px">
            <el-option label="HEADER" value="HEADER" />
            <el-option label="DETAIL" value="DETAIL" />
            <el-option label="SUMMARY" value="SUMMARY" />
            <el-option label="UNKNOWN" value="UNKNOWN" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :disabled="!selectedBatchId" @click="search">查询</el-button>
        </el-form-item>
      </el-form>

      <div class="table-scroll-wrap">
        <el-table v-loading="loading" :data="rows" style="width: 100%" table-layout="fixed" :height="'100%'">
          <el-table-column prop="id" label="RowID" width="90" />
          <el-table-column prop="sheet_id" label="SheetID" width="90" />
          <el-table-column prop="row_no" label="行号" width="90" />
          <el-table-column prop="row_type" label="行类型" width="110" />
          <el-table-column prop="raw_text" label="Raw Text" min-width="320" show-overflow-tooltip />
          <el-table-column label="操作" width="110">
            <template #default="scope">
              <el-button link type="primary" @click="openCells(scope.row.id)">查看Cells</el-button>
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
          :page-sizes="[20, 50, 100]"
          @current-change="onPageNoChange"
          @size-change="onPageSizeChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="cellDialogVisible" title="Raw Cells" width="860px">
      <el-table :data="cellRows" style="width: 100%" table-layout="fixed" max-height="460">
        <el-table-column prop="col_index" label="列" width="70" />
        <el-table-column prop="header_path" label="Header Path" min-width="220" show-overflow-tooltip />
        <el-table-column prop="cell_type" label="类型" width="100" />
        <el-table-column prop="cell_text" label="文本" min-width="220" show-overflow-tooltip />
        <el-table-column prop="cell_numeric" label="数值" width="100" />
        <el-table-column prop="cell_date" label="日期" width="120" />
      </el-table>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import {
  buildBatchDisplayLabel,
  type ImportBatchItem,
  type ImportSheetItem,
  listImportBatches,
  listImportSheets,
  listRawCells,
  listRawRows,
  parseImportBatchRaw,
  type RawCellItem,
  type RawRowItem,
} from "@/api/import-center";

const loading = ref(false);
const parsing = ref(false);
const batches = ref<ImportBatchItem[]>([]);
const sheets = ref<ImportSheetItem[]>([]);
const rows = ref<RawRowItem[]>([]);
const selectedBatchId = ref<number>();

const cellDialogVisible = ref(false);
const cellRows = ref<RawCellItem[]>([]);

const filters = reactive({
  sheetId: undefined as number | undefined,
  rowType: "" as string,
});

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

const onBatchChange = async () => {
  if (!selectedBatchId.value) return;
  pagination.pageNo = 1;
  try {
    sheets.value = await listImportSheets(selectedBatchId.value);
  } catch {
    sheets.value = [];
  }
  await loadRows();
};

const loadRows = async () => {
  if (!selectedBatchId.value) return;
  loading.value = true;
  try {
    const data = await listRawRows(selectedBatchId.value, {
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize,
      sheetId: filters.sheetId,
      rowType: filters.rowType || undefined,
    });
    rows.value = data.list;
    pagination.total = data.total;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载 raw rows 失败");
  } finally {
    loading.value = false;
  }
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
  pagination.pageSize = pageSize;
  pagination.pageNo = 1;
  await loadRows();
};

const runParse = async () => {
  if (!selectedBatchId.value) return;
  parsing.value = true;
  try {
    const result = await parseImportBatchRaw(selectedBatchId.value);
    if (result.status === "FAILED") {
      ElMessage.error(result.error_message || "解析失败");
    } else {
      ElMessage.success(`解析完成: ${result.status}`);
    }
    await onBatchChange();
    await loadBatches();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "执行解析失败");
  } finally {
    parsing.value = false;
  }
};

const openCells = async (rowId: number) => {
  try {
    cellRows.value = await listRawCells(rowId);
    cellDialogVisible.value = true;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载 raw cells 失败");
  }
};

onMounted(async () => {
  await loadBatches();
});
</script>
