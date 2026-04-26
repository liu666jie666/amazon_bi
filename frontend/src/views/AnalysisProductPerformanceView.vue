<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table analysis-card">
      <div class="module-header">
        <h2>产品业绩</h2>
        <el-button @click="search">刷新</el-button>
      </div>

      <el-form inline>
        <el-form-item label="月份">
          <el-date-picker v-model="filters.periodMonth" type="month" value-format="YYYY-MM-01" style="width: 150px" />
        </el-form-item>
        <el-form-item label="月份范围">
          <el-date-picker
            v-model="filters.monthRange"
            type="monthrange"
            value-format="YYYY-MM-01"
            start-placeholder="开始月份"
            end-placeholder="结束月份"
            style="width: 280px"
          />
        </el-form-item>
        <el-form-item label="店铺">
          <el-select v-model="filters.storeId" clearable placeholder="全部店铺" style="width: 260px">
            <el-option v-for="item in storeOptions" :key="item.store_id" :value="item.store_id" :label="item.store_name" />
          </el-select>
        </el-form-item>
        <el-form-item label="ASIN">
          <el-input v-model="filters.asin" style="width: 160px" />
        </el-form-item>
        <el-form-item label="SKU">
          <el-input v-model="filters.sku" style="width: 160px" />
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="filters.keyword" placeholder="ASIN/SKU/标题" style="width: 180px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <el-alert v-if="isMixedCurrency" type="warning" show-icon :closable="false" title="当前查询包含多币种，原币金额卡片与图表已隐藏，请按单币种店铺筛选查看。" />
      <el-alert v-if="errorMessage" :title="errorMessage" type="error" show-icon :closable="false" />

      <div class="summary-grid" v-loading="summaryLoading">
        <el-card class="summary-item"><div class="k">GMV</div><div class="v">{{ isMixedCurrency ? "--" : formatAmount(summary.gmv) }}</div></el-card>
        <el-card class="summary-item"><div class="k">Payment</div><div class="v">{{ isMixedCurrency ? "--" : formatAmount(summary.payment) }}</div></el-card>
        <el-card class="summary-item"><div class="k">SalesNum</div><div class="v">{{ formatAmount(summary.sales_num) }}</div></el-card>
        <el-card class="summary-item"><div class="k">MarketingFee</div><div class="v">{{ isMixedCurrency ? "--" : formatAmount(summary.marketing_fee) }}</div></el-card>
        <el-card class="summary-item"><div class="k">Inventory</div><div class="v">{{ formatAmount(summary.inventory) }}</div></el-card>
        <el-card class="summary-item"><div class="k">InventoryDisposal</div><div class="v">{{ formatAmount(summary.inventory_disposal) }}</div></el-card>
      </div>

      <div class="charts-grid">
        <el-card class="chart-card"><div ref="trendChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="pieChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="barChartRef" class="chart-box" /></el-card>
      </div>

      <div class="table-scroll-wrap">
        <el-table v-loading="tableLoading" :data="rows" table-layout="fixed" :height="'100%'" @sort-change="onSortChange">
          <el-table-column prop="store_id" label="Store" width="160">
            <template #default="{ row }">{{ storeName(row.store_id) }}</template>
          </el-table-column>
          <el-table-column prop="period_month" label="Month" width="120" sortable="custom" />
          <el-table-column prop="asin" label="ASIN" width="160" />
          <el-table-column prop="sku" label="SKU" width="180" />
          <el-table-column prop="title" label="Title" min-width="220" />
          <el-table-column prop="sales_num" label="SalesNum" width="120" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.sales_num) }}</template>
          </el-table-column>
          <el-table-column prop="sales_net" label="SalesNet" width="120" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.sales_net) }}</template>
          </el-table-column>
          <el-table-column prop="sales_refund" label="SalesRefund" width="130" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.sales_refund) }}</template>
          </el-table-column>
          <el-table-column prop="gmv" label="GMV" width="130" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.gmv) }}</template>
          </el-table-column>
          <el-table-column prop="payment" label="Payment" width="130" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.payment) }}</template>
          </el-table-column>
          <el-table-column prop="payment_rate" label="PaymentRate" width="120">
            <template #default="{ row }">{{ formatRate(row.payment_rate) }}</template>
          </el-table-column>
          <el-table-column prop="marketing_fee" label="MarketingFee" width="140" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.marketing_fee) }}</template>
          </el-table-column>
          <el-table-column prop="refund_rate" label="RefundRate" width="120">
            <template #default="{ row }">{{ formatRate(row.refund_rate) }}</template>
          </el-table-column>
          <el-table-column prop="avg_order_price" label="AvgOrderPrice" width="140">
            <template #default="{ row }">{{ formatAmount(row.avg_order_price) }}</template>
          </el-table-column>
          <el-table-column prop="inventory" label="Inventory" width="120" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.inventory) }}</template>
          </el-table-column>
          <el-table-column prop="inventory_disposal" label="InventoryDisposal" width="160" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.inventory_disposal) }}</template>
          </el-table-column>
          <el-table-column prop="inventory_gmv_ratio" label="InventoryGmvRatio" width="170">
            <template #default="{ row }">{{ formatRate(row.inventory_gmv_ratio) }}</template>
          </el-table-column>
          <el-table-column prop="turnover_months" label="TurnoverMonths" width="140">
            <template #default="{ row }">{{ formatAmount(row.turnover_months) }}</template>
          </el-table-column>
          <el-table-column prop="disposal_inventory_rate" label="DisposalInventoryRate" width="180">
            <template #default="{ row }">{{ formatRate(row.disposal_inventory_rate) }}</template>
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
import { computed, onMounted, onUnmounted, reactive, ref, watch } from "vue";

import { getMyPermissions } from "@/api/auth";
import { listProductPerformance, type ProductPerformanceRow } from "@/api/query";
import { formatAmount, formatRate, toNumber } from "@/utils/analysis";

type StoreOption = { store_id: number; store_name: string; currency_code: string | null };

const rows = ref<ProductPerformanceRow[]>([]);
const storeOptions = ref<StoreOption[]>([]);
const errorMessage = ref("");
const tableLoading = ref(false);
const summaryLoading = ref(false);
const isMixedCurrency = ref(false);

const filters = reactive({
  periodMonth: "",
  monthRange: [] as string[],
  storeId: undefined as number | undefined,
  asin: "",
  sku: "",
  keyword: "",
});

const pagination = reactive({ pageNo: 1, pageSize: 20, total: 0 });
const sortState = reactive({ sortBy: "gmv", sortOrder: "desc" as "asc" | "desc" });

const summary = reactive({
  gmv: 0,
  payment: 0,
  sales_num: 0,
  marketing_fee: 0,
  inventory: 0,
  inventory_disposal: 0,
});

const trendChartRef = ref<HTMLDivElement | null>(null);
const pieChartRef = ref<HTMLDivElement | null>(null);
const barChartRef = ref<HTMLDivElement | null>(null);
let trendChart: echarts.ECharts | null = null;
let pieChart: echarts.ECharts | null = null;
let barChart: echarts.ECharts | null = null;

const storeNameMap = computed(() => new Map(storeOptions.value.map((item) => [item.store_id, item.store_name])));
const storeCurrencyMap = computed(() => new Map(storeOptions.value.map((item) => [item.store_id, item.currency_code || ""])));
const storeName = (storeId: number): string => storeNameMap.value.get(storeId) || `店铺#${storeId}`;

const buildScope = () => {
  const periodStart = filters.monthRange?.[0] || filters.periodMonth || undefined;
  const periodEnd = filters.monthRange?.[1] || filters.periodMonth || undefined;
  return { periodStart, periodEnd };
};

const buildKeys = () => {
  const asin = filters.asin.trim() || undefined;
  const sku = filters.sku.trim() || undefined;
  const keyword = filters.keyword.trim() || undefined;
  return { asin, sku, keyword };
};

const loadTable = async () => {
  tableLoading.value = true;
  errorMessage.value = "";
  try {
    const scope = buildScope();
    const keys = buildKeys();
    const data = await listProductPerformance({
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize,
      storeId: filters.storeId,
      periodStart: scope.periodStart,
      periodEnd: scope.periodEnd,
      asin: keys.asin,
      sku: keys.sku,
      keyword: keys.keyword,
      sortBy: sortState.sortBy,
      sortOrder: sortState.sortOrder,
    });
    rows.value = data.list;
    pagination.total = data.total;
  } catch (error: any) {
    errorMessage.value = error?.response?.data?.message || "加载产品业绩失败";
    rows.value = [];
    pagination.total = 0;
  } finally {
    tableLoading.value = false;
  }
};

const loadAllRowsForSummary = async (): Promise<ProductPerformanceRow[]> => {
  const scope = buildScope();
  const keys = buildKeys();
  const allRows: ProductPerformanceRow[] = [];
  let pageNo = 1;
  const pageSize = 200;
  let total = 0;
  do {
    const data = await listProductPerformance({
      pageNo,
      pageSize,
      storeId: filters.storeId,
      periodStart: scope.periodStart,
      periodEnd: scope.periodEnd,
      asin: keys.asin,
      sku: keys.sku,
      keyword: keys.keyword,
      sortBy: "period_month",
      sortOrder: "asc",
    });
    total = data.total;
    allRows.push(...data.list);
    pageNo += 1;
  } while (allRows.length < total);
  return allRows;
};

const loadSummaryAndCharts = async () => {
  summaryLoading.value = true;
  try {
    const list = await loadAllRowsForSummary();
    const currencySet = new Set(
      list
        .map((item) => storeCurrencyMap.value.get(item.store_id) || "")
        .filter((item) => item),
    );
    isMixedCurrency.value = currencySet.size > 1;

    summary.sales_num = list.reduce((sum, item) => sum + toNumber(item.sales_num), 0);
    summary.inventory = list.reduce((sum, item) => sum + toNumber(item.inventory), 0);
    summary.inventory_disposal = list.reduce((sum, item) => sum + toNumber(item.inventory_disposal), 0);
    summary.gmv = isMixedCurrency.value ? 0 : list.reduce((sum, item) => sum + toNumber(item.gmv), 0);
    summary.payment = isMixedCurrency.value ? 0 : list.reduce((sum, item) => sum + toNumber(item.payment), 0);
    summary.marketing_fee = isMixedCurrency.value ? 0 : list.reduce((sum, item) => sum + toNumber(item.marketing_fee), 0);

    if (isMixedCurrency.value) {
      trendChart?.clear();
      pieChart?.clear();
      barChart?.clear();
      return;
    }

    const trendMap = new Map<string, { gmv: number; payment: number; sales: number }>();
    const asinGmvMap = new Map<string, number>();
    const skuSalesMap = new Map<string, number>();
    for (const item of list) {
      const month = item.period_month;
      const trend = trendMap.get(month) || { gmv: 0, payment: 0, sales: 0 };
      trend.gmv += toNumber(item.gmv);
      trend.payment += toNumber(item.payment);
      trend.sales += toNumber(item.sales_num);
      trendMap.set(month, trend);

      asinGmvMap.set(item.asin, (asinGmvMap.get(item.asin) || 0) + toNumber(item.gmv));
      skuSalesMap.set(item.sku, (skuSalesMap.get(item.sku) || 0) + toNumber(item.sales_num));
    }

    const trendRows = Array.from(trendMap.entries()).sort((a, b) => a[0].localeCompare(b[0]));
    const pieRows = Array.from(asinGmvMap.entries()).sort((a, b) => b[1] - a[1]).slice(0, 8);
    const barRows = Array.from(skuSalesMap.entries()).sort((a, b) => b[1] - a[1]).slice(0, 10);

    trendChart?.setOption({
      title: { text: "趋势 (GMV/Payment/SalesNum)", left: "center", textStyle: { fontSize: 13 } },
      tooltip: { trigger: "axis" },
      legend: { top: 28 },
      grid: { left: 42, right: 18, top: 60, bottom: 30 },
      xAxis: { type: "category", data: trendRows.map((item) => item[0]) },
      yAxis: { type: "value" },
      series: [
        { type: "line", smooth: true, name: "GMV", data: trendRows.map((item) => Number(item[1].gmv.toFixed(3))) },
        { type: "line", smooth: true, name: "Payment", data: trendRows.map((item) => Number(item[1].payment.toFixed(3))) },
        { type: "line", smooth: true, name: "SalesNum", data: trendRows.map((item) => Number(item[1].sales.toFixed(3))) },
      ],
    });
    pieChart?.setOption({
      title: { text: "ASIN GMV占比 Top8", left: "center", textStyle: { fontSize: 13 } },
      tooltip: { trigger: "item" },
      series: [{ type: "pie", radius: ["36%", "68%"], center: ["50%", "56%"], data: pieRows.map((item) => ({ name: item[0], value: Number(item[1].toFixed(3)) })) }],
    });
    barChart?.setOption({
      title: { text: "Top SKU by SalesNum", left: "center", textStyle: { fontSize: 13 } },
      tooltip: { trigger: "axis" },
      grid: { left: 52, right: 18, top: 60, bottom: 40 },
      xAxis: { type: "category", data: barRows.map((item) => item[0]), axisLabel: { rotate: 25 } },
      yAxis: { type: "value" },
      series: [{ type: "bar", data: barRows.map((item) => Number(item[1].toFixed(3))), itemStyle: { color: "#60a5fa" } }],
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
  storeOptions.value = (payload.stores || []).map((item) => ({
    store_id: Number(item.store_id),
    store_name: String(item.store_name || `店铺#${item.store_id}`),
    currency_code: item.currency_code ? String(item.currency_code) : null,
  }));
};

const bootstrapLatestMonth = async () => {
  const data = await listProductPerformance({
    pageNo: 1,
    pageSize: 1,
    storeId: filters.storeId,
    sortBy: "period_month",
    sortOrder: "desc",
  });
  if (data.list.length > 0) filters.periodMonth = data.list[0].period_month;
  else filters.periodMonth = "";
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
  sortState.sortBy = payload.prop || "gmv";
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

watch(
  () => filters.storeId,
  async () => {
    filters.monthRange = [];
    await bootstrapLatestMonth();
    await search();
  },
);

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
  grid-template-rows: auto auto auto auto 1fr auto;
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
