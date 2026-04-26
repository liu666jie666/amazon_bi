<template>
  <div class="layout-shell">
    <aside class="side-nav">
      <div class="brand">Amazon BI</div>
      <div class="user-meta">
        <strong>{{ permission?.user?.username || "-" }}</strong>
        <small>{{ (permission?.roles || []).join(" / ") || "-" }}</small>
      </div>

      <el-menu class="apple-nav" :default-active="activePath" :default-openeds="defaultOpenGroups" :router="true">
        <el-sub-menu v-for="group in groupedMenuItems" :key="group.group" :index="group.group">
          <template #title>{{ group.group }}</template>
          <el-menu-item v-for="item in group.items" :key="item.path" :index="item.path">
            {{ item.label }}
          </el-menu-item>
        </el-sub-menu>
      </el-menu>

      <el-button class="logout-btn" type="danger" plain @click="logout">退出登录</el-button>
    </aside>

    <main class="content-pane">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { getMyPermissions, type PermissionPayload } from "@/api/auth";
import { appChildRoutes, canAccessRoute } from "@/router/app-routes";
import { useAuthStore } from "@/stores/auth";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const permission = ref<PermissionPayload | null>(null);
const activePath = computed(() => route.path);

const menuItems = computed(() => {
  const roles = permission.value?.roles || [];
  return appChildRoutes
    .filter((item) => canAccessRoute(roles, item))
    .map((item) => {
      const meta = item.meta as { menuLabel: string; menuOrder: number; menuGroup: string };
      return {
        path: `/${item.path}`,
        label: meta.menuLabel,
        order: meta.menuOrder,
        group: meta.menuGroup,
      };
    })
    .sort((a, b) => a.order - b.order);
});

const groupedMenuItems = computed(() => {
  const groups = new Map<string, typeof menuItems.value>();
  for (const item of menuItems.value) {
    if (!groups.has(item.group)) {
      groups.set(item.group, []);
    }
    groups.get(item.group)!.push(item);
  }
  return Array.from(groups.entries()).map(([group, items]) => ({ group, items }));
});

const defaultOpenGroups = computed(() => groupedMenuItems.value.map((item) => item.group));

const logout = async () => {
  auth.logout();
  await router.push("/login");
};

const ensureRouteAccess = async () => {
  if (menuItems.value.length === 0) {
    ElMessage.error("当前账号没有可访问菜单");
    await logout();
    return;
  }

  const allowed = menuItems.value.some((item) => item.path === route.path);
  if (!allowed) {
    await router.replace(menuItems.value[0].path);
  }
};

const loadPermissions = async () => {
  try {
    permission.value = await getMyPermissions();
    await ensureRouteAccess();
  } catch {
    ElMessage.error("登录态失效，请重新登录");
    await logout();
  }
};

watch(
  () => route.path,
  async () => {
    if (permission.value) {
      await ensureRouteAccess();
    }
  },
);

onMounted(async () => {
  await loadPermissions();
});
</script>
