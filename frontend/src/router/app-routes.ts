import type { RouteRecordRaw } from "vue-router";

export type AppRole = "ADMIN" | "EDITOR" | "OPERATOR";

export interface AppRouteMeta {
  requiresAuth: true;
  menuLabel: string;
  menuOrder: number;
  menuGroup: string;
  allowedRoles?: AppRole[];
}

export const appChildRoutes: RouteRecordRaw[] = [
  {
    path: "dashboard",
    name: "dashboard",
    component: () => import("@/views/HomeView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "数据看板",
      menuOrder: 1,
      menuGroup: "总览",
    } satisfies AppRouteMeta,
  },
  {
    path: "users",
    name: "users",
    component: () => import("@/views/UserAdminView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "用户管理",
      menuOrder: 2,
      menuGroup: "系统管理",
      allowedRoles: ["ADMIN"],
    } satisfies AppRouteMeta,
  },
  {
    path: "stores",
    name: "stores",
    component: () => import("@/views/StoreAdminView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "店铺管理",
      menuOrder: 3,
      menuGroup: "系统管理",
      allowedRoles: ["ADMIN"],
    } satisfies AppRouteMeta,
  },
  {
    path: "store-auth",
    name: "store-auth",
    component: () => import("@/views/StoreAuthView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "店铺授权",
      menuOrder: 4,
      menuGroup: "系统管理",
      allowedRoles: ["ADMIN"],
    } satisfies AppRouteMeta,
  },
  {
    path: "spec-rules",
    name: "spec-rules",
    component: () => import("@/views/SpecRuleAdminView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "规格与规则",
      menuOrder: 5,
      menuGroup: "系统管理",
      allowedRoles: ["ADMIN"],
    } satisfies AppRouteMeta,
  },
  {
    path: "listings",
    name: "listings",
    component: () => import("@/views/ListingAdminView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "Listing管理",
      menuOrder: 6,
      menuGroup: "系统管理",
      allowedRoles: ["ADMIN"],
    } satisfies AppRouteMeta,
  },
  {
    path: "import-center",
    name: "import-center",
    component: () => import("@/views/ImportCenterView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "导入中心",
      menuOrder: 7,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "analysis/performance/product",
    name: "analysis-performance-product",
    component: () => import("@/views/AnalysisProductPerformanceView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "产品业绩",
      menuOrder: 18,
      menuGroup: "经营分析",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "analysis/performance/store",
    name: "analysis-performance-store",
    component: () => import("@/views/AnalysisStorePerformanceView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "店铺业绩",
      menuOrder: 19,
      menuGroup: "经营分析",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "analysis/profit/product",
    name: "analysis-profit-product",
    component: () => import("@/views/AnalysisProductProfitView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "产品利润分析",
      menuOrder: 20,
      menuGroup: "经营分析",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "analysis/profit/store",
    name: "analysis-profit-store",
    component: () => import("@/views/AnalysisStoreProfitView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "店铺利润分析",
      menuOrder: 21,
      menuGroup: "经营分析",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "analysis/diagnosis/asin",
    name: "analysis-diagnosis-asin",
    component: () => import("@/views/AsinDiagnosisPage.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "ASIN诊断",
      menuOrder: 23,
      menuGroup: "经营分析",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "analysis/diagnosis/store",
    name: "analysis-diagnosis-store",
    component: () => import("@/views/StoreDiagnosisPage.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "店铺诊断",
      menuOrder: 24,
      menuGroup: "经营分析",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "analysis/personal",
    name: "analysis-personal",
    component: () => import("@/views/PersonalPerformancePage.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "个人绩效",
      menuOrder: 25,
      menuGroup: "经营分析",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "analysis/diagnosis-personal-enhancement",
    name: "analysis-diagnosis-personal-enhancement",
    component: () => import("@/views/DiagnosisPersonalEnhancementView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "诊断与个人增强",
      menuOrder: 26,
      menuGroup: "经营分析",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "raw-data",
    name: "raw-data",
    component: () => import("@/views/RawDataView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "Raw数据",
      menuOrder: 9,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "stg-standardization",
    name: "stg-standardization",
    component: () => import("@/views/StgStandardizationView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "STG标准化",
      menuOrder: 10,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "spec-match-cost-fill",
    name: "spec-match-cost-fill",
    component: () => import("@/views/SpecMatchCostFillView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "规格匹配与成本回填",
      menuOrder: 11,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "auto-create-listings",
    name: "auto-create-listings",
    component: () => import("@/views/AutoCreateListingView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "自动创建Listing",
      menuOrder: 12,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "fact-product-month",
    name: "fact-product-month",
    component: () => import("@/views/FactProductMonthView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "产品月度事实",
      menuOrder: 13,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "fact-store-month",
    name: "fact-store-month",
    component: () => import("@/views/FactStoreMonthView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "店铺月度事实",
      menuOrder: 14,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "batch-cover-switch",
    name: "batch-cover-switch",
    component: () => import("@/views/BatchCoverSwitchView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "覆盖导入切换",
      menuOrder: 15,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "batch-delete-rollback",
    name: "batch-delete-rollback",
    component: () => import("@/views/BatchDeleteRollbackView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "批次删除回滚",
      menuOrder: 16,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN"],
    } satisfies AppRouteMeta,
  },
  {
    path: "query-api-regression",
    name: "query-api-regression",
    component: () => import("@/views/QueryApiRegressionView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "查询API与回归",
      menuOrder: 22,
      menuGroup: "业务模块",
      allowedRoles: ["ADMIN", "EDITOR", "OPERATOR"],
    } satisfies AppRouteMeta,
  },
  {
    path: "exchange-rates",
    name: "exchange-rates",
    component: () => import("@/views/ExchangeRateAdminView.vue"),
    meta: {
      requiresAuth: true,
      menuLabel: "汇率管理",
      menuOrder: 17,
      menuGroup: "系统管理",
      allowedRoles: ["ADMIN"],
    } satisfies AppRouteMeta,
  },
];

export const canAccessRoute = (roles: string[], route: RouteRecordRaw): boolean => {
  const meta = route.meta as AppRouteMeta | undefined;
  if (!meta?.allowedRoles || meta.allowedRoles.length === 0) {
    return true;
  }
  const roleSet = new Set(roles);
  return meta.allowedRoles.some((role) => roleSet.has(role));
};
