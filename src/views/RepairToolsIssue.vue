<template>
  <div class="repair-tools-issue-container">
    <div class="main-layout">
      <div class="content-area">
        <div class="content-wrapper">
          <div class="search-section">
            <div class="search-form">
              <div class="search-row">
                <div class="search-item">
                  <label
                    for="search_maintenancePersonnel"
                    class="search-label"
                  >运维人员：</label>
                  <SearchInput
                    v-model="filters.user"
                    input-id="search_maintenancePersonnel"
                    field-key="RepairToolsIssue_user"
                    placeholder="请输入运维人员"
                    @input="handleSearch"
                  />
                </div>
                <div class="search-item">
                  <label
                    for="search_toolName"
                    class="search-label"
                  >工具名称：</label>
                  <SearchInput
                    v-model="filters.toolName"
                    input-id="search_toolName"
                    field-key="RepairToolsIssue_toolName"
                    placeholder="请输入工具名称"
                    @input="handleSearch"
                  />
                </div>
                <div class="search-item">
                  <label
                    for="search_projectName"
                    class="search-label"
                  >项目名称：</label>
                  <SearchInput
                    v-model="filters.project"
                    input-id="search_projectName"
                    field-key="RepairToolsIssue_project"
                    placeholder="请输入项目名称"
                    @input="handleSearch"
                  />
                </div>
              </div>
            </div>
            <div class="action-buttons">
              <button
                class="btn btn-add"
                @click="handleAdd"
              >
                新增领用
              </button>
            </div>
          </div>

          <div class="table-section">
            <table class="data-table">
              <thead>
                <tr>
                  <th>序号</th>
                  <th>工具编号</th>
                  <th>工具名称</th>
                  <th>规格型号</th>
                  <th>领用数量</th>
                  <th>运维人员</th>
                  <th>领用时间</th>
                  <th>所属项目</th>
                  <th>状态</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="loading">
                  <td
                    colspan="9"
                    class="loading-cell"
                  >
                    <div class="loading-spinner" />
                    <span>加载中...</span>
                  </td>
                </tr>
                <tr v-else-if="dataList.length === 0">
                  <td
                    colspan="9"
                    class="empty-cell"
                  >
                    暂无数据
                  </td>
                </tr>
                <tr
                  v-for="(item, index) in dataList"
                  v-else
                  :key="item.id"
                >
                  <td>{{ (currentPage - 1) * pageSize + index + 1 }}</td>
                  <td>{{ item.tool_id }}</td>
                  <td>{{ item.tool_name }}</td>
                  <td>{{ item.specification }}</td>
                  <td>{{ item.quantity }}</td>
                  <td>{{ item.user_name }}</td>
                  <td>{{ item.issue_time }}</td>
                  <td>{{ item.project_name }}</td>
                  <td>
                    <span
                      :class="[
                        'status-badge',
                        item.status === '已领用' ? 'status-issued' : 'status-returned',
                      ]"
                    >
                      {{ item.status }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>

            <div class="pagination-section">
              <div class="pagination-info">
                共 {{ total }} 条记录，第 {{ currentPage }} / {{ totalPages }} 页
              </div>
              <div class="pagination-controls">
                <button
                  :disabled="currentPage === 1"
                  class="pagination-button"
                  @click="handlePageChange(currentPage - 1)"
                >
                  上一页
                </button>
                <span class="pagination-pages">
                  <input
                    v-model.number="currentPage"
                    type="number"
                    :min="1"
                    :max="totalPages"
                    class="pagination-input"
                  >
                  <span class="pagination-slash">/</span>
                  <span>{{ totalPages }}</span>
                </span>
                <button
                  :disabled="currentPage === totalPages"
                  class="pagination-button"
                  @click="handlePageChange(currentPage + 1)"
                >
                  下一页
                </button>
              </div>
              <div class="page-size-selector">
                <span>每页</span>
                <select
                  id="pageSize"
                  v-model="pageSize"
                  name="pageSize"
                  class="page-size-select"
                  @change="handlePageSizeChange"
                >
                  <option :value="10">
                    10
                  </option>
                  <option :value="20">
                    20
                  </option>
                  <option :value="50">
                    50
                  </option>
                  <option :value="100">
                    100
                  </option>
                </select>
                <span>条</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div
      v-if="showAddModal"
      class="modal-overlay"
      @click.self="closeAddModal"
    >
      <div class="modal-content modal-content-large">
        <div class="modal-header">
          <h3>新增工具领用</h3>
          <button
            class="close-btn"
            @click="closeAddModal"
          >
            &times;
          </button>
        </div>
        <div class="modal-body">
          <div class="form-item">
            <label
              for="toolName"
              class="form-label"
            >工具名称<span class="required">*</span></label>
            <div class="tool-search-wrapper">
              <input
                id="toolName"
                v-model="toolSearchKeyword"
                name="toolName"
                type="text"
                class="form-input"
                placeholder="输入关键词搜索工具..."
                @input="handleToolSearch"
                @focus="showToolDropdown = true"
              >
              <div
                v-if="showToolDropdown && filteredToolList.length > 0"
                class="tool-dropdown"
              >
                <div
                  v-for="tool in filteredToolList"
                  :key="tool.id"
                  class="tool-option"
                  @click="selectTool(tool)"
                >
                  <span class="tool-name">{{ tool.tool_name }}</span>
                  <span class="tool-spec">{{ tool.specification || '-' }}</span>
                  <span class="tool-stock">库存: {{ tool.stock }}</span>
                </div>
              </div>
              <div
                v-if="showToolDropdown && toolSearchKeyword && filteredToolList.length === 0"
                class="tool-dropdown"
              >
                <div class="tool-empty">
                  未找到匹配的工具
                </div>
              </div>
            </div>
            <div
              v-if="selectedTool"
              class="selected-tool-info"
            >
              已选择: {{ selectedTool.tool_name }} ({{ selectedTool.specification || '无规格' }}) -
              库存: {{ selectedTool.stock }}
            </div>
          </div>
          <div class="form-item">
            <label
              for="issueQuantity"
              class="form-label"
            >领用数量<span class="required">*</span></label>
            <input
              id="issueQuantity"
              v-model.number="formData.quantity"
              name="issueQuantity"
              type="number"
              :min="1"
              class="form-input"
              placeholder="请输入领用数量"
            >
          </div>
          <div class="form-item">
            <label
              for="maintenancePersonnel"
              class="form-label"
            >运维人员</label>
            <input
              id="maintenancePersonnel"
              name="maintenancePersonnel"
              :value="currentUser?.name || ''"
              type="text"
              class="form-input"
              readonly
              disabled
            >
          </div>
          <div class="form-item">
            <label
              for="project"
              class="form-label"
            >所属项目</label>
            <select
              id="project"
              v-model="formData.project_id"
              name="project"
              class="form-select"
              @change="handleProjectChange"
            >
              <option value="">
                请选择项目
              </option>
              <option
                v-for="project in filteredProjectList"
                :key="project.project_id"
                :value="project.project_id"
              >
                {{ project.project_name }}
              </option>
            </select>
          </div>
          <div class="form-item">
            <label
              for="remarks"
              class="form-label"
            >备注</label>
            <textarea
              id="remarks"
              v-model="formData.remark"
              name="remarks"
              class="form-textarea"
              placeholder="请输入备注"
            />
          </div>
        </div>
        <div class="modal-footer">
          <button
            class="cancel-btn"
            @click="closeAddModal"
          >
            取消
          </button>
          <button
            class="confirm-btn"
            :disabled="submitting"
            @click="handleSubmit"
          >
            {{ submitting ? '提交中...' : '确认' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, onMounted, computed, onUnmounted } from 'vue'
import { request } from '@/api/request'
import type { ApiResponse, PaginatedResponse } from '@/types/api'
import { USER_ROLES } from '@/config/constants'
import { SearchInput } from '@sstcp/shared'
import { useUserStore } from '@/stores/userStore'
import { ElMessage } from 'element-plus'
import { forceShowWarning } from '../utils/message'

interface RepairToolsIssueItem {
  id: number
  tool_id: string
  tool_name: string
  specification: string
  quantity: number
  user_name: string
  issue_time: string
  project_name: string
  status: string
}

interface Tool {
  id: number
  tool_id?: string
  tool_name: string
  specification: string
  stock: number
}

interface User {
  id: number
  name: string
  role: string
}

interface Project {
  project_id: string
  project_name: string
}

interface PersonnelProject {
  personnel_id: number
  personnel_name: string
  projects: Project[]
}

export default defineComponent({
  name: 'RepairToolsIssue',
  components: {
    SearchInput,
  },
  setup() {
    const userStore = useUserStore()
    const loading = ref(false)
    const submitting = ref(false)
    const dataList = ref<RepairToolsIssueItem[]>([])
    const total = ref(0)
    const currentPage = ref(1)
    const pageSize = ref(10)
    const showAddModal = ref(false)

    const filters = ref({
      user: '',
      toolName: '',
      project: '',
    })

    const formData = ref({
      tool_id: '',
      quantity: 1,
      project_id: '',
      remark: '',
      user_id: '',
    })

    const toolList = ref<Tool[]>([])
    const userList = ref<User[]>([])
    const projectList = ref<Project[]>([])
    const personnelProjects = ref<PersonnelProject[]>([])

    const toolSearchKeyword = ref('')
    const showToolDropdown = ref(false)
    const selectedTool = ref<Tool | null>(null)

    let abortController: AbortController | null = null
    let toolSearchTimer: ReturnType<typeof setTimeout> | null = null

    const totalPages = computed(() => {
      return Math.ceil(total.value / pageSize.value) || 1
    })

    const filteredToolList = computed(() => {
      if (!toolSearchKeyword.value) {
        return toolList.value.filter((t) => t.stock > 0)
      }
      const keyword = toolSearchKeyword.value.toLowerCase()
      return toolList.value.filter(
        (t) =>
          t.stock > 0 &&
          (t.tool_name.toLowerCase().includes(keyword) ||
            (t.tool_id && t.tool_id.toLowerCase().includes(keyword)) ||
            (t.specification && t.specification.toLowerCase().includes(keyword)))
      )
    })

    const filteredProjectList = computed(() => {
      if (formData.value.user_id) {
        const userProjects = personnelProjects.value.find(
          (pp) => pp.personnel_id === Number(formData.value.user_id)
        )
        if (userProjects) {
          return userProjects.projects
        }
      }
      return projectList.value
    })

    const loadData = async () => {
      if (abortController) {
        abortController.abort()
      }
      abortController = new AbortController()

      loading.value = true
      try {
        const params: Record<string, any> = {
          page: currentPage.value - 1,
          size: pageSize.value,
        }
        if (filters.value.user) params.user_name = filters.value.user
        if (filters.value.toolName) params.tool_name = filters.value.toolName
        if (filters.value.project) params.project_name = filters.value.project

        const response = (await request.get('/repair-tools/issue', {
          params,
          signal: abortController.signal,
        })) as unknown as PaginatedResponse<RepairToolsIssueItem>

        if (response && response.code === 200 && response.data) {
          dataList.value = response.data.items || []
          total.value = response.data.total || 0
        }
      } catch (error) {
        if (error instanceof Error && error.name === 'AbortError') return
        console.error('加载维修工具领用数据失败:', error)
      } finally {
        loading.value = false
      }
    }

    const loadTools = async () => {
      try {
        const response = (await request.get('/repair-tools/stock', {
          params: { page: 0, size: 500 },
        })) as unknown as PaginatedResponse<Tool>
        if (response && response.code === 200 && response.data) {
          toolList.value = response.data.items || []
        }
      } catch (error) {
        console.error('加载工具列表失败:', error)
      }
    }

    const loadUsers = async () => {
      try {
        const response = (await request.get('/personnel/all/list')) as unknown as ApiResponse<
          User[]
        >
        if (response && response.code === 200 && response.data) {
          userList.value = (Array.isArray(response.data) ? response.data : []).filter(
            (user: User) => user && user.name && user.role === USER_ROLES.EMPLOYEE
          )
        }
      } catch (error) {
        console.error('加载人员列表失败:', error)
      }
    }

    const loadProjects = async () => {
      try {
        const response = (await request.get('/project-info/all/list')) as unknown as ApiResponse<
          Project[]
        >
        if (response && response.code === 200 && response.data) {
          projectList.value = response.data || []
        }
      } catch (error) {
        console.error('加载项目列表失败:', error)
      }
    }

    const loadPersonnelProjects = async () => {
      try {
        const response = (await request.get(
          '/repair-tools/personnel-projects'
        )) as unknown as ApiResponse<PersonnelProject[]>
        if (response && response.code === 200 && response.data) {
          personnelProjects.value = response.data || []
        }
      } catch (error) {
        console.error('加载人员项目关联失败:', error)
      }
    }

    const handleToolSearch = () => {
      if (toolSearchTimer) {
        clearTimeout(toolSearchTimer)
      }
      toolSearchTimer = setTimeout(() => {
        showToolDropdown.value = true
      }, 300)
    }

    const selectTool = (tool: Tool) => {
      selectedTool.value = tool
      formData.value.tool_id = String(tool.id)
      if (formData.value.quantity > tool.stock) {
        formData.value.quantity = tool.stock
      }
      showToolDropdown.value = false
      toolSearchKeyword.value = tool.tool_name
    }

    const handleProjectChange = async () => {
      if (formData.value.project_id) {
        try {
          const response = (await request.get('/repair-tools/personnel-projects', {
            params: { project_id: formData.value.project_id },
          })) as unknown as ApiResponse<User[]>
          if (response && response.code === 200 && response.data && response.data.length > 0) {
            const projectUserIds = response.data.map((u: User) => u.id)
            if (
              formData.value.user_id &&
              !projectUserIds.includes(Number(formData.value.user_id))
            ) {
              formData.value.user_id = ''
            }
          }
        } catch (error) {
          console.error('加载项目关联人员失败:', error)
        }
      }
    }

    const handleSearch = () => {
      currentPage.value = 1
      loadData()
    }

    const handleAdd = () => {
      formData.value = {
        tool_id: '',
        quantity: 1,
        project_id: '',
        remark: '',
        user_id: '',
      }
      toolSearchKeyword.value = ''
      selectedTool.value = null
      showToolDropdown.value = false
      showAddModal.value = true
    }

    const closeAddModal = () => {
      showAddModal.value = false
      showToolDropdown.value = false
    }

    const handleSubmit = async () => {
      if (!selectedTool.value) {
        forceShowWarning('请选择工具')
        return
      }
      if (!formData.value.quantity || formData.value.quantity <= 0) {
        forceShowWarning('请输入领用数量')
        return
      }

      submitting.value = true
      try {
        const project = projectList.value.find((p) => p.project_id === formData.value.project_id)

        const submitData = {
          tool_id: formData.value.tool_id || null,
          quantity: formData.value.quantity,
          project_id: formData.value.project_id || null,
          remark: formData.value.remark || null,
          user_id: formData.value.user_id ? Number(formData.value.user_id) : null,
          user_name: userStore.currentUser?.name,
          project_name: project?.project_name || null,
        }

        const response = (await request.post(
          '/repair-tools/issue',
          submitData
        )) as unknown as ApiResponse<any>
        if (response && response.code === 200) {
          ElMessage.success('领用成功')
          closeAddModal()
          loadData()
          loadTools()
        } else {
          ElMessage.error(response?.message || '领用失败')
        }
      } catch (error) {
        console.error('提交失败:', error)
        ElMessage.error('提交失败')
      } finally {
        submitting.value = false
      }
    }

    const handlePageChange = (page: number) => {
      if (page < 1 || page > totalPages.value) return
      currentPage.value = page
      loadData()
    }

    const handlePageSizeChange = () => {
      currentPage.value = 1
      loadData()
    }

    const handleClickOutside = (event: MouseEvent) => {
      const target = event.target as HTMLElement
      if (!target.closest('.tool-search-wrapper')) {
        showToolDropdown.value = false
      }
    }

    const handleProjectInfoChanged = () => {
      loadProjects()
      loadPersonnelProjects()
    }

    onMounted(() => {
      loadTools()
      loadUsers()
      loadProjects()
      loadPersonnelProjects()
      loadData()
      window.addEventListener('user-changed', handleUserChanged)
      window.addEventListener('project-info-changed', handleProjectInfoChanged)
      document.addEventListener('click', handleClickOutside)
    })

    onUnmounted(() => {
      if (abortController) abortController.abort()
      if (toolSearchTimer) clearTimeout(toolSearchTimer)
      window.removeEventListener('user-changed', handleUserChanged)
      window.removeEventListener('project-info-changed', handleProjectInfoChanged)
      document.removeEventListener('click', handleClickOutside)
    })

    const handleUserChanged = () => {
      loadData()
    }

    return {
      loading,
      submitting,
      dataList,
      total,
      currentPage,
      pageSize,
      totalPages,
      filters,
      formData,
      toolList,
      userList,
      projectList,
      personnelProjects,
      showAddModal,
      toolSearchKeyword,
      showToolDropdown,
      selectedTool,
      filteredToolList,
      filteredProjectList,
      currentUser: userStore.currentUser,
      handleSearch,
      handleAdd,
      closeAddModal,
      handleToolSearch,
      selectTool,
      handleProjectChange,
      handleSubmit,
      handlePageChange,
      handlePageSizeChange,
    }
  },
})
</script>

<style scoped>
.repair-tools-issue-container {
  min-height: 100vh;
  background: var(--color-bg-page);
}

.main-layout {
  display: flex;
  min-height: 100vh;
}

.content-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: var(--color-bg-page);
}

.content-wrapper {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 20px;
  flex: 1;
  overflow-y: auto;
}

.search-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 20px;
  background: var(--color-bg-card);
  border-radius: 4px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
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

.action-buttons {
  display: flex;
  gap: 12px;
}

.btn {
  padding: 8px 16px;
  border: none;
  border-radius: 4px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-add {
  background: var(--color-success);
  color: var(--color-bg-card);
}

.btn-add:hover {
  background: #45a049;
}

.filter-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.filter-label {
  font-size: 14px;
  color: var(--color-text-primary);
  font-weight: 500;
}

.filter-select,
.filter-input {
  padding: 8px 12px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  font-size: 14px;
  min-width: 180px;
  transition: border-color 0.2s;
}

.filter-select:focus,
.filter-input:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px rgba(25, 118, 210, 0.1);
}

.table-section {
  background: var(--color-bg-card);
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  overflow: hidden;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
}

.data-table thead {
  background: var(--color-bg-page);
}

.data-table th {
  padding: 12px 16px;
  text-align: left;
  font-weight: 600;
  color: var(--color-text-primary);
  border-bottom: 2px solid var(--color-border);
  white-space: nowrap;
}

.data-table tbody tr {
  border-bottom: 1px solid var(--color-border);
  transition: background 0.2s;
}

.data-table tbody tr:hover {
  background: var(--color-bg-page);
}

.data-table td {
  padding: 12px 16px;
  text-align: left;
  color: #555;
  white-space: nowrap;
}

.loading-cell,
.empty-cell {
  padding: 40px 16px;
  text-align: center;
  color: var(--color-text-placeholder);
  font-size: 14px;
}

.loading-spinner {
  width: 24px;
  height: 24px;
  border: 3px solid #f3f3f3;
  border-top: 3px solid var(--color-primary);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto 12px;
}

@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

.status-badge {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.status-issued {
  background: var(--color-warning-subtle);
  color: var(--color-warning-dark);
}

.status-returned {
  background: var(--color-success-subtle);
  color: var(--color-success);
}

.pagination-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  background: var(--color-bg-page);
  border-top: 1px solid var(--color-border);
  flex-wrap: wrap;
  gap: 12px;
}

.pagination-info {
  font-size: 14px;
  color: var(--color-text-secondary);
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pagination-button {
  padding: 6px 16px;
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 4px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.pagination-button:hover:not(:disabled) {
  background: var(--color-primary);
  color: var(--color-bg-card);
}

.pagination-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.pagination-pages {
  display: flex;
  align-items: center;
  gap: 4px;
}

.pagination-input {
  width: 60px;
  padding: 6px 8px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  text-align: center;
  font-size: 14px;
}

.pagination-slash {
  color: var(--color-text-secondary);
}

.page-size-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: var(--color-text-secondary);
}

.page-size-select {
  padding: 6px 8px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  font-size: 14px;
  cursor: pointer;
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
  width: 600px;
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

.form-item {
  margin-bottom: 16px;
}

.form-label {
  display: block;
  margin-bottom: 6px;
  font-size: 14px;
  color: var(--color-text-primary);
  font-weight: 500;
}

.required {
  color: var(--color-danger);
  margin-left: 2px;
}

.form-select,
.form-input,
.form-textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  font-size: 14px;
  box-sizing: border-box;
}

.form-textarea {
  min-height: 80px;
  resize: vertical;
}

.form-select:focus,
.form-input:focus,
.form-textarea:focus {
  outline: none;
  border-color: var(--color-primary);
}

.tool-search-wrapper {
  position: relative;
}

.tool-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 4px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  max-height: 200px;
  overflow-y: auto;
  z-index: 100;
}

.tool-option {
  padding: 10px 12px;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--color-border-light);
}

.tool-option:last-child {
  border-bottom: none;
}

.tool-option:hover {
  background: var(--color-bg-page);
}

.tool-name {
  font-weight: 500;
  color: var(--color-text-primary);
}

.tool-spec {
  color: var(--color-text-secondary);
  font-size: 12px;
}

.tool-stock {
  color: var(--color-primary);
  font-size: 12px;
  font-weight: 500;
}

.tool-empty {
  padding: 20px;
  text-align: center;
  color: var(--color-text-placeholder);
}

.selected-tool-info {
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--color-primary-subtle);
  border-radius: 4px;
  font-size: 13px;
  color: var(--color-primary);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 20px;
  border-top: 1px solid var(--color-border);
}

.cancel-btn,
.confirm-btn {
  padding: 10px 24px;
  border: none;
  border-radius: 4px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.cancel-btn {
  background: var(--color-bg-page);
  color: var(--color-text-secondary);
}

.cancel-btn:hover {
  background: var(--color-border);
}

.confirm-btn {
  background: linear-gradient(135deg, var(--color-primary) 0%, #42a5f5 100%);
  color: var(--color-bg-card);
}

.confirm-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(25, 118, 210, 0.3);
}

.confirm-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>
