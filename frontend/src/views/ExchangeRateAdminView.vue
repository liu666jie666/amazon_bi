<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>汇率管理</h2>
      </div>

      <el-form inline>
        <el-form-item label="月份">
          <el-date-picker v-model="form.period_month" type="month" value-format="YYYY-MM-01" />
        </el-form-item>
        <el-form-item label="源币种">
          <el-input v-model="form.source_currency" placeholder="例如 EUR" style="width: 120px" />
        </el-form-item>
        <el-form-item label="目标币种">
          <el-input v-model="form.target_currency" style="width: 120px" />
        </el-form-item>
        <el-form-item label="汇率">
          <el-input v-model="form.rate_value" placeholder="例如 1.230000" style="width: 140px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="submit">{{ editingId ? "更新" : "新增" }}</el-button>
          <el-button v-if="editingId" @click="resetForm">取消</el-button>
        </el-form-item>
      </el-form>

      <div class="table-scroll-wrap">
        <el-table v-loading="loading" :data="rows" style="width: 100%" table-layout="fixed" :height="'100%'">
          <el-table-column prop="id" label="ID" width="90" />
          <el-table-column prop="period_month" label="月份" width="120" />
          <el-table-column prop="source_currency" label="源币种" width="120" />
          <el-table-column prop="target_currency" label="目标币种" width="120" />
          <el-table-column prop="rate_value" label="汇率" width="140" />
          <el-table-column prop="status" label="状态" width="120" />
          <el-table-column prop="remark" label="备注" min-width="160" show-overflow-tooltip />
          <el-table-column label="操作" width="150">
            <template #default="scope">
              <el-button link type="primary" @click="edit(scope.row)">编辑</el-button>
              <el-button link type="danger" @click="remove(scope.row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>
  </section>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import {
  createExchangeRate,
  deleteExchangeRate,
  listExchangeRates,
  type ExchangeRateItem,
  updateExchangeRate,
} from "@/api/exchange-rate";

const loading = ref(false);
const saving = ref(false);
const editingId = ref<number>();
const rows = ref<ExchangeRateItem[]>([]);

const now = new Date();
const month = String(now.getMonth() + 1).padStart(2, "0");
const form = reactive({
  period_month: `${now.getFullYear()}-${month}-01`,
  source_currency: "EUR",
  target_currency: "USD",
  rate_value: "1.000000",
  status: "ENABLED",
  remark: "",
});

const loadData = async () => {
  loading.value = true;
  try {
    rows.value = await listExchangeRates();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载汇率失败");
  } finally {
    loading.value = false;
  }
};

const resetForm = () => {
  editingId.value = undefined;
  form.source_currency = "EUR";
  form.target_currency = "USD";
  form.rate_value = "1.000000";
  form.status = "ENABLED";
  form.remark = "";
};

const submit = async () => {
  saving.value = true;
  try {
    if (editingId.value) {
      await updateExchangeRate(editingId.value, {
        period_month: form.period_month,
        source_currency: form.source_currency,
        target_currency: form.target_currency,
        rate_value: form.rate_value,
        status: form.status,
        remark: form.remark,
      });
      ElMessage.success("更新成功");
    } else {
      await createExchangeRate({
        period_month: form.period_month,
        source_currency: form.source_currency,
        target_currency: form.target_currency,
        rate_value: form.rate_value,
        status: form.status,
        remark: form.remark,
      });
      ElMessage.success("创建成功");
    }
    resetForm();
    await loadData();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  } finally {
    saving.value = false;
  }
};

const edit = (row: ExchangeRateItem) => {
  editingId.value = row.id;
  form.period_month = row.period_month;
  form.source_currency = row.source_currency;
  form.target_currency = row.target_currency;
  form.rate_value = row.rate_value;
  form.status = row.status;
  form.remark = row.remark || "";
};

const remove = async (id: number) => {
  try {
    await ElMessageBox.confirm("确认删除该汇率？", "提示", { type: "warning" });
    await deleteExchangeRate(id);
    ElMessage.success("删除成功");
    await loadData();
  } catch (error: any) {
    if (error === "cancel") return;
    ElMessage.error(error?.response?.data?.message || "删除失败");
  }
};

onMounted(async () => {
  await loadData();
});
</script>
