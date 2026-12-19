<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { showLoadingToast, closeToast, showSuccessToast } from 'vant'
import { forceShowFailToast } from '../utils/forceShowToast'
import { repairToolsService } from '../services'
import { formatDate } from '@sstcp/shared'
import { useNavigation } from '../composables/useNavigation'
import { useFormValidation } from '../composables'
const { formRef, validateRequired } = useFormValidation()
import { useUserStore } from '../stores/userStore'
const userStore = useUserStore()
import type { RepairToolsStock } from '../types/api'

const { goBack } = useNavigation()
const loading = ref(false)
const stockList = ref<RepairToolsStock[]>([])

const filterKeyword = ref('')
const filterCategory = ref('')

/**
 * 判断是否可以新增入库（管理员或部门经理）
 */
const canInbound = () => {
  return userStore.isManager || userStore.isDepartmentManager
}

const existingToolNames = computed(() => {
  const names = new Set<string>()
  stockList.value.forEach((item) => {
    if (item.tool_name) {
      names.add(item.tool_name)
    }
  })
  return Array.from(names).sort()
})

const filteredStockList = computed(() => {
  let result = stockList.value
  if (filterKeyword.value) {
    const keyword = filterKeyword.value.toLowerCase()
    result = result.filter(
      (item) =>
        item.tool_name?.toLowerCase().includes(keyword) ||
        item.tool_id?.toLowerCase().includes(keyword) ||
        item.specification?.toLowerCase().includes(keyword)
    )
  }
  if (filterCategory.value) {
    result = result.filter((item) => item.category === filterCategory.value)
  }
  return result.sort((a, b) => {
    const aStock = a.stock || 0
    const bStock = b.stock || 0
    if (aStock === 0 && bStock !== 0) return -1
    if (aStock !== 0 && bStock === 0) return 1
    return 0
  })
})

const showAddPopup = ref(false)

const addForm = ref({
  id: 0,
  tool_name: '',
  category: '',
  specification: '',
  unit: '',
  stock: 0,
  min_stock: 0,
  location: '',
  remark: '',
})

/**
 * 监听工具名称变化，自动填充已有工具的信息
 */
watch(
  () => addForm.value.tool_name,
  (newName) => {
    if (newName && existingToolNames.value.includes(newName)) {
      const existingTool = stockList.value.find((item) => item.tool_name === newName)
      if (existingTool) {
        addForm.value.category = existingTool.category || ''
        addForm.value.specification = existingTool.specification || ''
        addForm.value.unit = existingTool.unit || ''
        addForm.value.min_stock = existingTool.min_stock || 0
        addForm.value.location = existingTool.location || ''
      }
    }
  }
)

const categoryList = ['电动工具', '手动工具', '测量工具', '焊接工具', '起重工具', '其他']

/**
 * 获取库存列表
 */
const fetchStockList = async () => {
  loading.value = true
  showLoadingToast({ message: '加载中...', forbidClick: true })
  try {
    const response = await repairToolsService.getStockList({ page: 0, size: 100 })
    if (response.code === 200) {
      stockList.value = response.data?.items || []
    }
  } catch (error) {
    console.error('Failed to fetch stock list:', error)
  } finally {
    loading.value = false
    closeToast()
  }
}

/**
 * 新增工具
 */
const handleAdd = () => {
  addForm.value = {
    id: 0,
    tool_name: '',
    category: '',
    specification: '',
    unit: '',
    stock: 0,
    min_stock: 0,
    location: '',
    remark: '',
  }
  showAddPopup.value = true
}

/**
 * 提交新增
 */
const handleSubmitAdd = async () => {
  if (
    !validateRequired([
      { key: 'tool_name', label: '工具名称', value: () => addForm.value.tool_name },
      { key: 'category', label: '工具分类', value: () => addForm.value.category },
      { key: 'unit', label: '单位', value: () => addForm.value.unit },
      { key: 'stock', label: '库存数量', value: () => addForm.value.stock },
    ])
  )
    return

  loading.value = true
  showLoadingToast({ message: '提交中...', forbidClick: true })

  try {
    const response = await repairToolsService.createStock(addForm.value)

    if (response.code === 200) {
      showSuccessToast('新增成功')
      showAddPopup.value = false
      fetchStockList()
    } else {
      forceShowFailToast(response.message || '操作失败')
    }
  } catch (error) {
    console.error('Failed to submit:', error)
    forceShowFailToast('操作失败，请重试')
  } finally {
    loading.value = false
    closeToast()
  }
}

/**
 * 获取库存样式
 */
const getStockClass = (item: RepairToolsStock) => {
  return (item.stock || 0) <= (item.min_stock || 0) ? 'stock-low' : 'stock-normal'
}

const handleBack = () => {
  goBack()
}

onMounted(() => {
  fetchStockList()
})
</script>

<template>
  <div class="repair-tools-stock-page">
    <van-nav-bar fixed placeholder @click-left="handleBack">
      <template #left>
        <div class="nav-left">
          <van-icon name="arrow-left" />
          <span>返回</span>
        </div>
      </template>
    </van-nav-bar>

    <div class="action-bar">
      <van-search
        v-model="filterKeyword"
        name="filter_keyword"
        placeholder="搜索工具名称/编号/规格"
        shape="round"
        class="search-input"
      />
      <van-field
        v-model="filterCategory"
        name="filter_category"
        label=""
        placeholder="分类筛选"
        class="category-filter"
      >
        <template #input>
          <select
            id="filter_category"
            v-model="filterCategory"
            name="filter_category"
            class="category-select-filter"
          >
            <option value="">全部分类</option>
            <option v-for="cat in categoryList" :key="cat" :value="cat">{{ cat }}</option>
          </select>
        </template>
      </van-field>
      <van-button v-if="canInbound()" type="primary" size="small" @click="handleAdd">
        新增入库
      </van-button>
    </div>

    <van-pull-refresh v-model="loading" @refresh="fetchStockList">
      <van-list :loading="loading" :finished="true">
        <div class="stock-list">
          <div v-for="item in filteredStockList" :key="item.id" class="stock-card">
            <div class="card-header">
              <span class="tool-name">{{ item.tool_name }}</span>
              <span :class="['stock-badge', getStockClass(item)]"> 库存: {{ item.stock }} </span>
            </div>
            <div class="card-body">
              <div class="info-row">
                <span class="label">工具编号</span>
                <span class="value">{{ item.tool_id }}</span>
              </div>
              <div class="info-row">
                <span class="label">工具分类</span>
                <span class="value">{{ item.category }}</span>
              </div>
              <div class="info-row">
                <span class="label">规格型号</span>
                <span class="value">{{ item.specification || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">单位</span>
                <span class="value">{{ item.unit }}</span>
              </div>
              <div class="info-row">
                <span class="label">最低库存</span>
                <span class="value">{{ item.min_stock }}</span>
              </div>
              <div class="info-row">
                <span class="label">存放位置</span>
                <span class="value">{{ item.location || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">最后入库</span>
                <span class="value">{{ formatDate(item.last_stock_time) }}</span>
              </div>
            </div>
          </div>
        </div>
        <van-empty v-if="!loading && filteredStockList.length === 0" description="暂无工具库存" />
      </van-list>
    </van-pull-refresh>

    <van-popup v-model:show="showAddPopup" position="bottom" round :style="{ height: '80%' }">
      <div class="popup-content">
        <div class="popup-header">
          <span class="popup-title">新增工具入库</span>
          <van-icon name="cross" @click="showAddPopup = false" />
        </div>
        <van-form ref="formRef">
          <van-cell-group inset>
            <van-field
              v-model="addForm.tool_name"
              name="tool_name"
              label="工具名称"
              placeholder="请输入或选择工具名称"
              required
            >
              <template #input>
                <input
                  v-model="addForm.tool_name"
                  list="toolNames"
                  placeholder="请输入或选择工具名称"
                  class="datalist-input"
                />
                <datalist id="toolNames">
                  <option v-for="name in existingToolNames" :key="name" :value="name" />
                </datalist>
              </template>
            </van-field>
            <van-field
              v-model="addForm.category"
              name="category"
              label="工具分类"
              placeholder="请选择分类"
              required
            >
              <template #input>
                <select
                  id="category"
                  v-model="addForm.category"
                  name="category"
                  class="category-select"
                >
                  <option value="">请选择分类</option>
                  <option v-for="cat in categoryList" :key="cat" :value="cat">{{ cat }}</option>
                </select>
              </template>
            </van-field>
            <van-field
              v-model="addForm.specification"
              name="specification"
              label="规格型号"
              placeholder="请输入规格型号"
            />
            <van-field
              v-model="addForm.unit"
              name="unit"
              label="单位"
              placeholder="如：个、把、台"
              required
            />
            <van-field
              v-model="addForm.stock"
              name="stock"
              type="number"
              label="库存数量"
              placeholder="请输入数量"
              required
            />
            <van-field
              v-model="addForm.min_stock"
              name="min_stock"
              type="number"
              label="最低库存"
              placeholder="预警阈值"
            />
            <van-field
              v-model="addForm.location"
              name="location"
              label="存放位置"
              placeholder="如：A区1号柜"
            />
            <van-field
              v-model="addForm.remark"
              name="remark"
              label="备注"
              placeholder="请输入备注"
              type="textarea"
              rows="2"
            />
          </van-cell-group>
        </van-form>
        <div class="popup-footer">
          <van-button type="primary" block :loading="loading" @click="handleSubmitAdd">
            确认
          </van-button>
        </div>
      </div>
    </van-popup>
  </div>
</template>

<style scoped>
.repair-tools-stock-page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.action-bar {
  padding: 12px 16px;
  background: var(--color-bg-card);
  border-bottom: 1px solid var(--color-border-light);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.search-input {
  padding: 0 !important;
}

.category-filter {
  padding: 0 !important;
}

.category-select-filter {
  width: 100%;
  padding: 8px 0;
  border: none;
  font-size: 14px;
  background: transparent;
}

.action-buttons {
  display: flex;
  justify-content: flex-end;
}

.stock-list {
  padding: 12px;
}

.stock-card {
  background: var(--color-bg-card);
  border-radius: 8px;
  margin-bottom: 12px;
  overflow: hidden;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: var(--color-bg-page);
  border-bottom: 1px solid var(--color-border-light);
}

.tool-name {
  font-weight: 600;
  color: var(--color-text-primary);
}

.stock-badge {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}

.stock-normal {
  background: var(--color-success-subtle);
  color: var(--color-success);
}

.stock-low {
  background: var(--color-danger-subtle);
  color: var(--color-danger);
}

.card-body {
  padding: 12px 16px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 6px 0;
  font-size: 13px;
}

.info-row .label {
  color: var(--color-text-secondary);
  flex-shrink: 0;
  width: 70px;
}

.info-row .value {
  color: var(--color-text-primary);
  text-align: right;
  flex: 1;
  margin-left: 12px;
  word-break: break-all;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--color-nav-text);
}

.popup-content {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.popup-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid var(--color-border-light);
}

.popup-title {
  font-size: 16px;
  font-weight: 500;
}

.popup-footer {
  padding: 16px;
  margin-top: auto;
}

.category-select {
  width: 100%;
  padding: 8px 0;
  border: none;
  font-size: 14px;
  background: transparent;
}

.datalist-input {
  width: 100%;
  padding: 8px 0;
  border: none;
  font-size: 14px;
  background: transparent;
  outline: none;
}

:deep(.van-cell-group--inset) {
  margin: 12px;
}
</style>
