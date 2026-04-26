import http from "@/api/http";

export interface ExchangeRateItem {
  id: number;
  period_month: string;
  source_currency: string;
  target_currency: string;
  rate_value: string;
  status: string;
  remark: string | null;
  created_at: string;
  updated_at: string;
}

export const listExchangeRates = async (params?: {
  periodMonth?: string;
  sourceCurrency?: string;
  status?: string;
}): Promise<ExchangeRateItem[]> => {
  const response = await http.get("/api/v1/exchange-rates", { params });
  return response.data?.data || [];
};

export const createExchangeRate = async (payload: {
  period_month: string;
  source_currency: string;
  target_currency: string;
  rate_value: string;
  status?: string;
  remark?: string;
}): Promise<ExchangeRateItem> => {
  const response = await http.post("/api/v1/exchange-rates", payload);
  return response.data?.data;
};

export const updateExchangeRate = async (
  id: number,
  payload: Partial<{
    period_month: string;
    source_currency: string;
    target_currency: string;
    rate_value: string;
    status: string;
    remark: string;
  }>,
): Promise<ExchangeRateItem> => {
  const response = await http.put(`/api/v1/exchange-rates/${id}`, payload);
  return response.data?.data;
};

export const deleteExchangeRate = async (id: number): Promise<void> => {
  await http.delete(`/api/v1/exchange-rates/${id}`);
};
