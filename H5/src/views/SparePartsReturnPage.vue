<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import {
  showLoadingToast,
  closeToast,
  showSuccessToast,
  showConfirmDialog,
} from 'vant'
import { forceShowFailToast } from '../utils/forceShowToast'
import { sparePartsService } from '../services'
import { formatDate } from '@sstcp/shared'
import { useNavigation } from '../composables/useNavigation'
import { useFormValidation } from '../composables'
import type { SparePartsUsage } from '../types/api'

const { goBack } = useNavigation()
const { formRef, validateRequired } = useFormValidation()
const loading = ref(false)
const usageList = ref<SparePartsUsage[]>([])

const showReturnPopup = ref(false)
const selectedItem = ref<SparePartsUsage | null>(null)
const returnForm = ref({
  returnQuantity: 1 as number,
})

const maxReturnQuantity = computed(() => {
  if (!selectedItem.value) return 1
  return selectedItem.value.quantity - (selectedItem.value.return_quantity || 0)
})

/**
 * 获取待归还的领用记录
 */
const fetchUsageList = async () => {
  loading.value = true
  showLoadingToast({ message: '加载中...', forbidClick: true })
  try {
    const response = await sparePartsService.getUsageList({
      page: 0,
      pageSize: 100,
      status: '待归还',
    })
    if (response.code === 200) {
      usageList.value = response.data?.items || []
    }
  } catch (error) {
    console.error('Failed to fetch usage list:', error)
  } finally {
    loading.value = false
    closeToast()
  }
}

/**
 * 打开归还弹窗
 */
const handleOpenReturn = (item: SparePartsUsage) => {
  selectedItem.value = item
  returnForm.value.returnQuantity = 1
  showReturnPopup.value = true
}

/**
 * 提交归还
 */
const handleSubmitReturn = async () => {
  const valid = validateRequired([
    {
      key: 'selectedItem',
      label: '备品备件',
      value: () => selectedItem.value,
      message: '请选择要归还的备品备件',
    },
    {
      key: 'returnQuantity',
      label: '归还数量',
      value: () => returnForm.value.returnQuantity,
      message: '请输入归还数量',
    },
  ])
  if (!valid) return
  if (!selectedItem.value) return
  if (returnForm.value.returnQuantity > maxReturnQuantity.value) {
    forceShowFailToast('归还数量不能超过待归还数量')
    return
  }

  try {
    await showConfirmDialog({
      title: '确认归还',
      message: `确认归还 ${selectedItem.value.productName} ${returnForm.value.returnQuantity}${selectedItem.value.unit}?`,
    })
  } catch {
    return
  }

  loading.value = true
  showLoadingToast({ message: '提交中...', forbidClick: true })

  try {
    const response = await sparePartsService.returnSpare(selectedItem.value.id, {
      return_quantity: returnForm.value.returnQuantity,
    })

    if (response.code === 200) {
      showSuccessToast('归还成功')
      showReturnPopup.value = false
      selectedItem.value = null
      returnForm.value = {
        returnQuantity: 1,
      }
      fetchUsageList()
    } else {
      forceShowFailToast(response.message || '归还失败')
    }
  } catch (error) {
    console.error('Failed to submit:', error)
    forceShowFailToast('归还失败，请重试')
  } finally {
    loading.value = false
    closeToast()
  }
}

/**
 * 获取待归还数量
 */
const getPendingReturn = (item: SparePartsUsage | null) => {
  if (!item) return 0
  return item.quantity - (item.return_quantity || 0)
}

const handleBack = () => {
  goBack()
}

onMounted(() => {
  fetchUsageList()
})
</script>

<template>
  <div class="spare-parts-return-page">
    <van-nav-bar fixed placeholder @click-left="handleBack">
      <template #left>
        <div class="nav-left">
          <van-icon name="arrow-left" />
          <span>返回</span>
        </div>
      </template>
    </van-nav-bar>

    <van-pull-refresh v-model="loading" @refresh="fetchUsageList">
      <van-list :loading="loading" :finished="true">
        <div class="usage-list">
          <div v-for="item in usageList" :key="item.id" class="usage-card">
            <div class="card-header">
              <span class="product-name">{{ item.productName }}</span>
              <span class="status-badge status-pending">
                待归还 {{ getPendingReturn(item) }} {{ item.unit }}
              </span>
            </div>
            <div class="card-body">
              <div class="info-row">
                <span class="label">项目编号</span>
                <span class="value">{{ item.project_id || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">项目名称</span>
                <span class="value">{{ item.projectName || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">品牌</span>
                <span class="value">{{ item.brand || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">产品型号</span>
                <span class="value">{{ item.model || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">领用数量</span>
                <span class="value">{{ item.quantity }} {{ item.unit }}</span>
              </div>
              <div class="info-row">
                <span class="label">已归还</span>
                <span class="value returned">{{ item.return_quantity || 0 }} {{ item.unit }}</span>
              </div>
              <div class="info-row">
                <span class="label">运维人员</span>
                <span class="value">{{ item.userName }}</span>
              </div>
              <div class="info-row">
                <span class="label">领用时间</span>
                <span class="value">{{ formatDate(item.issueTime) }}</span>
              </div>
            </div>
            <div class="card-footer">
              <van-button type="primary" size="small" @click="handleOpenReturn(item)">
                归还
              </van-button>
            </div>
          </div>
        </div>
        <van-empty v-if="!loading && usageList.length === 0" description="暂无待归还备品备件" />
      </van-list>
    </van-pull-refresh>

    <van-popup v-model:show="showReturnPopup" position="bottom" round :style="{ height: '60%' }">
      <div class="popup-content">
        <div class="popup-header">
          <span class="popup-title">归还备品备件</span>
          <van-icon name="cross" @click="showReturnPopup = false" />
        </div>

        <div class="popup-body">
          <van-form ref="formRef">
            <van-cell-group inset>
              <van-field
                name="产品名称"
                :model-value="selectedItem?.productName || ''"
                label="产品名称"
                readonly
              />
              <van-field
                name="品牌"
                :model-value="selectedItem?.brand || '-'"
                label="品牌"
                readonly
              />
              <van-field
                name="产品型号"
                :model-value="selectedItem?.model || '-'"
                label="产品型号"
                readonly
              />
              <van-field
                name="所属项目"
                :model-value="selectedItem?.projectName || '-'"
                label="所属项目"
                readonly
              />
              <van-field
                name="领用数量"
                :model-value="selectedItem?.quantity || 0"
                label="领用数量"
                readonly
              >
                <template #extra>
                  <span class="unit-text">{{ selectedItem?.unit }}</span>
                </template>
              </van-field>
              <van-field
                name="已归还"
                :model-value="selectedItem?.return_quantity || 0"
                label="已归还"
                readonly
              >
                <template #extra>
                  <span class="unit-text">{{ selectedItem?.unit }}</span>
                </template>
              </van-field>
              <van-field
                name="待归还"
                :model-value="getPendingReturn(selectedItem)"
                label="待归还"
                readonly
              >
                <template #extra>
                  <span class="unit-text">{{ selectedItem?.unit }}</span>
                </template>
              </van-field>
              <van-field name="归还数量" label="归还数量" required>
                <template #input>
                  <van-stepper
                    v-model="returnForm.returnQuantity"
                    :min="1"
                    :max="maxReturnQuantity"
                    theme="round"
                    button-size="22"
                  />
                </template>
                <template #extra>
                  <span class="unit-text">{{ selectedItem?.unit }}</span>
                </template>
              </van-field>
            </van-cell-group>
          </van-form>
        </div>

        <div class="popup-footer">
          <van-button type="primary" block :loading="loading" @click="handleSubmitReturn">
            确认归还
          </van-button>
        </div>
      </div>
    </van-popup>
  </div>
</template>

<style scoped>
.spare-parts-return-page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.usage-list {
  padding: 12px;
}

.usage-card {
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

.product-name {
  font-weight: 600;
  color: var(--color-text-primary);
}

.status-badge {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.status-pending {
  background: var(--color-warning-subtle);
  color: var(--color-accent-dark);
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

.info-row .value.returned {
  color: var(--color-success);
  font-weight: 500;
}

.card-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 12px 16px;
  border-top: 1px solid var(--color-border-light);
}

.card-footer .van-button {
  min-width: 80px;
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
  flex-shrink: 0;
}

.popup-title {
  font-size: 16px;
  font-weight: 500;
}

.popup-body {
  flex: 1;
  overflow-y: auto;
  padding-top: 12px;
}

.popup-footer {
  padding: 16px;
  flex-shrink: 0;
  border-top: 1px solid var(--color-border-light);
}

.unit-text {
  color: var(--color-text-secondary);
  font-size: 12px;
  margin-left: 4px;
}

:deep(.van-pull-refresh) {
  min-height: calc(100vh - 46px);
}

:deep(.van-cell-group--inset) {
  margin: 12px;
}
</style>
