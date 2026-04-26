<template>
  <section class="module-page">
    <el-card class="module-card">
      <h2>数据看板</h2>
      <p class="sub">欢迎使用 Amazon BI，后续业务页面将按模块接入左侧菜单。</p>
      <div ref="chartRef" class="chart" />
    </el-card>
  </section>
</template>

<script setup lang="ts">
import * as echarts from "echarts";
import { onMounted, onUnmounted, ref } from "vue";

const chartRef = ref<HTMLDivElement | null>(null);
let chart: echarts.ECharts | null = null;

onMounted(() => {
  if (!chartRef.value) {
    return;
  }
  chart = echarts.init(chartRef.value);
  chart.setOption({
    tooltip: { trigger: "axis" },
    xAxis: { type: "category", data: ["Mon", "Tue", "Wed", "Thu", "Fri"] },
    yAxis: { type: "value" },
    series: [{ type: "line", smooth: true, data: [120, 132, 101, 134, 90] }],
  });
});

onUnmounted(() => {
  chart?.dispose();
});
</script>
