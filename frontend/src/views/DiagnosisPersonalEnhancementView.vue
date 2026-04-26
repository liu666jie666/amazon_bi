<template>
  <section class="module-page">
    <el-card class="module-card">
      <div class="module-header">
        <h2>TASK-17.1 Diagnosis & Personal Enhancement</h2>
      </div>
      <p class="desc">
        This entry groups the TASK-17.1 enhancements. Use the buttons below to open the enhanced pages.
      </p>
      <div class="actions">
        <el-button type="primary" @click="go('/app/analysis/diagnosis/asin')">Open ASIN Diagnosis</el-button>
        <el-button type="primary" @click="go('/app/analysis/diagnosis/store')">Open Store Diagnosis</el-button>
        <el-button type="primary" @click="go('/app/analysis/personal')">Open Personal Performance</el-button>
      </div>
    </el-card>
  </section>
</template>

<script setup lang="ts">
import { useRouter } from "vue-router";

const router = useRouter();
const go = (path: string) => {
  router.push(path);
};
</script>

<style scoped>
.desc {
  color: #475569;
  margin: 8px 0 16px;
}

.actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
</style>
