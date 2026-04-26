<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>自动创建Listing</h2>
        <el-space>
          <el-button type="primary" :disabled="!selectedBatchId" :loading="running" @click="runAutoCreate">
            执行自动创建
          </el-button>
          <el-button :disabled="!selectedBatchId" :loading="resultLoading" @click="loadResult">刷新结果</el-button>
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
      </el-form>

      <el-descriptions v-if="result" :column="4" border>
        <el-descriptions-item label="扫描行数">{{ result.scanned_rows }}</el-descriptions-item>
        <el-descriptions-item label="候选行数">{{ result.candidate_rows }}</el-descriptions-item>
        <el-descriptions-item label="命中已有">{{ result.hit_existing_rows }}</el-descriptions-item>
        <el-descriptions-item label="新建数量">{{ result.created_rows }}</el-descriptions-item>
        <el-descriptions-item label="补空更新">{{ result.updated_rows }}</el-descriptions-item>
        <el-descriptions-item label="跳过数量">{{ result.skipped_rows }}</el-descriptions-item>
        <el-descriptions-item label="异常数量">{{ result.error_rows }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";

import {
  autoCreateListingsFromBatch,
  buildBatchDisplayLabel,
  getAutoCreateListingsResult,
  listImportBatches,
  type AutoCreateListingResult,
  type ImportBatchItem,
} from "@/api/import-center";

const running = ref(false);
const resultLoading = ref(false);
const selectedBatchId = ref<number>();
const batches = ref<ImportBatchItem[]>([]);
const result = ref<AutoCreateListingResult | null>(null);

const loadBatches = async () => {
  try {
    const page = await listImportBatches({ pageNo: 1, pageSize: 200 });
    batches.value = page.list;
    if (!selectedBatchId.value && batches.value.length > 0) {
      selectedBatchId.value = batches.value[0].id;
      await loadResult();
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载批次失败");
  }
};

const loadResult = async () => {
  if (!selectedBatchId.value) return;
  resultLoading.value = true;
  try {
    result.value = await getAutoCreateListingsResult(selectedBatchId.value);
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载执行结果失败");
  } finally {
    resultLoading.value = false;
  }
};

const runAutoCreate = async () => {
  if (!selectedBatchId.value) return;
  running.value = true;
  try {
    result.value = await autoCreateListingsFromBatch(selectedBatchId.value);
    ElMessage.success(
      `执行完成：新建 ${result.value.created_rows}，补空 ${result.value.updated_rows}，跳过 ${result.value.skipped_rows}`,
    );
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "执行自动创建失败");
  } finally {
    running.value = false;
  }
};

const onBatchChange = async () => {
  await loadResult();
};

onMounted(async () => {
  await loadBatches();
});
</script>
