import http from "@/api/http";

export interface UserItem {
  id: number;
  username: string;
  real_name: string | null;
  email: string | null;
  mobile: string | null;
  status: string;
  created_at?: string;
  updated_at?: string;
}

export interface UserListData {
  list: UserItem[];
  total: number;
  pageNo: number;
  pageSize: number;
}

export interface UserDetailData {
  user: UserItem;
  roles: string[];
  stores: Array<{
    store_id: number;
    user_id: number;
    role_in_store: string | null;
    can_import: number;
    can_view_finance: number;
    status: string;
  }>;
}

export const listUsers = async (params: { username?: string; status?: string; pageNo: number; pageSize: number }): Promise<UserListData> => {
  const response = await http.get("/api/v1/users", { params });
  return response.data?.data;
};

export const createUser = async (payload: {
  username: string;
  password: string;
  real_name?: string;
  email?: string;
  mobile?: string;
  status: string;
}) => {
  const response = await http.post("/api/v1/users", payload);
  return response.data?.data;
};

export const updateUser = async (
  userId: number,
  payload: { real_name?: string; email?: string; mobile?: string; password?: string },
) => {
  const response = await http.put(`/api/v1/users/${userId}`, payload);
  return response.data?.data;
};

export const patchUserStatus = async (userId: number, status: "ENABLED" | "DISABLED") => {
  const response = await http.patch(`/api/v1/users/${userId}/status`, { status });
  return response.data?.data;
};

export const deleteUser = async (userId: number) => {
  const response = await http.delete(`/api/v1/users/${userId}`);
  return response.data?.data;
};

export const getUserDetail = async (userId: number): Promise<UserDetailData> => {
  const response = await http.get(`/api/v1/users/${userId}`);
  return response.data?.data;
};

export const assignUserRoles = async (userId: number, roleCodes: string[]) => {
  const response = await http.put(`/api/v1/users/${userId}/roles`, { role_codes: roleCodes });
  return response.data?.data;
};

export const assignUserStores = async (
  userId: number,
  stores: Array<{
    store_id: number;
    role_in_store?: string;
    can_import?: number;
    can_view_finance?: number;
    status?: string;
  }>,
) => {
  const response = await http.put(`/api/v1/users/${userId}/stores`, { stores });
  return response.data?.data;
};
