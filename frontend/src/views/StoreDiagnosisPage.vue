<template>
  <section class="module-page module-page--table diagnosis-page">
    <el-card class="module-card module-card--table analysis-card">
      <div class="module-header">
        <h2>店铺诊断</h2>
        <el-button @click="search">刷新</el-button>
      </div>

      <el-form inline class="analysis-filter-form">
        <el-form-item label="月份">
          <el-date-picker
            v-model="filters.monthRange"
            type="monthrange"
            value-format="YYYY-MM-01"
            start-placeholder="开始月份"
            end-placeholder="结束月份"
            style="width: 300px"
          />
        </el-form-item>
        <el-form-item label="店铺">
          <el-select v-model="filters.storeId" clearable placeholder="请选择店铺" style="width: 280px" popper-class="store-select-popper">
            <el-option v-for="item in storeOptions" :key="item.store_id" :label="item.store_name" :value="item.store_id" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="filters.keyword" placeholder="ASIN/SKU 关键词" style="width: 190px" />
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
      <el-card v-if="diagnosisItems.length > 0" class="chart-card diagnosis-result-card">
        <template #header>店铺诊断结果（规则命中明细）</template>
        <el-table :data="diagnosisItems" table-layout="fixed" size="small" max-height="420">
          <el-table-column prop="item" label="诊断项" min-width="180" />
          <el-table-column prop="current" label="当前值" min-width="140" />
          <el-table-column prop="threshold" label="阈值规则" min-width="140" />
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
        <el-card class="summary-item"><div class="k">Inventory</div><div class="v">{{ formatAmount(summary.inventory) }}</div></el-card>
        <el-card class="summary-item"><div class="k">TurnoverMonths</div><div class="v">{{ formatAmount(summary.turnover_months) }}</div></el-card>
      </div>

      <div class="charts-grid one-col">
        <el-card class="chart-card"><div ref="profitAsinChartRef" class="chart-box" /></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card"><div ref="inventoryAsinChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="turnoverAsinChartRef" class="chart-box" /></el-card>
      </div>
      <div class="charts-grid one-col">
        <el-card class="chart-card"><div ref="asinContributionChartRef" class="chart-box" /></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card"><div ref="marketProfitChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="marketProfitRateChartRef" class="chart-box" /></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card"><div ref="marketPaymentRateChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="marketAdRateChartRef" class="chart-box" /></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card"><div ref="marketDisposalChartRef" class="chart-box" /></el-card>
        <el-card class="chart-card"><div ref="marketInventoryRatioChartRef" class="chart-box" /></el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card">
          <template #header>ASIN（利润排序）</template>
          <el-table :data="topAsins" table-layout="fixed" size="small" max-height="360">
            <el-table-column prop="asin" label="ASIN" min-width="180" />
            <el-table-column prop="sku" label="SKU" min-width="160" />
            <el-table-column prop="gmv" label="GMV" min-width="120">
              <template #default="{ row }">{{ formatAmount(row.gmv) }}</template>
            </el-table-column>
            <el-table-column prop="estimated_gross_profit" label="EstimatedGrossProfit" min-width="180">
              <template #default="{ row }">{{ formatAmount(row.estimated_gross_profit) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
        <el-card class="chart-card">
          <template #header>废弃库存商品</template>
          <el-table :data="disposalAsins" table-layout="fixed" size="small" max-height="360">
            <el-table-column prop="asin" label="ASIN" min-width="180" />
            <el-table-column prop="sku" label="SKU" min-width="160" />
            <el-table-column prop="disposal_qty" label="废弃库存数量" min-width="140">
              <template #default="{ row }">{{ formatAmount(row.disposal_qty) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card">
          <template #header>ASIN（周转率）</template>
          <el-table :data="turnoverRows" table-layout="fixed" size="small" max-height="360">
            <el-table-column prop="asin" label="ASIN" min-width="180" />
            <el-table-column prop="inventory" label="库存数量" min-width="120">
              <template #default="{ row }">{{ formatAmount(row.inventory) }}</template>
            </el-table-column>
            <el-table-column prop="sales_num" label="月销量" min-width="120">
              <template #default="{ row }">{{ formatAmount(row.sales_num) }}</template>
            </el-table-column>
            <el-table-column prop="turnover_months" label="TurnoverMonths" min-width="160">
              <template #default="{ row }">{{ formatAmount(row.turnover_months) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
        <el-card class="chart-card">
          <template #header>仓储利用率</template>
          <el-table :data="storageUtilizationRows" table-layout="fixed" size="small" max-height="360">
            <el-table-column prop="asin" label="ASIN" min-width="180" />
            <el-table-column prop="storage_util_charged_qty" label="低效库存数量" min-width="140">
              <template #default="{ row }">{{ formatAmount(row.storage_util_charged_qty) }}</template>
            </el-table-column>
            <el-table-column prop="storage_util_surcharge_total" label="仓储利用率附加费" min-width="160">
              <template #default="{ row }">{{ formatAmount(row.storage_util_surcharge_total) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </div>

      <div class="charts-grid two-cols">
        <el-card class="chart-card">
          <template #header>超龄库存数量和费用</template>
          <el-table :data="agedInventoryRows" table-layout="fixed" size="small" max-height="360">
            <el-table-column prop="asin" label="ASIN" min-width="180" />
            <el-table-column prop="aged_inv_charged_qty" label="超龄库存数量" min-width="140">
              <template #default="{ row }">{{ formatAmount(row.aged_inv_charged_qty) }}</template>
            </el-table-column>
            <el-table-column prop="aged_inv_surcharge_total" label="超龄库存费" min-width="140">
              <template #default="{ row }">{{ formatAmount(row.aged_inv_surcharge_total) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
        <el-card class="chart-card">
          <template #header>广告利用率</template>
          <el-table :data="adEfficiencyRows" table-layout="fixed" size="small" max-height="360">
            <el-table-column prop="asin" label="ASIN" min-width="180" />
            <el-table-column prop="sponsored_prod_charged_qty" label="广告点击数" min-width="130">
              <template #default="{ row }">{{ formatAmount(row.sponsored_prod_charged_qty) }}</template>
            </el-table-column>
            <el-table-column prop="sales_num" label="销量" min-width="120">
              <template #default="{ row }">{{ formatAmount(row.sales_num) }}</template>
            </el-table-column>
            <el-table-column prop="sales_per_click" label="销量/点击" min-width="120">
              <template #default="{ row }">{{ formatAmount(row.sales_per_click) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </div>

      <el-card class="chart-card">
        <template #header>诊断建议</template>
        <el-empty v-if="diagnosisTips.length === 0" description="暂无异常建议" />
        <el-space v-else direction="vertical" alignment="start" style="width: 100%">
          <el-alert
            v-for="(tip, idx) in diagnosisTips"
            :key="`tip-${idx}`"
            :title="tip"
            type="warning"
            :closable="false"
            show-icon
          />
        </el-space>
      </el-card>

      <div v-if="!loading && topAsins.length === 0" class="empty-wrap">
        <el-empty description="暂无店铺诊断数据" />
      </div>
    </el-card>
  </section>
</template>

<script setup lang="ts">
import * as echarts from "echarts";
import { ElMessage } from "element-plus";
import { onMounted, onUnmounted, reactive, ref } from "vue";
import { useRoute } from "vue-router";

import { getMyPermissions } from "@/api/auth";
import { getStoreDiagnosis, listStorePerformance, type StoreDiagnosisPayload } from "@/api/query";
import { formatAmount, formatRate, toNumber } from "@/utils/analysis";

type StoreOption = { store_id: number; store_name: string };
type Row = Record<string, string | null>;

const route = useRoute();
const loading = ref(false);
const errorMessage = ref("");
const storeOptions = ref<StoreOption[]>([]);
const topAsins = ref<Row[]>([]);
const disposalAsins = ref<Row[]>([]);
const turnoverRows = ref<Row[]>([]);
const agedInventoryRows = ref<Row[]>([]);
const storageUtilizationRows = ref<Row[]>([]);
const adEfficiencyRows = ref<Row[]>([]);
const diagnosisTips = ref<string[]>([]);
const diagnosisItems = ref<Array<{ item: string; current: string; threshold: string; severity: string }>>([]);
const diagnosisHeadline = ref("");
const diagnosisHeadlineType = ref<"success" | "warning" | "error">("success");
const summary = reactive({
  gmv: null as string | null,
  payment: null as string | null,
  gross_profit: null as string | null,
  profit_rate: null as string | null,
  inventory: null as string | null,
  turnover_months: null as string | null,
});

const filters = reactive({
  monthRange: [] as string[],
  storeId: undefined as number | undefined,
  keyword: "",
});

const profitAsinChartRef = ref<HTMLDivElement | null>(null);
const inventoryAsinChartRef = ref<HTMLDivElement | null>(null);
const turnoverAsinChartRef = ref<HTMLDivElement | null>(null);
const marketProfitChartRef = ref<HTMLDivElement | null>(null);
const marketProfitRateChartRef = ref<HTMLDivElement | null>(null);
const marketPaymentRateChartRef = ref<HTMLDivElement | null>(null);
const marketAdRateChartRef = ref<HTMLDivElement | null>(null);
const marketDisposalChartRef = ref<HTMLDivElement | null>(null);
const marketInventoryRatioChartRef = ref<HTMLDivElement | null>(null);
const asinContributionChartRef = ref<HTMLDivElement | null>(null);

let profitAsinChart: echarts.ECharts | null = null;
let inventoryAsinChart: echarts.ECharts | null = null;
let turnoverAsinChart: echarts.ECharts | null = null;
let marketProfitChart: echarts.ECharts | null = null;
let marketProfitRateChart: echarts.ECharts | null = null;
let marketPaymentRateChart: echarts.ECharts | null = null;
let marketAdRateChart: echarts.ECharts | null = null;
let marketDisposalChart: echarts.ECharts | null = null;
let marketInventoryRatioChart: echarts.ECharts | null = null;
let asinContributionChart: echarts.ECharts | null = null;

const setMarketChart = (
  chart: echarts.ECharts | null,
  title: string,
  metric: string,
  payload: { rows: Row[]; avg_line: string | null } | undefined,
  isRate = false,
) => {
  if (!chart) return;
  const rows = payload?.rows || [];
  const avgLine = payload?.avg_line || null;
  chart.setOption({
    title: { text: title, left: "center", textStyle: { fontSize: 13 } },
    tooltip: { trigger: "axis" },
    grid: { left: 52, right: 24, top: 62, bottom: 58 },
    xAxis: {
      type: "category",
      data: rows.map((item) => String(item.store_name || "-")),
      axisLabel: { rotate: 25 },
    },
    yAxis: { type: "value" },
    series: [
      {
        type: "bar",
        data: rows.map((item) => toNumber(item[metric])),
        markLine: avgLine
          ? {
              symbol: "none",
              lineStyle: { type: "dashed", color: "#ef4444" },
              label: {
                formatter: isRate ? `平均值: ${formatRate(avgLine)}` : `平均值: ${formatAmount(avgLine)}`,
              },
              data: [{ yAxis: toNumber(avgLine) }],
            }
          : undefined,
      },
    ],
  });
};

const applyDiagnosis = (payload: StoreDiagnosisPayload) => {
  summary.gmv = payload.summary?.gmv ?? null;
  summary.payment = payload.summary?.payment ?? null;
  summary.gross_profit = payload.summary?.gross_profit ?? null;
  summary.profit_rate = payload.summary?.profit_rate ?? null;
  summary.inventory = payload.summary?.inventory ?? null;
  summary.turnover_months = payload.summary?.turnover_months ?? null;

  topAsins.value = payload.top_asins || [];
  disposalAsins.value = (payload.disposal_inventory_asins || []) as Row[];
  turnoverRows.value = ((payload.asin_turnover_bars || []) as Row[]).filter((item) => toNumber(item.inventory) > 20);
  agedInventoryRows.value = (payload.aged_inventory_asins || []) as Row[];
  storageUtilizationRows.value = (payload.storage_utilization_asins || []) as Row[];
  adEfficiencyRows.value = (payload.ad_efficiency_asins || []) as Row[];
  diagnosisTips.value = payload.diagnosis_tips || [];
  diagnosisItems.value = payload.diagnosis_items || [];
  if (diagnosisTips.value.length === 0) {
    diagnosisHeadline.value = "店铺诊断结果：整体健康，未发现明显风险。";
    diagnosisHeadlineType.value = "success";
  } else {
    const hasCritical = diagnosisTips.value.some((item) => /亏损|异常|过低|过多|风险/.test(item));
    diagnosisHeadline.value = `店铺诊断结果：发现 ${diagnosisTips.value.length} 项风险，请优先处理“诊断建议”中的异常项。`;
    diagnosisHeadlineType.value = hasCritical ? "error" : "warning";
  }

  profitAsinChart?.setOption({
    title: { text: "ASIN（利润排序）", left: "center", textStyle: { fontSize: 13 } },
    tooltip: { trigger: "axis" },
    grid: { left: 52, right: 18, top: 60, bottom: 44 },
    xAxis: { type: "category", data: topAsins.value.map((item) => String(item.asin || "-")), axisLabel: { rotate: 25 } },
    yAxis: { type: "value" },
    series: [
      { type: "bar", data: topAsins.value.map((item) => toNumber(item.estimated_gross_profit as string | null)), itemStyle: { color: "#60a5fa" } },
    ],
  });

  const invRows = (payload.asin_inventory_bars || []) as Row[];
  inventoryAsinChart?.setOption({
    title: { text: "ASIN（库存排序）", left: "center", textStyle: { fontSize: 13 } },
    tooltip: { trigger: "axis" },
    grid: { left: 52, right: 18, top: 60, bottom: 44 },
    xAxis: { type: "category", data: invRows.map((item) => String(item.asin || "-")), axisLabel: { rotate: 25 } },
    yAxis: { type: "value" },
    series: [{ type: "bar", data: invRows.map((item) => toNumber(item.inventory)) }],
  });

  const turnRows = ((payload.asin_turnover_bars || []) as Row[]).filter((item) => toNumber(item.inventory) > 20);
  turnoverAsinChart?.setOption({
    title: { text: "ASIN（周转率）", left: "center", textStyle: { fontSize: 13 } },
    tooltip: { trigger: "axis" },
    grid: { left: 52, right: 18, top: 60, bottom: 44 },
    xAxis: { type: "category", data: turnRows.map((item) => String(item.asin || "-")), axisLabel: { rotate: 25 } },
    yAxis: { type: "value" },
    series: [{ type: "bar", data: turnRows.map((item) => toNumber(item.turnover_months)) }],
  });
  setMarketChart(
    asinContributionChart,
    "ASIN贡献率 (GMV/Inventory)",
    "contribution_rate",
    payload.asin_contribution_bars,
    true,
  );

  setMarketChart(marketProfitChart, "同市场同月利润", "estimated_gross_profit", payload.market_profit, false);
  setMarketChart(marketProfitRateChart, "同市场同月利润率", "profit_rate", payload.market_profit_rate, true);
  setMarketChart(marketPaymentRateChart, "同市场同月回款率", "payment_rate", payload.market_payment_rate, true);
  setMarketChart(marketAdRateChart, "同市场同月 AdGmvRate", "ad_gmv_rate", payload.market_ad_gmv_rate, true);
  setMarketChart(marketDisposalChart, "同市场同月废弃库存数量", "disposal_qty", payload.market_disposal_qty, false);
  setMarketChart(marketInventoryRatioChart, "同市场同月 InventoryGmvRatio", "inventory_gmv_ratio", payload.market_inventory_gmv_ratio, true);
};

const loadPermissions = async () => {
  const permissions = await getMyPermissions();
  storeOptions.value = (permissions.stores || []).map((item) => ({
    store_id: Number(item.store_id),
    store_name: String(item.store_name || `店铺#${item.store_id}`),
  }));
};

const bootstrapLatestMonth = async () => {
  const data = await listStorePerformance({ pageNo: 1, pageSize: 1, sortBy: "period_month", sortOrder: "desc" });
  if (data.list.length > 0) {
    const month = data.list[0].period_month;
    filters.monthRange = [month, month];
  }
};

const search = async () => {
  if (!filters.storeId) {
    ElMessage.warning("请先选择店铺");
    return;
  }
  loading.value = true;
  errorMessage.value = "";
  try {
    let payload = await getStoreDiagnosis({
      storeId: filters.storeId,
      keyword: filters.keyword.trim() || undefined,
      periodStart: filters.monthRange?.[0],
      periodEnd: filters.monthRange?.[1],
      topN: 20,
    });
    if (filters.monthRange?.[0] && filters.monthRange?.[1] && (payload.top_asins?.length || 0) === 0) {
      payload = await getStoreDiagnosis({
        storeId: filters.storeId,
        keyword: filters.keyword.trim() || undefined,
        topN: 20,
      });
    }
    applyDiagnosis(payload);
  } catch (error: any) {
    errorMessage.value = error?.response?.data?.message || "加载店铺诊断失败";
    topAsins.value = [];
    profitAsinChart?.clear();
  } finally {
    loading.value = false;
  }
};

const resetFilters = () => {
  filters.storeId = undefined;
  filters.keyword = "";
  topAsins.value = [];
  disposalAsins.value = [];
  turnoverRows.value = [];
  agedInventoryRows.value = [];
  storageUtilizationRows.value = [];
  adEfficiencyRows.value = [];
  diagnosisTips.value = [];
  diagnosisItems.value = [];
  diagnosisHeadline.value = "";
  diagnosisHeadlineType.value = "success";
  Object.assign(summary, { gmv: null, payment: null, gross_profit: null, profit_rate: null, inventory: null, turnover_months: null });
  profitAsinChart?.clear();
  inventoryAsinChart?.clear();
  turnoverAsinChart?.clear();
  marketProfitChart?.clear();
  marketProfitRateChart?.clear();
  marketPaymentRateChart?.clear();
  marketAdRateChart?.clear();
  marketDisposalChart?.clear();
  marketInventoryRatioChart?.clear();
  asinContributionChart?.clear();
};

const resizeCharts = () => {
  profitAsinChart?.resize();
  inventoryAsinChart?.resize();
  turnoverAsinChart?.resize();
  marketProfitChart?.resize();
  marketProfitRateChart?.resize();
  marketPaymentRateChart?.resize();
  marketAdRateChart?.resize();
  marketDisposalChart?.resize();
  marketInventoryRatioChart?.resize();
  asinContributionChart?.resize();
};

onMounted(async () => {
  if (profitAsinChartRef.value) profitAsinChart = echarts.init(profitAsinChartRef.value);
  if (inventoryAsinChartRef.value) inventoryAsinChart = echarts.init(inventoryAsinChartRef.value);
  if (turnoverAsinChartRef.value) turnoverAsinChart = echarts.init(turnoverAsinChartRef.value);
  if (marketProfitChartRef.value) marketProfitChart = echarts.init(marketProfitChartRef.value);
  if (marketProfitRateChartRef.value) marketProfitRateChart = echarts.init(marketProfitRateChartRef.value);
  if (marketPaymentRateChartRef.value) marketPaymentRateChart = echarts.init(marketPaymentRateChartRef.value);
  if (marketAdRateChartRef.value) marketAdRateChart = echarts.init(marketAdRateChartRef.value);
  if (marketDisposalChartRef.value) marketDisposalChart = echarts.init(marketDisposalChartRef.value);
  if (marketInventoryRatioChartRef.value) marketInventoryRatioChart = echarts.init(marketInventoryRatioChartRef.value);
  if (asinContributionChartRef.value) asinContributionChart = echarts.init(asinContributionChartRef.value);

  window.addEventListener("resize", resizeCharts);
  try {
    await loadPermissions();
    await bootstrapLatestMonth();
    const routeStore = Number(route.query.storeId || "");
    if (Number.isFinite(routeStore) && routeStore > 0) filters.storeId = routeStore;
    const routeMonth = String(route.query.periodMonth || "").trim();
    if (routeMonth) filters.monthRange = [routeMonth, routeMonth];
    if (filters.storeId) await search();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "初始化失败");
  }
});

onUnmounted(() => {
  window.removeEventListener("resize", resizeCharts);
  profitAsinChart?.dispose();
  inventoryAsinChart?.dispose();
  turnoverAsinChart?.dispose();
  marketProfitChart?.dispose();
  marketProfitRateChart?.dispose();
  marketPaymentRateChart?.dispose();
  marketAdRateChart?.dispose();
  marketDisposalChart?.dispose();
  marketInventoryRatioChart?.dispose();
  asinContributionChart?.dispose();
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

.one-col {
  grid-template-columns: minmax(0, 1fr);
}

.two-cols {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.chart-card :deep(.el-card__body) {
  padding: 8px 10px;
}

.diagnosis-result-card {
  min-height: 360px;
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

  .two-cols {
    grid-template-columns: 1fr;
  }
}
</style>

<style>
.store-select-popper .el-select-dropdown__wrap {
  max-height: 760px !important;
}
</style>
