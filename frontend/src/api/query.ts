import http from "@/api/http";

export interface QueryPage<T> {
  list: T[];
  total: number;
  pageNo: number;
  pageSize: number;
}

export interface QueryChartPayload<T = Record<string, unknown>> {
  chartType: string;
  dimensions: string[];
  metrics: string[];
  rows: T[];
}

export interface ProductPerformanceRow {
  id: number;
  batch_id: number;
  store_id: number;
  period_month: string;
  asin: string;
  sku: string;
  title: string | null;
  gmv: string | null;
  payment: string | null;
  total_cost: string | null;
  gross_profit: string | null;
  estimated_gross_profit: string | null;
  sales_num: string | null;
  sales_net: string | null;
  sales_refund: string | null;
  marketing_fee: string | null;
  inventory: string | null;
  inventory_disposal: string | null;
  payment_rate: string | null;
  profit_rate: string | null;
  refund_rate: string | null;
  marketing_rate: string | null;
  avg_order_price: string | null;
  inventory_gmv_ratio: string | null;
  turnover_months: string | null;
  disposal_inventory_rate: string | null;
}

export interface StorePerformanceRow {
  id: number;
  batch_id: number;
  store_id: number;
  period_month: string;
  gmv: string | null;
  payment: string | null;
  total_cost: string | null;
  gross_profit: string | null;
  estimated_gross_profit: string | null;
  sales_num: string | null;
  inventory: string | null;
  inventory_disposal: string | null;
  payment_rate: string | null;
  profit_rate: string | null;
  refund_rate: string | null;
  marketing_rate: string | null;
  avg_order_price: string | null;
  inventory_gmv_ratio: string | null;
  turnover_months: string | null;
  disposal_inventory_rate: string | null;
}

export interface ProfitSummary {
  gmv: string | null;
  payment: string | null;
  sales_num?: string | null;
  inventory?: string | null;
  total_cost: string | null;
  gross_profit: string | null;
  estimated_gross_profit: string | null;
  payment_rate: string | null;
  profit_rate: string | null;
  refund_rate: string | null;
  marketing_rate: string | null;
  avg_order_price: string | null;
  inventory_gmv_ratio: string | null;
  turnover_months: string | null;
  disposal_inventory_rate: string | null;
  rows: string;
}

export interface AsinSearchItem {
  asin: string;
  latest_period_month: string | null;
}

export interface AsinDiagnosisPayload {
  asin: string;
  summary: ProfitSummary;
  trends: Array<Record<string, string | null>>;
  stores: Array<Record<string, string | null>>;
  sku_pnl?: {
    profit_sku_count: number;
    loss_sku_count: number;
    profit_sku_rate: string | null;
    loss_sku_rate: string | null;
  };
  top_contributors?: Array<Record<string, string | null>>;
  top_drags?: Array<Record<string, string | null>>;
  cost_composition?: Record<string, string | null>;
  cost_platforms_pie?: {
    total: string | null;
    rows: Array<{
      name: string;
      value: string | null;
      ratio: string | null;
    }>;
  };
  inventory_composition_pie?: {
    total: string | null;
    rows: Array<{
      name: string;
      value: string | null;
      ratio: string | null;
    }>;
  };
  diagnosis_tips?: string[];
  major_items?: Array<{
    item: string;
    value: string | null;
  }>;
  avg_order_price_market?: {
    marketplace: string | null;
    period_month: string | null;
    spec_id: number | null;
    rows: Array<{
      store_id: string;
      store_name: string;
      value: string | null;
    }>;
    avg_line: string | null;
  };
  avg_payment_per_sales_market?: {
    marketplace: string | null;
    period_month: string | null;
    spec_id: number | null;
    rows: Array<{
      store_id: string;
      store_name: string;
      value: string | null;
    }>;
    avg_line: string | null;
  };
  avg_inventory_gmv_ratio_market?: {
    marketplace: string | null;
    period_month: string | null;
    spec_id: number | null;
    rows: Array<{
      store_id: string;
      store_name: string;
      value: string | null;
    }>;
    avg_line: string | null;
  };
  avg_ad_gmv_rate_market?: {
    marketplace: string | null;
    period_month: string | null;
    spec_id: number | null;
    rows: Array<{
      store_id: string;
      store_name: string;
      value: string | null;
    }>;
    avg_line: string | null;
  };
}

export interface StoreDiagnosisPayload {
  store_id: number;
  store_name: string;
  summary: ProfitSummary;
  top_asins: Array<Record<string, string | null>>;
  top_contributors?: Array<Record<string, string | null>>;
  top_drags?: Array<Record<string, string | null>>;
  gmv_composition?: Record<string, string | null>;
  platform_cost_breakdown?: Record<string, string | null>;
  market_avg_rates?: Record<string, string | null>;
  inventory_risk_status?: string;
  asin_inventory_bars?: Array<Record<string, string | null>>;
  asin_turnover_bars?: Array<Record<string, string | null>>;
  disposal_inventory_asins?: Array<Record<string, string | null>>;
  asin_contribution_bars?: {
    rows: Array<Record<string, string | null>>;
    avg_line: string | null;
  };
  market_profit?: {
    rows: Array<Record<string, string | null>>;
    avg_line: string | null;
  };
  market_profit_rate?: {
    rows: Array<Record<string, string | null>>;
    avg_line: string | null;
  };
  market_payment_rate?: {
    rows: Array<Record<string, string | null>>;
    avg_line: string | null;
  };
  market_ad_gmv_rate?: {
    rows: Array<Record<string, string | null>>;
    avg_line: string | null;
  };
  market_disposal_qty?: {
    rows: Array<Record<string, string | null>>;
    avg_line: string | null;
  };
  market_inventory_gmv_ratio?: {
    rows: Array<Record<string, string | null>>;
    avg_line: string | null;
  };
  aged_inventory_asins?: Array<{
    asin: string;
    aged_inv_charged_qty: string | null;
    aged_inv_surcharge_total: string | null;
  }>;
  storage_utilization_asins?: Array<{
    asin: string;
    storage_util_charged_qty: string | null;
    storage_util_surcharge_total: string | null;
  }>;
  ad_efficiency_asins?: Array<{
    asin: string;
    sponsored_prod_charged_qty: string | null;
    sales_num: string | null;
    sales_per_click: string | null;
  }>;
  diagnosis_items?: Array<{
    item: string;
    current: string;
    threshold: string;
    severity: string;
  }>;
  diagnosis_tips?: string[];
  marketplace?: string | null;
  period_month?: string | null;
}

export interface PersonalPerformanceRankPayload {
  ranking: Array<{
    rank: number;
    user_id: number;
    username: string;
    task_count: number;
    store_count: number;
    gmv: string | null;
    payment: string | null;
    estimated_gross_profit: string | null;
    profit_rate: string | null;
  }>;
  my_rank: number | null;
  monthly_trends?: Array<{
    period_month: string;
    gmv: string | null;
    payment: string | null;
    estimated_gross_profit: string | null;
    profit_rate: string | null;
  }>;
  improvement_status?: string;
}

export interface QueryCommonParams {
  storeId?: number;
  periodStart?: string;
  periodEnd?: string;
}

export interface ProductPerformanceParams extends QueryCommonParams {
  asin?: string;
  sku?: string;
  keyword?: string;
  sortBy?: string;
  sortOrder?: "asc" | "desc";
  includeInactive?: boolean;
  pageNo: number;
  pageSize: number;
}

export interface StorePerformanceParams extends QueryCommonParams {
  keyword?: string;
  sortBy?: string;
  sortOrder?: "asc" | "desc";
  includeInactive?: boolean;
  pageNo: number;
  pageSize: number;
}

export const listProductPerformance = async (params: ProductPerformanceParams): Promise<QueryPage<ProductPerformanceRow>> => {
  const response = await http.get("/api/v1/query/product-performance", { params });
  return response.data?.data;
};

export const listStorePerformance = async (params: StorePerformanceParams): Promise<QueryPage<StorePerformanceRow>> => {
  const response = await http.get("/api/v1/query/store-performance", { params });
  return response.data?.data;
};

export const getProductProfitSummary = async (params: QueryCommonParams): Promise<ProfitSummary> => {
  const response = await http.get("/api/v1/query/product-profit/summary", { params });
  return response.data?.data;
};

export const getStoreProfitSummary = async (params: QueryCommonParams): Promise<ProfitSummary> => {
  const response = await http.get("/api/v1/query/store-profit/summary", { params });
  return response.data?.data;
};

export const getProductProfitTrends = async (params: QueryCommonParams): Promise<QueryChartPayload> => {
  const response = await http.get("/api/v1/query/product-profit/trends", { params });
  return response.data?.data;
};

export const getProductProfitPies = async (params: QueryCommonParams): Promise<QueryChartPayload> => {
  const response = await http.get("/api/v1/query/product-profit/pies", { params });
  return response.data?.data;
};

export const getProductProfitBars = async (
  params: QueryCommonParams & { limit?: number },
): Promise<QueryChartPayload> => {
  const response = await http.get("/api/v1/query/product-profit/bars", { params });
  return response.data?.data;
};

export const getStoreProfitTrends = async (params: QueryCommonParams): Promise<QueryChartPayload> => {
  const response = await http.get("/api/v1/query/store-profit/trends", { params });
  return response.data?.data;
};

export const getStoreProfitPies = async (params: QueryCommonParams): Promise<QueryChartPayload> => {
  const response = await http.get("/api/v1/query/store-profit/pies", { params });
  return response.data?.data;
};

export const getStoreProfitBars = async (
  params: QueryCommonParams & { limit?: number },
): Promise<QueryChartPayload> => {
  const response = await http.get("/api/v1/query/store-profit/bars", { params });
  return response.data?.data;
};

export const searchAsin = async (params: {
  q: string;
  storeId?: number;
  limit?: number;
}): Promise<AsinSearchItem[]> => {
  const response = await http.get("/api/v1/query/asin/search", { params });
  return response.data?.data?.list || [];
};

export const getAsinDiagnosis = async (params: {
  asin: string;
  storeId?: number;
  sku?: string;
  keyword?: string;
  periodStart?: string;
  periodEnd?: string;
}): Promise<AsinDiagnosisPayload> => {
  const response = await http.get("/api/v1/query/asin-diagnosis", { params });
  return response.data?.data;
};

export const getStoreDiagnosis = async (params: {
  storeId: number;
  keyword?: string;
  periodStart?: string;
  periodEnd?: string;
  topN?: number;
}): Promise<StoreDiagnosisPayload> => {
  const response = await http.get("/api/v1/query/store-diagnosis", { params });
  return response.data?.data;
};

export const getPersonalPerformanceRank = async (params: {
  storeId?: number;
  periodStart?: string;
  periodEnd?: string;
  limit?: number;
}): Promise<PersonalPerformanceRankPayload> => {
  const response = await http.get("/api/v1/query/personal-performance/rank", { params });
  return response.data?.data;
};
