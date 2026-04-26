<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table analysis-card">
      <div class="module-header">
        <h2>产品利润分析</h2>
        <el-button @click="search">刷新</el-button>
      </div>

      <el-form inline>
        <el-form-item label="月份">
          <el-date-picker v-model="filters.periodMonth" type="month" value-format="YYYY-MM-01" style="width: 150px" />
        </el-form-item>
        <el-form-item label="月份范围">
          <el-date-picker v-model="filters.monthRange" type="monthrange" value-format="YYYY-MM-01" style="width: 280px" />
        </el-form-item>
        <el-form-item label="店铺">
          <el-select v-model="filters.storeId" clearable placeholder="全部店铺" style="width: 220px">
            <el-option v-for="item in storeOptions" :key="item.store_id" :label="item.store_name" :value="item.store_id" />
          </el-select>
        </el-form-item>
        <el-form-item label="ASIN"><el-input v-model="filters.asin" style="width: 160px" /></el-form-item>
        <el-form-item label="SKU"><el-input v-model="filters.sku" style="width: 160px" /></el-form-item>
        <el-form-item label="关键字"><el-input v-model="filters.keyword" style="width: 180px" /></el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <p class="currency-tip">收入侧按原币口径展示；成本/利润侧按 USD 口径展示。</p>
      <el-alert v-if="errorMessage" :title="errorMessage" type="error" show-icon :closable="false" />

      <div class="summary-grid" v-loading="summaryLoading">
        <el-card class="summary-item"><div class="k">GMV</div><div class="v">{{ formatAmount(summary.gmv) }}</div></el-card>
        <el-card class="summary-item"><div class="k">Payment</div><div class="v">{{ formatAmount(summary.payment) }}</div></el-card>
        <el-card class="summary-item"><div class="k">TotalCost (USD)</div><div class="v">{{ formatAmount(summary.total_cost) }}</div></el-card>
        <el-card class="summary-item"><div class="k">GrossProfit (USD)</div><div class="v">{{ formatAmount(summary.gross_profit) }}</div></el-card>
        <el-card class="summary-item"><div class="k">EstimatedGrossProfit (USD)</div><div class="v">{{ formatAmount(summary.estimated_gross_profit) }}</div></el-card>
        <el-card class="summary-item"><div class="k">ProfitRate</div><div class="v">{{ formatRate(summary.profit_rate) }}</div></el-card>
      </div>

      <div class="charts-grid">
        <el-card class="chart-card"><div ref="trendChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="pieChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="barChartRef" class="chart-box" /></el-card>
      </div>

      <div class="table-scroll-wrap">
        <el-table v-loading="tableLoading" :data="rows" table-layout="fixed" :height="'100%'" @sort-change="onSortChange">
          <el-table-column prop="store_id" label="Store" width="130">
            <template #default="{ row }">{{ storeName(row.store_id) }}</template>
          </el-table-column>
          <el-table-column prop="period_month" label="Month" width="120" sortable="custom" />
          <el-table-column prop="asin" label="ASIN" width="160" />
          <el-table-column prop="sku" label="SKU" width="170" />
          <el-table-column prop="gmv" label="GMV" width="130" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.gmv) }}</template>
          </el-table-column>
          <el-table-column prop="payment" label="Payment" width="130" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.payment) }}</template>
          </el-table-column>
          <el-table-column prop="total_cost" label="TotalCost(USD)" width="150" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.total_cost) }}</template>
          </el-table-column>
          <el-table-column prop="gross_profit" label="GrossProfit(USD)" width="150" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.gross_profit) }}</template>
          </el-table-column>
          <el-table-column prop="estimated_gross_profit" label="EstimatedGrossProfit(USD)" width="190" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.estimated_gross_profit) }}</template>
          </el-table-column>
          <el-table-column prop="payment_rate" label="PaymentRate" width="120">
            <template #default="{ row }">{{ formatRate(row.payment_rate) }}</template>
          </el-table-column>
          <el-table-column prop="profit_rate" label="ProfitRate" width="120">
            <template #default="{ row }">{{ formatRate(row.profit_rate) }}</template>
          </el-table-column>
          <el-table-column prop="marketing_rate" label="MarketingRate" width="130">
            <template #default="{ row }">{{ formatRate(row.marketing_rate) }}</template>
          </el-table-column>
        </el-table>
      </div>

      <div v-if="!tableLoading && rows.length === 0" class="empty-wrap">
        <el-empty description="暂无数据" />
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
  </section>
</template>

<script setup lang="ts">
import * as echarts from "echarts";
import { ElMessage } from "element-plus";
import { computed, onMounted, onUnmounted, reactive, ref } from "vue";

import { getMyPermissions } from "@/api/auth";
import {
  getProductProfitBars,
  getProductProfitPies,
  getProductProfitSummary,
  getProductProfitTrends,
  listProductPerformance,
  type ProductPerformanceRow,
  type ProfitSummary,
} from "@/api/query";
import { formatAmount, formatRate } from "@/utils/analysis";

type StoreOption = { store_id: number; store_name: string };

const rows = ref<ProductPerformanceRow[]>([]);
const storeOptions = ref<StoreOption[]>([]);
const errorMessage = ref("");
const tableLoading = ref(false);
const summaryLoading = ref(false);
const summary = reactive<ProfitSummary>({
  gmv: null,
  payment: null,
  total_cost: null,
  gross_profit: null,
  estimated_gross_profit: null,
  payment_rate: null,
  profit_rate: null,
  refund_rate: null,
  marketing_rate: null,
  avg_order_price: null,
  inventory_gmv_ratio: null,
  turnover_months: null,
  disposal_inventory_rate: null,
  rows: "0",
});

const filters = reactive({
  periodMonth: "",
  monthRange: [] as string[],
  storeId: undefined as number | undefined,
  asin: "",
  sku: "",
  keyword: "",
});
const pagination = reactive({ pageNo: 1, pageSize: 20, total: 0 });
const sortState = reactive({ sortBy: "gross_profit", sortOrder: "desc" as "asc" | "desc" });

const trendChartRef = ref<HTMLDivElement | null>(null);
const pieChartRef = ref<HTMLDivElement | null>(null);
const barChartRef = ref<HTMLDivElement | null>(null);
let trendChart: echarts.ECharts | null = null;
let pieChart: echarts.ECharts | null = null;
let barChart: echarts.ECharts | null = null;

const storeNameMap = computed(() => new Map(storeOptions.value.map((item) => [item.store_id, item.store_name])));
const storeName = (storeId: number): string => storeNameMap.value.get(storeId) || `店铺#${storeId}`;

const buildScope = () => {
  const periodStart = filters.monthRange?.[0] || filters.periodMonth || undefined;
  const periodEnd = filters.monthRange?.[1] || filters.periodMonth || undefined;
  return { periodStart, periodEnd };
};

const buildAsinAndSku = () => {
  const asin = filters.asin.trim();
  const sku = filters.sku.trim();
  const keyword = filters.keyword.trim();
  if (!asin && !sku && keyword) return { asin: keyword, sku: undefined as string | undefined };
  return { asin: asin || undefined, sku: sku || undefined };
};

const loadTable = async () => {
  tableLoading.value = true;
  errorMessage.value = "";
  try {
    const scope = buildScope();
    const keys = buildAsinAndSku();
    const data = await listProductPerformance({
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize,
      storeId: filters.storeId,
      periodStart: scope.periodStart,
      periodEnd: scope.periodEnd,
      asin: keys.asin,
      sku: keys.sku,
      sortBy: sortState.sortBy,
      sortOrder: sortState.sortOrder,
    });
    rows.value = data.list;
    pagination.total = data.total;
  } catch (error: any) {
    errorMessage.value = error?.response?.data?.message || "加载产品利润明细失败";
    rows.value = [];
    pagination.total = 0;
  } finally {
    tableLoading.value = false;
  }
};

const loadSummaryAndCharts = async () => {
  summaryLoading.value = true;
  try {
    const scope = buildScope();
    const [summaryResp, trends, pies, bars] = await Promise.all([
      getProductProfitSummary({ storeId: filters.storeId, periodStart: scope.periodStart, periodEnd: scope.periodEnd }),
      getProductProfitTrends({ storeId: filters.storeId, periodStart: scope.periodStart, periodEnd: scope.periodEnd }),
      getProductProfitPies({ storeId: filters.storeId, periodStart: scope.periodStart, periodEnd: scope.periodEnd }),
      getProductProfitBars({ storeId: filters.storeId, periodStart: scope.periodStart, periodEnd: scope.periodEnd, limit: 10 }),
    ]);
    Object.assign(summary, summaryResp);

    trendChart?.setOption({
      title: { text: "利润趋势", left: "center", textStyle: { fontSize: 13 } },
      tooltip: { trigger: "axis" },
      legend: { top: 28 },
      grid: { left: 42, right: 18, top: 60, bottom: 30 },
      xAxis: { type: "category", data: (trends.rows || []).map((item: any) => item.period_month) },
      yAxis: { type: "value" },
      series: [
        { type: "line", smooth: true, name: "GMV", data: (trends.rows || []).map((item: any) => Number(item.gmv || 0)) },
        { type: "line", smooth: true, name: "TotalCost", data: (trends.rows || []).map((item: any) => Number(item.total_cost || 0)) },
        { type: "line", smooth: true, name: "EstimatedGrossProfit", data: (trends.rows || []).map((item: any) => Number(item.estimated_gross_profit || 0)) },
      ],
    });
    pieChart?.setOption({
      title: { text: "利润占比（店铺）", left: "center", textStyle: { fontSize: 13 } },
      tooltip: { trigger: "item" },
      series: [
        {
          type: "pie",
          radius: ["36%", "68%"],
          center: ["50%", "56%"],
          data: (pies.rows || []).map((item: any) => ({ name: item.store_name, value: Number(item.estimated_gross_profit || 0) })),
        },
      ],
    });
    barChart?.setOption({
      title: { text: "Top ASIN 利润", left: "center", textStyle: { fontSize: 13 } },
      tooltip: { trigger: "axis" },
      grid: { left: 52, right: 18, top: 60, bottom: 44 },
      xAxis: { type: "category", data: (bars.rows || []).map((item: any) => item.asin), axisLabel: { rotate: 25 } },
      yAxis: { type: "value" },
      series: [{ type: "bar", data: (bars.rows || []).map((item: any) => Number(item.estimated_gross_profit || 0)), itemStyle: { color: "#60a5fa" } }],
    });
  } catch {
    trendChart?.clear();
    pieChart?.clear();
    barChart?.clear();
  } finally {
    summaryLoading.value = false;
  }
};

const loadPermissions = async () => {
  const payload = await getMyPermissions();
  storeOptions.value = (payload.stores || []).map((item: Record<string, unknown>) => ({
    store_id: Number(item.store_id),
    store_name: String(item.store_name || `店铺#${item.store_id}`),
  }));
};

const bootstrapLatestMonth = async () => {
  const data = await listProductPerformance({ pageNo: 1, pageSize: 1, sortBy: "period_month", sortOrder: "desc" });
  if (data.list.length > 0) filters.periodMonth = data.list[0].period_month;
};

const search = async () => {
  pagination.pageNo = 1;
  await Promise.all([loadTable(), loadSummaryAndCharts()]);
};

const resetFilters = async () => {
  filters.periodMonth = "";
  filters.monthRange = [];
  filters.storeId = undefined;
  filters.asin = "";
  filters.sku = "";
  filters.keyword = "";
  await search();
};

const onSortChange = async (payload: { prop?: string; order?: "ascending" | "descending" | null }) => {
  sortState.sortBy = payload.prop || "estimated_gross_profit";
  sortState.sortOrder = payload.order === "ascending" ? "asc" : "desc";
  await search();
};

const onPageNoChange = async (pageNo: number) => {
  pagination.pageNo = pageNo;
  await loadTable();
};

const onPageSizeChange = async (pageSize: number) => {
  pagination.pageNo = 1;
  pagination.pageSize = pageSize;
  await loadTable();
};

const resizeCharts = () => {
  trendChart?.resize();
  pieChart?.resize();
  barChart?.resize();
};

onMounted(async () => {
  if (trendChartRef.value) trendChart = echarts.init(trendChartRef.value);
  if (pieChartRef.value) pieChart = echarts.init(pieChartRef.value);
  if (barChartRef.value) barChart = echarts.init(barChartRef.value);
  window.addEventListener("resize", resizeCharts);
  try {
    await loadPermissions();
    await bootstrapLatestMonth();
    await search();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "初始化失败");
  }
});

onUnmounted(() => {
  window.removeEventListener("resize", resizeCharts);
  trendChart?.dispose();
  pieChart?.dispose();
  barChart?.dispose();
});
</script>

<style scoped>
.analysis-card :deep(.el-card__body) {
  display: grid;
  grid-template-rows: auto auto auto auto auto 1fr auto;
}

.currency-tip {
  margin: 0;
  color: #64748b;
  font-size: 13px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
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
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.chart-card :deep(.el-card__body) {
  padding: 8px 10px;
}

.chart-box {
  height: 260px;
  width: 100%;
}

@media (max-width: 1280px) {
  .summary-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .charts-grid {
    grid-template-columns: 1fr;
  }
}
</style>
