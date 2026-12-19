<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import {
  showLoadingToast,
  closeToast,
  showSuccessToast,
  showConfirmDialog,
} from 'vant'
import { forceShowFailToast } from '../utils/forceShowToast'
import { repairToolsService, projectInfoService } from '../services'
import { formatDate } from '@sstcp/shared'
import { useUserStore } from '../stores/userStore'
const userStore = useUserStore()
import { useNavigation } from '../composables/useNavigation'
import { useFormValidation } from '../composables'
import type { RepairToolsUsage, RepairToolsStock, ProjectInfo } from '../types/api'

const { goBack } = useNavigation()
const { formRef, validateRequired } = useFormValidation()
const loading = ref(false)
const issueList = ref<RepairToolsUsage[]>([])
const toolStockList = ref<RepairToolsStock[]>([])
const projectList = ref<ProjectInfo[]>([])

const showIssuePopup = ref(false)
const selectedToolId = ref<number | null>(null)
const issueForm = ref({
  projectId: '',
  projectName: '',
  quantity: 1 as number,
  remark: '',
})

const filteredToolList = computed(() => {
  return toolStockList.value.filter((item) => (item.stock || 0) > 0)
})

const selectedTool = computed(() => {
  if (!selectedToolId.value) return null
  return toolStockList.value.find((item) => item.id === selectedToolId.value) || null
})

const maxQuantity = computed(() => {
  return selectedTool.value?.stock || 1
})

/**
 * 获取领用记录
 */
const fetchIssueList = async () => {
  loading.value = true
  showLoadingToast({ message: '加载中...', forbidClick: true })
  try {
    const response = await repairToolsService.getIssueList({ page: 0, size: 100 })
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
 * 获取工具库存列表
 */
const fetchToolStockList = async () => {
  try {
    const response = await repairToolsService.getStockList({ page: 0, size: 500 })
    if (response.code === 200) {
      toolStockList.value = response.data?.items || []
    }
  } catch (error) {
    console.error('Failed to fetch tool stock list:', error)
  }
}

/**
 * 获取项目列表（根据用户权限自动过滤）
 */
const fetchProjectList = async () => {
  try {
    const response = await projectInfoService.getAll()
    if (response.code === 200) {
      projectList.value = response.data || []
    }
  } catch (error) {
    console.error('Failed to fetch project list:', error)
  }
}

/**
 * 提交领用
 */
const handleSubmitIssue = async () => {
  const valid = validateRequired([
    { key: 'selectedTool', label: '工具', value: () => selectedTool.value, message: '请选择工具' },
    {
      key: 'projectId',
      label: '项目',
      value: () => issueForm.value.projectId,
      message: '请选择项目',
    },
    {
      key: 'quantity',
      label: '领用数量',
      value: () => issueForm.value.quantity,
      message: '请输入领用数量',
    },
  ])
  if (!valid) return
  if (!selectedTool.value) return

  try {
    await showConfirmDialog({
      title: '确认领用',
      message: `确认领用 ${selectedTool.value.tool_name} ${issueForm.value.quantity}件?`,
    })
  } catch {
    return
  }

  loading.value = true
  showLoadingToast({ message: '提交中...', forbidClick: true })

  try {
    const tool = selectedTool.value
    const response = await repairToolsService.issue({
      tool_id: tool.tool_id || String(tool.id),
      tool_name: tool.tool_name,
      specification: tool.specification || null,
      quantity: issueForm.value.quantity,
      user_name: userStore.currentUser?.name,
      project_id: issueForm.value.projectId || null,
      project_name: issueForm.value.projectName || null,
      remark: issueForm.value.remark || null,
    })

    if (response.code === 200) {
      showSuccessToast('领用成功')
      showIssuePopup.value = false
      selectedToolId.value = null
      issueForm.value = {
        projectId: '',
        projectName: '',
        quantity: 1,
        remark: '',
      }
      fetchIssueList()
      fetchToolStockList()
    } else {
      forceShowFailToast(response.message || '领用失败')
    }
  } catch (error) {
    console.error('Failed to submit:', error)
    forceShowFailToast('领用失败，请重试')
  } finally {
    loading.value = false
    closeToast()
  }
}

/**
 * 获取状态样式
 */
const getStatusClass = (status: string) => {
  if (status === '已领用' || status === '待归还') return 'status-issued'
  return 'status-returned'
}

const handleBack = () => {
  goBack()
}

onMounted(() => {
  fetchIssueList()
  fetchToolStockList()
  fetchProjectList()
})
</script>

<template>
  <div class="repair-tools-issue-page">
    <van-nav-bar fixed placeholder @click-left="handleBack">
      <template #left>
        <div class="nav-left">
          <van-icon name="arrow-left" />
          <span>返回</span>
        </div>
      </template>
    </van-nav-bar>

    <div class="action-bar">
      <van-button type="primary" size="small" @click="showIssuePopup = true"> 新增领用 </van-button>
    </div>

    <van-pull-refresh v-model="loading" @refresh="fetchIssueList">
      <van-list :loading="loading" :finished="true">
        <div class="issue-list">
          <div v-for="item in issueList" :key="item.id" class="issue-card">
            <div class="card-header">
              <span class="tool-name">{{ item.tool_name }}</span>
              <span :class="['status-badge', getStatusClass(item.status)]">
                {{ item.status }}
              </span>
            </div>
            <div class="card-body">
              <div class="info-row">
                <span class="label">工具编号</span>
                <span class="value">{{ item.tool_id }}</span>
              </div>
              <div class="info-row">
                <span class="label">规格型号</span>
                <span class="value">{{ item.specification || '-' }}</span>
              </div>
              <div class="info-row">
                <span class="label">领用数量</span>
                <span class="value">{{ item.quantity }}</span>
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
          </div>
        </div>
        <van-empty v-if="!loading && issueList.length === 0" description="暂无领用记录" />
      </van-list>
    </van-pull-refresh>

    <van-popup v-model:show="showIssuePopup" position="bottom" round :style="{ height: '85%' }">
      <div class="popup-content">
        <div class="popup-header">
          <span class="popup-title">新增维修工具领用</span>
          <van-icon name="cross" @click="showIssuePopup = false" />
        </div>

        <div class="popup-body">
          <van-form ref="formRef">
            <van-cell-group inset>
              <van-field name="选择工具" label="选择工具" placeholder="请选择工具" required>
                <template #input>
                  <select
                    v-model="selectedToolId"
                    class="tool-select"
                    @change="issueForm.quantity = 1"
                  >
                    <option :value="null">请选择工具</option>
                    <option v-for="item in filteredToolList" :key="item.id" :value="item.id">
                      {{ item.tool_name }}
                      {{ item.specification ? `(${item.specification})` : '' }} - 库存:
                      {{ item.stock }}
                    </option>
                  </select>
                </template>
              </van-field>
              <van-field
                name="工具名称"
                :model-value="selectedTool?.tool_name || ''"
                label="工具名称"
                placeholder="请选择工具"
                readonly
              />
              <van-field
                name="工具编号"
                :model-value="selectedTool?.tool_id || ''"
                label="工具编号"
                readonly
              />
              <van-field
                name="规格型号"
                :model-value="selectedTool?.specification || ''"
                label="规格型号"
                readonly
              />
              <van-field
                name="库存数量"
                :model-value="selectedTool?.stock || 0"
                label="库存数量"
                readonly
              />
              <van-field name="领用数量" label="领用数量" required>
                <template #input>
                  <van-stepper
                    v-model="issueForm.quantity"
                    :min="1"
                    :max="maxQuantity"
                    theme="round"
                    button-size="22"
                  />
                </template>
              </van-field>
              <van-field
                v-model="issueForm.projectName"
                name="project_name"
                label="所属项目"
                placeholder="请选择项目"
                required
              >
                <template #input>
                  <select
                    v-model="issueForm.projectId"
                    class="project-select"
                    @change="
                      () => {
                        const project = projectList.find(
                          (p) => p.project_id === issueForm.projectId
                        )
                        issueForm.projectName = project ? project.project_name : ''
                      }
                    "
                  >
                    <option value="">请选择项目</option>
                    <option
                      v-for="project in projectList"
                      :key="project.project_id"
                      :value="project.project_id"
                    >
                      {{ project.project_name }}
                    </option>
                  </select>
                </template>
              </van-field>
              <van-field
                v-model="issueForm.remark"
                name="remark"
                label="备注"
                placeholder="请输入备注"
                type="textarea"
                rows="2"
              />
            </van-cell-group>
          </van-form>
        </div>

        <div class="popup-footer">
          <van-button type="primary" block :loading="loading" @click="handleSubmitIssue">
            确认领用
          </van-button>
        </div>
      </div>
    </van-popup>
  </div>
</template>

<style scoped>
.repair-tools-issue-page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.action-bar {
  padding: 12px 16px;
  background: var(--color-bg-card);
  border-bottom: 1px solid var(--color-border-light);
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

.status-issued {
  background: var(--color-warning-subtle);
  color: var(--color-accent-dark);
}

.status-returned {
  background: var(--color-success-subtle);
  color: var(--color-success);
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
  flex-shrink: 0;
}

.popup-title {
  font-size: 16px;
  font-weight: 500;
}

.popup-body {
  flex: 1;
  overflow-y: auto;
}

.popup-footer {
  padding: 16px;
  flex-shrink: 0;
  border-top: 1px solid var(--color-border-light);
}

.project-select,
.tool-select {
  width: 100%;
  padding: 8px 0;
  border: none;
  font-size: 14px;
  background: transparent;
}

:deep(.van-pull-refresh) {
  min-height: calc(100vh - 92px);
}

:deep(.van-cell-group--inset) {
  margin: 12px;
}
</style>
