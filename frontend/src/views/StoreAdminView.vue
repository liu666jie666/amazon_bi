<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>店铺管理</h2>
        <el-button type="primary" @click="openCreate">新建店铺</el-button>
      </div>

      <div class="table-scroll-wrap">
        <el-table :data="stores" v-loading="loading" style="width: 100%" table-layout="fixed" :height="'100%'">
          <el-table-column prop="id" label="ID" width="72" />
          <el-table-column prop="store_code" label="店铺编码" min-width="120" show-overflow-tooltip />
          <el-table-column prop="store_name" label="店铺名称" min-width="140" show-overflow-tooltip />
          <el-table-column prop="marketplace" label="市场" width="90" />
          <el-table-column prop="status" label="状态" width="92" />
          <el-table-column prop="owner_user_id" label="负责人" width="92" />
          <el-table-column label="操作" min-width="140">
            <template #default="scope">
              <el-space>
                <el-button link type="primary" @click="openEdit(scope.row)">编辑</el-button>
                <el-button link type="danger" @click="removeStore(scope.row)">删除</el-button>
              </el-space>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>

    <el-dialog v-model="dialog.visible" :title="dialog.mode === 'create' ? '新建店铺' : '编辑店铺'" width="560px">
      <el-form label-width="110px">
        <el-form-item label="店铺编码" v-if="dialog.mode === 'create'">
          <el-input v-model="dialog.form.store_code" />
        </el-form-item>
        <el-form-item label="店铺名称">
          <el-input v-model="dialog.form.store_name" />
        </el-form-item>
        <el-form-item label="市场">
          <el-input v-model="dialog.form.marketplace" />
        </el-form-item>
        <el-form-item label="国家编码">
          <el-input v-model="dialog.form.country_code" />
        </el-form-item>
        <el-form-item label="币种编码">
          <el-input v-model="dialog.form.currency_code" />
        </el-form-item>
        <el-form-item label="时区">
          <el-input v-model="dialog.form.timezone" />
        </el-form-item>
        <el-form-item label="负责人">
          <el-select
            v-model="dialog.form.owner_user_id"
            clearable
            filterable
            placeholder="请选择负责人"
            style="width: 100%"
          >
            <el-option
              v-for="u in userOptions"
              :key="u.id"
              :label="`${u.username}${u.real_name ? ` (${u.real_name})` : ''}`"
              :value="u.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="dialog.form.status">
            <el-option label="ENABLED" value="ENABLED" />
            <el-option label="DISABLED" value="DISABLED" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="dialog.form.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitStore">保存</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import { listUsers, type UserItem } from "@/api/user-admin";
import { createStore, deleteStore, listStores, type StoreItem, updateStore } from "@/api/store";

const loading = ref(false);
const stores = ref<StoreItem[]>([]);
const userOptions = ref<UserItem[]>([]);

const dialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  storeId: 0,
  form: {
    store_code: "",
    store_name: "",
    marketplace: "",
    country_code: "",
    currency_code: "",
    timezone: "",
    owner_user_id: undefined as number | undefined,
    status: "ENABLED",
    remark: "",
  },
});

const loadStores = async () => {
  loading.value = true;
  try {
    stores.value = await listStores();
  } finally {
    loading.value = false;
  }
};

const loadUsersLite = async () => {
  const data = await listUsers({ pageNo: 1, pageSize: 200 });
  userOptions.value = data.list || [];
};

const resetForm = () => {
  dialog.form.store_code = "";
  dialog.form.store_name = "";
  dialog.form.marketplace = "";
  dialog.form.country_code = "";
  dialog.form.currency_code = "";
  dialog.form.timezone = "";
  dialog.form.owner_user_id = undefined;
  dialog.form.status = "ENABLED";
  dialog.form.remark = "";
};

const openCreate = () => {
  dialog.mode = "create";
  dialog.storeId = 0;
  resetForm();
  dialog.visible = true;
};

const openEdit = (row: StoreItem) => {
  dialog.mode = "edit";
  dialog.storeId = row.id;
  dialog.form.store_code = row.store_code;
  dialog.form.store_name = row.store_name;
  dialog.form.marketplace = row.marketplace;
  dialog.form.country_code = row.country_code || "";
  dialog.form.currency_code = row.currency_code || "";
  dialog.form.timezone = row.timezone || "";
  dialog.form.owner_user_id = row.owner_user_id || undefined;
  dialog.form.status = row.status;
  dialog.form.remark = row.remark || "";
  dialog.visible = true;
};

const submitStore = async () => {
  try {
    if (dialog.mode === "create") {
      if (!dialog.form.store_code || !dialog.form.store_name || !dialog.form.marketplace) {
        ElMessage.warning("店铺编码、名称、市场必填");
        return;
      }
      await createStore({
        store_code: dialog.form.store_code,
        store_name: dialog.form.store_name,
        marketplace: dialog.form.marketplace,
        country_code: dialog.form.country_code || undefined,
        currency_code: dialog.form.currency_code || undefined,
        timezone: dialog.form.timezone || undefined,
        owner_user_id: dialog.form.owner_user_id,
        status: dialog.form.status,
        remark: dialog.form.remark || undefined,
      });
      ElMessage.success("创建成功");
    } else {
      await updateStore(dialog.storeId, {
        store_name: dialog.form.store_name,
        marketplace: dialog.form.marketplace,
        country_code: dialog.form.country_code || undefined,
        currency_code: dialog.form.currency_code || undefined,
        timezone: dialog.form.timezone || undefined,
        owner_user_id: dialog.form.owner_user_id,
        status: dialog.form.status,
        remark: dialog.form.remark || undefined,
      });
      ElMessage.success("更新成功");
    }
    dialog.visible = false;
    await loadStores();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  }
};

const removeStore = async (row: StoreItem) => {
  try {
    await ElMessageBox.confirm(`确认删除店铺 ${row.store_name}？`, "提示", { type: "warning" });
    await deleteStore(row.id);
    ElMessage.success("删除成功");
    await loadStores();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除失败");
    }
  }
};

onMounted(async () => {
  await loadUsersLite();
  await loadStores();
});
</script>
