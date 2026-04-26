import http from "@/api/http";

export interface PermissionPayload {
  is_admin: boolean;
  roles: string[];
  stores: Array<{
    store_id: number;
    store_code?: string | null;
    store_name?: string | null;
    currency_code?: string | null;
    role_in_store?: string | null;
    can_import?: number;
    can_view_finance?: number;
    status?: string | null;
  }>;
  scope_summary: {
    store_scope: string;
    store_count: number;
  };
  user: {
    id: number;
    username: string;
    real_name: string | null;
    email: string | null;
    mobile: string | null;
    status: string;
  };
}

export const login = async (username: string, password: string): Promise<string> => {
  const response = await http.post("/api/v1/auth/login", { username, password });
  return response.data?.data?.access_token || "";
};

export const getMyPermissions = async (): Promise<PermissionPayload> => {
  const response = await http.get("/api/v1/auth/me/permissions");
  return response.data?.data;
};
