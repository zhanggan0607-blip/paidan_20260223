<template>
  <div class="spot-work-page">
    <Toast
      :visible="toast.visible"
      :message="toast.message"
      :type="toast.type"
    />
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
                v-model="searchForm.project_name"
                input-id="search_projectName"
                field-key="SpotWorkManagement_project_name"
                placeholder="请输入项目名称"
                @input="handleSearch"
              />
            </div>
            <div class="search-item">
              <label
                for="search_workOrderId"
                class="search-label"
              >工单编号：</label>
              <SearchInput
                v-model="searchForm.work_id"
                input-id="search_workOrderId"
                field-key="SpotWorkManagement_work_id"
                placeholder="请输入工单编号"
                @input="handleSearch"
              />
            </div>
            <div class="search-item">
              <label
                for="search_status"
                class="search-label"
              >状态：</label>
              <select
                id="search_status"
                v-model="searchForm.status"
                class="search-select"
                @change="handleSearch"
              >
                <option value="">
                  全部状态
                </option>
                <option
                  v-for="s in statusOptions"
                  :key="s.value"
                  :value="s.value"
                >
                  {{ s.label }}
                </option>
              </select>
            </div>
          </div>
        </div>
        <div class="action-buttons">
          <button
            class="btn btn-add"
            @click="handleAdd"
          >
            新增零星用工单
          </button>
        </div>
      </div>

      <div class="table-section">
        <table class="data-table">
          <thead>
            <tr>
              <th>序号</th>
              <th>项目编号</th>
              <th>项目名称</th>
              <th>零星用工编号</th>
              <th>用工周期</th>
              <th>用工天数</th>
              <th>施工人数</th>
              <th>客户联系人</th>
              <th>客户联系电话</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td
                colspan="11"
                style="text-align: center; padding: 20px"
              >
                加载中...
              </td>
            </tr>
            <tr v-else-if="workData.length === 0">
              <td
                colspan="11"
                style="text-align: center; padding: 20px"
              >
                暂无数据
              </td>
            </tr>
            <tr
              v-for="(item, index) in workData"
              v-else
              :key="item.id"
              :class="{ 'even-row': index % 2 === 0 }"
            >
              <td>{{ (currentPage - 1) * pageSize + index + 1 }}</td>
              <td>{{ item.project_id }}</td>
              <td>{{ item.project_name }}</td>
              <td>{{ item.work_id }}</td>
              <td>
                {{ formatDate(item.plan_start_date) }} 至 {{ formatDate(item.plan_end_date) }}
              </td>
              <td>
                {{ item.work_days || calculateDays(item.plan_start_date, item.plan_end_date) }} 天
              </td>
              <td>{{ item.worker_count || 0 }} 人</td>
              <td>{{ item.client_contact || '-' }}</td>
              <td>{{ item.client_contact_info || '-' }}</td>
              <td>
                <span
                  v-if="item.status === WORK_STATUS.IN_PROGRESS"
                  class="status-tag status-in-progress"
                >执行中</span>
                <span
                  v-else-if="item.status === WORK_STATUS.PENDING_CONFIRM"
                  class="status-tag status-waiting"
                >待确认</span>
                <span
                  v-else-if="item.status === WORK_STATUS.COMPLETED"
                  class="status-tag status-completed"
                >已完成</span>
                <span
                  v-else-if="item.status === WORK_STATUS.RETURNED"
                  class="status-tag status-returned"
                >已退回</span>
                <span
                  v-else
                  class="status-tag"
                >{{ item.status }}</span>
              </td>
              <td class="action-cell">
                <a
                  href="#"
                  class="action-link action-view"
                  @click.prevent="handleView(item)"
                >查看</a>
                <a
                  v-if="canEditWork(item) && item.status === WORK_STATUS.IN_PROGRESS"
                  href="#"
                  class="action-link action-edit"
                  @click.prevent="handleEdit(item)"
                >编辑</a>
                <a
                  v-if="canUpdateWork(item)"
                  href="#"
                  class="action-link action-edit"
                  @click.prevent="handleEdit(item)"
                >更新</a>
                <a
                  v-if="isAdmin && item.status === WORK_STATUS.PENDING_CONFIRM"
                  href="#"
                  class="action-link action-reject"
                  @click.prevent="handleReject(item)"
                >退回</a>
                <a
                  v-if="isAdmin && item.status === WORK_STATUS.PENDING_CONFIRM"
                  href="#"
                  class="action-link action-approve"
                  @click.prevent="handleApprove(item)"
                >审批通过</a>
                <a
                v-if="item.status === WORK_STATUS.COMPLETED"
                href="#"
                class="action-link action-export"
                @click.prevent="handleExport(item)"
              >导出</a>
              <a
                v-if="canDeleteWork(item)"
                href="#"
                class="action-link action-delete"
                @click.prevent="handleDelete(item)"
              >删除</a>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="pagination-section">
        <div class="pagination-info">
          共 {{ totalElements }} 条记录
        </div>
        <div class="pagination-controls">
          <button
            class="page-btn page-nav"
            :disabled="currentPage === 1"
            @click="currentPage--"
          >
            &lt;
          </button>
          <button
            v-for="page in totalPages"
            :key="page"
            class="page-btn page-num"
            :class="{ active: page === currentPage }"
            @click="currentPage = page"
          >
            {{ page }}
          </button>
          <button
            class="page-btn page-nav"
            :disabled="currentPage === totalPages"
            @click="currentPage++"
          >
            &gt;
          </button>
          <select
            id="pageSize"
            v-model="pageSize"
            name="pageSize"
            class="page-select"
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
      v-if="isAddModalOpen"
      class="modal-overlay"
      @click.self="closeAddModal"
    >
      <div class="modal-container modal-large">
        <div class="modal-header">
          <h3 class="modal-title">
            新增零星用工单
          </h3>
          <button
            class="modal-close"
            @click="closeAddModal"
          >
            ×
          </button>
        </div>
        <div class="modal-body">
          <div class="form-grid">
            <div class="form-column">
              <div class="form-item">
                <label
                  for="projectName"
                  class="form-label"
                > <span class="required">*</span> 项目名称 </label>
                <select
                  id="projectName"
                  v-model="formData.project_name"
                  name="projectName"
                  class="form-input"
                  @change="handleProjectChange"
                >
                  <option value="">
                    请选择项目
                  </option>
                  <option
                    v-for="project in projectList"
                    :key="project.id"
                    :value="project.project_name"
                  >
                    {{ project.project_name }}
                  </option>
                </select>
              </div>
              <div class="form-item">
                <span class="form-label">项目编号</span>
                <div class="form-value-readonly">
                  {{ formData.project_id || '-' }}
                </div>
              </div>
              <div class="form-item">
                <label
                  for="planStartDate"
                  class="form-label"
                > <span class="required">*</span> 计划开始日期 </label>
                <input
                  id="planStartDate"
                  v-model="formData.plan_start_date"
                  name="planStartDate"
                  type="date"
                  class="form-input"
                  @change="calculateWorkDays"
                >
              </div>
              <div class="form-item">
                <span class="form-label">用工天数</span>
                <div class="form-value-readonly">
                  {{ workDays }} 天
                </div>
              </div>
              <div class="form-item">
                <label
                  for="clientContact"
                  class="form-label"
                >客户联系人</label>
                <input
                  id="clientContact"
                  v-model="formData.client_contact"
                  name="clientContact"
                  type="text"
                  class="form-input"
                  placeholder="请输入客户联系人"
                >
              </div>
            </div>
            <div class="form-column">
              <div class="form-item">
                <label
                  for="maintenancePersonnel"
                  class="form-label"
                > <span class="required">*</span> 运维人员 </label>
                <select
                  id="maintenancePersonnel"
                  v-model="formData.maintenance_personnel"
                  name="maintenancePersonnel"
                  class="form-input"
                >
                  <option value="">
                    请选择
                  </option>
                  <option
                    v-for="person in personnelList"
                    :key="person.id"
                    :value="person.name"
                  >
                    {{ person.name }}
                  </option>
                </select>
              </div>
              <div class="form-item">
                <span class="form-label">工单编号</span>
                <div class="form-value-readonly">
                  {{ formData.work_id || '自动生成' }}
                </div>
              </div>
              <div class="form-item">
                <label
                  for="planEndDate"
                  class="form-label"
                > <span class="required">*</span> 计划结束日期 </label>
                <input
                  id="planEndDate"
                  v-model="formData.plan_end_date"
                  name="planEndDate"
                  type="date"
                  class="form-input"
                  @change="calculateWorkDays"
                >
              </div>
              <div class="form-item">
                <span class="form-label">施工人数</span>
                <div class="form-value-readonly">
                  {{ workerCount }} 人
                </div>
              </div>
              <div class="form-item">
                <label
                  for="clientContactPhone"
                  class="form-label"
                >客户联系电话</label>
                <input
                  id="clientContactPhone"
                  v-model="formData.client_contact_info"
                  name="clientContactPhone"
                  type="text"
                  class="form-input"
                  placeholder="请输入客户联系电话"
                >
              </div>
            </div>
          </div>
          <div class="form-item-full">
            <label
              for="workContent"
              class="form-label"
            > <span class="required">*</span> 工作内容 </label>
            <textarea
              id="workContent"
              v-model="formData.work_content"
              name="workContent"
              class="form-input form-textarea"
              placeholder="请输入工作内容"
              maxlength="800"
            />
          </div>

          <div class="form-item-full">
            <span class="form-label">施工人员</span>
            <div class="worker-section">
              <button
                type="button"
                class="btn btn-worker"
                @click="openWorkerModal"
              >
                {{ workerCount > 0 ? `已录入 ${workerCount} 人` : '录入施工人员' }}
              </button>
            </div>
          </div>

          <div class="form-item-full">
            <span class="form-label"> <span class="required">*</span> 现场图片 </span>
            <PhotoUpload
              v-model="formData.photos"
              :max-count="9"
            />
          </div>

          <div class="form-item-full">
            <span class="form-label"> <span class="required">*</span> 班组签字 </span>
            <div class="signature-section">
              <div
                v-if="formData.signature"
                class="signature-preview"
              >
                <img
                  :src="formData.signature"
                  alt="班组签字"
                >
                <button
                  class="btn-clear-signature"
                  @click="formData.signature = ''"
                >
                  清除签字
                </button>
              </div>
              <button
                v-else
                class="btn btn-signature"
                @click="openSignatureModal"
              >
                点击签字
              </button>
            </div>
          </div>

          <div class="form-item-full">
            <label
              for="remarks"
              class="form-label"
            >备注</label>
            <textarea
              id="remarks"
              v-model="formData.remarks"
              name="remarks"
              class="form-input form-textarea"
              placeholder="请输入备注"
              maxlength="500"
            />
          </div>
        </div>
        <div class="modal-footer">
          <button
            class="btn btn-cancel"
            @click="closeAddModal"
          >
            取消
          </button>
          <button
            class="btn btn-save"
            :disabled="saving"
            @click="handleSave"
          >
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="isEditModalOpen"
      class="modal-overlay"
      @click.self="closeEditModal"
    >
      <div class="modal-container">
        <div class="modal-header">
          <h3 class="modal-title">
            编辑零星用工单
          </h3>
          <button
            class="modal-close"
            @click="closeEditModal"
          >
            ×
          </button>
        </div>
        <div class="modal-body">
          <div class="form-grid">
            <div class="form-column">
              <div class="form-item">
                <span class="form-label">项目名称</span>
                <div class="form-value-readonly">
                  {{ editFormData.project_name }}
                </div>
              </div>
              <div class="form-item">
                <span class="form-label">工单编号</span>
                <div class="form-value-readonly">
                  {{ editFormData.work_id }}
                </div>
              </div>
              <div class="form-item">
                <label
                  for="planStartDate"
                  class="form-label"
                > <span class="required">*</span> 计划开始日期 </label>
                <input
                  id="planStartDate"
                  v-model="editFormData.plan_start_date"
                  name="planStartDate"
                  type="date"
                  class="form-input"
                >
              </div>
              <div class="form-item">
                <label
                  for="clientContact"
                  class="form-label"
                >客户联系人</label>
                <input
                  id="clientContact"
                  v-model="editFormData.client_contact"
                  name="clientContact"
                  type="text"
                  class="form-input"
                  placeholder="请输入客户联系人"
                >
              </div>
            </div>
            <div class="form-column">
              <div class="form-item">
                <label
                  for="maintenancePersonnel"
                  class="form-label"
                > <span class="required">*</span> 运维人员 </label>
                <select
                  id="maintenancePersonnel"
                  v-model="editFormData.maintenance_personnel"
                  name="maintenancePersonnel"
                  class="form-input"
                >
                  <option value="">
                    请选择
                  </option>
                  <option
                    v-for="person in personnelList"
                    :key="person.id"
                    :value="person.name"
                  >
                    {{ person.name }}
                  </option>
                </select>
              </div>
              <div class="form-item">
                <label
                  for="planEndDate"
                  class="form-label"
                > <span class="required">*</span> 计划结束日期 </label>
                <input
                  id="planEndDate"
                  v-model="editFormData.plan_end_date"
                  name="planEndDate"
                  type="date"
                  class="form-input"
                >
              </div>
              <div class="form-item">
                <label
                  for="clientContactInfo"
                  class="form-label"
                >客户联系方式</label>
                <input
                  id="clientContactInfo"
                  v-model="editFormData.client_contact_info"
                  name="clientContactInfo"
                  type="text"
                  class="form-input"
                  placeholder="请输入客户联系方式"
                >
              </div>
              <div class="form-item">
                <label
                  for="status"
                  class="form-label"
                >状态</label>
                <select
                  id="status"
                  v-model="editFormData.status"
                  name="status"
                  class="form-input"
                >
                  <option value="执行中">
                    执行中
                  </option>
                  <option value="待确认">
                    待确认
                  </option>
                  <option value="已完成">
                    已完成
                  </option>
                  <option value="已退回">
                    已退回
                  </option>
                </select>
              </div>
            </div>
          </div>
          <div class="form-item-full">
            <label
              for="remarks"
              class="form-label"
            >备注</label>
            <textarea
              id="remarks"
              v-model="editFormData.remarks"
              name="remarks"
              class="form-input form-textarea"
              placeholder="请输入备注"
              maxlength="500"
            />
          </div>
          <div class="form-item-full">
            <span class="form-label">施工人员</span>
            <div class="worker-section">
              <button
                type="button"
                class="btn btn-worker"
                @click="showEditWorkerModal = true"
              >
                {{ editWorkerCount > 0 ? `已录入 ${editWorkerCount} 人` : '录入施工人员' }}
              </button>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button
            class="btn btn-cancel"
            @click="closeEditModal"
          >
            取消
          </button>
          <button
            class="btn btn-save"
            :disabled="saving"
            @click="handleUpdate"
          >
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="showSignatureModal"
      class="modal-overlay"
      @click.self="showSignatureModal = false"
    >
      <div class="modal-container signature-modal">
        <div class="modal-header">
          <h3 class="modal-title">
            班组签字
          </h3>
          <button
            class="modal-close"
            @click="showSignatureModal = false"
          >
            ×
          </button>
        </div>
        <div class="modal-body">
          <SignaturePad
            @confirm="handleSignatureConfirm"
            @cancel="showSignatureModal = false"
          />
        </div>
      </div>
    </div>

    <WorkerEntryModal
      v-if="showWorkerModal"
      :project-id="formData.project_id"
      :project-name="formData.project_name"
      :work-date-start="formData.plan_start_date"
      :work-date-end="formData.plan_end_date"
      :initial-workers="workers"
      @close="showWorkerModal = false"
      @confirm="handleWorkerConfirm"
    />

    <WorkerEntryModal
      v-if="showEditWorkerModal"
      :project-id="editFormData.project_id"
      :project-name="editFormData.project_name"
      :work-date-start="editFormData.plan_start_date"
      :work-date-end="editFormData.plan_end_date"
      :initial-workers="editWorkers"
      @close="showEditWorkerModal = false"
      @confirm="handleEditWorkerConfirm"
    />

    <div
      v-if="showRejectModal"
      class="modal-overlay"
      @click.self="closeRejectModal"
    >
      <div class="modal-container modal-small">
        <div class="modal-header">
          <h3 class="modal-title">
            退回确认
          </h3>
          <button
            class="modal-close"
            @click="closeRejectModal"
          >
            ×
          </button>
        </div>
        <div class="modal-body">
          <div class="form-item-full">
            <label
              for="rejectReason"
              class="form-label"
            >退回原因 <span class="required">*</span></label>
            <textarea
              id="rejectReason"
              v-model="rejectReason"
              name="rejectReason"
              class="form-input form-textarea"
              placeholder="请输入退回原因（10-500字符）"
              maxlength="500"
              rows="4"
            />
            <div class="char-count">
              {{ rejectReason.length }}/500
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button
            class="btn btn-cancel"
            @click="closeRejectModal"
          >
            取消
          </button>
          <button
            class="btn btn-reject"
            :disabled="saving"
            @click="confirmReject"
          >
            {{ saving ? '处理中...' : '确认退回' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, onMounted, onUnmounted, reactive, watch, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { spotWorkService, type SpotWork } from '@/services/spotWork'
import { projectInfoService, type ProjectInfo } from '@/services/projectInfo'
import { personnelService, type Personnel } from '@/services/personnel'
import { Toast, SearchInput } from '@sstcp/shared'
import PhotoUpload from '@/components/PhotoUpload.vue'
import SignaturePad from '@/components/SignaturePad.vue'
import WorkerEntryModal from '@/components/WorkerEntryModal.vue'
import { WORK_STATUS, formatDate as formatDateUtil } from '@/config/constants'
import { useUserStore } from '@/stores/userStore'

interface WorkerInfo {
  id?: number
  name: string
  gender: string
  birthDate: string
  address: string
  idCardNumber: string
  issuingAuthority: string
  validPeriod: string
  idCardFront: string
  idCardBack: string
}

interface WorkItem {
  id: number
  work_id: string
  project_id: string
  project_name: string
  plan_start_date: string
  plan_end_date: string
  client_name: string
  client_contact: string
  client_contact_info: string
  maintenance_personnel: string
  status: string
  remarks?: string
  work_content?: string
  worker_count?: number
  work_days?: number
  photos?: string[]
  signature?: string
}

export default defineComponent({
  name: 'SpotWorkManagement',
  components: {
    Toast,
    SearchInput,
    PhotoUpload,
    SignaturePad,
    WorkerEntryModal,
  },
  setup() {
    const userStore = useUserStore()
    const router = useRouter()
    const currentPage = ref(1)
    const pageSize = ref(10)
    const jumpPage = ref(1)
    const loading = ref(false)
    const saving = ref(false)
    const totalElements = ref(0)
    const totalPages = ref(1)
    const isAddModalOpen = ref(false)
    const isEditModalOpen = ref(false)
    const editingId = ref<number | null>(null)
    const showSignatureModal = ref(false)
    const showWorkerModal = ref(false)
    const showEditWorkerModal = ref(false)
    const editWorkers = ref<WorkerInfo[]>([])
    const editWorkerCount = computed(() => editWorkers.value.length)

    const isAdmin = ref(userStore.isAdmin())
    const isDepartmentManager = ref(userStore.isDepartmentManager?.() || false)
    const currentUserName = ref(userStore.currentUser?.name || '')

    const canEditWork = (item: WorkItem): boolean => {
      if (isAdmin.value) return true
      if (item.status !== WORK_STATUS.IN_PROGRESS) return false
      return item.maintenance_personnel === currentUserName.value
    }

    const canUpdateWork = (item: WorkItem): boolean => {
      const isEditableStatus = item.status === WORK_STATUS.PENDING_CONFIRM ||
                               item.status === WORK_STATUS.RETURNED
      if (!isEditableStatus) return false
      if (isAdmin.value) return true
      return item.maintenance_personnel === currentUserName.value
    }

    const canRecallWork = (item: WorkItem): boolean => {
      if (item.status !== WORK_STATUS.PENDING_CONFIRM) return false
      if (isAdmin.value) return true
      return item.maintenance_personnel === currentUserName.value
    }

    const canDeleteWork = (item: WorkItem): boolean => {
      if (isAdmin.value) return true
      if (item.status === WORK_STATUS.RETURNED && item.maintenance_personnel === currentUserName.value) return true
      return false
    }

    const toast = reactive({
      visible: false,
      message: '',
      type: 'success' as 'success' | 'error' | 'warning' | 'info',
    })

    let showTimer: ReturnType<typeof setTimeout> | null = null
    const showToast = (
      message: string,
      type: 'success' | 'error' | 'warning' | 'info' = 'success'
    ) => {
      if (showTimer) { clearTimeout(showTimer); showTimer = null }
      if (toast.visible) {
        toast.visible = false
        showTimer = setTimeout(() => {
          toast.message = message
          toast.type = type
          toast.visible = true
          showTimer = null
        }, 50)
      } else {
        toast.message = message
        toast.type = type
        toast.visible = true
      }
    }

    const searchForm = ref({
      project_name: '',
      work_id: '',
      status: '',
    })

    const statusOptions = [
      { label: '执行中', value: WORK_STATUS.IN_PROGRESS },
      { label: '待确认', value: WORK_STATUS.PENDING_CONFIRM },
      { label: '已完成', value: WORK_STATUS.COMPLETED },
      { label: '已退回', value: WORK_STATUS.RETURNED },
    ]

    const projectList = ref<ProjectInfo[]>([])
    const personnelList = ref<Personnel[]>([])
    const workers = ref<WorkerInfo[]>([])

    const formData = ref({
      project_name: '',
      project_id: '',
      work_id: '',
      client_name: '',
      client_contact: '',
      client_contact_info: '',
      plan_start_date: '',
      plan_end_date: '',
      maintenance_personnel: '',
      status: WORK_STATUS.IN_PROGRESS,
      work_content: '',
      remarks: '',
      photos: [] as string[],
      signature: '',
    })

    const editFormData = ref({
      id: 0,
      work_id: '',
      project_id: '',
      project_name: '',
      plan_start_date: '',
      plan_end_date: '',
      client_name: '',
      client_contact: '',
      client_contact_info: '',
      maintenance_personnel: '',
      status: '',
      remarks: '',
      work_content: '',
      photos: [] as string[],
      signature: '',
    })

    const workDays = computed(() => {
      if (!formData.value.plan_start_date || !formData.value.plan_end_date) return 0
      const start = new Date(formData.value.plan_start_date)
      const end = new Date(formData.value.plan_end_date)
      const diffTime = Math.abs(end.getTime() - start.getTime())
      return Math.ceil(diffTime / (1000 * 60 * 60 * 24)) + 1
    })

    const workerCount = computed(() => workers.value.length)

    const calculateDays = (startDate: string, endDate: string) => {
      if (!startDate || !endDate) return 0
      const start = new Date(startDate)
      const end = new Date(endDate)
      const diffTime = Math.abs(end.getTime() - start.getTime())
      return Math.ceil(diffTime / (1000 * 60 * 60 * 24)) + 1
    }

    const calculateWorkDays = () => {
      // This is just to trigger the computed property update
    }

    const workData = ref<WorkItem[]>([])

    const loadData = async () => {
      loading.value = true
      try {
        const response = await spotWorkService.getList({
          page: currentPage.value - 1,
          size: pageSize.value,
          project_name: searchForm.value.project_name || undefined,
          work_id: searchForm.value.work_id || undefined,
          status: searchForm.value.status || undefined,
        })

        if (response.code === 200 && response.data) {
          const pageData = response.data as { items?: SpotWork[]; total?: number; totalPages?: number }
          workData.value = (pageData.items || []).map((item: SpotWork) => ({
            id: item.id,
            work_id: item.work_id,
            project_id: item.project_id,
            project_name: item.project_name,
            plan_start_date: item.plan_start_date,
            plan_end_date: item.plan_end_date,
            client_name: item.client_name || '',
            client_contact: item.client_contact || '',
            client_contact_info: item.client_contact_info || '',
            maintenance_personnel: item.maintenance_personnel || '',
            status: item.status || '执行中',
            remarks: item.remarks || '',
            work_content: item.work_content || '',
            worker_count: item.worker_count || 0,
            photos: Array.isArray(item.photos) ? item.photos : (typeof item.photos === 'string' ? JSON.parse(item.photos) : []),
            signature: item.signature || '',
          }))
          totalElements.value = pageData.total || 0
          totalPages.value = pageData.totalPages || 1
        }
      } catch (error: any) {
        console.error('加载数据失败:', error)
      } finally {
        loading.value = false
      }
    }

    const formatDate = (dateStr: string) => {
      return formatDateUtil(dateStr)
    }

    const handleSearch = () => {
      currentPage.value = 1
      loadData()
    }

    const loadProjects = async () => {
      try {
        const response = await projectInfoService.getAll()
        if (response.code === 200 && response.data) {
          projectList.value = response.data
        }
      } catch (error) {
        console.error('加载项目列表失败:', error)
      }
    }

    const loadPersonnel = async () => {
      try {
        const response = await personnelService.getAll()
        if (response.code === 200 && response.data) {
          personnelList.value = response.data
        }
      } catch (error) {
        console.error('加载人员列表失败:', error)
      }
    }

    const handleProjectChange = async () => {
      const selectedProject = projectList.value.find(
        (p) => p.project_name === formData.value.project_name
      )
      if (selectedProject) {
        formData.value.project_id = selectedProject.project_id
        formData.value.client_name = selectedProject.client_name ?? ''
        formData.value.client_contact = selectedProject.client_contact || ''
        formData.value.client_contact_info = selectedProject.client_contact_info || ''
        formData.value.maintenance_personnel = selectedProject.project_manager || ''
        await generateWorkId()
      }
    }

    const generateWorkId = async () => {
      if (!formData.value.project_id) return

      try {
        const response = await spotWorkService.generateId(formData.value.project_id)
        if (response.code === 200 && response.data) {
          formData.value.work_id = response.data.work_id
        }
      } catch (error) {
        console.error('生成用工单编号失败:', error)
        const today = new Date()
        const year = today.getFullYear()
        const month = String(today.getMonth() + 1).padStart(2, '0')
        const day = String(today.getDate()).padStart(2, '0')
        const dateStr = `${year}${month}${day}`
        formData.value.work_id = `YG-${formData.value.project_id}-${dateStr}-01`
      }
    }

    const getTodayDate = () => {
      const today = new Date()
      const year = today.getFullYear()
      const month = String(today.getMonth() + 1).padStart(2, '0')
      const day = String(today.getDate()).padStart(2, '0')
      return `${year}-${month}-${day}`
    }

    const handleAdd = async () => {
      resetForm()
      await Promise.all([loadProjects(), loadPersonnel()])
      isAddModalOpen.value = true
    }

    const closeAddModal = () => {
      isAddModalOpen.value = false
      resetForm()
    }

    const resetForm = () => {
      const today = getTodayDate()
      formData.value = {
        project_name: '',
        project_id: '',
        work_id: '',
        client_name: '',
        client_contact: '',
        client_contact_info: '',
        plan_start_date: today,
        plan_end_date: today,
        maintenance_personnel: '',
        status: WORK_STATUS.IN_PROGRESS,
        work_content: '',
        remarks: '',
        photos: [],
        signature: '',
      }
      workers.value = []
    }

    const openSignatureModal = () => {
      showSignatureModal.value = true
    }

    const handleSignatureConfirm = (signatureData: string) => {
      formData.value.signature = signatureData
      showSignatureModal.value = false
    }

    const openWorkerModal = () => {
      showWorkerModal.value = true
    }

    const handleWorkerConfirm = (workerList: WorkerInfo[]) => {
      workers.value = workerList
      showWorkerModal.value = false
    }

    const handleEditWorkerConfirm = (workerList: WorkerInfo[]) => {
      editWorkers.value = workerList
      showEditWorkerModal.value = false
    }

    const handleSave = async () => {
      if (!formData.value.project_name) {
        showToast('请选择项目名称', 'error')
        return
      }
      if (!formData.value.maintenance_personnel) {
        showToast('请选择运维人员', 'error')
        return
      }
      if (!formData.value.plan_start_date) {
        showToast('请选择计划开始日期', 'error')
        return
      }
      if (!formData.value.plan_end_date) {
        showToast('请选择计划结束日期', 'error')
        return
      }
      if (!formData.value.work_content) {
        showToast('请输入工作内容', 'error')
        return
      }
      if (formData.value.photos.length === 0) {
        showToast('请上传现场图片', 'error')
        return
      }
      if (!formData.value.signature) {
        showToast('请完成班组签字', 'error')
        return
      }

      saving.value = true

      try {
        // 不传 work_id，由后端保存时通过数据库序列实时生成唯一编号，避免预生成编号已被占用导致 409
        const response = await spotWorkService.create({
          project_id: formData.value.project_id,
          project_name: formData.value.project_name,
          plan_start_date: formData.value.plan_start_date,
          plan_end_date: formData.value.plan_end_date,
          client_name: formData.value.client_name,
          client_contact: formData.value.client_contact,
          client_contact_info: formData.value.client_contact_info,
          maintenance_personnel: formData.value.maintenance_personnel,
          status: '待确认',
          work_content: formData.value.work_content,
          remarks: formData.value.remarks || '',
          photos: formData.value.photos,
          signature: formData.value.signature,
        })

        if (response.code === 200) {
          if (workers.value.length > 0) {
            try {
              await spotWorkService.saveWorkers({
                project_id: formData.value.project_id,
                project_name: formData.value.project_name,
                start_date: formData.value.plan_start_date,
                end_date: formData.value.plan_end_date,
                workers: workers.value.map(w => ({
                  name: w.name,
                  gender: w.gender || null,
                  birthDate: w.birthDate || null,
                  address: w.address || null,
                  idCardNumber: w.idCardNumber,
                  issuingAuthority: w.issuingAuthority || null,
                  validPeriod: w.validPeriod || null,
                  idCardFront: w.idCardFront,
                  idCardBack: w.idCardBack,
                })),
              })
            } catch (e) {
              console.error('Failed to save workers:', e)
              showToast('工单创建成功，但施工人员保存失败', 'warning')
            }
          }
          showToast('保存成功', 'success')
          closeAddModal()
          loadData()
        } else {
          showToast(response.message || '保存失败', 'error')
        }
      } catch (error: any) {
        console.error('保存失败:', error)
        showToast(error?.message || '保存失败，请检查网络连接', 'error')
      } finally {
        saving.value = false
      }
    }

    const handleView = (item: WorkItem) => {
      router.push({
        name: 'SpotWorkDetail',
        query: { id: item.id },
      })
    }

    const handleEdit = async (item: WorkItem) => {
      try {
        const response = await spotWorkService.getById(item.id)
        if (response.code === 200) {
          const data = response.data as SpotWork
          editFormData.value = {
            id: data.id,
            work_id: data.work_id,
            project_id: data.project_id,
            project_name: data.project_name,
            plan_start_date: data.plan_start_date ? String(data.plan_start_date).split('T')[0] : '',
            plan_end_date: data.plan_end_date ? String(data.plan_end_date).split('T')[0] : '',
            client_name: data.client_name || '',
            client_contact: data.client_contact || '',
            client_contact_info: data.client_contact_info || '',
            maintenance_personnel: data.maintenance_personnel || '',
            status: data.status || '执行中',
            remarks: data.remarks || '',
            work_content: data.work_content || '',
            photos: Array.isArray(data.photos) ? data.photos : (typeof data.photos === 'string' ? (() => { try { return JSON.parse(data.photos) } catch { return [] } })() : []),
            signature: data.signature || '',
          }
          editingId.value = data.id
          editWorkers.value = (data.workers || []).map((w: any) => ({
            id: w.id,
            name: w.name || '',
            gender: w.gender || '',
            birthDate: w.birth_date || '',
            address: w.address || '',
            idCardNumber: w.id_card_number || '',
            issuingAuthority: w.issuing_authority || '',
            validPeriod: w.valid_period || '',
            idCardFront: w.id_card_front || '',
            idCardBack: w.id_card_back || '',
          }))
          isEditModalOpen.value = true
        }
      } catch (error) {
        console.error('获取工单详情失败:', error)
        showToast('获取工单详情失败', 'error')
      }
    }

    const closeEditModal = () => {
      isEditModalOpen.value = false
      editingId.value = null
      editWorkers.value = []
    }

    const handleUpdate = async () => {
      if (!editFormData.value.maintenance_personnel) {
        showToast('请选择运维人员', 'error')
        return
      }
      if (!editFormData.value.plan_start_date) {
        showToast('请选择计划开始日期', 'error')
        return
      }
      if (!editFormData.value.plan_end_date) {
        showToast('请选择计划结束日期', 'error')
        return
      }

      saving.value = true

      try {
        const response = await spotWorkService.patch(editFormData.value.id, {
          project_name: editFormData.value.project_name,
          plan_start_date: editFormData.value.plan_start_date,
          plan_end_date: editFormData.value.plan_end_date,
          client_name: editFormData.value.client_name,
          client_contact: editFormData.value.client_contact,
          client_contact_info: editFormData.value.client_contact_info,
          maintenance_personnel: editFormData.value.maintenance_personnel,
          work_content: editFormData.value.work_content,
          remarks: editFormData.value.remarks || '',
        })

        if (response.code === 200) {
          if (editWorkers.value.length > 0) {
            try {
              await spotWorkService.saveWorkers({
                project_id: editFormData.value.project_id,
                project_name: editFormData.value.project_name,
                start_date: editFormData.value.plan_start_date,
                end_date: editFormData.value.plan_end_date,
                workers: editWorkers.value.map(w => ({
                  name: w.name,
                  gender: w.gender || null,
                  birthDate: w.birthDate || null,
                  address: w.address || null,
                  idCardNumber: w.idCardNumber,
                  issuingAuthority: w.issuingAuthority || null,
                  validPeriod: w.validPeriod || null,
                  idCardFront: w.idCardFront || null,
                  idCardBack: w.idCardBack || null,
                  ...(w.id ? { id: w.id } : {}),
                })),
              })
            } catch (workerError) {
              console.error('施工人员保存失败:', workerError)
              showToast('工单更新成功，但施工人员保存失败', 'warning')
            }
          }
          showToast('更新成功', 'success')
          await loadData()
          closeEditModal()
        } else {
          showToast(response.message || '更新失败', 'error')
        }
      } catch (error: any) {
        console.error('更新失败:', error)
        showToast('更新失败，请检查网络连接', 'error')
      } finally {
        saving.value = false
      }
    }

    const handleExport = async (item: WorkItem) => {
      const filename = `零星用工单_${item.work_id}.pdf`
      
      try {
        const token = localStorage.getItem('token')
        const response = await fetch(`/api/v1/export/spot-work/${item.id}`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        })

        if (!response.ok) {
          let errorMsg = '导出失败'
          try {
            const error = await response.json()
            errorMsg = error.message || errorMsg
          } catch {
            errorMsg = `导出失败 (${response.status})`
          }
          showToast(errorMsg, 'error')
          return
        }

        const contentType = response.headers.get('content-type') || ''
        if (!contentType.includes('application/pdf') && !contentType.includes('octet-stream')) {
          showToast('服务器返回了非PDF文件', 'error')
          return
        }

        const blob = await response.blob()

        if (blob.size === 0) {
          showToast('导出的PDF文件为空', 'error')
          return
        }

        let fileHandle: any = null

        if ('showSaveFilePicker' in window && window.isSecureContext) {
          try {
            fileHandle = await (window as any).showSaveFilePicker({
              suggestedName: filename,
              types: [{
                description: 'PDF文件',
                accept: { 'application/pdf': ['.pdf'] }
              }]
            })
          } catch (err: any) {
            if (err.name === 'AbortError') {
              return
            }
          }
        }

        if (fileHandle) {
          const writable = await fileHandle.createWritable()
          await writable.write(blob)
          await writable.close()
          showToast('导出成功', 'success')
        } else {
          const url = window.URL.createObjectURL(blob)
          const a = document.createElement('a')
          a.href = url
          a.download = filename
          document.body.appendChild(a)
          a.click()
          document.body.removeChild(a)
          setTimeout(() => window.URL.revokeObjectURL(url), 1000)
          showToast('导出成功', 'success')
        }
      } catch (error) {
        console.error('导出失败:', error)
        showToast('导出失败，请检查网络连接', 'error')
      }
    }

    const showRejectModal = ref(false)
    const rejectReason = ref('')
    const pendingRejectItem = ref<WorkItem | null>(null)

    const handleReject = (item: WorkItem) => {
      pendingRejectItem.value = item
      rejectReason.value = ''
      showRejectModal.value = true
    }

    const handleApprove = async (item: WorkItem) => {
      if (!confirm('确认审批通过此工单？')) return
      saving.value = true
      try {
        const response = await spotWorkService.approve(item.id, true)
        if (response.code === 200) {
          showToast('审批通过', 'success')
          await loadData()
        } else {
          showToast(response.message || '审批失败', 'error')
        }
      } catch (error: any) {
        console.error('审批失败:', error)
        showToast(error.response?.data?.detail || '审批失败，请检查网络连接', 'error')
      } finally {
        saving.value = false
      }
    }

    const handleRecall = async (item: WorkItem) => {
      if (!confirm('确认撤回此工单？撤回后可继续编辑。')) return
      try {
        const response = await spotWorkService.recall(item.id)
        if (response.code === 200) {
          showToast('撤回成功', 'success')
          await loadData()
        } else {
          showToast(response.message || '撤回失败', 'error')
        }
      } catch (error) {
        console.error('撤回失败:', error)
        showToast('撤回失败', 'error')
      }
    }

    const closeRejectModal = () => {
      showRejectModal.value = false
      pendingRejectItem.value = null
      rejectReason.value = ''
    }

    const confirmReject = async () => {
      if (!pendingRejectItem.value) return

      const reason = rejectReason.value.trim()
      if (!reason) {
        showToast('请输入退回原因', 'error')
        return
      }
      if (reason.length < 10) {
        showToast('退回原因至少需要10个字符', 'error')
        return
      }
      if (reason.length > 500) {
        showToast('退回原因不能超过500个字符', 'error')
        return
      }

      saving.value = true
      try {
        const response = await spotWorkService.patch(pendingRejectItem.value.id, {
          status: '已退回',
          reject_reason: reason,
        })

        if (response.code === 200) {
          showToast('已退回', 'success')
          closeRejectModal()
          await loadData()
        } else {
          showToast(response.message || '退回失败', 'error')
        }
      } catch (error: any) {
        console.error('退回失败:', error)
        showToast(error.response?.data?.detail || '退回失败，请检查网络连接', 'error')
      } finally {
        saving.value = false
      }
    }

    const handleDelete = async (item: WorkItem) => {
      try {
        await ElMessageBox.confirm(`确定要删除用工单 ${item.work_id} 吗？`, '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning',
        })

        await spotWorkService.delete(item.id)
        showToast('删除成功', 'success')
        loadData()
      } catch (error: any) {
        if (error !== 'cancel') {
          console.error('删除失败:', error)
          showToast('删除失败', 'error')
        }
      }
    }

    const handleJump = () => {
      const page = parseInt(String(jumpPage.value))
      if (page >= 1 && page <= totalPages.value) {
        currentPage.value = page
      }
    }

    const handleProjectInfoChanged = () => {
      loadProjects()
    }

    watch([currentPage, pageSize], () => {
      loadData()
    })

    onMounted(() => {
      loadData()
      window.addEventListener('user-changed', handleUserChanged)
      window.addEventListener('project-info-changed', handleProjectInfoChanged)
    })

    onUnmounted(() => {
      window.removeEventListener('user-changed', handleUserChanged)
      window.removeEventListener('project-info-changed', handleProjectInfoChanged)
    })

    const handleUserChanged = () => {
      isAdmin.value = userStore.isAdmin()
      loadData()
    }

    return {
      currentPage,
      pageSize,
      jumpPage,
      loading,
      saving,
      totalElements,
      totalPages,
      isAddModalOpen,
      isEditModalOpen,
      editingId,
      isAdmin,
      isDepartmentManager,
      toast,
      searchForm,
      statusOptions,
      formData,
      editFormData,
      projectList,
      personnelList,
      workData,
      workers,
      workDays,
      workerCount,
      showSignatureModal,
      showWorkerModal,
      showEditWorkerModal,
      editWorkers,
      editWorkerCount,
      showRejectModal,
      rejectReason,
      pendingRejectItem,
      formatDate,
      WORK_STATUS,
      handleSearch,
      handleProjectChange,
      handleAdd,
      closeAddModal,
      handleSave,
      handleView,
      handleEdit,
      closeEditModal,
      handleUpdate,
      handleExport,
      handleReject,
      handleApprove,
      handleRecall,
      canEditWork,
      canUpdateWork,
      canRecallWork,
      canDeleteWork,
      closeRejectModal,
      confirmReject,
      handleDelete,
      handleJump,
      showToast,
      calculateDays,
      calculateWorkDays,
      openSignatureModal,
      handleSignatureConfirm,
      openWorkerModal,
      handleWorkerConfirm,
      handleEditWorkerConfirm,
    }
  },
})
</script>

<style scoped>
.spot-work-page {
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
  align-items: center;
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
  min-width: 200px;
}

.search-input:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.1);
}

.search-select {
  padding: 8px 12px;
  border: 1px solid #d0d7de;
  border-radius: 4px;
  font-size: 14px;
  outline: none;
  min-width: 120px;
  background: var(--color-bg-card);
  cursor: pointer;
}

.search-select:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.1);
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

.btn-search {
  background: var(--color-primary);
  color: var(--color-bg-card);
}

.btn-search:hover {
  background: var(--color-primary-dark);
}

.table-section {
  background: var(--color-bg-card);
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
}

.data-table {
  width: 100%;
  border-collapse: collapse;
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

.action-cell {
  display: flex;
  gap: 8px;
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

.action-edit {
  color: var(--color-primary);
}

.action-edit:hover {
  color: var(--color-primary-dark);
}

.action-confirm {
  color: var(--color-success);
}

.action-confirm:hover {
  color: #45a049;
}

.action-delete {
  color: var(--color-danger);
}

.action-delete:hover {
  color: var(--color-danger);
}

.action-export {
  color: var(--color-success);
}

.action-export:hover {
  color: #45a049;
}

.action-reject {
  color: var(--color-danger);
}

.action-reject:hover {
  color: #c53030;
}

.action-approve {
  color: var(--color-success);
}

.action-approve:hover {
  color: #45a049;
}

.status-tag {
  display: inline-block;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.status-pending {
  background: var(--color-bg-card)3cd;
  color: #856404;
}

.status-waiting {
  background: var(--color-bg-card)7e0;
  color: var(--color-warning);
}

.status-in-progress {
  background: var(--color-primary-subtle);
  color: var(--color-bg-card);
}

.status-completed {
  background: #9e9e9e;
  color: var(--color-text-secondary);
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

.page-select:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.1);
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

.page-input:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.1);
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

.modal-container {
  background: var(--color-bg-card);
  border-radius: 8px;
  width: 900px;
  max-width: 95vw;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--color-text-primary);
  margin: 0;
}

.modal-close {
  width: 32px;
  height: 32px;
  border: none;
  background: none;
  font-size: 24px;
  color: var(--color-text-placeholder);
  cursor: pointer;
  transition: color 0.15s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.modal-close:hover {
  color: var(--color-text-primary);
}

.modal-body {
  padding: 24px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 24px 40px;
  align-items: start;
}

.form-column {
  display: flex;
  flex-direction: column;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-height: 90px;
  padding: 4px 0;
}

.form-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text-regular);
}

.required {
  color: var(--color-danger);
  margin-right: 4px;
}

.form-input {
  padding: 8px 12px;
  border: 1px solid var(--color-border);
  border-radius: 3px;
  font-size: 14px;
  color: var(--color-text-primary);
  background: var(--color-bg-card);
  transition: border-color 0.15s;
}

.form-input:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.1);
}

.form-input::placeholder {
  color: var(--color-text-placeholder);
}

.form-input-readonly {
  background: var(--color-bg-page);
  color: var(--color-text-secondary);
  cursor: not-allowed;
}

.form-input-readonly:focus {
  outline: none;
  border-color: var(--color-border);
  box-shadow: none;
}

.form-value-readonly {
  padding: 8px 12px;
  background: var(--color-bg-page);
  border: 1px solid var(--color-border);
  border-radius: 3px;
  font-size: 14px;
  color: var(--color-text-secondary);
  min-height: 36px;
  display: flex;
  align-items: center;
}

.form-item-full {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 16px;
}

.form-textarea {
  min-height: 100px;
  resize: vertical;
  line-height: 1.5;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 20px 24px;
  border-top: 1px solid var(--color-border);
}

.btn-cancel {
  background: var(--color-bg-card);
  color: var(--color-text-secondary);
  border: 1px solid var(--color-border);
}

.btn-cancel:hover:not(:disabled) {
  background: var(--color-bg-page);
}

.btn-save {
  background: var(--color-primary);
  color: var(--color-bg-card);
}

.btn-save:hover:not(:disabled) {
  background: var(--color-primary-dark);
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.modal-large {
  width: 1000px;
}

.signature-modal {
  width: 600px;
}

.worker-section {
  padding: 12px 0;
}

.btn-worker {
  background: var(--color-bg-card);
  color: var(--color-primary);
  border: 1px solid var(--color-primary);
  padding: 10px 20px;
}

.btn-worker:hover {
  background: var(--color-primary-subtle);
}

.signature-section {
  padding: 12px 0;
}

.signature-preview {
  display: flex;
  align-items: center;
  gap: 16px;
}

.signature-preview img {
  max-width: 200px;
  max-height: 100px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: var(--color-bg-page);
}

.btn-clear-signature {
  padding: 6px 12px;
  border: 1px solid var(--color-danger);
  border-radius: 4px;
  background: var(--color-bg-card);
  color: var(--color-danger);
  font-size: 12px;
  cursor: pointer;
}

.btn-clear-signature:hover {
  background: var(--color-danger-subtle);
}

.btn-signature {
  background: var(--color-bg-card);
  color: var(--color-primary);
  border: 1px solid var(--color-primary);
  padding: 12px 24px;
}

.btn-signature:hover {
  background: var(--color-primary-subtle);
}
</style>
