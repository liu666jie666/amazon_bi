import { createRouter, createWebHistory } from "vue-router";

import { useAuthStore } from "@/stores/auth";
import LoginView from "@/views/LoginView.vue";
import MainLayout from "@/views/MainLayout.vue";

import { appChildRoutes } from "./app-routes";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/login",
      name: "login",
      component: LoginView,
      meta: { public: true },
    },
    {
      path: "/",
      component: MainLayout,
      meta: { requiresAuth: true },
      redirect: "/dashboard",
      children: appChildRoutes,
    },
  ],
});

router.beforeEach((to) => {
  const auth = useAuthStore();
  if (to.meta.public) {
    if (to.path === "/login" && auth.isLoggedIn) {
      return "/dashboard";
    }
    return true;
  }

  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return "/login";
  }
  return true;
});

export default router;
