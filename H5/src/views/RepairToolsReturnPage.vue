<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import {
  showLoadingToast,
  closeToast,
  showSuccessToast,
  showConfirmDialog,
} from 'vant'
import { forceShowFailToast } from '../utils/forceShowToast'
import { repairToolsService } from '../services'
import { formatDate } from '@sstcp/shared'
import { useNavigation } from '../composables/useNavigation'
import { useFormValidation } from '../composables'
import type { RepairToolsUsage } from '../types/api'

const { goBack } = useNavigation()
const { formRef, validateRequired } = useFormValidation()
const loading = ref(false)
const issueList = ref<RepairToolsUsage[]>([])

const showReturnPopup = ref(false)
const selectedItem = ref<RepairToolsUsage | null>(null)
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
const fetchIssueList = async () => {
  loading.value = true
  showLoadingToast({ message: '加载中...', forbidClick: true })
  try {
    const response = await repairToolsService.getIssueList({ page: 0, size: 100, status: '待归还' })
    if (response.code === 200) {
      issueList.value = response.data?.items || []
    }
  } catch (error) {
    console.error('Failed to fetch issue list:', error)
  } finally {
    loading.value = false
    closeToast()
  }
}

/**
 * 打开归还弹窗
 */
const handleOpenReturn = (item: RepairToolsUsage) => {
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
      label: '工具',
      value: () => selectedItem.value,
      message: '请选择要归还的工具',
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
      message: `确认归还 ${selectedItem.value.tool_name} ${returnForm.value.returnQuantity}件?`,
    })
  } catch {
    return
  }

  loading.value = true
  showLoadingToast({ message: '提交中...', forbidClick: true })

  try {
    const response = await repairToolsService.returnTool(selectedItem.value.id, {
      return_quantity: returnForm.value.returnQuantity,
    })

    if (response.code === 200) {
      showSuccessToast('归还成功')
      showReturnPopup.value = false
      selectedItem.value = null
      returnForm.value = {
        returnQuantity: 1,
      }
      fetchIssueList()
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
const getPendingReturn = (item: RepairToolsUsage | null) => {
  if (!item) return 0
  return item.quantity - (item.return_quantity || 0)
}

const handleBack = () => {
  goBack()
}

onMounted(() => {
  fetchIssueList()
})
</script>

<template>
  <div class="repair-tools-return-page">
    <van-nav-bar fixed placeholder @click-left="handleBack">
      <template #left>
        <div class="nav-left">
          <van-icon name="arrow-left" />
          <span>返回</span>
        </div>
      </template>
    </van-nav-bar>

    <van-pull-refresh v-model="loading" @refresh="fetchIssueList">
      <van-list :loading="loading" :finished="true">
        <div class="issue-list">
          <div v-for="item in issueList" :key="item.id" class="issue-card">
            <div class="card-header">
              <span class="tool-name">{{ item.tool_name }}</span>
              <span class="status-badge status-pending">
                {{ item.status || '待归还' }} {{ getPendingReturn(item) }} 件
              </span>
            </div>
            <div class="card-body">
              <div class="info-row">
                <span class="label">工具编号</span>
                <span class="value">{{ item.tool_id || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">规格型号</span>
                <span class="value">{{ item.specification || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">领用数量</span>
                <span class="value">{{ item.quantity }} 件</span>
              </div>
              <div class="info-row">
                <span class="label">已归还</span>
                <span class="value returned">{{ item.return_quantity || 0 }} 件</span>
              </div>
              <div class="info-row">
                <span class="label">运维人员</span>
                <span class="value">{{ item.user_name || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">领用时间</span>
                <span class="value">{{ formatDate(item.issue_time) || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">所属项目</span>
                <span class="value">{{ item.project_name || '-' }}</span>
              </div>
            </div>
            <div class="card-footer">
              <van-button type="primary" size="small" @click="handleOpenReturn(item)">
                归还
              </van-button>
            </div>
          </div>
        </div>
        <van-empty v-if="!loading && issueList.length === 0" description="暂无待归还工具" />
      </van-list>
    </van-pull-refresh>

    <van-popup v-model:show="showReturnPopup" position="bottom" round :style="{ height: '50%' }">
      <div class="popup-content">
        <div class="popup-header">
          <span class="popup-title">归还工具</span>
          <van-icon name="cross" @click="showReturnPopup = false" />
        </div>

        <div class="popup-body">
          <van-form ref="formRef">
            <van-cell-group inset>
              <van-field
                name="工具名称"
                :model-value="selectedItem?.tool_name || ''"
                label="工具名称"
                readonly
              />
              <van-field
                name="规格型号"
                :model-value="selectedItem?.specification || '-'"
                label="规格型号"
                readonly
              />
              <van-field
                name="领用数量"
                :model-value="selectedItem?.quantity || 0"
                label="领用数量"
                readonly
              />
              <van-field
                name="已归还"
                :model-value="selectedItem?.return_quantity || 0"
                label="已归还"
                readonly
              />
              <van-field
                name="待归还"
                :model-value="getPendingReturn(selectedItem)"
                label="待归还"
                readonly
              />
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
.repair-tools-return-page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.issue-list {
  padding: 12px;
}

.issue-card {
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

:deep(.van-pull-refresh) {
  min-height: calc(100vh - 46px);
}

:deep(.van-cell-group--inset) {
  margin: 12px;
}
</style>
