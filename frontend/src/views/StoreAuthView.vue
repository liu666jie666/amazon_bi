<template>
  <section class="module-page module-page--table store-auth-page">
    <el-card class="module-card module-card--table store-auth-card">
      <div class="module-header">
        <h2>店铺授权</h2>
      </div>

      <el-form inline class="store-auth-filters">
        <el-form-item label="店铺">
          <el-select v-model="selectedStoreId" placeholder="请选择店铺" style="width: 260px" @change="loadMappings">
            <el-option v-for="item in stores" :key="item.id" :label="`${item.store_name} (${item.store_code})`" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :disabled="!selectedStoreId" @click="openGrant">新增授权</el-button>
        </el-form-item>
      </el-form>

      <div class="table-scroll-wrap store-auth-table-wrap" v-loading="loading">
        <div class="auth-grid auth-grid--head">
          <span>用户ID</span>
          <span>用户名</span>
          <span>店铺角色</span>
          <span>导入</span>
          <span>财务</span>
          <span>状态</span>
          <span>操作</span>
        </div>
        <el-scrollbar height="420px">
          <div
            v-for="row in mappings"
            :key="`${row.store_id}-${row.user_id}`"
            class="auth-grid auth-grid--row"
          >
            <span>{{ row.user_id }}</span>
            <span :title="row.username || '-'">{{ row.username || "-" }}</span>
            <span :title="row.role_in_store || '-'">{{ row.role_in_store || "-" }}</span>
            <span>{{ row.can_import }}</span>
            <span>{{ row.can_view_finance }}</span>
            <span>{{ row.status }}</span>
            <span class="auth-actions">
              <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
              <el-button link type="danger" @click="removeMapping(row)">移除</el-button>
            </span>
          </div>
        </el-scrollbar>
      </div>
    </el-card>

    <el-dialog v-model="dialog.visible" :title="dialog.mode === 'create' ? '新增授权' : '编辑授权'" width="520px">
      <el-form label-width="110px">
        <el-form-item label="用户" v-if="dialog.mode === 'create'">
          <el-select v-model="dialog.form.user_id" filterable placeholder="选择用户" style="width: 100%">
            <el-option v-for="u in userOptions" :key="u.id" :label="`${u.username} (ID:${u.id})`" :value="u.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="店铺角色">
          <el-input v-model="dialog.form.role_in_store" placeholder="例如 EDITOR" />
        </el-form-item>
        <el-form-item label="可导入">
          <el-switch v-model="dialog.form.can_import_bool" />
        </el-form-item>
        <el-form-item label="可看财务">
          <el-switch v-model="dialog.form.can_view_finance_bool" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="dialog.form.status">
            <el-option label="ENABLED" value="ENABLED" />
            <el-option label="DISABLED" value="DISABLED" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitMapping">保存</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from "element-plus";
import { computed, onMounted, reactive, ref } from "vue";

import { listUsers, type UserItem } from "@/api/user-admin";
import {
  grantStoreUser,
  listStoreUsers,
  listStores,
  removeStoreUser,
  type StoreItem,
  type StoreUserItem,
  updateStoreUser,
} from "@/api/store";

const loading = ref(false);
const stores = ref<StoreItem[]>([]);
const selectedStoreId = ref<number | undefined>();
const mappings = ref<Array<StoreUserItem & { username?: string }>>([]);
const userOptions = ref<UserItem[]>([]);

const dialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  editUserId: 0,
  form: {
    user_id: undefined as number | undefined,
    role_in_store: "",
    can_import_bool: false,
    can_view_finance_bool: true,
    status: "ENABLED",
  },
});

const userMap = computed(() => {
  const map = new Map<number, string>();
  for (const u of userOptions.value) {
    map.set(u.id, u.username);
  }
  return map;
});

const loadUsersLite = async () => {
  const data = await listUsers({ pageNo: 1, pageSize: 200 });
  userOptions.value = data.list || [];
};

const loadStores = async () => {
  stores.value = await listStores();
  if (!selectedStoreId.value && stores.value.length > 0) {
    selectedStoreId.value = stores.value[0].id;
  }
};

const loadMappings = async () => {
  if (!selectedStoreId.value) {
    mappings.value = [];
    return;
  }
  loading.value = true;
  try {
    const rows = await listStoreUsers(selectedStoreId.value);
    mappings.value = rows.map((row) => ({ ...row, username: userMap.value.get(row.user_id) || "-" }));
  } finally {
    loading.value = false;
  }
};

const resetForm = () => {
  dialog.form.user_id = undefined;
  dialog.form.role_in_store = "";
  dialog.form.can_import_bool = false;
  dialog.form.can_view_finance_bool = true;
  dialog.form.status = "ENABLED";
};

const openGrant = () => {
  dialog.mode = "create";
  dialog.editUserId = 0;
  resetForm();
  dialog.visible = true;
};

const openEdit = (row: StoreUserItem) => {
  dialog.mode = "edit";
  dialog.editUserId = row.user_id;
  dialog.form.user_id = row.user_id;
  dialog.form.role_in_store = row.role_in_store || "";
  dialog.form.can_import_bool = row.can_import === 1;
  dialog.form.can_view_finance_bool = row.can_view_finance === 1;
  dialog.form.status = row.status;
  dialog.visible = true;
};

const submitMapping = async () => {
  if (!selectedStoreId.value) {
    ElMessage.warning("请先选择店铺");
    return;
  }
  try {
    if (dialog.mode === "create") {
      if (!dialog.form.user_id) {
        ElMessage.warning("请选择用户");
        return;
      }
      await grantStoreUser(selectedStoreId.value, {
        user_id: dialog.form.user_id,
        role_in_store: dialog.form.role_in_store || undefined,
        can_import: dialog.form.can_import_bool ? 1 : 0,
        can_view_finance: dialog.form.can_view_finance_bool ? 1 : 0,
        status: dialog.form.status,
      });
      ElMessage.success("授权成功");
    } else {
      await updateStoreUser(selectedStoreId.value, dialog.editUserId, {
        role_in_store: dialog.form.role_in_store || undefined,
        can_import: dialog.form.can_import_bool ? 1 : 0,
        can_view_finance: dialog.form.can_view_finance_bool ? 1 : 0,
        status: dialog.form.status,
      });
      ElMessage.success("更新成功");
    }
    dialog.visible = false;
    await loadMappings();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  }
};

const removeMapping = async (row: StoreUserItem) => {
  if (!selectedStoreId.value) {
    return;
  }
  try {
    await ElMessageBox.confirm(`确认移除用户 ${row.user_id} 的授权？`, "提示", { type: "warning" });
    await removeStoreUser(selectedStoreId.value, row.user_id);
    ElMessage.success("移除成功");
    await loadMappings();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "移除失败");
    }
  }
};

onMounted(async () => {
  await loadUsersLite();
  await loadStores();
  await loadMappings();
});
</script>

<style scoped>
.store-auth-page {
  height: calc(100vh - 96px);
  min-height: 540px;
  overflow: hidden;
}

.store-auth-card {
  height: 100%;
  overflow: hidden;
}

.store-auth-card :deep(.el-card__body) {
  height: 100%;
  overflow: hidden;
}

.store-auth-filters {
  flex: 0 0 auto;
}

.store-auth-table-wrap {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #fff;
  padding: 0 8px 8px;
}

.auth-grid {
  display: grid;
  grid-template-columns: 70px 150px 130px 60px 60px 90px 130px;
  align-items: center;
  column-gap: 8px;
  min-width: 0;
}

.auth-grid > span {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.auth-grid--head {
  height: 40px;
  font-weight: 600;
  color: #334155;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 4px;
}

.auth-grid--row {
  min-height: 42px;
  border-bottom: 1px dashed #e2e8f0;
}

.auth-actions {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}
</style>
