<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>覆盖导入切换</h2>
        <el-space>
          <el-button type="primary" :disabled="!selectedBatchId" :loading="switching" @click="runCoverSwitch">
            执行覆盖切换
          </el-button>
          <el-button @click="loadBatches">刷新批次</el-button>
        </el-space>
      </div>

      <el-form inline>
        <el-form-item label="批次">
          <el-select v-model="selectedBatchId" filterable placeholder="选择批次" style="width: 520px">
            <el-option
              v-for="item in batches"
              :key="item.id"
              :label="buildBatchDisplayLabel(item)"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
      </el-form>

      <el-descriptions v-if="result" :column="3" border>
        <el-descriptions-item label="覆盖批次数">{{ result.covered_batches }}</el-descriptions-item>
        <el-descriptions-item label="产品事实停用">{{ result.product_deactivated }}</el-descriptions-item>
        <el-descriptions-item label="产品事实启用">{{ result.product_activated }}</el-descriptions-item>
        <el-descriptions-item label="店铺事实停用">{{ result.store_deactivated }}</el-descriptions-item>
        <el-descriptions-item label="店铺事实启用">{{ result.store_activated }}</el-descriptions-item>
        <el-descriptions-item label="批次ID">{{ result.batch_id }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";

import {
  buildBatchDisplayLabel,
  type ImportBatchItem,
  listImportBatches,
  switchBatchCoverActive,
} from "@/api/import-center";

const batches = ref<ImportBatchItem[]>([]);
const selectedBatchId = ref<number>();
const switching = ref(false);
const result = ref<{
  batch_id: number;
  covered_batches: number;
  product_deactivated: number;
  product_activated: number;
  store_deactivated: number;
  store_activated: number;
} | null>(null);

const loadBatches = async () => {
  try {
    const page = await listImportBatches({ pageNo: 1, pageSize: 200, status: "SUCCESS" });
    batches.value = page.list;
    if (!selectedBatchId.value && batches.value.length > 0) {
      selectedBatchId.value = batches.value[0].id;
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载批次失败");
  }
};

const runCoverSwitch = async () => {
  if (!selectedBatchId.value) return;
  switching.value = true;
  try {
    result.value = await switchBatchCoverActive(selectedBatchId.value);
    ElMessage.success("覆盖切换完成");
    await loadBatches();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "覆盖切换失败");
  } finally {
    switching.value = false;
  }
};

onMounted(async () => {
  await loadBatches();
});
</script>
