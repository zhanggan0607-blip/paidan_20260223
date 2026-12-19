<template>
  <div class="maintenance-log-page">
    <div class="content">
      <div class="search-section">
        <div class="search-form">
          <div class="search-row">
            <div class="search-item">
              <label
                for="search_projectName"
                class="search-label"
              >项目名称：</label>
              <SearchInput
                v-model="filters.project"
                input-id="search_projectName"
                field-key="MaintenanceLogList_project"
                placeholder="请输入项目名称"
                @input="handleSearch"
              />
            </div>
            <div class="search-item">
              <label class="search-label">日志日期：</label>
              <input
                v-model="filters.logDate"
                type="date"
                class="search-input"
                @change="handleSearch"
              >
            </div>
            <div
              v-if="canViewAll"
              class="search-item"
            >
              <label
                for="search_submitter"
                class="search-label"
              >提交人：</label>
              <SearchInput
                v-model="filters.createdBy"
                input-id="search_submitter"
                field-key="MaintenanceLogList_created_by"
                placeholder="请输入提交人"
                @input="handleSearch"
              />
            </div>
          </div>
        </div>
      </div>

      <div class="table-section">
        <table class="data-table">
          <thead>
            <tr>
              <th>序号</th>
              <th>日志编号</th>
              <th>项目名称</th>
              <th>项目编号</th>
              <th>日志类型</th>
              <th>日志日期</th>
              <th>工作内容</th>
              <th v-if="canViewAll">
                提交人
              </th>
              <th>提交时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td
                :colspan="canViewAll ? 10 : 9"
                style="text-align: center; padding: 20px"
              >
                加载中...
              </td>
            </tr>
            <tr v-else-if="dataList.length === 0">
              <td
                :colspan="canViewAll ? 10 : 9"
                style="text-align: center; padding: 20px"
              >
                暂无数据
              </td>
            </tr>
            <tr
              v-for="(item, index) in dataList"
              v-else
              :key="item.id"
              :class="{ 'even-row': index % 2 === 0 }"
            >
              <td>{{ (currentPage - 1) * pageSize + index + 1 }}</td>
              <td class="log-id-cell">
                {{ item.log_id }}
              </td>
              <td>{{ item.project_name }}</td>
              <td>{{ item.project_id }}</td>
              <td>
                <span
                  class="log-type-tag"
                  :class="item.log_type"
                >
                  {{ getLogTypeName(item.log_type) }}
                </span>
              </td>
              <td>{{ formatDate(item.log_date) }}</td>
              <td class="content-cell">
                <span
                  class="content-text"
                  :title="item.work_content"
                >
                  {{ truncateContent(item.work_content) }}
                </span>
              </td>
              <td v-if="canViewAll">
                {{ item.created_by || '-' }}
              </td>
              <td>{{ formatDateTime(item.created_at) }}</td>
              <td class="action-cell">
                <a
                  href="#"
                  class="action-link action-view"
                  @click.prevent="handleView(item)"
                >查看</a>
                <a
                  v-if="canViewAll && (!item.status || item.status === 'submitted')"
                  href="#"
                  class="action-link action-reject"
                  @click.prevent="handleReject(item)"
                >退回</a>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="pagination-section">
        <div class="pagination-info">
          共 {{ total }} 条记录
        </div>
        <div class="pagination-controls">
          <button
            class="page-btn page-nav"
            :disabled="currentPage === 1"
            @click="handlePageChange(currentPage - 1)"
          >
            &lt;
          </button>
          <button
            v-for="page in displayedPages"
            :key="page"
            class="page-btn page-num"
            :class="{ active: page === currentPage }"
            @click="handlePageChange(page)"
          >
            {{ page }}
          </button>
          <button
            class="page-btn page-nav"
            :disabled="currentPage >= totalPages"
            @click="handlePageChange(currentPage + 1)"
          >
            &gt;
          </button>
          <select
            id="pageSize"
            v-model="pageSize"
            name="pageSize"
            class="page-select"
            @change="handlePageSizeChange"
          >
            <option value="10">
              10 条 / 页
            </option>
            <option value="20">
              20 条 / 页
            </option>
            <option value="50">
              50 条 / 页
            </option>
          </select>
          <div class="page-jump">
            <span>跳至</span>
            <input
              id="jumpPage"
              v-model="jumpPage"
              name="jumpPage"
              type="number"
              class="page-input"
              min="1"
              :max="totalPages"
              aria-label="跳转页码"
            >
            <span>页</span>
            <button
              class="page-btn page-go"
              @click="handleJump"
            >
              Go
            </button>
          </div>
        </div>
      </div>
    </div>

    <div
      v-if="showDetailModal"
      class="modal-overlay"
      @click.self="closeDetailModal"
    >
      <div class="modal-content modal-content-large">
        <div class="modal-header">
          <h3>日志详情</h3>
          <button
            class="close-btn"
            @click="closeDetailModal"
          >
            &times;
          </button>
        </div>
        <div
          v-if="detailData"
          class="modal-body"
        >
          <div class="detail-section">
            <div class="detail-row">
              <div class="detail-item">
                <span class="detail-label">日志编号</span>
                <div class="detail-value">
                  {{ detailData.log_id }}
                </div>
              </div>
              <div class="detail-item">
                <span class="detail-label">日志类型</span>
                <div class="detail-value">
                  <span
                    class="log-type-tag"
                    :class="detailData.log_type"
                  >
                    {{ getLogTypeName(detailData.log_type) }}
                  </span>
                </div>
              </div>
            </div>
            <div class="detail-row">
              <div class="detail-item">
                <span class="detail-label">项目名称</span>
                <div class="detail-value">
                  {{ detailData.project_name }}
                </div>
              </div>
              <div class="detail-item">
                <span class="detail-label">项目编号</span>
                <div class="detail-value">
                  {{ detailData.project_id }}
                </div>
              </div>
            </div>
            <div class="detail-row">
              <div class="detail-item">
                <span class="detail-label">日志日期</span>
                <div class="detail-value">
                  {{ formatDate(detailData.log_date) }}
                </div>
              </div>
              <div class="detail-item">
                <span class="detail-label">提交时间</span>
                <div class="detail-value">
                  {{ formatDateTime(detailData.created_at) }}
                </div>
              </div>
            </div>
            <div class="detail-row full-width">
              <div class="detail-item">
                <span class="detail-label">工作内容</span>
                <div class="detail-value content-full">
                  {{ detailData.work_content || '-' }}
                </div>
              </div>
            </div>
            <div class="detail-row full-width">
              <div class="detail-item">
                <span class="detail-label">备注</span>
                <div class="detail-value content-full">
                  {{ detailData.remark || '-' }}
                </div>
              </div>
            </div>
            <div
              v-if="parseImages(detailData.images).length > 0"
              class="detail-row full-width"
            >
              <div class="detail-item">
                <span class="detail-label">现场照片</span>
                <div class="detail-images">
                  <img
                    v-for="(img, index) in parseImages(detailData.images)"
                    :key="index"
                    :src="getFullImageUrl(img)"
                    alt="现场照片"
                    class="detail-image"
                    loading="lazy"
                    @click="previewImage(img)"
                  >
                </div>
              </div>
            </div>
          </div>

          <div
            v-if="operationLogs.length > 0"
            class="operation-log-section"
          >
            <div class="section-title">
              内部确认区
            </div>
            <div class="timeline">
              <div
                v-for="(log, index) in operationLogs"
                :key="log.id"
                class="timeline-item"
                :class="{ last: index === operationLogs.length - 1 }"
              >
                <div class="timeline-dot" />
                <div class="timeline-content">
                  <span class="timeline-time">{{ formatOperationTime(log.created_at) }}</span>
                  <span class="timeline-operator">{{ log.operator_name }}</span>
                  <span class="timeline-action">{{ log.operation_type_name }}</span>
                </div>
              </div>
            </div>
          </div>
          <div
            v-else-if="!loadingLogs"
            class="operation-log-section"
          >
            <div class="section-title">
              内部确认区
            </div>
            <div class="no-logs">
              暂无操作记录
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button
            class="cancel-btn"
            @click="closeDetailModal"
          >
            关闭
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="showImagePreview"
      class="image-preview-overlay"
      @click="closeImagePreview"
    >
      <img
        :src="getFullImageUrl(previewImageUrl)"
        alt="预览图片"
        class="preview-image"
        loading="lazy"
      >
    </div>

    <div
      v-if="showRejectModal"
      class="modal-overlay"
      @click.self="closeRejectModal"
    >
      <div class="modal-content modal-content-small">
        <div class="modal-header">
          <h3>退回确认</h3>
          <button
            class="close-btn"
            @click="closeRejectModal"
          >
            &times;
          </button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label
              for="rejectReason"
              class="form-label"
            >退回原因 <span class="required">*</span></label>
            <textarea
              id="rejectReason"
              v-model="rejectReason"
              name="rejectReason"
              class="form-textarea"
              placeholder="请输入退回原因（10-500字符）"
              rows="4"
            />
          </div>
        </div>
        <div class="modal-footer">
          <button
            class="cancel-btn"
            @click="closeRejectModal"
          >
            取消
          </button>
          <button
            class="confirm-btn reject"
            :disabled="submitting"
            @click="confirmReject"
          >
            {{ submitting ? '处理中...' : '确认退回' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, computed, onMounted, onUnmounted } from 'vue'
import { request } from '@/api/request'
import type { ApiResponse, PaginatedResponse } from '@/types/api'
import { useUserStore } from '@/stores/userStore'
import { formatDate, formatDateTime } from '@/config/constants'
import { SearchInput, getFullImageUrl } from '@sstcp/shared'
import { ElMessage } from 'element-plus'
import { forceShowWarning } from '../utils/message'

/**
 * 维保日志项接口定义
 */
interface MaintenanceLogItem {
  id: number
  log_id: string
  project_id: string
  project_name: string
  log_type: string
  log_date: string
  work_content: string
  images: string[] | string | null
  remark: string
  status: string
  reject_reason: string
  created_by: string
  created_at: string
  updated_at: string
}

/**
 * 操作日志项接口定义
 */
interface OperationLogItem {
  id: number
  work_order_type: string
  work_order_id: number
  work_order_no: string
  operator_name: string
  operator_id: number | null
  operation_type_code: string
  operation_type_name: string
  operation_remark: string | null
  created_at: string
}

export default defineComponent({
  name: 'MaintenanceLogList',
  components: {
    SearchInput,
  },
  setup() {
    const userStore = useUserStore()
    const loading = ref(false)
    const dataList = ref<MaintenanceLogItem[]>([])
    const total = ref(0)
    const currentPage = ref(1)
    const pageSize = ref(10)
    const jumpPage = ref(1)
    const showDetailModal = ref(false)
    const detailData = ref<MaintenanceLogItem | null>(null)
    const showImagePreview = ref(false)
    const previewImageUrl = ref('')
    const operationLogs = ref<OperationLogItem[]>([])
    const loadingLogs = ref(false)
    const showRejectModal = ref(false)
    const rejectReason = ref('')
    const pendingRejectItem = ref<MaintenanceLogItem | null>(null)
    const submitting = ref(false)

    const filters = ref({
      project: '',
      logDate: '',
      createdBy: '',
    })

    const isAdmin = computed(() => {
      return userStore.isAdmin()
    })

    const isDepartmentManager = computed(() => {
      return userStore.isDepartmentManager()
    })

    const canViewAll = computed(() => {
      return isAdmin.value || isDepartmentManager.value
    })

    const totalPages = computed(() => {
      return Math.ceil(total.value / pageSize.value) || 1
    })

    /**
     * 计算显示的页码
     */
    const displayedPages = computed(() => {
      const pages: number[] = []
      const start = Math.max(1, currentPage.value - 2)
      const end = Math.min(totalPages.value, start + 4)
      for (let i = start; i <= end; i++) {
        pages.push(i)
      }
      return pages
    })

    /**
     * 获取日志类型名称
     */
    const getLogTypeName = (logType: string) => {
      const typeMap: Record<string, string> = {
        maintenance: '维修日志',
        spot: '维修日志',
        repair: '维修日志',
      }
      return typeMap[logType] || '维修日志'
    }

    /**
     * 截断内容
     */
    const truncateContent = (content: string) => {
      if (!content) return '-'
      if (content.length > 30) {
        return content.substring(0, 30) + '...'
      }
      return content
    }

    /**
     * 解析图片URL列表
     */
    const parseImages = (images: unknown): string[] => {
      if (!images) return []
      if (Array.isArray(images)) return images.filter((url): url is string => typeof url === 'string' && !!url.trim())
      if (typeof images !== 'string') return []
      try {
        const parsed = JSON.parse(images)
        if (Array.isArray(parsed)) {
          return parsed.filter((url): url is string => typeof url === 'string' && !!url.trim())
        }
        return []
      } catch {
        return images.split(',').filter((url: string) => url.trim())
      }
    }

    /**
     * 加载数据
     */
    const loadData = async () => {
      loading.value = true
      try {
        const params: Record<string, any> = {
          page: currentPage.value - 1,
          size: pageSize.value,
        }
        if (filters.value.project) params.project_name = filters.value.project
        if (filters.value.logDate) params.log_date = filters.value.logDate

        // 管理员和部门经理能看到所有数据，支持按提交人筛选
        if (canViewAll.value) {
          if (filters.value.createdBy) params.created_by = filters.value.createdBy
        } else {
          // 普通员工只能看到自己的数据
          const user = userStore.currentUser
          if (user && user.name) {
            params.created_by = user.name
          }
        }

        const response = (await request.get('/maintenance-log', {
          params,
        })) as unknown as PaginatedResponse<MaintenanceLogItem>

        if (response && response.code === 200 && response.data) {
          dataList.value = response.data.items || response.data.content || []
          total.value = response.data.total || response.data.totalElements || 0
        }
      } catch (error) {
        console.error('加载维保日志数据失败:', error)
      } finally {
        loading.value = false
      }
    }

    /**
     * 搜索
     */
    const handleSearch = () => {
      currentPage.value = 1
      loadData()
    }

    /**
     * 查看详情
     */
    const handleView = async (item: MaintenanceLogItem) => {
      detailData.value = item
      showDetailModal.value = true
      // 获取操作日志
      await fetchOperationLogs(item.id)
    }

    /**
     * 获取操作日志
     */
    const fetchOperationLogs = async (logId: number) => {
      loadingLogs.value = true
      try {
        const response = (await request.get(
          `/maintenance-log/${logId}/operation-logs`
        )) as unknown as ApiResponse<OperationLogItem[]>
        if (response.code === 200) {
          operationLogs.value = response.data || []
        }
      } catch (error) {
        console.error('获取操作日志失败:', error)
        operationLogs.value = []
      } finally {
        loadingLogs.value = false
      }
    }

    /**
     * 格式化操作时间
     */
    const formatOperationTime = (dateStr: string) => {
      if (!dateStr) return '-'
      const date = new Date(dateStr)
      const year = date.getFullYear()
      const month = String(date.getMonth() + 1).padStart(2, '0')
      const day = String(date.getDate()).padStart(2, '0')
      const hours = String(date.getHours()).padStart(2, '0')
      const minutes = String(date.getMinutes()).padStart(2, '0')
      return `${year}-${month}-${day} ${hours}:${minutes}`
    }

    /**
     * 关闭详情弹窗
     */
    const closeDetailModal = () => {
      showDetailModal.value = false
      detailData.value = null
      operationLogs.value = []
    }

    /**
     * 预览图片
     */
    const previewImage = (url: string) => {
      previewImageUrl.value = getFullImageUrl(url)
      showImagePreview.value = true
    }

    /**
     * 关闭图片预览
     */
    const closeImagePreview = () => {
      showImagePreview.value = false
      previewImageUrl.value = ''
    }

    /**
     * 打开退回弹窗
     */
    const handleReject = (item: MaintenanceLogItem) => {
      pendingRejectItem.value = item
      showRejectModal.value = true
    }

    /**
     * 确认退回
     */
    const confirmReject = async () => {
      const reason = rejectReason.value.trim()
      if (!reason) {
        forceShowWarning('请输入退回原因')
        return
      }
      if (reason.length < 10) {
        forceShowWarning('退回原因至少需要10个字符')
        return
      }
      if (reason.length > 500) {
        forceShowWarning('退回原因不能超过500个字符')
        return
      }

      if (!pendingRejectItem.value) return

      submitting.value = true
      try {
        const response = (await request.post(
          `/maintenance-log/${pendingRejectItem.value.id}/reject`,
          {
            reject_reason: rejectReason.value,
          }
        )) as unknown as ApiResponse<null>

        if (response.code === 200) {
          ElMessage.success('已退回')
          closeRejectModal()
          loadData()
        } else {
          ElMessage.error(response.message || '退回失败')
        }
      } catch (error) {
        console.error('Failed to reject:', error)
        ElMessage.error('退回失败，请重试')
      } finally {
        submitting.value = false
      }
    }

    /**
     * 关闭退回弹窗
     */
    const closeRejectModal = () => {
      showRejectModal.value = false
      pendingRejectItem.value = null
      rejectReason.value = ''
    }

    /**
     * 分页变更
     */
    const handlePageChange = (page: number) => {
      if (page < 1 || page > totalPages.value) return
      currentPage.value = page
      loadData()
    }

    /**
     * 每页数量变更
     */
    const handlePageSizeChange = () => {
      currentPage.value = 1
      loadData()
    }

    /**
     * 跳转到指定页
     */
    const handleJump = () => {
      const page = parseInt(String(jumpPage.value))
      if (page >= 1 && page <= totalPages.value) {
        handlePageChange(page)
      }
    }

    const handleUserChanged = () => {
      loadData()
    }

    onMounted(() => {
      loadData()
      window.addEventListener('user-changed', handleUserChanged)
    })

    onUnmounted(() => {
      window.removeEventListener('user-changed', handleUserChanged)
    })

    return {
      loading,
      submitting,
      dataList,
      total,
      currentPage,
      pageSize,
      totalPages,
      jumpPage,
      displayedPages,
      filters,
      currentUser: userStore.currentUser,
      isAdmin,
      isDepartmentManager,
      canViewAll,
      showDetailModal,
      detailData,
      showImagePreview,
      previewImageUrl,
      operationLogs,
      loadingLogs,
      showRejectModal,
      rejectReason,
      pendingRejectItem,
      getLogTypeName,
      truncateContent,
      parseImages,
      formatDate,
      formatDateTime,
      getFullImageUrl,
      formatOperationTime,
      handleSearch,
      handleView,
      closeDetailModal,
      previewImage,
      closeImagePreview,
      handleReject,
      confirmReject,
      closeRejectModal,
      handlePageChange,
      handlePageSizeChange,
      handleJump,
    }
  },
})
</script>

<style scoped>
.maintenance-log-page {
  background: var(--color-bg-card);
  min-height: 100vh;
}

.content {
  padding: 20px;
}

.search-section {
  display: flex;
  gap: 16px;
  margin-bottom: 20px;
  align-items: flex-start;
}

.search-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
  align-items: flex-start;
  flex: 1;
}

.search-row {
  display: flex;
  gap: 16px;
  align-items: center;
  flex-wrap: wrap;
}

.search-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.search-label {
  font-size: 14px;
  color: var(--color-text-secondary);
  font-weight: 500;
  white-space: nowrap;
}

.search-input {
  padding: 8px 12px;
  border: 1px solid #d0d7de;
  border-radius: 4px;
  font-size: 14px;
  outline: none;
  min-width: 180px;
}

.search-input:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.1);
}

.table-section {
  background: var(--color-bg-card);
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  min-width: 1200px;
}

.data-table thead {
  background: var(--color-bg-page);
}

.data-table th {
  padding: 12px 8px;
  text-align: left;
  font-size: 14px;
  font-weight: 600;
  color: var(--color-text-primary);
  border-bottom: 2px solid var(--color-border);
  white-space: nowrap;
}

.data-table tbody tr {
  transition: background 0.15s;
}

.data-table tbody tr:hover {
  background: #f9f9f9;
}

.data-table tbody tr.even-row {
  background: var(--color-bg-page);
}

.data-table td {
  padding: 12px 8px;
  border-bottom: 1px solid var(--color-border);
  font-size: 14px;
  color: var(--color-text-secondary);
}

.log-id-cell {
  font-family: monospace;
  font-size: 13px;
  white-space: nowrap;
}

.log-type-tag {
  display: inline-block;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.log-type-tag.maintenance {
  background: var(--color-primary-subtle);
  color: var(--color-primary);
}

.log-type-tag.spot {
  background: var(--color-primary-subtle);
  color: var(--color-primary);
}

.log-type-tag.repair {
  background: var(--color-warning-subtle);
  color: var(--color-warning);
}

.content-cell {
  max-width: 200px;
}

.content-text {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.action-cell {
  display: flex;
  gap: 8px;
  white-space: nowrap;
}

.action-link {
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  transition: color 0.2s;
}

.action-view {
  color: var(--color-primary);
}

.action-view:hover {
  color: var(--color-primary-dark);
}

.pagination-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 0;
  border-top: 1px solid var(--color-border);
}

.pagination-info {
  font-size: 14px;
  color: var(--color-text-secondary);
}

.pagination-controls {
  display: flex;
  gap: 8px;
  align-items: center;
}

.page-btn {
  min-width: 32px;
  padding: 6px 12px;
  border: 1px solid #d0d7de;
  border-radius: 4px;
  background: var(--color-bg-card);
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.page-btn:hover:not(:disabled) {
  background: var(--color-bg-page);
  border-color: var(--color-primary);
}

.page-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-btn.page-num {
  min-width: 36px;
}

.page-btn.active {
  background: var(--color-primary);
  color: var(--color-bg-card);
  border-color: var(--color-primary);
}

.page-select {
  padding: 6px 8px;
  border: 1px solid #d0d7de;
  border-radius: 4px;
  font-size: 14px;
  background: var(--color-bg-card);
  cursor: pointer;
  outline: none;
}

.page-jump {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: var(--color-text-secondary);
}

.page-input {
  width: 60px;
  padding: 6px 8px;
  border: 1px solid #d0d7de;
  border-radius: 4px;
  font-size: 14px;
  text-align: center;
  outline: none;
}

.page-btn.page-go {
  background: var(--color-primary);
  color: var(--color-bg-card);
}

.page-btn.page-go:hover {
  background: var(--color-primary-dark);
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: var(--color-bg-card);
  border-radius: 8px;
  width: 500px;
  max-width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.modal-content-large {
  width: 700px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid var(--color-border);
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
  color: var(--color-text-primary);
}

.close-btn {
  background: none;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: var(--color-text-placeholder);
}

.modal-body {
  padding: 20px;
}

.detail-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.detail-row {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.detail-row.full-width {
  grid-template-columns: 1fr;
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.detail-label {
  font-size: 13px;
  color: var(--color-text-placeholder);
}

.detail-value {
  font-size: 14px;
  color: var(--color-text-primary);
}

.content-full {
  white-space: pre-wrap;
  word-break: break-all;
  line-height: 1.6;
}

.detail-images {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.detail-image {
  width: 100px;
  height: 100px;
  object-fit: cover;
  border-radius: 4px;
  cursor: pointer;
  transition: transform 0.2s;
}

.detail-image:hover {
  transform: scale(1.05);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 20px;
  border-top: 1px solid var(--color-border);
}

.cancel-btn {
  padding: 10px 24px;
  border: none;
  border-radius: 4px;
  font-size: 14px;
  cursor: pointer;
  background: var(--color-bg-page);
  color: var(--color-text-secondary);
}

.cancel-btn:hover {
  background: var(--color-border);
}

.image-preview-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.9);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  cursor: pointer;
}

.preview-image {
  max-width: 90%;
  max-height: 90%;
  object-fit: contain;
}

.operation-log-section {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid var(--color-border);
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: 16px;
  padding-left: 12px;
  border-left: 3px solid var(--color-primary);
}

.timeline {
  position: relative;
  padding-left: 24px;
}

.timeline::before {
  content: '';
  position: absolute;
  left: 8px;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--color-border);
}

.timeline-item {
  position: relative;
  padding-bottom: 16px;
}

.timeline-item.last {
  padding-bottom: 0;
}

.timeline-item.last::before {
  display: none;
}

.timeline-dot {
  position: absolute;
  left: -20px;
  top: 4px;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--color-primary);
  border: 2px solid var(--color-bg-card);
  box-shadow: 0 0 0 2px var(--color-primary);
}

.timeline-content {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.timeline-time {
  font-size: 14px;
  color: var(--color-text-secondary);
  font-family: monospace;
}

.timeline-operator {
  font-size: 14px;
  color: var(--color-text-primary);
  font-weight: 500;
}

.timeline-action {
  font-size: 13px;
  color: var(--color-primary);
  background: var(--color-primary-subtle);
  padding: 2px 8px;
  border-radius: 4px;
}

.no-logs {
  text-align: center;
  color: var(--color-text-placeholder);
  font-size: 14px;
  padding: 20px 0;
}

.modal-content-small {
  width: 400px;
  max-width: 90%;
}

.form-group {
  margin-bottom: 16px;
}

.form-label {
  display: block;
  margin-bottom: 6px;
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text-primary);
}

.required {
  color: var(--color-danger);
}

.form-textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  font-size: 14px;
  resize: vertical;
  min-height: 80px;
}

.form-textarea:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px rgba(25, 118, 210, 0.1);
}

.confirm-btn {
  padding: 10px 24px;
  border: none;
  border-radius: 4px;
  font-size: 14px;
  cursor: pointer;
  background: var(--color-primary);
  color: var(--color-bg-card);
}

.confirm-btn:hover {
  background: var(--color-primary-dark);
}

.confirm-btn:disabled {
  background: var(--color-border);
  cursor: not-allowed;
}

.confirm-btn.reject {
  background: var(--color-danger);
}

.confirm-btn.reject:hover {
  background: var(--color-danger);
}

.action-reject {
  color: var(--color-danger);
}

.action-reject:hover {
  color: var(--color-danger);
}
</style>
