<template>
  <section class="module-page">
    <el-card class="module-card">
      <div class="module-header">
        <h2>用户管理</h2>
        <el-button type="primary" @click="openCreate">新建用户</el-button>
      </div>

      <el-form inline>
        <el-form-item label="用户名">
          <el-input v-model="query.username" placeholder="模糊搜索" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="query.status" clearable placeholder="全部">
            <el-option label="ENABLED" value="ENABLED" />
            <el-option label="DISABLED" value="DISABLED" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadUsers">查询</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="users" v-loading="loading" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" min-width="130" />
        <el-table-column prop="real_name" label="姓名" min-width="120" />
        <el-table-column prop="email" label="邮箱" min-width="180" />
        <el-table-column prop="mobile" label="手机号" min-width="140" />
        <el-table-column prop="status" label="状态" width="110" />
        <el-table-column label="操作" min-width="420" fixed="right">
          <template #default="scope">
            <el-space wrap>
              <el-button link type="primary" @click="openEdit(scope.row)">编辑</el-button>
              <el-button link type="primary" @click="toggleStatus(scope.row)">
                {{ scope.row.status === "ENABLED" ? "禁用" : "启用" }}
              </el-button>
              <el-button link type="primary" @click="openRole(scope.row)">角色</el-button>
              <el-button link type="danger" @click="removeUser(scope.row)">删除</el-button>
            </el-space>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <el-pagination
          background
          layout="prev, pager, next, total"
          :total="total"
          :page-size="query.pageSize"
          :current-page="query.pageNo"
          @current-change="onPageChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="userDialog.visible" :title="userDialog.mode === 'create' ? '新建用户' : '编辑用户'" width="520px">
      <el-form label-width="100px">
        <el-form-item label="用户名" v-if="userDialog.mode === 'create'">
          <el-input v-model="userDialog.form.username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="userDialog.form.password" type="password" show-password />
        </el-form-item>
        <el-form-item label="姓名">
          <el-input v-model="userDialog.form.real_name" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="userDialog.form.email" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="userDialog.form.mobile" />
        </el-form-item>
        <el-form-item label="状态" v-if="userDialog.mode === 'create'">
          <el-select v-model="userDialog.form.status">
            <el-option label="ENABLED" value="ENABLED" />
            <el-option label="DISABLED" value="DISABLED" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="userDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitUser">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="roleDialog.visible" title="分配角色" width="420px">
      <el-checkbox-group v-model="roleDialog.roleCodes">
        <el-checkbox label="ADMIN">ADMIN</el-checkbox>
        <el-checkbox label="EDITOR">EDITOR</el-checkbox>
        <el-checkbox label="OPERATOR">OPERATOR</el-checkbox>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="roleDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitRoles">保存</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import {
  assignUserRoles,
  createUser,
  deleteUser,
  getUserDetail,
  listUsers,
  patchUserStatus,
  type UserItem,
  updateUser,
} from "@/api/user-admin";

const loading = ref(false);
const users = ref<UserItem[]>([]);
const total = ref(0);

const query = reactive({
  username: "",
  status: "",
  pageNo: 1,
  pageSize: 20,
});

const userDialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  userId: 0,
  form: {
    username: "",
    password: "",
    real_name: "",
    email: "",
    mobile: "",
    status: "ENABLED",
  },
});

const roleDialog = reactive({
  visible: false,
  userId: 0,
  roleCodes: [] as string[],
});

const loadUsers = async () => {
  loading.value = true;
  try {
    const data = await listUsers({
      username: query.username || undefined,
      status: query.status || undefined,
      pageNo: query.pageNo,
      pageSize: query.pageSize,
    });
    users.value = data.list || [];
    total.value = data.total || 0;
  } finally {
    loading.value = false;
  }
};

const onPageChange = async (page: number) => {
  query.pageNo = page;
  await loadUsers();
};

const resetDialogForm = () => {
  userDialog.form.username = "";
  userDialog.form.password = "";
  userDialog.form.real_name = "";
  userDialog.form.email = "";
  userDialog.form.mobile = "";
  userDialog.form.status = "ENABLED";
};

const openCreate = () => {
  userDialog.mode = "create";
  userDialog.userId = 0;
  resetDialogForm();
  userDialog.visible = true;
};

const openEdit = (row: UserItem) => {
  userDialog.mode = "edit";
  userDialog.userId = row.id;
  userDialog.form.username = row.username;
  userDialog.form.password = "";
  userDialog.form.real_name = row.real_name || "";
  userDialog.form.email = row.email || "";
  userDialog.form.mobile = row.mobile || "";
  userDialog.visible = true;
};

const submitUser = async () => {
  try {
    if (userDialog.mode === "create") {
      if (!userDialog.form.username || !userDialog.form.password) {
        ElMessage.warning("用户名和密码必填");
        return;
      }
      await createUser({
        username: userDialog.form.username,
        password: userDialog.form.password,
        real_name: userDialog.form.real_name || undefined,
        email: userDialog.form.email || undefined,
        mobile: userDialog.form.mobile || undefined,
        status: userDialog.form.status,
      });
      ElMessage.success("创建成功");
    } else {
      await updateUser(userDialog.userId, {
        real_name: userDialog.form.real_name || undefined,
        email: userDialog.form.email || undefined,
        mobile: userDialog.form.mobile || undefined,
        password: userDialog.form.password || undefined,
      });
      ElMessage.success("更新成功");
    }
    userDialog.visible = false;
    await loadUsers();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  }
};

const toggleStatus = async (row: UserItem) => {
  const target = row.status === "ENABLED" ? "DISABLED" : "ENABLED";
  try {
    await patchUserStatus(row.id, target);
    ElMessage.success("状态更新成功");
    await loadUsers();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "状态更新失败");
  }
};

const removeUser = async (row: UserItem) => {
  try {
    await ElMessageBox.confirm(`确认删除用户 ${row.username}？`, "提示", { type: "warning" });
    await deleteUser(row.id);
    ElMessage.success("删除成功");
    await loadUsers();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除失败");
    }
  }
};

const openRole = async (row: UserItem) => {
  try {
    const detail = await getUserDetail(row.id);
    roleDialog.userId = row.id;
    roleDialog.roleCodes = detail.roles || [];
    roleDialog.visible = true;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "读取用户详情失败");
  }
};

const submitRoles = async () => {
  if (roleDialog.roleCodes.length === 0) {
    ElMessage.warning("至少选择一个角色");
    return;
  }
  try {
    await assignUserRoles(roleDialog.userId, roleDialog.roleCodes);
    roleDialog.visible = false;
    ElMessage.success("角色分配成功");
    await loadUsers();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "角色分配失败");
  }
};

onMounted(async () => {
  await loadUsers();
});
</script>
