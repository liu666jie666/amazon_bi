<template>
  <section class="module-page module-page--table spec-rule-page">
    <el-card class="module-card module-card--table spec-rule-card">
      <div class="module-header">
        <h2>规格与规则</h2>
      </div>

      <div class="spec-layout">
        <div class="panel panel-left">
          <div class="panel-toolbar">
            <strong>规格列表</strong>
            <el-button size="small" type="primary" @click="openSpecCreate">新增规格</el-button>
          </div>
          <div class="table-scroll-wrap">
            <el-table
              :data="specs"
              v-loading="specLoading"
              :row-class-name="specRowClassName"
              @row-click="selectSpec"
              style="width: 100%"
              table-layout="fixed"
              :height="'100%'"
            >
              <el-table-column prop="spec_name_std" label="规格" min-width="120" show-overflow-tooltip />
              <el-table-column prop="marketplace" label="市场" width="80" />
              <el-table-column prop="priority" label="优先级" width="78" />
              <el-table-column prop="is_active" label="启用" width="70">
                <template #default="scope">{{ scope.row.is_active === 1 ? "是" : "否" }}</template>
              </el-table-column>
              <el-table-column label="操作" width="110">
                <template #default="scope">
                  <el-space>
                    <el-button link type="primary" @click.stop="openSpecEdit(scope.row)">编辑</el-button>
                    <el-button link type="danger" @click.stop="removeSpec(scope.row)">删</el-button>
                  </el-space>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>

        <div class="panel panel-right">
          <div class="panel-toolbar">
            <strong>规则列表</strong>
            <el-space>
              <el-button size="small" :disabled="!selectedSpec" @click="bulkReorderRules">按优先级重排</el-button>
              <el-button size="small" type="primary" :disabled="!selectedSpec" @click="openRuleCreate">新增规则</el-button>
            </el-space>
          </div>
          <div class="selected-tip">
            当前规格：{{ selectedSpec ? `${selectedSpec.spec_name_std} (${selectedSpec.marketplace})` : "请先选择左侧规格" }}
          </div>
          <div class="table-scroll-wrap">
            <el-table :data="rules" v-loading="ruleLoading" style="width: 100%" table-layout="fixed" :height="'100%'">
              <el-table-column prop="rule_type" label="类型" width="90" />
              <el-table-column prop="pattern_text" label="匹配文本" min-width="200" show-overflow-tooltip />
              <el-table-column prop="priority" label="优先级" width="85" />
              <el-table-column prop="ignore_case" label="忽略大小写" width="95">
                <template #default="scope">{{ scope.row.ignore_case === 1 ? "是" : "否" }}</template>
              </el-table-column>
              <el-table-column prop="is_active" label="启用" width="70">
                <template #default="scope">{{ scope.row.is_active === 1 ? "是" : "否" }}</template>
              </el-table-column>
              <el-table-column label="操作" width="130">
                <template #default="scope">
                  <el-space>
                    <el-button link type="primary" @click="openRuleEdit(scope.row)">编辑</el-button>
                    <el-button link type="danger" @click="removeRule(scope.row)">删</el-button>
                  </el-space>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="specDialog.visible" :title="specDialog.mode === 'create' ? '新增规格' : '编辑规格'" width="560px">
      <el-form label-width="120px">
        <el-form-item label="标准规格名">
          <el-input v-model="specDialog.form.spec_name_std" />
        </el-form-item>
        <el-form-item label="市场">
          <el-input v-model="specDialog.form.marketplace" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="specDialog.form.priority" :min="0" :step="1" />
        </el-form-item>
        <el-form-item label="默认产品成本">
          <el-input v-model="specDialog.form.unit_product_cost" placeholder="例如 12.345" />
        </el-form-item>
        <el-form-item label="默认头程费">
          <el-input v-model="specDialog.form.unit_intl_fee" placeholder="例如 1.230" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="specDialog.form.is_active_bool" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="specDialog.form.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="specDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitSpec">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="ruleDialog.visible" :title="ruleDialog.mode === 'create' ? '新增规则' : '编辑规则'" width="560px">
      <el-form label-width="120px">
        <el-form-item label="规则类型">
          <el-select v-model="ruleDialog.form.rule_type" style="width: 100%">
            <el-option label="EXACT" value="EXACT" />
            <el-option label="PREFIX" value="PREFIX" />
            <el-option label="REGEX" value="REGEX" />
          </el-select>
        </el-form-item>
        <el-form-item label="匹配文本">
          <el-input v-model="ruleDialog.form.pattern_text" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="ruleDialog.form.priority" :min="0" :step="1" />
        </el-form-item>
        <el-form-item label="忽略大小写">
          <el-switch v-model="ruleDialog.form.ignore_case_bool" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="ruleDialog.form.is_active_bool" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="ruleDialog.form.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="ruleDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitRule">保存</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import {
  createSpec,
  createSpecRule,
  deleteSpec,
  deleteSpecRule,
  listSpecRules,
  listSpecs,
  reorderSpecRules,
  type SpecItem,
  type SpecRuleItem,
  updateSpec,
  updateSpecRule,
} from "@/api/spec";

const specLoading = ref(false);
const ruleLoading = ref(false);
const specs = ref<SpecItem[]>([]);
const rules = ref<SpecRuleItem[]>([]);
const selectedSpec = ref<SpecItem | null>(null);

const specDialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  specId: 0,
  form: {
    spec_name_std: "",
    marketplace: "",
    priority: 0,
    unit_product_cost: "",
    unit_intl_fee: "",
    is_active_bool: true,
    remark: "",
  },
});

const ruleDialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  ruleId: 0,
  form: {
    rule_type: "EXACT" as "EXACT" | "PREFIX" | "REGEX",
    pattern_text: "",
    priority: 0,
    ignore_case_bool: true,
    is_active_bool: true,
    remark: "",
  },
});

const loadSpecs = async () => {
  specLoading.value = true;
  try {
    specs.value = await listSpecs();
    if (specs.value.length === 0) {
      selectedSpec.value = null;
      rules.value = [];
      return;
    }
    if (!selectedSpec.value) {
      selectedSpec.value = specs.value[0];
    } else {
      const latest = specs.value.find((item) => item.id === selectedSpec.value?.id);
      selectedSpec.value = latest || specs.value[0];
    }
    await loadRules();
  } finally {
    specLoading.value = false;
  }
};

const loadRules = async () => {
  if (!selectedSpec.value) {
    rules.value = [];
    return;
  }
  ruleLoading.value = true;
  try {
    rules.value = await listSpecRules(selectedSpec.value.id);
  } finally {
    ruleLoading.value = false;
  }
};

const selectSpec = async (row: SpecItem) => {
  selectedSpec.value = row;
  await loadRules();
};

const specRowClassName = ({ row }: { row: SpecItem }) => {
  return selectedSpec.value?.id === row.id ? "row-selected" : "";
};

const resetSpecForm = () => {
  specDialog.form.spec_name_std = "";
  specDialog.form.marketplace = "";
  specDialog.form.priority = 0;
  specDialog.form.unit_product_cost = "";
  specDialog.form.unit_intl_fee = "";
  specDialog.form.is_active_bool = true;
  specDialog.form.remark = "";
};

const openSpecCreate = () => {
  specDialog.mode = "create";
  specDialog.specId = 0;
  resetSpecForm();
  specDialog.visible = true;
};

const openSpecEdit = (row: SpecItem) => {
  specDialog.mode = "edit";
  specDialog.specId = row.id;
  specDialog.form.spec_name_std = row.spec_name_std;
  specDialog.form.marketplace = row.marketplace;
  specDialog.form.priority = row.priority;
  specDialog.form.unit_product_cost = row.unit_product_cost || "";
  specDialog.form.unit_intl_fee = row.unit_intl_fee || "";
  specDialog.form.is_active_bool = row.is_active === 1;
  specDialog.form.remark = row.remark || "";
  specDialog.visible = true;
};

const submitSpec = async () => {
  if (!specDialog.form.spec_name_std || !specDialog.form.marketplace) {
    ElMessage.warning("标准规格名和市场必填");
    return;
  }

  const payload = {
    spec_name_std: specDialog.form.spec_name_std,
    marketplace: specDialog.form.marketplace,
    priority: specDialog.form.priority,
    unit_product_cost: specDialog.form.unit_product_cost || undefined,
    unit_intl_fee: specDialog.form.unit_intl_fee || undefined,
    is_active: specDialog.form.is_active_bool ? 1 : 0,
    remark: specDialog.form.remark || undefined,
  };

  try {
    if (specDialog.mode === "create") {
      await createSpec(payload);
      ElMessage.success("创建规格成功");
    } else {
      await updateSpec(specDialog.specId, payload);
      ElMessage.success("更新规格成功");
    }
    specDialog.visible = false;
    await loadSpecs();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "保存规格失败");
  }
};

const removeSpec = async (row: SpecItem) => {
  try {
    await ElMessageBox.confirm(`确认删除规格 ${row.spec_name_std}？`, "提示", { type: "warning" });
    await deleteSpec(row.id);
    ElMessage.success("删除规格成功");
    await loadSpecs();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除规格失败");
    }
  }
};

const resetRuleForm = () => {
  ruleDialog.form.rule_type = "EXACT";
  ruleDialog.form.pattern_text = "";
  ruleDialog.form.priority = 0;
  ruleDialog.form.ignore_case_bool = true;
  ruleDialog.form.is_active_bool = true;
  ruleDialog.form.remark = "";
};

const openRuleCreate = () => {
  ruleDialog.mode = "create";
  ruleDialog.ruleId = 0;
  resetRuleForm();
  ruleDialog.visible = true;
};

const openRuleEdit = (row: SpecRuleItem) => {
  ruleDialog.mode = "edit";
  ruleDialog.ruleId = row.id;
  ruleDialog.form.rule_type = row.rule_type;
  ruleDialog.form.pattern_text = row.pattern_text;
  ruleDialog.form.priority = row.priority;
  ruleDialog.form.ignore_case_bool = row.ignore_case === 1;
  ruleDialog.form.is_active_bool = row.is_active === 1;
  ruleDialog.form.remark = row.remark || "";
  ruleDialog.visible = true;
};

const submitRule = async () => {
  if (!selectedSpec.value) {
    ElMessage.warning("请先选择规格");
    return;
  }
  if (!ruleDialog.form.pattern_text) {
    ElMessage.warning("匹配文本必填");
    return;
  }

  const payload = {
    rule_type: ruleDialog.form.rule_type,
    pattern_text: ruleDialog.form.pattern_text,
    priority: ruleDialog.form.priority,
    ignore_case: ruleDialog.form.ignore_case_bool ? 1 : 0,
    is_active: ruleDialog.form.is_active_bool ? 1 : 0,
    remark: ruleDialog.form.remark || undefined,
  };

  try {
    if (ruleDialog.mode === "create") {
      await createSpecRule(selectedSpec.value.id, payload);
      ElMessage.success("创建规则成功");
    } else {
      await updateSpecRule(ruleDialog.ruleId, payload);
      ElMessage.success("更新规则成功");
    }
    ruleDialog.visible = false;
    await loadRules();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "保存规则失败");
  }
};

const removeRule = async (row: SpecRuleItem) => {
  try {
    await ElMessageBox.confirm("确认删除该规则？", "提示", { type: "warning" });
    await deleteSpecRule(row.id);
    ElMessage.success("删除规则成功");
    await loadRules();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除规则失败");
    }
  }
};

const bulkReorderRules = async () => {
  if (!selectedSpec.value || rules.value.length === 0) {
    return;
  }
  const sorted = [...rules.value]
    .sort((a, b) => a.priority - b.priority || a.id - b.id)
    .map((item, index) => ({ rule_id: item.id, priority: index + 1 }));

  try {
    await reorderSpecRules(selectedSpec.value.id, sorted);
    ElMessage.success("重排成功");
    await loadRules();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "重排失败");
  }
};

onMounted(async () => {
  await loadSpecs();
});
</script>

<style scoped>
.spec-layout {
  display: grid;
  grid-template-columns: minmax(300px, 30%) minmax(0, 1fr);
  gap: 16px;
  flex: 1;
  min-height: 0;
  overflow: hidden;
  width: 100%;
}

.spec-rule-page,
.spec-rule-card {
  width: 100%;
}

.panel {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #fff;
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
}

.panel-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-bottom: 1px solid #e2e8f0;
}

.selected-tip {
  padding: 8px 12px;
  font-size: 12px;
  color: #64748b;
  border-bottom: 1px dashed #e2e8f0;
}

:deep(.row-selected > td.el-table__cell) {
  background: #ecfeff;
}

@media (max-width: 1200px) {
  .spec-layout {
    grid-template-columns: 1fr;
  }
}
</style>
