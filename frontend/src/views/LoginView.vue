<template>
  <main class="page">
    <el-card class="panel login-panel">
      <h1>Amazon BI 登录</h1>
      <el-form :model="form" label-position="top" @submit.prevent="submitLogin">
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password placeholder="请输入密码" />
        </el-form-item>
        <el-button :loading="loading" type="primary" @click="submitLogin">登录</el-button>
      </el-form>
      <p class="hint">请使用管理员分配的账号登录。</p>
    </el-card>
  </main>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { login } from "@/api/auth";
import { useAuthStore } from "@/stores/auth";

const router = useRouter();
const auth = useAuthStore();
const loading = ref(false);
const form = reactive({
  username: "",
  password: "",
});

const submitLogin = async () => {
  if (!form.username || !form.password) {
    ElMessage.warning("请输入用户名和密码");
    return;
  }

  loading.value = true;
  try {
    const token = await login(form.username, form.password);
    if (!token) {
      ElMessage.error("登录失败，未获取到令牌");
      return;
    }
    auth.setToken(token);
    ElMessage.success("登录成功");
    await router.push("/dashboard");
  } catch {
    ElMessage.error("登录失败，请检查用户名或密码");
  } finally {
    loading.value = false;
  }
};
</script>

