import http from "@/api/http";

export interface ListingItem {
  id: number;
  store_id: number;
  asin: string;
  sku: string;
  title: string;
  models_raw: string | null;
  spec_id: number | null;
  unit_product_cost: string | null;
  unit_intl_fee: string | null;
  weight: string | null;
  match_status: string;
  status: string;
}

export interface ListingPage {
  list: ListingItem[];
  total: number;
  pageNo: number;
  pageSize: number;
}

export const listListings = async (params: {
  pageNo: number;
  pageSize: number;
  storeId?: number;
  asin?: string;
  sku?: string;
  specId?: number;
  matchStatus?: string;
}): Promise<ListingPage> => {
  const response = await http.get("/api/v1/listings", { params });
  return response.data?.data;
};

export const createListing = async (payload: {
  store_id: number;
  asin: string;
  sku: string;
  title: string;
  models_raw?: string;
  spec_id?: number;
  unit_product_cost?: string;
  unit_intl_fee?: string;
  weight?: string;
  match_status?: string;
  status?: string;
}) => {
  const response = await http.post("/api/v1/listings", payload);
  return response.data?.data as ListingItem;
};

export const updateListing = async (
  listingId: number,
  payload: Partial<{
    asin: string;
    sku: string;
    title: string;
    models_raw: string;
    spec_id: number | null;
    unit_product_cost: string;
    unit_intl_fee: string;
    weight: string;
    match_status: string;
    status: string;
  }>,
) => {
  const response = await http.put(`/api/v1/listings/${listingId}`, payload);
  return response.data?.data as ListingItem;
};

export const deleteListing = async (listingId: number) => {
  const response = await http.delete(`/api/v1/listings/${listingId}`);
  return response.data?.data;
};

export const batchUpdateListing = async (payload: {
  ids: number[];
  spec_id?: number | null;
  unit_product_cost?: string;
  unit_intl_fee?: string;
  weight?: string;
  match_status?: string;
  status?: string;
}) => {
  const response = await http.put("/api/v1/listings/batch", payload);
  return response.data?.data;
};

export const batchDeleteListing = async (ids: number[]) => {
  const response = await http.delete("/api/v1/listings/batch", { data: { ids } });
  return response.data?.data;
};
