<template>
  <section class="module-page">
    <el-card class="module-card">
      <h2>查询API与回归</h2>
      <p class="sub">TASK-15 已提供后端查询接口，前端完整分析页在后续任务接入。</p>
      <ul class="api-list">
        <li>/api/v1/query/product-performance</li>
        <li>/api/v1/query/store-performance</li>
        <li>/api/v1/query/product-profit/*</li>
        <li>/api/v1/query/store-profit/*</li>
        <li>/api/v1/query/asin/search</li>
        <li>/api/v1/query/asin-diagnosis</li>
        <li>/api/v1/query/store-diagnosis</li>
        <li>/api/v1/query/personal-performance/rank</li>
      </ul>
    </el-card>
  </section>
</template>

<style scoped>
.module-page {
  min-height: 100%;
  padding: 16px;
}

.module-card {
  border-radius: 14px;
}

.sub {
  margin: 6px 0 12px;
  color: #6b7280;
}

.api-list {
  margin: 0;
  padding-left: 20px;
  line-height: 1.9;
}
</style>
