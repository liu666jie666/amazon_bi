<template>
  <section class="module-page module-page--table">
    <el-card class="module-card module-card--table">
      <div class="module-header">
        <h2>Listing 管理</h2>
        <el-space>
          <el-button :disabled="selectedIds.length === 0" @click="openBatchEdit">批量编辑</el-button>
          <el-button type="danger" :disabled="selectedIds.length === 0" @click="removeBatch">批量删除</el-button>
          <el-button type="primary" @click="openCreate">新建 Listing</el-button>
        </el-space>
      </div>

      <el-form inline>
        <el-form-item label="店铺ID">
          <el-select v-model="filters.storeId" clearable filterable placeholder="全部店铺" style="width: 240px">
            <el-option
              v-for="store in storeOptions"
              :key="store.id"
              :label="`${store.store_name} (${store.id})`"
              :value="store.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="ASIN">
          <el-input v-model="filters.asin" placeholder="ASIN" />
        </el-form-item>
        <el-form-item label="SKU">
          <el-input v-model="filters.sku" placeholder="SKU" />
        </el-form-item>
        <el-form-item label="规格ID">
          <el-input-number v-model="filters.specId" :min="1" :controls="false" placeholder="规格ID" />
        </el-form-item>
        <el-form-item label="匹配状态">
          <el-select v-model="filters.matchStatus" clearable placeholder="全部" style="width: 160px">
            <el-option v-for="item in matchStatusOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <div class="table-scroll-wrap">
        <el-table
          v-loading="loading"
          :data="rows"
          style="width: 100%"
          table-layout="fixed"
          :height="'100%'"
          @selection-change="onSelectionChange"
        >
          <el-table-column type="selection" width="44" />
          <el-table-column prop="id" label="ID" width="72" />
          <el-table-column prop="store_id" label="店铺" width="72" />
          <el-table-column prop="asin" label="ASIN" min-width="120" show-overflow-tooltip />
          <el-table-column prop="sku" label="SKU" min-width="140" show-overflow-tooltip />
          <el-table-column prop="title" label="标题" min-width="180" show-overflow-tooltip />
          <el-table-column prop="spec_id" label="规格" width="72" />
          <el-table-column prop="match_status" label="匹配状态" width="130" />
          <el-table-column prop="status" label="状态" width="96" />
          <el-table-column label="操作" width="150">
            <template #default="scope">
              <el-space>
                <el-button link type="primary" @click="openEdit(scope.row)">编辑</el-button>
                <el-button link type="danger" @click="removeOne(scope.row)">删除</el-button>
              </el-space>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="table-footer">
        <el-pagination
          background
          layout="total, prev, pager, next, sizes"
          :total="pagination.total"
          :current-page="pagination.pageNo"
          :page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          @current-change="onPageNoChange"
          @size-change="onPageSizeChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="dialog.visible" :title="dialog.mode === 'create' ? '新建 Listing' : '编辑 Listing'" width="640px">
      <el-form label-width="120px">
        <el-form-item label="店铺ID" v-if="dialog.mode === 'create'">
          <el-select v-model="dialog.form.store_id" filterable placeholder="选择店铺" style="width: 100%">
            <el-option
              v-for="store in storeOptions"
              :key="store.id"
              :label="`${store.store_name} (${store.id})`"
              :value="store.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="ASIN">
          <el-input v-model="dialog.form.asin" />
        </el-form-item>
        <el-form-item label="SKU">
          <el-input v-model="dialog.form.sku" />
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="dialog.form.title" />
        </el-form-item>
        <el-form-item label="规格ID">
          <el-select v-model="dialog.form.spec_id" clearable filterable placeholder="选择规格" style="width: 100%">
            <el-option
              v-for="spec in specOptions"
              :key="spec.id"
              :label="`${spec.spec_name_std} (${spec.id})`"
              :value="spec.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="产品成本">
          <el-input v-model="dialog.form.unit_product_cost" />
        </el-form-item>
        <el-form-item label="头程费">
          <el-input v-model="dialog.form.unit_intl_fee" />
        </el-form-item>
        <el-form-item label="重量">
          <el-input v-model="dialog.form.weight" />
        </el-form-item>
        <el-form-item label="匹配状态">
          <el-select v-model="dialog.form.match_status" style="width: 100%">
            <el-option v-for="item in matchStatusOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="dialog.form.status" style="width: 100%">
            <el-option label="ENABLED" value="ENABLED" />
            <el-option label="DISABLED" value="DISABLED" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitDialog">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="batchDialog.visible" title="批量编辑" width="520px">
      <el-form label-width="120px">
        <el-form-item label="规格ID">
          <el-select v-model="batchDialog.form.spec_id" clearable filterable placeholder="选择规格" style="width: 100%">
            <el-option
              v-for="spec in specOptions"
              :key="spec.id"
              :label="`${spec.spec_name_std} (${spec.id})`"
              :value="spec.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="匹配状态">
          <el-select v-model="batchDialog.form.match_status" clearable style="width: 100%">
            <el-option v-for="item in matchStatusOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="batchDialog.form.status" clearable style="width: 100%">
            <el-option label="ENABLED" value="ENABLED" />
            <el-option label="DISABLED" value="DISABLED" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="batchDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitBatchEdit">保存</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import {
  batchDeleteListing,
  batchUpdateListing,
  createListing,
  deleteListing,
  listListings,
  type ListingItem,
  updateListing,
} from "@/api/listing";
import { listStores, type StoreItem } from "@/api/store";
import { listSpecs, type SpecItem } from "@/api/spec";

const matchStatusOptions = ["UNMATCHED", "AUTO_MATCHED", "MANUAL_MATCHED", "MANUAL_CONFIRMED", "MATCH_FAILED"];

const loading = ref(false);
const rows = ref<ListingItem[]>([]);
const selectedIds = ref<number[]>([]);
const storeOptions = ref<StoreItem[]>([]);
const specOptions = ref<SpecItem[]>([]);

const filters = reactive({
  storeId: undefined as number | undefined,
  asin: "",
  sku: "",
  specId: undefined as number | undefined,
  matchStatus: "",
});

const pagination = reactive({
  pageNo: 1,
  pageSize: 20,
  total: 0,
});

const dialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  listingId: 0,
  form: {
    store_id: 1,
    asin: "",
    sku: "",
    title: "",
    spec_id: undefined as number | undefined,
    unit_product_cost: "",
    unit_intl_fee: "",
    weight: "",
    match_status: "UNMATCHED",
    status: "ENABLED",
  },
});

const batchDialog = reactive({
  visible: false,
  form: {
    spec_id: undefined as number | undefined,
    match_status: "" as string,
    status: "" as string,
  },
});

const loadData = async () => {
  loading.value = true;
  try {
    const data = await listListings({
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize,
      storeId: filters.storeId,
      asin: filters.asin || undefined,
      sku: filters.sku || undefined,
      specId: filters.specId,
      matchStatus: filters.matchStatus || undefined,
    });
    rows.value = data.list;
    pagination.total = data.total;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "加载失败");
  } finally {
    loading.value = false;
  }
};

const loadStores = async () => {
  try {
    storeOptions.value = await listStores();
    if (storeOptions.value.length > 0 && !dialog.form.store_id) {
      dialog.form.store_id = storeOptions.value[0].id;
    }
  } catch {
    storeOptions.value = [];
  }
};

const loadSpecs = async () => {
  try {
    specOptions.value = await listSpecs();
  } catch {
    specOptions.value = [];
  }
};

const search = async () => {
  pagination.pageNo = 1;
  await loadData();
};

const resetFilters = async () => {
  filters.storeId = undefined;
  filters.asin = "";
  filters.sku = "";
  filters.specId = undefined;
  filters.matchStatus = "";
  pagination.pageNo = 1;
  await loadData();
};

const onPageNoChange = async (pageNo: number) => {
  pagination.pageNo = pageNo;
  await loadData();
};

const onPageSizeChange = async (pageSize: number) => {
  pagination.pageSize = pageSize;
  pagination.pageNo = 1;
  await loadData();
};

const onSelectionChange = (list: ListingItem[]) => {
  selectedIds.value = list.map((item) => item.id);
};

const resetDialogForm = () => {
  dialog.form.store_id = 1;
  dialog.form.asin = "";
  dialog.form.sku = "";
  dialog.form.title = "";
  dialog.form.spec_id = undefined;
  dialog.form.unit_product_cost = "";
  dialog.form.unit_intl_fee = "";
  dialog.form.weight = "";
  dialog.form.match_status = "UNMATCHED";
  dialog.form.status = "ENABLED";
};

const openCreate = () => {
  dialog.mode = "create";
  dialog.listingId = 0;
  resetDialogForm();
  dialog.visible = true;
};

const openEdit = (row: ListingItem) => {
  dialog.mode = "edit";
  dialog.listingId = row.id;
  dialog.form.store_id = row.store_id;
  dialog.form.asin = row.asin;
  dialog.form.sku = row.sku;
  dialog.form.title = row.title;
  dialog.form.spec_id = row.spec_id || undefined;
  dialog.form.unit_product_cost = row.unit_product_cost || "";
  dialog.form.unit_intl_fee = row.unit_intl_fee || "";
  dialog.form.weight = row.weight || "";
  dialog.form.match_status = row.match_status;
  dialog.form.status = row.status;
  dialog.visible = true;
};

const submitDialog = async () => {
  try {
    if (dialog.mode === "create") {
      await createListing({
        store_id: dialog.form.store_id,
        asin: dialog.form.asin,
        sku: dialog.form.sku,
        title: dialog.form.title,
        spec_id: dialog.form.spec_id,
        unit_product_cost: dialog.form.unit_product_cost || undefined,
        unit_intl_fee: dialog.form.unit_intl_fee || undefined,
        weight: dialog.form.weight || undefined,
        match_status: dialog.form.match_status,
        status: dialog.form.status,
      });
      ElMessage.success("创建成功");
    } else {
      await updateListing(dialog.listingId, {
        asin: dialog.form.asin,
        sku: dialog.form.sku,
        title: dialog.form.title,
        spec_id: dialog.form.spec_id,
        unit_product_cost: dialog.form.unit_product_cost || undefined,
        unit_intl_fee: dialog.form.unit_intl_fee || undefined,
        weight: dialog.form.weight || undefined,
        match_status: dialog.form.match_status,
        status: dialog.form.status,
      });
      ElMessage.success("更新成功");
    }
    dialog.visible = false;
    await loadData();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  }
};

const removeOne = async (row: ListingItem) => {
  try {
    await ElMessageBox.confirm(`确认删除 ${row.sku} ?`, "提示", { type: "warning" });
    await deleteListing(row.id);
    ElMessage.success("删除成功");
    await loadData();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除失败");
    }
  }
};

const openBatchEdit = () => {
  batchDialog.form.spec_id = undefined;
  batchDialog.form.match_status = "";
  batchDialog.form.status = "";
  batchDialog.visible = true;
};

const submitBatchEdit = async () => {
  const payload: any = { ids: selectedIds.value };
  if (batchDialog.form.spec_id !== undefined) payload.spec_id = batchDialog.form.spec_id;
  if (batchDialog.form.match_status) payload.match_status = batchDialog.form.match_status;
  if (batchDialog.form.status) payload.status = batchDialog.form.status;

  if (!payload.spec_id && !payload.match_status && !payload.status) {
    ElMessage.warning("请至少填写一个更新字段");
    return;
  }

  try {
    await batchUpdateListing(payload);
    batchDialog.visible = false;
    ElMessage.success("批量更新成功");
    await loadData();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || "批量更新失败");
  }
};

const removeBatch = async () => {
  try {
    await ElMessageBox.confirm(`确认删除已选 ${selectedIds.value.length} 条记录？`, "提示", { type: "warning" });
    await batchDeleteListing(selectedIds.value);
    selectedIds.value = [];
    ElMessage.success("批量删除成功");
    await loadData();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "批量删除失败");
    }
  }
};

onMounted(async () => {
  await loadStores();
  await loadSpecs();
  await loadData();
});
</script>
