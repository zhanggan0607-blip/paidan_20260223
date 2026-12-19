<script setup lang="ts">
defineOptions({ name: 'SpotWorkQuickFillPage' })
import { ref, onMounted, computed, onActivated } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { showLoadingToast, closeToast, showSuccessToast } from 'vant'
import { forceShowFailToast } from '../utils/forceShowToast'
import { spotWorkService, projectInfoService } from '../services'
import { formatDate } from '@sstcp/shared'
import { useNavigation } from '../composables/useNavigation'
import { useFormValidation } from '../composables'
import type { ProjectInfo } from '../types/api'

const router = useRouter()
const route = useRoute()
const { goBack } = useNavigation()
const { formRef, requiredRule, validateRequired, validateForm } = useFormValidation()

const formData = ref({
  projectId: '',
  projectName: '',
  workDateStart: formatDate(new Date()),
  workDateEnd: formatDate(new Date()),
  workContent: '',
  remark: '',
})

const projectList = ref<ProjectInfo[]>([])
const showProjectPicker = ref(false)
const showDateRangePicker = ref(false)
const loading = ref(false)

const selectedProjectName = ref('')

const minDate = new Date(2020, 0, 1)
const maxDate = new Date(2030, 11, 31)

const dateDisplayText = computed(() => {
  if (formData.value.workDateStart === formData.value.workDateEnd) {
    return formData.value.workDateStart
  }
  return `${formData.value.workDateStart} 至 ${formData.value.workDateEnd}`
})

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

const handleProjectConfirm = ({
  selectedOptions,
  selectedValues,
}: {
  selectedOptions: Array<{ text: string; value: string }>
  selectedValues: string[]
}) => {
  const selectedValue = selectedValues && selectedValues.length > 0 ? selectedValues[0] : null
  if (selectedValue) {
    const project = projectList.value.find((p) => p.id.toString() === selectedValue)
    if (project) {
      formData.value.projectId = project.project_id
      formData.value.projectName = project.project_name
      selectedProjectName.value = project.project_name
    }
  } else if (selectedOptions && selectedOptions.length > 0) {
    const selected = selectedOptions[0]
    if (selected) {
      const project = projectList.value.find((p) => p.id.toString() === selected.value)
      if (project) {
        formData.value.projectId = project.project_id
        formData.value.projectName = project.project_name
        selectedProjectName.value = project.project_name
      }
    }
  }
  showProjectPicker.value = false
}

const handleDateRangeConfirm = (values: Date[]) => {
  if (values && values.length === 2) {
    formData.value.workDateStart = formatDate(values[0])
    formData.value.workDateEnd = formatDate(values[1])
  }
  showDateRangePicker.value = false
}

const QUICK_FILL_STORAGE_KEY = 'spot_work_quick_fill_form'

const saveFormToStorage = () => {
  const data = {
    formData: formData.value,
    selectedProjectName: selectedProjectName.value,
  }
  sessionStorage.setItem(QUICK_FILL_STORAGE_KEY, JSON.stringify(data))
}

const restoreFormFromStorage = () => {
  const saved = sessionStorage.getItem(QUICK_FILL_STORAGE_KEY)
  if (saved) {
    try {
      const data = JSON.parse(saved)
      if (data.formData) {
        formData.value = { ...formData.value, ...data.formData }
      }
      if (data.selectedProjectName) {
        selectedProjectName.value = data.selectedProjectName
      }
    } catch (e) {
      console.error('Failed to restore form data:', e)
    }
  }
}

const clearFormStorage = () => {
  sessionStorage.removeItem(QUICK_FILL_STORAGE_KEY)
}

const handleWorkerEntry = () => {
  saveFormToStorage()
  router.push({
    path: '/spot-work/worker-entry',
    query: {
      projectId: formData.value.projectId,
      projectName: formData.value.projectName,
      workDateStart: formData.value.workDateStart,
      workDateEnd: formData.value.workDateEnd,
      from: route.fullPath,
    },
  })
}

const handleSubmit = async () => {
  const pickerValid = validateRequired([
    { key: 'projectName', label: '项目名称', value: () => formData.value.projectName, message: '请选择项目名称' },
    { key: 'workDateStart', label: '用工开始日期', value: () => formData.value.workDateStart, message: '请选择用工开始日期' },
    { key: 'workDateEnd', label: '用工结束日期', value: () => formData.value.workDateEnd, message: '请选择用工结束日期' },
  ])
  if (!pickerValid) return

  const formValid = await validateForm()
  if (!formValid) return

  loading.value = true
  showLoadingToast({ message: '提交中...', forbidClick: true })

  try {
    const response = await spotWorkService.quickFill({
      project_id: formData.value.projectId,
      project_name: formData.value.projectName,
      plan_start_date: formData.value.workDateStart,
      plan_end_date: formData.value.workDateEnd,
      work_content: formData.value.workContent,
      remark: formData.value.remark,
    } as any)
    if (response.code === 200) {
      showSuccessToast('提交成功')
      clearFormStorage()
      goBack()
    } else {
      forceShowFailToast(response.message || '提交失败')
    }
  } catch (error) {
    console.error('Failed to submit:', error)
    forceShowFailToast('提交失败，请重试')
  } finally {
    loading.value = false
    closeToast()
  }
}

const handleBack = () => {
  goBack()
}

const projectColumns = computed(() => {
  return projectList.value.map((p) => ({
    text: p.project_name,
    value: p.id.toString(),
    project_id: p.project_id,
    client_name: p.client_name,
  }))
})

onMounted(() => {
  fetchProjectList()
  restoreFormFromStorage()
})

onActivated(() => {
  restoreFormFromStorage()
})
</script>

<template>
  <div class="quick-fill-page">
    <van-nav-bar fixed placeholder @click-left="handleBack">
      <template #left>
        <div class="nav-left">
          <van-icon name="arrow-left" />
          <span>返回</span>
        </div>
      </template>
    </van-nav-bar>

    <van-form ref="formRef">
    <van-cell-group inset title="基本信息">
      <van-cell
        :title="selectedProjectName || '请选择项目'"
        label="项目名称"
        is-link
        required
        @click="showProjectPicker = true"
      />
      <van-cell
        :title="dateDisplayText"
        label="用工日期"
        is-link
        required
        @click="showDateRangePicker = true"
      />
      <van-field
        v-model="formData.workContent"
        name="work_content"
        label="工作内容"
        placeholder="请输入工作内容"
        type="textarea"
        rows="3"
        maxlength="800"
        show-word-limit
        required
        :rules="requiredRule('工作内容')"
      />
      <van-cell is-link @click="handleWorkerEntry">
        <template #title>
          <van-button type="primary" size="small">施工人员录入</van-button>
        </template>
      </van-cell>
      <van-field
        v-model="formData.remark"
        name="remark"
        label="备注"
        placeholder="请输入备注"
        type="textarea"
        rows="2"
      />
    </van-cell-group>

    <div class="submit-btn">
      <van-button type="primary" block :loading="loading" @click="handleSubmit"> 提交 </van-button>
    </div>
    </van-form>

    <van-popup v-model:show="showProjectPicker" position="bottom" round>
      <van-picker
        name="选择项目"
        title="选择项目"
        :columns="projectColumns"
        @confirm="handleProjectConfirm"
        @cancel="showProjectPicker = false"
      />
    </van-popup>

    <van-calendar
      v-model:show="showDateRangePicker"
      type="range"
      title="选择用工日期"
      :min-date="minDate"
      :max-date="maxDate"
      :poppable="true"
      :show-confirm="true"
      color="var(--color-primary)"
      @confirm="handleDateRangeConfirm"
    />
  </div>
</template>

<style scoped>
.quick-fill-page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

:deep(.van-cell-group--inset) {
  margin: 12px;
}

.submit-btn {
  padding: 16px;
  margin-top: 16px;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--color-nav-text);
}
</style>
