<template>
  <section class="module-page module-page--table diagnosis-page">
    <el-card class="module-card module-card--table analysis-card">
      <div class="module-header">
        <h2>ASIN诊断</h2>
        <el-button @click="search">刷新</el-button>
      </div>

      <el-form inline class="analysis-filter-form">
        <el-form-item label="月份">
          <el-date-picker v-model="filters.periodMonth" type="month" value-format="YYYY-MM-01" style="width: 150px" />
        </el-form-item>
        <el-form-item label="店铺">
          <el-select v-model="filters.storeId" clearable placeholder="全部店铺" style="width: 240px" popper-class="store-select-popper">
            <el-option v-for="item in storeOptions" :key="item.store_id" :label="item.store_name" :value="item.store_id" />
          </el-select>
        </el-form-item>
        <el-form-item label="ASIN">
          <el-select
            v-model="filters.asin"
            filterable
            remote
            reserve-keyword
            clearable
            placeholder="输入 ASIN 关键字搜索"
            :remote-method="handleAsinSearch"
            :loading="asinSearching"
            popper-class="asin-select-popper"
            style="width: 260px"
          >
            <el-option v-for="item in asinOptions" :key="item.asin" :label="item.asin" :value="item.asin" />
          </el-select>
        </el-form-item>
        <el-form-item label="SKU">
          <el-input v-model="filters.sku" placeholder="可选" style="width: 170px" />
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="filters.keyword" placeholder="可选" style="width: 170px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <el-alert v-if="errorMessage" :title="errorMessage" type="error" show-icon :closable="false" />
      <el-alert
        v-else-if="diagnosisHeadline"
        class="diagnosis-highlight"
        :title="diagnosisHeadline"
        :type="diagnosisHeadlineType"
        show-icon
        :closable="false"
      />
      <el-card v-if="majorItems.length > 0" class="chart-card diagnosis-result-card">
        <template #header>诊断结果（规则命中明细）</template>
        <el-table :data="diagnosisRows" table-layout="fixed" size="small" max-height="420">
          <el-table-column prop="item" label="诊断项" min-width="220" />
          <el-table-column prop="current" label="当前值" min-width="160" />
          <el-table-column prop="severity" label="等级" min-width="100">
            <template #default="{ row }">
              <el-tag :type="row.severity === 'HIGH' ? 'danger' : 'warning'">{{ row.severity }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <div class="summary-grid" v-loading="loading">
        <el-card class="summary-item"><div class="k">GMV</div><div class="v">{{ formatAmount(summary.gmv) }}</div></el-card>
        <el-card class="summary-item"><div class="k">Payment</div><div class="v">{{ formatAmount(summary.payment) }}</div></el-card>
        <el-card class="summary-item"><div class="k">GrossProfit</div><div class="v">{{ formatAmount(summary.gross_profit) }}</div></el-card>
        <el-card class="summary-item"><div class="k">ProfitRate</div><div class="v">{{ formatRate(summary.profit_rate) }}</div></el-card>
        <el-card class="summary-item"><div class="k">SalesNum</div><div class="v">{{ formatAmount(summary.sales_num) }}</div></el-card>
        <el-card class="summary-item"><div class="k">Inventory</div><div class="v">{{ formatAmount(summary.inventory) }}</div></el-card>
      </div>

      <div class="summary-grid summary-grid--compact" v-loading="loading">
        <el-card class="summary-item"><div class="k">Profit SKU</div><div class="v">{{ skuPnl.profit_sku_count }}</div></el-card>
        <el-card class="summary-item"><div class="k">Loss SKU</div><div class="v">{{ skuPnl.loss_sku_count }}</div></el-card>
        <el-card class="summary-item"><div class="k">Profit SKU Rate</div><div class="v">{{ formatRate(skuPnl.profit_sku_rate) }}</div></el-card>
        <el-card class="summary-item"><div class="k">Loss SKU Rate</div><div class="v">{{ formatRate(skuPnl.loss_sku_rate) }}</div></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card"><div ref="trendChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="storePieChartRef" class="chart-box" /></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card"><div ref="costPieChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="inventoryPieChartRef" class="chart-box" /></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card"><div ref="avgOrderChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="avgPaymentChartRef" class="chart-box" /></el-card>
      </div>
      <div class="charts-grid two-cols">
        <el-card class="chart-card"><div ref="avgInventoryRatioChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="avgAdRateChartRef" class="chart-box" /></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card">
          <template #header>店铺贡献</template>
          <el-table :data="storeRows" table-layout="fixed" size="small" max-height="360">
            <el-table-column prop="store_name" label="店铺" min-width="150" />
            <el-table-column prop="asin_gmv" label="ASIN GMV" min-width="130">
              <template #default="{ row }">{{ formatAmount(row.asin_gmv) }}</template>
            </el-table-column>
            <el-table-column prop="store_gmv" label="店铺 GMV" min-width="130">
              <template #default="{ row }">{{ formatAmount(row.store_gmv) }}</template>
            </el-table-column>
            <el-table-column prop="contribution_rate" label="贡献率" min-width="120">
              <template #default="{ row }">{{ formatRate(row.contribution_rate) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
        <el-card class="chart-card">
          <template #header>主要项目</template>
          <el-table :data="majorItems" table-layout="fixed" size="small" max-height="360">
            <el-table-column prop="item" label="项目" min-width="160" />
            <el-table-column prop="value" label="数值" min-width="220" />
          </el-table>
        </el-card>
      </div>

      <div v-if="!loading && storeRows.length === 0" class="empty-wrap">
        <el-empty description="暂无诊断数据" />
      </div>
    </el-card>
  </section>
</template>

<script setup lang="ts">
import * as echarts from "echarts";
import { ElMessage } from "element-plus";
import { computed, onMounted, onUnmounted, reactive, ref } from "vue";
import { useRoute } from "vue-router";

import { getMyPermissions } from "@/api/auth";
import { getAsinDiagnosis, listProductPerformance, searchAsin, type AsinDiagnosisPayload, type AsinSearchItem } from "@/api/query";
import { formatAmount, formatRate, toNumber } from "@/utils/analysis";

type StoreOption = { store_id: number; store_name: string };
type RecordRow = Record<string, string | null>;

const route = useRoute();
const loading = ref(false);
const asinSearching = ref(false);
const errorMessage = ref("");
const storeOptions = ref<StoreOption[]>([]);
const asinOptions = ref<AsinSearchItem[]>([]);
const storeRows = ref<RecordRow[]>([]);
const majorItems = ref<Array<{ item: string; value: string | null }>>([]);
const contributors = ref<RecordRow[]>([]);
const drags = ref<RecordRow[]>([]);
const diagnosisHeadline = ref("");
const diagnosisHeadlineType = ref<"success" | "warning" | "error">("success");
const diagnosisRows = computed(() =>
  majorItems.value.map((item) => ({
    item: item.item,
    current: item.value || "--",
    severity: /亏损|异常|过低|过多|风险/.test(item.item) ? "HIGH" : "MEDIUM",
  })),
);

const summary = reactive({
  gmv: null as string | null,
  payment: null as string | null,
  gross_profit: null as string | null,
  profit_rate: null as string | null,
  sales_num: null as string | null,
  inventory: null as string | null,
});

const skuPnl = reactive({
  profit_sku_count: 0,
  loss_sku_count: 0,
  profit_sku_rate: null as string | null,
  loss_sku_rate: null as string | null,
});

const filters = reactive({
  periodMonth: "",
  storeId: undefined as number | undefined,
  asin: "",
  sku: "",
  keyword: "",
});

const trendChartRef = ref<HTMLDivElement | null>(null);
const storePieChartRef = ref<HTMLDivElement | null>(null);
const costPieChartRef = ref<HTMLDivElement | null>(null);
const inventoryPieChartRef = ref<HTMLDivElement | null>(null);
const avgOrderChartRef = ref<HTMLDivElement | null>(null);
const avgPaymentChartRef = ref<HTMLDivElement | null>(null);
const avgInventoryRatioChartRef = ref<HTMLDivElement | null>(null);
const avgAdRateChartRef = ref<HTMLDivElement | null>(null);
let trendChart: echarts.ECharts | null = null;
let storePieChart: echarts.ECharts | null = null;
let costPieChart: echarts.ECharts | null = null;
let inventoryPieChart: echarts.ECharts | null = null;
let avgOrderChart: echarts.ECharts | null = null;
let avgPaymentChart: echarts.ECharts | null = null;
let avgInventoryRatioChart: echarts.ECharts | null = null;
let avgAdRateChart: echarts.ECharts | null = null;

const setBarWithAvgLine = (
  chart: echarts.ECharts | null,
  title: string,
  rows: Array<{ store_name: string; value: string | null }>,
  avgLine: string | null,
) => {
  if (!chart) return;
  chart.setOption({
    title: { text: title, left: "center", textStyle: { fontSize: 13 } },
    tooltip: { trigger: "axis" },
    grid: { left: 52, right: 24, top: 62, bottom: 58 },
    xAxis: {
      type: "category",
      data: rows.map((item) => item.store_name),
      axisLabel: { rotate: 25 },
    },
    yAxis: { type: "value" },
    series: [
      {
        type: "bar",
        data: rows.map((item) => toNumber(item.value)),
        markLine: avgLine
          ? {
              symbol: "none",
              lineStyle: { type: "dashed", color: "#ef4444" },
              label: { formatter: `平均值: ${formatAmount(avgLine)}` },
              data: [{ yAxis: toNumber(avgLine) }],
            }
          : undefined,
      },
    ],
  });
};

const applyDiagnosis = (payload: AsinDiagnosisPayload) => {
  summary.gmv = payload.summary?.gmv ?? null;
  summary.payment = payload.summary?.payment ?? null;
  summary.gross_profit = payload.summary?.gross_profit ?? null;
  summary.profit_rate = payload.summary?.profit_rate ?? null;
  summary.sales_num = payload.summary?.sales_num ?? null;
  summary.inventory = payload.summary?.inventory ?? null;

  storeRows.value = payload.stores || [];
  majorItems.value = payload.major_items || [];
  contributors.value = (payload.top_contributors || []) as RecordRow[];
  drags.value = (payload.top_drags || []) as RecordRow[];
  if (majorItems.value.length === 0) {
    diagnosisHeadline.value = "商品诊断结果：当前指标表现稳定。";
    diagnosisHeadlineType.value = "success";
  } else {
    const hasCritical = majorItems.value.some((item) => /亏损|异常|过低|过多|风险/.test(item.item));
    diagnosisHeadline.value = `商品诊断结果：发现 ${majorItems.value.length} 项异常，请优先处理“主要项目”。`;
    diagnosisHeadlineType.value = hasCritical ? "error" : "warning";
  }

  skuPnl.profit_sku_count = Number(payload.sku_pnl?.profit_sku_count || 0);
  skuPnl.loss_sku_count = Number(payload.sku_pnl?.loss_sku_count || 0);
  skuPnl.profit_sku_rate = payload.sku_pnl?.profit_sku_rate ?? null;
  skuPnl.loss_sku_rate = payload.sku_pnl?.loss_sku_rate ?? null;

  const trendRows = payload.trends || [];
  trendChart?.setOption({
    title: { text: "趋势 (GMV / EstimatedGrossProfit)", left: "center", textStyle: { fontSize: 13 } },
    tooltip: { trigger: "axis" },
    legend: { top: 30 },
    grid: { left: 42, right: 18, top: 62, bottom: 30 },
    xAxis: { type: "category", data: trendRows.map((item) => String(item.period_month || "")) },
    yAxis: { type: "value" },
    series: [
      { type: "line", smooth: true, name: "GMV", data: trendRows.map((item) => toNumber(item.gmv as string | null)) },
      {
        type: "line",
        smooth: true,
        name: "EstimatedGrossProfit",
        data: trendRows.map((item) => toNumber(item.estimated_gross_profit as string | null)),
      },
    ],
  });

  storePieChart?.setOption({
    title: { text: "店铺贡献 (EstimatedGrossProfit)", left: "center", textStyle: { fontSize: 13 } },
    tooltip: { trigger: "item" },
    series: [
      {
        type: "pie",
        radius: ["36%", "68%"],
        center: ["50%", "56%"],
        data: (payload.stores || []).map((item) => ({
          name: String(item.store_name || `店铺#${item.store_id || "-"}`),
          value: toNumber(item.estimated_gross_profit as string | null),
        })),
      },
    ],
  });

  const costTotal = toNumber(payload.cost_platforms_pie?.total || 0);
  costPieChart?.setOption({
    title: { text: "成本构成 (CostPlatforms=100%)", left: "center", textStyle: { fontSize: 13 } },
    tooltip: {
      trigger: "item",
      formatter: (params: any) => {
        const value = Number(params.value || 0);
        const pct = costTotal > 0 ? ((value / costTotal) * 100).toFixed(2) : "0.00";
        return `${params.name}<br/>数量: ${value.toFixed(3)}<br/>占比: ${pct}%`;
      },
    },
    series: [
      {
        type: "pie",
        radius: ["36%", "68%"],
        center: ["50%", "56%"],
        data: (payload.cost_platforms_pie?.rows || []).map((item) => ({
          name: item.name,
          value: toNumber(item.value),
        })),
      },
    ],
  });

  const inventoryTotal = toNumber(payload.inventory_composition_pie?.total || 0);
  inventoryPieChart?.setOption({
    title: { text: "库存构成 (Inventory=100%)", left: "center", textStyle: { fontSize: 13 } },
    tooltip: {
      trigger: "item",
      formatter: (params: any) => {
        const value = Number(params.value || 0);
        const pct = inventoryTotal > 0 ? ((value / inventoryTotal) * 100).toFixed(2) : "0.00";
        return `${params.name}<br/>数量: ${value.toFixed(3)}<br/>占比: ${pct}%`;
      },
    },
    series: [
      {
        type: "pie",
        radius: ["36%", "68%"],
        center: ["50%", "56%"],
        data: (payload.inventory_composition_pie?.rows || []).map((item) => ({
          name: item.name,
          value: toNumber(item.value),
        })),
      },
    ],
  });

  setBarWithAvgLine(
    avgOrderChart,
    "同市场同月同规格 AvgOrderPrice",
    payload.avg_order_price_market?.rows || [],
    payload.avg_order_price_market?.avg_line || null,
  );
  setBarWithAvgLine(
    avgPaymentChart,
    "同市场同月同规格 Payment/SalesNum",
    payload.avg_payment_per_sales_market?.rows || [],
    payload.avg_payment_per_sales_market?.avg_line || null,
  );
  setBarWithAvgLine(
    avgInventoryRatioChart,
    "同市场同月同规格 InventoryGmvRatio",
    payload.avg_inventory_gmv_ratio_market?.rows || [],
    payload.avg_inventory_gmv_ratio_market?.avg_line || null,
  );
  setBarWithAvgLine(
    avgAdRateChart,
    "同市场同月同规格 AdGmvRate",
    payload.avg_ad_gmv_rate_market?.rows || [],
    payload.avg_ad_gmv_rate_market?.avg_line || null,
  );
};

const loadPermissions = async () => {
  const permissions = await getMyPermissions();
  storeOptions.value = (permissions.stores || []).map((item) => ({
    store_id: Number(item.store_id),
    store_name: String(item.store_name || `店铺#${item.store_id}`),
  }));
};

const bootstrapLatestMonth = async () => {
  const data = await listProductPerformance({ pageNo: 1, pageSize: 1, sortBy: "period_month", sortOrder: "desc" });
  if (data.list.length > 0) filters.periodMonth = data.list[0].period_month;
};

const handleAsinSearch = async (q: string) => {
  const keyword = q.trim();
  if (!keyword) {
    asinOptions.value = [];
    return;
  }
  asinSearching.value = true;
  try {
    let options = await searchAsin({ q: keyword, storeId: filters.storeId, limit: 20 });
    if (options.length === 0 && filters.storeId) {
      options = await searchAsin({ q: keyword, limit: 20 });
    }
    asinOptions.value = options;
  } finally {
    asinSearching.value = false;
  }
};

const search = async () => {
  if (!filters.asin.trim()) {
    ElMessage.warning("请先选择或输入 ASIN");
    return;
  }
  loading.value = true;
  errorMessage.value = "";
  try {
    let payload = await getAsinDiagnosis({
      asin: filters.asin.trim(),
      storeId: filters.storeId,
      sku: filters.sku.trim() || undefined,
      keyword: filters.keyword.trim() || undefined,
      periodStart: filters.periodMonth || undefined,
      periodEnd: filters.periodMonth || undefined,
    });
    if (filters.periodMonth && (payload.trends?.length || 0) === 0 && (payload.stores?.length || 0) === 0) {
      payload = await getAsinDiagnosis({
        asin: filters.asin.trim(),
        storeId: filters.storeId,
        sku: filters.sku.trim() || undefined,
        keyword: filters.keyword.trim() || undefined,
      });
    }
    if ((payload.trends?.length || 0) === 0 && (payload.stores?.length || 0) === 0 && filters.storeId) {
      payload = await getAsinDiagnosis({
        asin: filters.asin.trim(),
        sku: filters.sku.trim() || undefined,
        keyword: filters.keyword.trim() || undefined,
      });
    }
    applyDiagnosis(payload);
  } catch (error: any) {
    errorMessage.value = error?.response?.data?.message || "加载 ASIN 诊断失败";
    storeRows.value = [];
    majorItems.value = [];
    trendChart?.clear();
    storePieChart?.clear();
    costPieChart?.clear();
    inventoryPieChart?.clear();
    avgOrderChart?.clear();
    avgPaymentChart?.clear();
    avgInventoryRatioChart?.clear();
    avgAdRateChart?.clear();
  } finally {
    loading.value = false;
  }
};

const resetFilters = () => {
  filters.storeId = undefined;
  filters.asin = "";
  filters.sku = "";
  filters.keyword = "";
  asinOptions.value = [];
  errorMessage.value = "";
  storeRows.value = [];
  majorItems.value = [];
  contributors.value = [];
  drags.value = [];
  diagnosisHeadline.value = "";
  diagnosisHeadlineType.value = "success";
  Object.assign(summary, {
    gmv: null,
    payment: null,
    gross_profit: null,
    profit_rate: null,
    sales_num: null,
    inventory: null,
  });
  Object.assign(skuPnl, {
    profit_sku_count: 0,
    loss_sku_count: 0,
    profit_sku_rate: null,
    loss_sku_rate: null,
  });
  trendChart?.clear();
  storePieChart?.clear();
  costPieChart?.clear();
  inventoryPieChart?.clear();
  avgOrderChart?.clear();
  avgPaymentChart?.clear();
  avgInventoryRatioChart?.clear();
  avgAdRateChart?.clear();
};

const resizeCharts = () => {
  trendChart?.resize();
  storePieChart?.resize();
  costPieChart?.resize();
  inventoryPieChart?.resize();
  avgOrderChart?.resize();
  avgPaymentChart?.resize();
  avgInventoryRatioChart?.resize();
  avgAdRateChart?.resize();
};

onMounted(async () => {
  if (trendChartRef.value) trendChart = echarts.init(trendChartRef.value);
  if (storePieChartRef.value) storePieChart = echarts.init(storePieChartRef.value);
  if (costPieChartRef.value) costPieChart = echarts.init(costPieChartRef.value);
  if (inventoryPieChartRef.value) inventoryPieChart = echarts.init(inventoryPieChartRef.value);
  if (avgOrderChartRef.value) avgOrderChart = echarts.init(avgOrderChartRef.value);
  if (avgPaymentChartRef.value) avgPaymentChart = echarts.init(avgPaymentChartRef.value);
  if (avgInventoryRatioChartRef.value) avgInventoryRatioChart = echarts.init(avgInventoryRatioChartRef.value);
  if (avgAdRateChartRef.value) avgAdRateChart = echarts.init(avgAdRateChartRef.value);
  window.addEventListener("resize", resizeCharts);
  try {
    await loadPermissions();
    await bootstrapLatestMonth();
    const routeAsin = String(route.query.asin || "").trim();
    if (routeAsin) filters.asin = routeAsin;
    const routeStore = Number(route.query.storeId || "");
    if (Number.isFinite(routeStore) && routeStore > 0) filters.storeId = routeStore;
    const routeMonth = String(route.query.periodMonth || "").trim();
    if (routeMonth) filters.periodMonth = routeMonth;
    if (filters.asin) await search();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "初始化失败");
  }
});

onUnmounted(() => {
  window.removeEventListener("resize", resizeCharts);
  trendChart?.dispose();
  storePieChart?.dispose();
  costPieChart?.dispose();
  inventoryPieChart?.dispose();
  avgOrderChart?.dispose();
  avgPaymentChart?.dispose();
  avgInventoryRatioChart?.dispose();
  avgAdRateChart?.dispose();
});
</script>

<style scoped>
.analysis-card :deep(.el-card__body) {
  display: flex;
  flex-direction: column;
  gap: 12px;
  overflow-y: auto;
}

.analysis-filter-form :deep(.el-form-item) {
  margin-bottom: 16px;
  min-height: 40px;
}

.analysis-filter-form {
  padding: 12px 14px 6px;
  border-radius: 14px;
  background: rgba(248, 250, 252, 0.92);
}

.analysis-filter-form :deep(.el-form-item__label) {
  line-height: 40px;
}

.analysis-filter-form :deep(.el-input__wrapper),
.analysis-filter-form :deep(.el-select__wrapper),
.analysis-filter-form :deep(.el-date-editor.el-input__wrapper) {
  min-height: 38px;
}

.diagnosis-page {
  height: calc(100vh - 24px);
}

.diagnosis-highlight {
  border-width: 2px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
}

.summary-grid--compact {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.summary-item :deep(.el-card__body) {
  padding: 12px;
}

.summary-item .k {
  color: #64748b;
  font-size: 12px;
}

.summary-item .v {
  margin-top: 8px;
  font-size: 20px;
  font-weight: 600;
}

.charts-grid {
  display: grid;
  gap: 10px;
}

.two-cols {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.chart-card :deep(.el-card__body) {
  padding: 8px 10px;
}

.diagnosis-result-card {
  min-height: 320px;
}

.diagnosis-result-card :deep(.el-card__body) {
  padding: 8px 10px 12px;
  overflow: auto;
}

.chart-box {
  height: 300px;
  width: 100%;
}

@media (max-width: 1280px) {
  .summary-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .summary-grid--compact {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .two-cols {
    grid-template-columns: 1fr;
  }
}
</style>

<style>
.store-select-popper .el-select-dropdown__wrap,
.asin-select-popper .el-select-dropdown__wrap {
  max-height: 760px !important;
}
</style>
