import http from "@/api/http";

export interface SpecItem {
  id: number;
  spec_name_std: string;
  marketplace: string;
  priority: number;
  unit_product_cost: string | null;
  unit_intl_fee: string | null;
  is_active: number;
  remark: string | null;
}

export interface SpecRuleItem {
  id: number;
  spec_id: number;
  rule_type: "EXACT" | "PREFIX" | "REGEX";
  pattern_text: string;
  ignore_case: number;
  priority: number;
  is_active: number;
  remark: string | null;
}

export const listSpecs = async (): Promise<SpecItem[]> => {
  const response = await http.get("/api/v1/specs");
  return response.data?.data || [];
};

export const createSpec = async (payload: {
  spec_name_std: string;
  marketplace: string;
  priority?: number;
  unit_product_cost?: string;
  unit_intl_fee?: string;
  is_active?: number;
  remark?: string;
}) => {
  const response = await http.post("/api/v1/specs", payload);
  return response.data?.data as SpecItem;
};

export const updateSpec = async (
  specId: number,
  payload: Partial<{
    spec_name_std: string;
    marketplace: string;
    priority: number;
    unit_product_cost: string;
    unit_intl_fee: string;
    is_active: number;
    remark: string;
  }>,
) => {
  const response = await http.put(`/api/v1/specs/${specId}`, payload);
  return response.data?.data as SpecItem;
};

export const deleteSpec = async (specId: number) => {
  const response = await http.delete(`/api/v1/specs/${specId}`);
  return response.data?.data;
};

export const listSpecRules = async (specId: number): Promise<SpecRuleItem[]> => {
  const response = await http.get(`/api/v1/specs/${specId}/rules`);
  return response.data?.data || [];
};

export const createSpecRule = async (
  specId: number,
  payload: {
    rule_type: "EXACT" | "PREFIX" | "REGEX";
    pattern_text: string;
    ignore_case?: number;
    priority?: number;
    is_active?: number;
    remark?: string;
  },
) => {
  const response = await http.post(`/api/v1/specs/${specId}/rules`, payload);
  return response.data?.data as SpecRuleItem;
};

export const updateSpecRule = async (
  ruleId: number,
  payload: Partial<{
    rule_type: "EXACT" | "PREFIX" | "REGEX";
    pattern_text: string;
    ignore_case: number;
    priority: number;
    is_active: number;
    remark: string;
  }>,
) => {
  const response = await http.put(`/api/v1/spec-rules/${ruleId}`, payload);
  return response.data?.data as SpecRuleItem;
};

export const deleteSpecRule = async (ruleId: number) => {
  const response = await http.delete(`/api/v1/spec-rules/${ruleId}`);
  return response.data?.data;
};

export const reorderSpecRules = async (
  specId: number,
  items: Array<{ rule_id: number; priority: number }>,
): Promise<SpecRuleItem[]> => {
  const response = await http.put(`/api/v1/specs/${specId}/rules/reorder`, { items });
  return response.data?.data || [];
};
