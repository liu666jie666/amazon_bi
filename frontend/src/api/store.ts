import http from "@/api/http";

export interface StoreItem {
  id: number;
  store_code: string;
  store_name: string;
  marketplace: string;
  country_code: string | null;
  currency_code: string | null;
  timezone: string | null;
  owner_user_id: number | null;
  status: string;
  remark: string | null;
}

export interface StoreUserItem {
  id: number;
  store_id: number;
  user_id: number;
  role_in_store: string | null;
  can_import: number;
  can_view_finance: number;
  status: string;
}

export const listStores = async (): Promise<StoreItem[]> => {
  const response = await http.get("/api/v1/stores");
  return response.data?.data || [];
};

export const getStore = async (storeId: number): Promise<StoreItem> => {
  const response = await http.get(`/api/v1/stores/${storeId}`);
  return response.data?.data;
};

export const createStore = async (payload: {
  store_code: string;
  store_name: string;
  marketplace: string;
  country_code?: string;
  currency_code?: string;
  timezone?: string;
  owner_user_id?: number;
  status: string;
  remark?: string;
}) => {
  const response = await http.post("/api/v1/stores", payload);
  return response.data?.data;
};

export const updateStore = async (
  storeId: number,
  payload: Partial<{
    store_name: string;
    marketplace: string;
    country_code: string;
    currency_code: string;
    timezone: string;
    owner_user_id: number;
    status: string;
    remark: string;
  }>,
) => {
  const response = await http.put(`/api/v1/stores/${storeId}`, payload);
  return response.data?.data;
};

export const deleteStore = async (storeId: number) => {
  const response = await http.delete(`/api/v1/stores/${storeId}`);
  return response.data?.data;
};

export const listStoreUsers = async (storeId: number): Promise<StoreUserItem[]> => {
  const response = await http.get(`/api/v1/stores/${storeId}/users`);
  return response.data?.data || [];
};

export const grantStoreUser = async (
  storeId: number,
  payload: {
    user_id: number;
    role_in_store?: string;
    can_import?: number;
    can_view_finance?: number;
    status?: string;
  },
) => {
  const response = await http.post(`/api/v1/stores/${storeId}/users`, payload);
  return response.data?.data;
};

export const updateStoreUser = async (
  storeId: number,
  userId: number,
  payload: Partial<{
    role_in_store: string;
    can_import: number;
    can_view_finance: number;
    status: string;
  }>,
) => {
  const response = await http.put(`/api/v1/stores/${storeId}/users/${userId}`, payload);
  return response.data?.data;
};

export const removeStoreUser = async (storeId: number, userId: number) => {
  const response = await http.delete(`/api/v1/stores/${storeId}/users/${userId}`);
  return response.data?.data;
};
