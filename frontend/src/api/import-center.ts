import http from "@/api/http";

export interface ImportFileItem {
  id: number;
  file_name: string;
  file_ext: string;
  file_size: number;
  file_hash: string;
  mime_type: string | null;
  storage_type: string;
  storage_path: string | null;
  uploaded_by: number;
  created_at: string;
}

export interface ImportBatchItem {
  id: number;
  file_id: number;
  file_name: string | null;
  store_id: number;
  report_type: string;
  period_month: string;
  status: string;
  uploaded_by: number;
  created_at: string;
  updated_at: string;
}

export const buildBatchDisplayLabel = (item: ImportBatchItem): string => {
  const fileName = (item.file_name || "").trim();
  if (fileName) {
    return `${fileName} (#${item.id}, ${item.period_month}, ${item.status})`;
  }
  return `#${item.id} ${item.report_type} ${item.period_month} [${item.status}]`;
};

export interface ImportBatchPage {
  list: ImportBatchItem[];
  total: number;
  pageNo: number;
  pageSize: number;
}

export interface ImportBatchDetail extends ImportBatchItem {
  previous_active_batch_id: number | null;
  total_rows: number;
  success_rows: number;
  failed_rows: number;
  unmatched_spec_rows: number;
  unmapped_column_count: number;
  abnormal_amount_rows: number;
  error_message: string | null;
}

export interface ImportSheetItem {
  id: number;
  batch_id: number;
  sheet_no: number;
  sheet_name: string;
  header_row_count: number;
  data_start_row_no: number;
  total_rows: number;
  total_cols: number;
  created_at: string;
}

export interface RawRowItem {
  id: number;
  batch_id: number;
  sheet_id: number;
  row_no: number;
  row_type: string;
  raw_json: string | null;
  raw_text: string | null;
  created_at: string;
}

export interface RawRowPage {
  list: RawRowItem[];
  total: number;
  pageNo: number;
  pageSize: number;
}

export interface RawCellItem {
  id: number;
  row_id: number;
  col_index: number;
  header_path: string | null;
  original_header: string | null;
  cell_type: string;
  cell_text: string | null;
  cell_numeric: string | null;
  cell_date: string | null;
  created_at: string;
}

export interface StgRowItem {
  id: number;
  batch_id: number;
  raw_row_id: number;
  store_id: number;
  listing_id: number | null;
  spec_id: number | null;
  spec_name?: string | null;
  asin: string | null;
  sku: string | null;
  date_m: string | null;
  models: string | null;
  title: string | null;
  gmv: string | null;
  payment: string | null;
  payment_rate: string | null;
  cost_platforms: string | null;
  sales_num: string | null;
  sales_net: string | null;
  sales_refund: string | null;
  fba_fee: string | null;
  amz_fee: string | null;
  marketing_fee: string | null;
  ad_fee: string | null;
  inventory: string | null;
  inventory_clearance: string | null;
  inventory_disposal: string | null;
  inventory_remove: string | null;
  aged_inv_surcharge_total: string | null;
  aged_inv_charged_qty: string | null;
  storage_util_surcharge_total: string | null;
  storage_util_charged_qty: string | null;
  sponsored_prod_charged_qty: string | null;
  asin_product: string | null;
  asin_intl_fee: string | null;
  refund_rate: string | null;
  match_status: string;
  parse_status: string;
  parse_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface StgRowPage {
  list: StgRowItem[];
  total: number;
  pageNo: number;
  pageSize: number;
}

export interface MatchSpecCostResult {
  batch_id: number;
  status: string;
  total_rows: number;
  matched_rows: number;
  unmatched_rows: number;
}

export interface FactProductMonthRow {
  id: number;
  batch_id: number;
  store_id: number;
  period_month: string;
  asin: string;
  sku: string;
  listing_id: number | null;
  spec_id: number | null;
  title: string | null;
  gmv: string;
  payment: string;
  cost_platforms: string;
  sales_num: string;
  sales_net: string;
  sales_refund: string;
  fba_fee: string;
  amz_fee: string;
  marketing_fee: string;
  ad_fee: string;
  inventory: string;
  inventory_clearance: string;
  inventory_disposal: string;
  inventory_remove: string;
  aged_inv_surcharge_total: string;
  aged_inv_charged_qty: string;
  storage_util_surcharge_total: string;
  storage_util_charged_qty: string;
  sponsored_prod_charged_qty: string;
  unit_product_cost: string;
  unit_intl_fee: string;
  cost_qty: string;
  total_product_cost: string;
  total_intl_fee: string;
  total_cost: string;
  gross_profit: string;
  estimated_gross_profit: string;
  payment_rate: string | null;
  profit_rate: string | null;
  refund_rate: string | null;
  marketing_rate: string | null;
  avg_order_price: string | null;
  inventory_gmv_ratio: string | null;
  turnover_months: string | null;
  disposal_inventory_rate: string | null;
  cost_gmv_rate: string | null;
  ad_gmv_rate: string | null;
  is_active: number;
  is_deleted: number;
  created_at: string | null;
  updated_at: string | null;
}

export interface FactProductMonthPage {
  list: FactProductMonthRow[];
  total: number;
  pageNo: number;
  pageSize: number;
}

export interface FactStoreMonthRow {
  id: number;
  batch_id: number;
  store_id: number;
  period_month: string;
  gmv: string;
  payment: string;
  cost_platforms: string;
  sales_num: string;
  inventory: string;
  inventory_disposal: string;
  aged_inv_surcharge_total: string;
  aged_inv_charged_qty: string;
  storage_util_surcharge_total: string;
  storage_util_charged_qty: string;
  sponsored_prod_charged_qty: string;
  total_product_cost: string;
  total_intl_fee: string;
  total_cost: string;
  gross_profit: string;
  estimated_gross_profit: string;
  payment_rate: string | null;
  profit_rate: string | null;
  refund_rate: string | null;
  marketing_rate: string | null;
  avg_order_price: string | null;
  inventory_gmv_ratio: string | null;
  turnover_months: string | null;
  disposal_inventory_rate: string | null;
  is_active: number;
  is_deleted: number;
  created_at: string | null;
  updated_at: string | null;
}

export interface FactStoreMonthPage {
  list: FactStoreMonthRow[];
  total: number;
  pageNo: number;
  pageSize: number;
}

export interface AutoCreateListingResult {
  batch_id: number;
  scanned_rows: number;
  candidate_rows: number;
  hit_existing_rows: number;
  created_rows: number;
  updated_rows: number;
  skipped_rows: number;
  error_rows: number;
}

export const uploadImportFile = async (file: File): Promise<ImportFileItem> => {
  const formData = new FormData();
  formData.append("file", file);
  const response = await http.post("/api/v1/imports/files", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data?.data;
};

export const createImportBatch = async (payload: {
  file_id: number;
  store_id: number;
  report_type: string;
  period_month: string;
}): Promise<ImportBatchItem> => {
  const response = await http.post("/api/v1/imports/batches", payload);
  return response.data?.data;
};

export const listImportBatches = async (params: {
  pageNo: number;
  pageSize: number;
  storeId?: number;
  reportType?: string;
  status?: string;
  periodMonth?: string;
  includeDeleted?: boolean;
}): Promise<ImportBatchPage> => {
  const response = await http.get("/api/v1/imports/batches", { params });
  return response.data?.data;
};

export const getImportBatchDetail = async (batchId: number): Promise<ImportBatchDetail> => {
  const response = await http.get(`/api/v1/imports/batches/${batchId}`);
  return response.data?.data;
};

export const deleteImportBatch = async (batchId: number): Promise<{ deleted: boolean }> => {
  const response = await http.delete(`/api/v1/imports/batches/${batchId}`);
  return response.data?.data;
};

export const switchBatchCoverActive = async (
  batchId: number,
): Promise<{
  batch_id: number;
  covered_batches: number;
  product_deactivated: number;
  product_activated: number;
  store_deactivated: number;
  store_activated: number;
}> => {
  const response = await http.post(`/api/v1/imports/batches/${batchId}/cover-switch`);
  return response.data?.data;
};

export const parseImportBatchRaw = async (batchId: number): Promise<{ id: number; status: string; error_message: string | null }> => {
  const response = await http.post(`/api/v1/imports/batches/${batchId}/parse-raw`);
  return response.data?.data;
};

export const listImportSheets = async (batchId: number): Promise<ImportSheetItem[]> => {
  const response = await http.get(`/api/v1/imports/batches/${batchId}/sheets`);
  return response.data?.data || [];
};

export const listRawRows = async (batchId: number, params: {
  pageNo: number;
  pageSize: number;
  sheetId?: number;
  rowType?: string;
}): Promise<RawRowPage> => {
  const response = await http.get(`/api/v1/imports/batches/${batchId}/raw-rows`, { params });
  return response.data?.data;
};

export const listRawCells = async (rowId: number): Promise<RawCellItem[]> => {
  const response = await http.get(`/api/v1/imports/raw-rows/${rowId}/cells`);
  return response.data?.data || [];
};

export const standardizeImportBatch = async (
  batchId: number,
): Promise<{ id: number; status: string; success_rows: number; failed_rows: number; error_message: string | null }> => {
  const response = await http.post(`/api/v1/imports/batches/${batchId}/standardize`);
  return response.data?.data;
};

export const listStgRows = async (
  batchId: number,
  params: {
    pageNo: number;
    pageSize: number;
    parseStatus?: string;
    matchStatus?: string;
    asin?: string;
    sku?: string;
    sortBy?: string;
    sortOrder?: "asc" | "desc";
  },
): Promise<StgRowPage> => {
  const response = await http.get(`/api/v1/imports/batches/${batchId}/stg-rows`, { params });
  return response.data?.data;
};

export const matchSpecAndFillCost = async (batchId: number): Promise<MatchSpecCostResult> => {
  const response = await http.post(`/api/v1/imports/batches/${batchId}/match-spec-cost`);
  return response.data?.data;
};

export const bulkAssignSpecForStgRows = async (
  batchId: number,
  payload: { row_ids: number[]; spec_id: number },
): Promise<{ batch_id: number; updated_rows: number }> => {
  const response = await http.post(`/api/v1/imports/batches/${batchId}/stg-rows/spec-bulk`, payload);
  return response.data?.data;
};

export const listUnmatchedStgRows = async (
  batchId: number,
  params: {
    pageNo: number;
    pageSize: number;
  },
): Promise<StgRowPage> => {
  const response = await http.get(`/api/v1/imports/batches/${batchId}/unmatched`, { params });
  return response.data?.data;
};

export const autoCreateListingsFromBatch = async (batchId: number): Promise<AutoCreateListingResult> => {
  const response = await http.post(`/api/v1/imports/batches/${batchId}/auto-create-listings`);
  return response.data?.data;
};

export const getAutoCreateListingsResult = async (batchId: number): Promise<AutoCreateListingResult> => {
  const response = await http.get(`/api/v1/imports/batches/${batchId}/auto-create-listings/result`);
  return response.data?.data;
};

export const calculateFactProductMonth = async (
  batchId: number,
): Promise<{ batch_id: number; status: string; fact_rows: number }> => {
  const response = await http.post(`/api/v1/imports/batches/${batchId}/calculate-fact-product`);
  return response.data?.data;
};

export const listFactProductMonth = async (
  batchId: number,
  params: {
    pageNo: number;
    pageSize: number;
    asin?: string;
    sku?: string;
    sortBy?: string;
    sortOrder?: "asc" | "desc";
  },
): Promise<FactProductMonthPage> => {
  const response = await http.get(`/api/v1/imports/batches/${batchId}/fact-product-month`, { params });
  return response.data?.data;
};

export const calculateFactStoreMonth = async (
  batchId: number,
  params?: { storeId?: number; periodMonth?: string },
): Promise<{ batch_id: number; status: string; fact_rows: number }> => {
  const response = await http.post(`/api/v1/imports/batches/${batchId}/calculate-fact-store`, null, { params });
  return response.data?.data;
};

export const listFactStoreMonth = async (
  batchId: number,
  params: {
    pageNo: number;
    pageSize: number;
    storeId?: number;
    periodMonth?: string;
    sortBy?: string;
    sortOrder?: "asc" | "desc";
  },
): Promise<FactStoreMonthPage> => {
  const response = await http.get(`/api/v1/imports/batches/${batchId}/fact-store-month`, { params });
  return response.data?.data;
};
