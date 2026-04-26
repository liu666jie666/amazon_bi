<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table analysis-card">
      <div class="module-header">
        <h2>个人绩效</h2>
        <el-button @click="search">刷新</el-button>
      </div>

      <el-form inline>
        <el-form-item label="月份">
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
          <el-select v-model="filters.storeId" clearable placeholder="全部可见店铺" style="width: 260px">
            <el-option v-for="item in storeOptions" :key="item.store_id" :label="item.store_name" :value="item.store_id" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="filters.keyword" placeholder="用户名关键词" style="width: 180px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <el-alert v-if="errorMessage" :title="errorMessage" type="error" show-icon :closable="false" />
      <el-alert type="info" show-icon :closable="false" title="当前排名最多返回 100 条（后端 limit 限制）" />

      <div class="summary-grid" v-loading="loading">
        <el-card class="summary-item"><div class="k">我的GMV</div><div class="v">{{ formatAmount(mySummary.gmv) }}</div></el-card>
        <el-card class="summary-item"><div class="k">我的Payment</div><div class="v">{{ formatAmount(mySummary.payment) }}</div></el-card>
        <el-card class="summary-item"><div class="k">我的GrossProfit</div><div class="v">{{ formatAmount(mySummary.estimated_gross_profit) }}</div></el-card>
        <el-card class="summary-item"><div class="k">我的ProfitRate</div><div class="v">{{ formatRate(mySummary.profit_rate) }}</div></el-card>
        <el-card class="summary-item"><div class="k">当前排名</div><div class="v">{{ myRankDisplay }}</div></el-card>
        <el-card class="summary-item"><div class="k">改善状态</div><div class="v">{{ improvementStatus || "--" }}</div></el-card>
      </div>

      <el-card class="trend-card">
        <template #header>月度趋势</template>
        <div ref="trendChartRef" class="chart-box" />
      </el-card>

      <div class="table-scroll-wrap">
        <el-table
          v-loading="loading"
          :data="pageRows"
          table-layout="fixed"
          :height="'100%'"
          :row-class-name="rowClassName"
          @sort-change="onSortChange"
        >
          <el-table-column prop="rank" label="排名" width="90" sortable="custom" />
          <el-table-column prop="username" label="用户名" width="180" />
          <el-table-column prop="task_count" label="批次数" width="110" sortable="custom" />
          <el-table-column prop="store_count" label="店铺数" width="110" sortable="custom" />
          <el-table-column prop="gmv" label="GMV" width="150" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.gmv) }}</template>
          </el-table-column>
          <el-table-column prop="payment" label="Payment" width="150" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.payment) }}</template>
          </el-table-column>
          <el-table-column prop="estimated_gross_profit" label="GrossProfit" width="150" sortable="custom">
            <template #default="{ row }">{{ formatAmount(row.estimated_gross_profit) }}</template>
          </el-table-column>
          <el-table-column prop="profit_rate" label="ProfitRate" width="130" sortable="custom">
            <template #default="{ row }">{{ formatRate(row.profit_rate) }}</template>
          </el-table-column>
        </el-table>
      </div>

      <div v-if="!loading && pageRows.length === 0" class="empty-wrap">
        <el-empty description="暂无绩效数据" />
      </div>

      <div class="table-footer">
        <el-pagination
          background
          layout="total, prev, pager, next, sizes"
          :total="filteredRows.length"
          :current-page="pagination.pageNo"
          :page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50]"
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
import { getPersonalPerformanceRank, listStorePerformance, type PersonalPerformanceRankPayload } from "@/api/query";
import { formatAmount, formatRate } from "@/utils/analysis";

type StoreOption = { store_id: number; store_name: string };
type RankRow = PersonalPerformanceRankPayload["ranking"][number];

const loading = ref(false);
const errorMessage = ref("");
const currentUserId = ref<number | null>(null);
const myRank = ref<number | null>(null);
const rows = ref<RankRow[]>([]);
const storeOptions = ref<StoreOption[]>([]);
const monthlyTrends = ref<NonNullable<PersonalPerformanceRankPayload["monthly_trends"]>>([]);
const improvementStatus = ref("");

const filters = reactive({
  monthRange: [] as string[],
  storeId: undefined as number | undefined,
  keyword: "",
});

const pagination = reactive({ pageNo: 1, pageSize: 10 });
const sortState = reactive({ sortBy: "rank", sortOrder: "asc" as "asc" | "desc" });

const trendChartRef = ref<HTMLDivElement | null>(null);
let trendChart: echarts.ECharts | null = null;

const filteredRows = computed(() => {
  const keyword = filters.keyword.trim().toLowerCase();
  let list = rows.value;
  if (keyword) {
    list = list.filter((item) => item.username.toLowerCase().includes(keyword));
  }
  return [...list].sort((a, b) => {
    const dir = sortState.sortOrder === "desc" ? -1 : 1;
    const av = a[sortState.sortBy as keyof RankRow];
    const bv = b[sortState.sortBy as keyof RankRow];
    if (av === bv) return 0;
    if (typeof av === "string" || typeof bv === "string") return String(av).localeCompare(String(bv)) * dir;
    return ((Number(av) || 0) - (Number(bv) || 0)) * dir;
  });
});

const pageRows = computed(() => {
  const start = (pagination.pageNo - 1) * pagination.pageSize;
  return filteredRows.value.slice(start, start + pagination.pageSize);
});

const mySummary = computed(() => {
  const row = rows.value.find((item) => item.user_id === currentUserId.value);
  return {
    gmv: row?.gmv ?? null,
    payment: row?.payment ?? null,
    estimated_gross_profit: row?.estimated_gross_profit ?? null,
    profit_rate: row?.profit_rate ?? null,
  };
});

const myRankDisplay = computed(() => (myRank.value ? `#${myRank.value}` : "--"));

const renderTrend = () => {
  if (!trendChart) return;
  trendChart.setOption({
    tooltip: { trigger: "axis" },
    legend: { top: 8 },
    grid: { left: 42, right: 18, top: 42, bottom: 28 },
    xAxis: { type: "category", data: monthlyTrends.value.map((item) => item.period_month || "") },
    yAxis: { type: "value" },
    series: [
      { type: "line", smooth: true, name: "GMV", data: monthlyTrends.value.map((item) => Number(item.gmv || 0)) },
      { type: "line", smooth: true, name: "Payment", data: monthlyTrends.value.map((item) => Number(item.payment || 0)) },
      {
        type: "line",
        smooth: true,
        name: "EstimatedGrossProfit",
        data: monthlyTrends.value.map((item) => Number(item.estimated_gross_profit || 0)),
      },
      { type: "line", smooth: true, name: "ProfitRate", data: monthlyTrends.value.map((item) => Number(item.profit_rate || 0)) },
    ],
  });
};

const resizeTrend = () => {
  trendChart?.resize();
};

const loadPermissions = async () => {
  const permissions = await getMyPermissions();
  currentUserId.value = permissions.user?.id || null;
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
  loading.value = true;
  errorMessage.value = "";
  try {
    const payload = await getPersonalPerformanceRank({
      storeId: filters.storeId,
      periodStart: filters.monthRange?.[0],
      periodEnd: filters.monthRange?.[1],
      limit: 100,
    });
    myRank.value = payload.my_rank;
    rows.value = payload.ranking || [];
    monthlyTrends.value = payload.monthly_trends || [];
    improvementStatus.value = payload.improvement_status || "";
    pagination.pageNo = 1;
    renderTrend();
  } catch (error: any) {
    errorMessage.value = error?.response?.data?.message || "加载个人绩效失败";
    rows.value = [];
    monthlyTrends.value = [];
    improvementStatus.value = "";
    trendChart?.clear();
  } finally {
    loading.value = false;
  }
};

const resetFilters = async () => {
  filters.storeId = undefined;
  filters.keyword = "";
  await search();
};

const onSortChange = (payload: { prop?: string; order?: "ascending" | "descending" | null }) => {
  sortState.sortBy = payload.prop || "rank";
  sortState.sortOrder = payload.order === "descending" ? "desc" : "asc";
};

const onPageNoChange = (pageNo: number) => {
  pagination.pageNo = pageNo;
};

const onPageSizeChange = (pageSize: number) => {
  pagination.pageNo = 1;
  pagination.pageSize = pageSize;
};

const rowClassName = ({ row }: { row: RankRow }) => (row.user_id === currentUserId.value ? "current-user-row" : "");

onMounted(async () => {
  try {
    if (trendChartRef.value) trendChart = echarts.init(trendChartRef.value);
    window.addEventListener("resize", resizeTrend);
    await loadPermissions();
    await bootstrapLatestMonth();
    await search();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "初始化失败");
  }
});

onUnmounted(() => {
  window.removeEventListener("resize", resizeTrend);
  trendChart?.dispose();
});
</script>

<style scoped>
.analysis-card :deep(.el-card__body) {
  display: grid;
  grid-template-rows: auto auto auto auto auto 1fr auto;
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

.trend-card :deep(.el-card__body) {
  padding: 8px 12px;
}

.chart-box {
  width: 100%;
  height: 260px;
}

:deep(.current-user-row) {
  background: #fef3c7;
}

@media (max-width: 1280px) {
  .summary-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
</style>
