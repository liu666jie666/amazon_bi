<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>批次删除回滚</h2>
        <el-space>
          <el-button @click="loadBatches">刷新批次</el-button>
          <el-popconfirm
            title="确认删除该批次并执行回滚恢复？"
            confirm-button-text="确认删除"
            cancel-button-text="取消"
            @confirm="runDelete"
          >
            <template #reference>
              <el-button type="danger" :disabled="!selectedBatchId" :loading="deleting">删除批次</el-button>
            </template>
          </el-popconfirm>
        </el-space>
      </div>

      <el-form inline>
        <el-form-item label="批次">
          <el-select v-model="selectedBatchId" filterable placeholder="选择批次" style="width: 560px">
            <el-option
              v-for="item in batches"
              :key="item.id"
              :label="buildBatchDisplayLabel(item)"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
      </el-form>

      <el-alert
        type="warning"
        show-icon
        :closable="false"
        title="删除会清理该批次 raw/stg/fact 关联数据；若删除的是当前 active 批次，将自动恢复上一有效批次。"
      />

      <el-descriptions v-if="result" :column="2" border style="margin-top: 16px">
        <el-descriptions-item label="删除批次ID">{{ result.batch_id }}</el-descriptions-item>
        <el-descriptions-item label="最终状态">{{ result.status }}</el-descriptions-item>
        <el-descriptions-item label="恢复批次ID">{{ result.previous_active_batch_id ?? "-" }}</el-descriptions-item>
        <el-descriptions-item label="当前提示">{{ result.message }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";

import {
  buildBatchDisplayLabel,
  deleteImportBatch,
  getImportBatchDetail,
  type ImportBatchItem,
  listImportBatches,
} from "@/api/import-center";

const batches = ref<ImportBatchItem[]>([]);
const selectedBatchId = ref<number>();
const deleting = ref(false);
const result = ref<{
  batch_id: number;
  status: string;
  previous_active_batch_id: number | null;
  message: string;
} | null>(null);

const loadBatches = async () => {
  try {
    const page = await listImportBatches({ pageNo: 1, pageSize: 200 });
    batches.value = page.list.filter((item) => item.status !== "DELETING" && item.status !== "DELETED");
    if (!selectedBatchId.value && batches.value.length > 0) {
      selectedBatchId.value = batches.value[0].id;
    } else if (selectedBatchId.value && !batches.value.some((item) => item.id === selectedBatchId.value)) {
      selectedBatchId.value = batches.value[0]?.id;
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载批次失败");
  }
};

const runDelete = async () => {
  if (!selectedBatchId.value) return;
  deleting.value = true;
  try {
    await deleteImportBatch(selectedBatchId.value);
    const detail = await getImportBatchDetail(selectedBatchId.value);
    result.value = {
      batch_id: detail.id,
      status: detail.status,
      previous_active_batch_id: detail.previous_active_batch_id,
      message: "删除与回滚完成",
    };
    ElMessage.success("删除与回滚完成");
    await loadBatches();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "删除批次失败");
  } finally {
    deleting.value = false;
  }
};

onMounted(async () => {
  await loadBatches();
});
</script>
