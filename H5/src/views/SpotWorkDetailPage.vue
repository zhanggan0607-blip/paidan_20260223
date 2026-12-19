<script setup lang="ts">
import { ref, onMounted, onActivated, computed, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  showLoadingToast,
  closeToast,
  showSuccessToast,
  showConfirmDialog,
  showImagePreview,
} from 'vant'
import { forceShowFailToast } from '../utils/forceShowToast'
import { spotWorkService, uploadService, operationLogService } from '../services'
import {
  formatDate,
  getWorkIdFontSize,
  processPhoto,
  getCurrentLocation,
  maskIdCard,
} from '@sstcp/shared'
import { WORK_STATUS } from '../config/constants'
import { copyOrderId } from '../utils/clipboard'
import { getUploadUrl } from '../utils/uploadUrl'
import { useNavigation, useFormValidation } from '../composables'
import { useUserStore } from '../stores/userStore'
const userStore = useUserStore()
import OperationLogTimeline from '../components/OperationLogTimeline.vue'
import type { SpotWork, SpotWorkWorker } from '../types/api'

const router = useRouter()
const route = useRoute()
const { goBack } = useNavigation()
const { formRef, requiredRule, validateRequired, validateForm, showValidationToast } = useFormValidation()

const loading = ref(false)
const detail = ref<SpotWork | null>(null)
const operationLogRef = ref<InstanceType<typeof OperationLogTimeline> | null>(null)
const isSubmitting = ref(false)
const isInitialized = ref(false)

const formData = ref({
  work_content: '',
  remarks: '',
  signature: '',
})

const currentPhotos = ref<string[]>([])
const showPhotoPopup = ref(false)
const showWorkerPopup = ref(false)
const currentWorker = ref<SpotWorkWorker | null>(null)
const showRejectDialog = ref(false)
const rejectReason = ref('')

const isEditable = computed(() => {
  if (!isWorker.value && !userStore.isManager()) return false
  const status = detail.value?.status
  if (status === WORK_STATUS.COMPLETED) return false
  return (
    status === WORK_STATUS.IN_PROGRESS ||
    status === WORK_STATUS.PENDING_CONFIRM ||
    status === WORK_STATUS.RETURNED
  )
})

const canSubmit = computed(() => {
  if (!formData.value.work_content) return false
  if (currentPhotos.value.length === 0) return false
  if (!formData.value.signature) return false
  if (!isWorker.value && !userStore.isManager()) return false
  return detail.value?.status === WORK_STATUS.IN_PROGRESS
})

const canUpdate = computed(() => {
  if (!isWorker.value && !userStore.isManager()) return false
  const status = detail.value?.status
  return status === WORK_STATUS.PENDING_CONFIRM || status === WORK_STATUS.RETURNED
})

const canApprove = computed(() => userStore.canApproveSpotWork())

const isApproveMode = computed(() => {
  if (!canApprove.value) return false
  if (detail.value?.status !== WORK_STATUS.PENDING_CONFIRM) return false
  if (isWorker.value) return false
  return true
})

const isWorker = computed(() => {
  const user = userStore.currentUser
  if (!user || !detail.value) return false
  const workerName = detail.value.maintenance_personnel?.trim()
  const userName = user.name?.trim()
  if (!workerName || !userName) return false
  if (workerName === userName) return true
  if (workerName.toLowerCase() === userName.toLowerCase()) return true
  const normalize = (s: string) => s.replace(/\s+/g, '').toLowerCase()
  return normalize(workerName) === normalize(userName)
})

const handleBackToList = () => {
  goBack()
}

const showWorkerDetail = (worker: SpotWorkWorker) => {
  currentWorker.value = worker
  showWorkerPopup.value = true
}

const onIdCardError = (event: Event) => {
  const img = event.target as HTMLImageElement
  img.style.display = 'none'
  const parent = img.parentElement
  if (parent) {
    const noPhoto = parent.querySelector('.no-photo')
    if (!noPhoto) {
      const placeholder = document.createElement('div')
      placeholder.className = 'no-photo'
      placeholder.textContent = '图片加载失败'
      parent.appendChild(placeholder)
    }
  }
}

/**
 * 获取状态样式类名
 * @param status 状态
 * @returns 样式类名
 */
const getStatusClass = (status: string) => {
  if (status === '执行中') {
    return 'status-in-progress'
  }
  if (status === '待确认') {
    return 'status-waiting'
  }
  if (status === '已完成') {
    return 'status-completed'
  }
  if (status === '已退回') {
    return 'status-returned'
  }
  return ''
}

const fetchDetail = async () => {
  const id = route.params.id
  if (!id) return

  loading.value = true
  showLoadingToast({ message: '加载中...', forbidClick: true })

  try {
    const response = await spotWorkService.getById(Number(id))
    if (response.code === 200) {
      detail.value = response.data
      if (response.data) {
        formData.value.work_content = response.data.work_content || ''
        formData.value.remarks = response.data.remarks || ''
        formData.value.signature = response.data.signature || ''
        if (response.data.photos) {
          try {
            currentPhotos.value =
              typeof response.data.photos === 'string'
                ? JSON.parse(response.data.photos)
                : response.data.photos
          } catch {
            currentPhotos.value = []
          }
        } else {
          currentPhotos.value = []
        }
      }
    }
  } catch (error) {
    console.error('Failed to fetch detail:', error)
    forceShowFailToast('加载失败')
  } finally {
    loading.value = false
    closeToast()
  }
}

const loadSignature = () => {
  const signatureData = localStorage.getItem('spot_work_signature')
  if (signatureData) {
    formData.value.signature = signatureData
  }
}

const handlePhotoUpload = () => {
  showPhotoPopup.value = true
}

const handlePhotoCapture = () => {
  const ua = navigator.userAgent.toLowerCase()
  const isIOS =
    /iphone|ipad|ipod/.test(ua) ||
    (/mac/i.test(navigator.userAgent) && navigator.maxTouchPoints > 1)
  const isDingTalk = /dingtalk|ddwebview|dd/.test(ua)
  const isMobile = /mobile|android|iphone|ipad|ipod|blackberry|iemobile|opera mini/i.test(ua)
  const useBase64Upload = isIOS || isDingTalk || isMobile || navigator.maxTouchPoints > 1

  if (useBase64Upload) {
    tryCaptureOnIOS()
  } else {
    const input = document.createElement('input')
    input.type = 'file'
    input.accept = 'image/*'
    input.multiple = true
    input.capture = 'environment'

    input.onchange = async (e: Event) => {
      const target = e.target as HTMLInputElement
      const allFiles = target.files
      if (!allFiles || allFiles.length === 0) return

      const remaining = 9 - currentPhotos.value.length
      if (remaining <= 0) {
        forceShowFailToast('已达到最大上传数量')
        return
      }
      const files = Array.from(allFiles).slice(0, remaining)

      showLoadingToast({ message: `处理中(0/${files.length})...`, forbidClick: true })

      const processedFiles: File[] = []
      let processFailed = 0

      for (let i = 0; i < files.length; i++) {
        try {
          showLoadingToast({ message: `处理中(${i + 1}/${files.length})...`, forbidClick: true })
          const userName = userStore.currentUser?.name || '未知用户'
          const location = await getCurrentLocation()
          try {
            const processedFile = await processPhoto(files[i], {
              userName,
              includeLocation: true,
              latitude: location?.latitude,
              longitude: location?.longitude,
            })
            processedFiles.push(processedFile)
          } catch (watermarkError) {
            console.warn('水印处理失败，使用原图:', watermarkError)
            processedFiles.push(files[i])
          }
        } catch (error) {
          console.error('Failed to process photo:', error)
          processFailed++
        }
      }

      if (processedFiles.length === 0) {
        closeToast()
        forceShowFailToast('图片处理失败')
        return
      }

      showLoadingToast({ message: `上传中(${processedFiles.length}张)...`, forbidClick: true })

      try {
        const response = await uploadService.uploadFiles(processedFiles)
        let uploadedCount = 0
        let failedCount = processFailed

        if (response.code === 200 && response.data) {
          const successList = response.data.success || response.data
          if (Array.isArray(successList)) {
            for (const item of successList) {
              if (item.url) {
                currentPhotos.value.push(item.url)
                uploadedCount++
              }
            }
          }
          const failedList = response.data.failed || []
          failedCount += failedList.length
        } else {
          failedCount += processedFiles.length
        }

        closeToast()
        if (uploadedCount > 0) {
          const detailId = detail.value?.id
          if (detailId) {
            try {
              const saveData = {
                work_content: formData.value.work_content,
                photos: currentPhotos.value,
                signature: formData.value.signature,
                remarks: formData.value.remarks,
              }
              await spotWorkService.patch(detailId, saveData)
            } catch (saveError) {
              console.error('保存照片到后端失败:', saveError)
            }
          }
          showSuccessToast(
            `成功上传${uploadedCount}张图片${failedCount > 0 ? `，${failedCount}张失败` : ''}`
          )
        } else {
          forceShowFailToast('上传失败')
        }
      } catch (error) {
        console.error('Batch upload failed:', error)
        closeToast()
        forceShowFailToast('上传失败')
      }
    }

    input.click()
  }
}

/**
 * iOS设备拍照上传
 */
let isIOSUploading = false

const tryCaptureOnIOS = () => {
  isIOSUploading = true
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = 'image/jpeg,image/png'
  input.multiple = true
  input.style.position = 'fixed'
  input.style.top = '0'
  input.style.left = '0'
  input.style.width = '100%'
  input.style.height = '100%'
  input.style.opacity = '0'
  input.style.zIndex = '999999'

  input.onchange = async (e: Event) => {
    const target = e.target as HTMLInputElement
    const allFiles = target.files
    if (!allFiles || allFiles.length === 0) {
      isIOSUploading = false
      return
    }

    if (document.body.contains(input)) {
      document.body.removeChild(input)
    }

    const remaining = 9 - currentPhotos.value.length
    if (remaining <= 0) {
      isIOSUploading = false
      forceShowFailToast('已达到最大上传数量')
      return
    }
    const files = Array.from(allFiles).slice(0, remaining)

    showLoadingToast({ message: `上传中(0/${files.length})...`, forbidClick: true, duration: 0 })

    let uploadedCount = 0
    let failedCount = 0

    for (const file of files) {
      try {
        showLoadingToast({
          message: `处理中(${uploadedCount + failedCount + 1}/${files.length})...`,
          forbidClick: true,
          duration: 0,
        })
        const userName = userStore.currentUser?.name || '未知用户'
        let watermarkedFile: File
        try {
          const location = await getCurrentLocation()
          watermarkedFile = await processPhoto(file, {
            userName,
            includeLocation: true,
            latitude: location?.latitude,
            longitude: location?.longitude,
          })
        } catch (watermarkError: any) {
          console.warn('水印处理失败，使用原图上传:', watermarkError)
          watermarkedFile = file
        }

        showLoadingToast({
          message: `上传中(${uploadedCount + failedCount + 1}/${files.length}) 0%...`,
          forbidClick: true,
          duration: 0,
        })

        const reader = new FileReader()

        const base64Data = await new Promise<string>((resolve, reject) => {
          reader.onload = (ev) => resolve(ev.target?.result as string)
          reader.onerror = reject
          reader.readAsDataURL(watermarkedFile)
        })

        const response = await uploadService.uploadImageBase64(
          base64Data,
          watermarkedFile.name,
          (progress) => {
            showLoadingToast({
              message: `上传中(${uploadedCount + failedCount + 1}/${files.length}) ${progress.percent}%...`,
              forbidClick: true,
              duration: 0,
            })
          }
        )

        if (response.code === 200 && response.data) {
          currentPhotos.value.push(response.data.url)
          uploadedCount++
        } else {
          console.error('上传失败:', response.message)
          failedCount++
        }
      } catch (uploadError: any) {
        console.error('上传请求失败:', uploadError)
        failedCount++
      }
    }

    if (uploadedCount > 0) {
      const photosToSave = [...currentPhotos.value]
      const detailId = detail.value?.id
      if (detailId) {
        const saveData = {
          work_content: formData.value.work_content,
          photos: photosToSave,
          signature: formData.value.signature,
          remarks: formData.value.remarks,
        }

        closeToast()
        showLoadingToast({ message: '正在保存...', forbidClick: true })

        try {
          const saveResponse = await spotWorkService.patch(detailId, saveData)
          closeToast()
          isIOSUploading = false
          if (saveResponse.code === 200) {
            showSuccessToast(
              `成功上传${uploadedCount}张图片${failedCount > 0 ? `，${failedCount}张失败` : ''}`
            )
          } else {
            forceShowFailToast('保存失败: ' + (saveResponse.message || '未知错误'))
          }
        } catch (saveError: any) {
          console.error('保存请求失败:', saveError)
          closeToast()
          isIOSUploading = false
          forceShowFailToast('保存请求失败')
        }
      } else {
        closeToast()
        isIOSUploading = false
        showSuccessToast(
          `成功上传${uploadedCount}张图片${failedCount > 0 ? `，${failedCount}张失败` : ''}`
        )
      }
    } else {
      closeToast()
      isIOSUploading = false
      forceShowFailToast('上传失败')
    }
  }

  document.body.appendChild(input)
  input.click()
}

const handleRemovePhoto = async (index: number) => {
  try {
    await showConfirmDialog({
      title: '提示',
      message: '是否要删除，新增的图片会重新打水印',
    })
    const removedPhoto = currentPhotos.value[index]
    currentPhotos.value.splice(index, 1)
    const detailId = detail.value?.id
    if (detailId) {
      try {
        await spotWorkService.patch(detailId, {
          work_content: formData.value.work_content,
          photos: currentPhotos.value,
          signature: formData.value.signature,
          remarks: formData.value.remarks,
        })
      } catch (saveError) {
        currentPhotos.value.splice(index, 0, removedPhoto)
        forceShowFailToast('删除失败，请重试')
      }
    }
  } catch {}
}

const handlePhotoSave = async () => {
  const detailId = detail.value?.id
  if (detailId) {
    try {
      showLoadingToast({ message: '保存中...', forbidClick: true })
      const saveData = {
        work_content: formData.value.work_content,
        photos: currentPhotos.value,
        signature: formData.value.signature,
        remarks: formData.value.remarks,
      }
      await spotWorkService.patch(detailId, saveData)
      showPhotoPopup.value = false
      showSuccessToast('保存成功')
    } catch (error) {
      console.error('保存失败:', error)
      forceShowFailToast('保存失败')
    } finally {
      closeToast()
    }
  } else {
    showPhotoPopup.value = false
  }
}

const handlePreviewPhoto = (index: number) => {
  const fullUrls = currentPhotos.value.map((url) => getUploadUrl(url) || '')
  showImagePreview({
    images: fullUrls,
    startPosition: index,
    closeable: true,
    showIndex: true,
  })
}

const handleSignature = () => {
  router.push({
    path: '/signature',
    query: {
      from: route.fullPath,
      type: 'spot-work',
    },
  })
}

/**
 * 查看签字图片
 */
const handleViewSignature = () => {
  if (formData.value.signature) {
    showImagePreview([formData.value.signature])
  } else {
    forceShowFailToast('暂无签字')
  }
}

const handleSubmit = async () => {
  console.log('[SpotWorkDetail] handleSubmit 触发', {
    canSubmit: canSubmit.value,
    status: detail.value?.status,
    work_content: formData.value.work_content ? '已填写' : '未填写',
    photosCount: currentPhotos.value.length,
    hasSignature: !!formData.value.signature,
  })
  if (!canSubmit.value) {
    console.warn('[SpotWorkDetail] handleSubmit 校验未通过，canSubmit=false')
    const status = detail.value?.status
    if (status === WORK_STATUS.PENDING_CONFIRM) {
      showValidationToast('工单已提交，等待审批中')
    } else if (status === WORK_STATUS.RETURNED) {
      showValidationToast('工单已退回，请使用更新按钮重新提交')
    } else if (status === WORK_STATUS.COMPLETED) {
      showValidationToast('工单已完成')
    } else if (!formData.value.work_content) {
      showValidationToast('请填写工作内容')
    } else if (currentPhotos.value.length === 0) {
      showValidationToast('请上传现场照片')
    } else if (!formData.value.signature) {
      showValidationToast('请完成班组签字')
    } else {
      showValidationToast('无法提交')
    }
    return
  }

  const formValid = await validateForm()
  if (!formValid) return

  try {
    console.log('[SpotWorkDetail] handleSubmit 校验通过，准备提交')
    await showConfirmDialog({
      title: '提示',
      message: '确认提交工单吗？',
    })

    showLoadingToast({ message: '提交中...', forbidClick: true })

    const patchData = {
      work_content: formData.value.work_content,
      photos: currentPhotos.value,
      signature: formData.value.signature,
      remarks: formData.value.remarks,
    }

    const patchResponse = await spotWorkService.patch(detail.value?.id!, patchData)

    if (patchResponse.code !== 200) {
      forceShowFailToast('保存工单数据失败')
      return
    }

    const response = await spotWorkService.submit(detail.value?.id!)

    if (response.code === 200) {
      await addOperationLog('submit', '员工提交工单')
      localStorage.removeItem('spot_work_signature')
      console.log('[SpotWorkDetail] handleSubmit 提交成功')
      showSuccessToast('提交成功')
      goBack()
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('[SpotWorkDetail] handleSubmit 提交失败:', error)
      console.error('Failed to submit:', error)
      forceShowFailToast('提交失败')
    }
  } finally {
    closeToast()
  }
}

const handleRecall = async () => {
  try {
    await showConfirmDialog({
      title: '确认撤回',
      message: '撤回后工单将回到执行中状态，您可以继续编辑。',
    })

    const response = await spotWorkService.recall(detail.value?.id!)
    if (response.code === 200) {
      showSuccessToast('撤回成功')
      await fetchDetail()
    } else {
      forceShowFailToast(response.message || '撤回失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('撤回失败:', error)
      if (error.response?.data?.detail) {
        forceShowFailToast(error.response.data.detail)
      } else {
        forceShowFailToast('撤回失败')
      }
    }
  }
}

const handleUpdate = async () => {
  console.log('[SpotWorkDetail] handleUpdate 触发', {
    canUpdate: canUpdate.value,
    status: detail.value?.status,
    work_content: formData.value.work_content ? '已填写' : '未填写',
    photosCount: currentPhotos.value.length,
    hasSignature: !!formData.value.signature,
  })
  if (!canUpdate.value) {
    showValidationToast('当前状态不允许更新')
    return
  }

  const valid = validateRequired([
    { key: 'work_content', label: '工作内容', value: () => formData.value.work_content, message: '请填写工作内容' },
    { key: 'photos', label: '现场照片', value: () => currentPhotos.value, message: '请上传现场照片' },
    { key: 'signature', label: '班组签字', value: () => formData.value.signature, message: '请完成班组签字' },
  ])
  if (!valid) return

  console.log('[SpotWorkDetail] handleUpdate 必填校验通过')

  const formValid = await validateForm()
  if (!formValid) return

  try {
    await showConfirmDialog({
      title: '提示',
      message: '确认更新工单内容吗？',
    })

    showLoadingToast({ message: '更新中...', forbidClick: true })

    const currentStatus = detail.value?.status
    const updateData: Record<string, any> = {
      work_content: formData.value.work_content,
      photos: currentPhotos.value,
      signature: formData.value.signature,
      remarks: formData.value.remarks,
    }

    if (currentStatus === WORK_STATUS.RETURNED) {
      updateData.status = WORK_STATUS.PENDING_CONFIRM
    }

    const response = await spotWorkService.patch(detail.value?.id!, updateData)

    if (response.code === 200) {
      if (currentStatus === WORK_STATUS.RETURNED) {
        await addOperationLog('update', '员工更新工单并重新提交审核')
        showSuccessToast('更新成功，已重新提交审核')
      } else {
        await addOperationLog('update', '员工更新工单内容')
        showSuccessToast('更新成功')
      }

      await fetchDetail()
      console.log('[SpotWorkDetail] handleUpdate 更新成功')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to update:', error)
      forceShowFailToast('更新失败')
    }
  } finally {
    closeToast()
  }
}

const handleResubmit = async () => {
  console.log('[SpotWorkDetail] handleResubmit 触发', {
    canUpdate: canUpdate.value,
    status: detail.value?.status,
    work_content: formData.value.work_content ? '已填写' : '未填写',
    photosCount: currentPhotos.value.length,
    hasSignature: !!formData.value.signature,
  })
  if (!canUpdate.value) {
    showValidationToast('当前状态不允许重新提交')
    return
  }

  const valid = validateRequired([
    { key: 'work_content', label: '工作内容', value: () => formData.value.work_content, message: '请填写工作内容' },
    { key: 'photos', label: '现场照片', value: () => currentPhotos.value, message: '请上传现场照片' },
    { key: 'signature', label: '班组签字', value: () => formData.value.signature, message: '请完成班组签字' },
  ])
  if (!valid) return

  console.log('[SpotWorkDetail] handleResubmit 必填校验通过')

  const formValid = await validateForm()
  if (!formValid) return

  try {
    await showConfirmDialog({
      title: '提示',
      message: '确认重新提交工单吗？提交后将进入审批流程。',
    })

    showLoadingToast({ message: '提交中...', forbidClick: true })

    const patchData = {
      work_content: formData.value.work_content,
      photos: currentPhotos.value,
      signature: formData.value.signature,
      remarks: formData.value.remarks,
    }

    const patchResponse = await spotWorkService.patch(detail.value?.id!, patchData)

    if (patchResponse.code !== 200) {
      forceShowFailToast('保存工单数据失败')
      return
    }

    const response = await spotWorkService.submit(detail.value?.id!)

    if (response.code === 200) {
      await addOperationLog('resubmit', '员工修改后重新提交工单')
      localStorage.removeItem('spot_work_signature')
      showSuccessToast('重新提交成功，等待审批')
      goBack()
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('重新提交失败:', error)
      if (error.response?.data?.detail) {
        forceShowFailToast(error.response.data.detail)
      } else {
        forceShowFailToast('重新提交失败')
      }
    }
  } finally {
    closeToast()
  }
}

const handleDeleteWorkOrder = async () => {
  try {
    await showConfirmDialog({
      title: '确认删除',
      message: '确定要删除该工单吗？删除后不可恢复。',
      confirmButtonText: '删除',
      confirmButtonColor: '#ee0a24',
    })

    showLoadingToast({ message: '删除中...', forbidClick: true })
    const response = await spotWorkService.delete(detail.value?.id!)
    if (response.code === 200) {
      showSuccessToast('删除成功')
      goBack()
    } else {
      forceShowFailToast(response.message || '删除失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      if (error.response?.data?.detail) {
        forceShowFailToast(error.response.data.detail)
      } else {
        forceShowFailToast('删除失败')
      }
    }
  } finally {
    closeToast()
  }
}

let autoSaveTimer: ReturnType<typeof setTimeout> | null = null

/**
 * 自动保存内容到后端（防抖）
 */
const autoSaveContent = async () => {
  if (!detail.value?.id || !isEditable.value) return

  if (isIOSUploading) {
    return
  }

  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer)
  }

  autoSaveTimer = setTimeout(async () => {
    if (isIOSUploading) {
      return
    }
    try {
      const saveData: Record<string, any> = {
        work_content: formData.value.work_content,
        photos: currentPhotos.value,
        signature: formData.value.signature,
        remarks: formData.value.remarks,
      }

      await spotWorkService.patch(detail.value?.id!, saveData)
    } catch (error) {
      console.error('Auto save failed:', error)
    }
  }, 1000)
}

watch(
  () => formData.value.work_content,
  () => {
    autoSaveContent()
  }
)

watch(
  () => formData.value.remarks,
  () => {
    autoSaveContent()
  }
)

watch(
  () => currentPhotos.value.length,
  () => {
    autoSaveContent()
  }
)

/**
 * 审批通过
 */
const handleApprovePass = async () => {
  if (!detail.value?.id) return

  if (isSubmitting.value) {
    forceShowFailToast('正在处理中，请勿重复提交')
    return
  }

  try {
    await showConfirmDialog({
      title: '审批确认',
      message: '确认审批通过该工单吗？',
    })

    isSubmitting.value = true
    showLoadingToast({ message: '处理中...', forbidClick: true })

    const response = await spotWorkService.approve(detail.value?.id!, true)

    if (response.code === 200) {
      await addOperationLog('approve', '部门经理审批通过')
      showSuccessToast('审批通过')
      goBack()
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to approve:', error)
      forceShowFailToast('审批失败')
    }
  } finally {
    closeToast()
    isSubmitting.value = false
  }
}

/**
 * 审批退回 - 显示退回原因输入弹窗
 */
const handleApproveReject = () => {
  if (!detail.value?.id) return

  if (isSubmitting.value) {
    forceShowFailToast('正在处理中，请勿重复提交')
    return
  }

  rejectReason.value = ''
  showRejectDialog.value = true
}

/**
 * 确认退回
 */
const confirmReject = async () => {
  if (!detail.value?.id) return

  const reason = rejectReason.value.trim()
  if (!reason) {
    showValidationToast('请输入工单退回原因')
    return
  }
  if (reason.length < 10) {
    showValidationToast('退回原因至少需要10个字符')
    return
  }
  if (reason.length > 500) {
    showValidationToast('退回原因不能超过500个字符')
    return
  }

  try {
    await showConfirmDialog({
      title: '退回确认',
      message: '确认退回该工单吗？退回后员工需重新填写。',
      confirmButtonText: '确认退回',
      confirmButtonColor: 'var(--color-danger)',
    })

    showRejectDialog.value = false
    isSubmitting.value = true
    showLoadingToast({ message: '处理中...', forbidClick: true })

    const response = await spotWorkService.reject(detail.value?.id!, reason)

    if (response.code === 200) {
      await addOperationLog('reject', `部门经理退回工单，原因：${reason}`)
      showSuccessToast('已退回')
      goBack()
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to reject:', error)
      forceShowFailToast('退回失败')
    }
  } finally {
    closeToast()
    isSubmitting.value = false
  }
}

onMounted(async () => {
  if (isInitialized.value) return

  if (userStore.isLoggedIn) {
    const user = userStore.currentUser
    if (user) {
      isInitialized.value = true
      await fetchDetail()
      loadSignature()
    }
  }
})

onActivated(async () => {
  if (!isInitialized.value && userStore.isLoggedIn) {
    isInitialized.value = true
    await fetchDetail()
    loadSignature()
  }
})

watch(
  () => route.params.id,
  async (newId, oldId) => {
    if (newId && newId !== oldId) {
      await fetchDetail()
      loadSignature()
    }
  }
)

/**
 * 记录操作日志
 * @param operationTypeCode 操作类型编码
 * @param operationRemark 操作备注
 */
const addOperationLog = async (operationTypeCode: string, operationRemark?: string) => {
  if (!detail.value?.id) return

  const user = userStore.currentUser
  if (!user) return

  try {
    await operationLogService.create({
      work_order_type: 'spot_work',
      work_order_id: detail.value.id,
      work_order_no: detail.value.work_id,
      operator_name: user.name,
      operator_id: user.id,
      operation_type_code: operationTypeCode,
      operation_remark: operationRemark,
    })

    if (operationLogRef.value) {
      operationLogRef.value.refresh()
    }
  } catch (error) {
    console.error('Failed to add operation log:', error)
  }
}
</script>

<template>
  <div class="spot-work-detail">
    <van-nav-bar fixed placeholder @click-left="handleBackToList">
      <template #left>
        <div class="nav-left">
          <van-icon name="arrow-left" />
          <span>返回</span>
        </div>
      </template>
    </van-nav-bar>

    <div v-if="detail" class="content">
      <van-form ref="formRef">
      <van-cell-group inset title="基本资料">
        <van-cell title="项目名称" :value="detail.project_name" />
        <van-cell title="项目编号" :value="detail.project_id" />
        <van-cell title="工单编号">
          <template #value>
            <div class="order-id-cell">
              <div
                class="order-id-text"
                :style="{ fontSize: getWorkIdFontSize(detail.work_id) + 'px' }"
              >
                {{ detail.work_id }}
              </div>
              <van-button size="mini" type="primary" plain @click.stop="copyOrderId(detail.work_id)"
                >复制单号</van-button
              >
            </div>
          </template>
        </van-cell>
        <van-cell
          title="用工周期"
          :value="`${formatDate(detail.plan_start_date)} 至 ${formatDate(detail.plan_end_date)}`"
        />
        <van-cell v-if="detail.work_days" title="用工天数" :value="detail.work_days + ' 工天'" />
        <van-cell title="客户单位" :value="detail.client_name || '-'" />
        <van-cell title="客户联系人" :value="detail.client_contact || '-'" />
        <van-cell title="客户联系电话" :value="detail.client_contact_info || '-'" />
        <van-cell title="状态">
          <template #value>
            <span class="status-tag" :class="getStatusClass(detail.status)">{{
              detail.status
            }}</span>
          </template>
        </van-cell>
      </van-cell-group>

      <van-cell-group inset title="工作内容">
        <van-field
          v-model="formData.work_content"
          name="work_content"
          rows="3"
          autosize
          label="工作内容"
          type="textarea"
          placeholder="请输入工作内容"
          show-word-limit
          maxlength="800"
          :readonly="!isEditable"
          :rules="requiredRule('工作内容')"
        />
      </van-cell-group>

      <van-cell-group inset title="工人信息">
        <van-cell v-if="detail.workers && detail.workers.length > 0">
          <template #title>
            <div class="workers-summary">
              <span>共 {{ detail.worker_count }} 人，{{ detail.work_days }} 工天</span>
            </div>
          </template>
        </van-cell>
        <van-cell
          v-for="(worker, index) in detail.workers"
          :key="worker.id || index"
          :title="worker.name"
          :label="maskIdCard(worker.id_card_number)"
          is-link
          @click="showWorkerDetail(worker)"
        >
          <template #value>
            <div class="worker-photos">
              <van-icon v-if="worker.id_card_front" name="idcard" class="photo-icon done" />
              <van-icon v-else name="idcard" class="photo-icon pending" />
              <van-icon v-if="worker.id_card_back" name="idcard" class="photo-icon done" />
              <van-icon v-else name="idcard" class="photo-icon pending" />
            </div>
          </template>
        </van-cell>
        <van-empty
          v-if="!detail.workers || detail.workers.length === 0"
          description="暂无工人信息"
          image-size="60"
        />
      </van-cell-group>

      <van-cell-group inset title="图片上传">
        <van-cell is-link @click="handlePhotoUpload">
          <template #title>
            <span>现场图片</span>
          </template>
          <template #value>
            <span :class="currentPhotos.length > 0 ? 'status-done' : 'status-pending'">
              {{ currentPhotos.length > 0 ? `已上传${currentPhotos.length}张` : '暂无图片' }}
            </span>
          </template>
        </van-cell>
      </van-cell-group>

      <van-cell-group inset title="班组签字">
        <van-cell v-if="isEditable" is-link @click="handleSignature">
          <template #title>
            <span>班组签字</span>
          </template>
          <template #value>
            <img
              v-if="formData.signature"
              :src="formData.signature"
              class="signature-preview"
              loading="lazy"
            />
            <span v-else class="status-action">待签字</span>
          </template>
        </van-cell>
        <van-cell v-else is-link @click="handleViewSignature">
          <template #title>
            <span>班组签字</span>
          </template>
          <template #value>
            <img
              v-if="formData.signature"
              :src="formData.signature"
              class="signature-preview"
              loading="lazy"
            />
            <span v-else class="status-pending">暂无签字</span>
          </template>
        </van-cell>
      </van-cell-group>

      <OperationLogTimeline
        v-if="detail?.id"
        ref="operationLogRef"
        work-order-type="spot_work"
        :work-order-id="detail.id"
      />

      </van-form>

      <div v-if="canUpdate && !isApproveMode" class="action-buttons">
        <van-notice-bar
          v-if="detail?.status === WORK_STATUS.RETURNED"
          left-icon="warning-o"
          text="工单已退回，请修改内容后点击重新提交"
          color="#ed6a0c"
          background="#fffbe8"
          style="margin-bottom: 12px;"
        />
        <van-notice-bar
          v-else-if="detail?.status === WORK_STATUS.PENDING_CONFIRM"
          left-icon="info-o"
          text="工单待审批中，可修改内容后点击更新"
          color="#1989fa"
          background="#e8f4ff"
          style="margin-bottom: 12px;"
        />
        <van-button
          v-if="detail?.status === WORK_STATUS.PENDING_CONFIRM"
          type="default"
          size="large"
          plain
          style="color: #ed6a0c; border-color: #ed6a0c;"
          @click="handleRecall"
        >撤回</van-button>
        <van-button
          v-if="detail?.status === WORK_STATUS.PENDING_CONFIRM"
          type="primary"
          size="large"
          @click="handleUpdate"
        >更新</van-button>
        <van-button
          v-if="detail?.status === WORK_STATUS.RETURNED"
          type="primary"
          size="large"
          @click="handleResubmit"
        >重新提交</van-button>
        <van-button
          v-if="detail?.status === WORK_STATUS.RETURNED"
          type="default"
          size="large"
          plain
          style="color: #ee0a24; border-color: #ee0a24;"
          @click="handleDeleteWorkOrder"
        >删除工单</van-button>
      </div>

      <div
        v-else-if="isWorker && detail?.status === WORK_STATUS.IN_PROGRESS"
        class="action-buttons"
      >
        <van-button type="primary" size="large" :disabled="!canSubmit" @click="handleSubmit"
          >提交</van-button
        >
      </div>

      <div v-if="isApproveMode" class="action-buttons">
        <van-button type="danger" size="large" :disabled="isSubmitting" @click="handleApproveReject"
          >退回</van-button
        >
        <van-button type="success" size="large" :disabled="isSubmitting" @click="handleApprovePass"
          >审批通过</van-button
        >
      </div>
    </div>

    <van-empty v-else-if="!loading" description="暂无数据" />

    <van-popup v-model:show="showPhotoPopup" position="bottom" round :style="{ height: '60%' }">
      <div class="popup-content">
        <div class="popup-header">
          <span class="popup-title">现场图片</span>
          <van-icon name="cross" @click="showPhotoPopup = false" />
        </div>
        <div class="popup-body">
          <div class="photo-section">
            <div v-if="currentPhotos.length === 0" class="empty-photos">
              <van-icon name="photo-o" size="48" color="#dcdee0" />
              <span>暂无现场图片</span>
            </div>
            <div v-else class="photo-grid">
              <div
                v-for="(photo, index) in currentPhotos"
                :key="index"
                class="photo-item"
                @click="handlePreviewPhoto(index)"
              >
                <img :src="getUploadUrl(photo)" alt="现场照片" loading="lazy" />
                <van-icon
                  v-if="isEditable"
                  name="delete"
                  class="delete-icon"
                  @click.stop="handleRemovePhoto(index)"
                />
              </div>
            </div>
            <div v-if="isEditable && currentPhotos.length < 9" class="photo-add-wrapper">
              <div class="photo-add" @click="handlePhotoCapture">
                <van-icon name="photograph" size="24" />
                <span>拍照</span>
              </div>
            </div>
            <div v-if="isEditable" class="photo-tip">支持拍照或从相册选择，最多上传9张，可多选</div>
          </div>
        </div>
        <div v-if="isEditable" class="popup-footer">
          <van-button type="primary" block @click="handlePhotoSave">保存</van-button>
        </div>
        <div v-else class="popup-footer">
          <van-button type="default" block @click="showPhotoPopup = false">关闭</van-button>
        </div>
      </div>
    </van-popup>

    <van-popup v-model:show="showWorkerPopup" position="bottom" round :style="{ height: '70%' }">
      <div v-if="currentWorker" class="popup-content">
        <div class="popup-header">
          <span class="popup-title">工人详情</span>
          <van-icon name="cross" @click="showWorkerPopup = false" />
        </div>
        <div class="popup-body">
          <van-cell-group inset>
            <van-cell title="姓名" :value="currentWorker.name" />
            <van-cell title="性别" :value="currentWorker.gender" />
            <van-cell title="出生日期" :value="currentWorker.birth_date" />
            <van-cell title="身份证号" :value="maskIdCard(currentWorker.id_card_number)" />
            <van-cell title="住址" :value="currentWorker.address" />
            <van-cell title="签发机关" :value="currentWorker.issuing_authority" />
            <van-cell title="有效期限" :value="currentWorker.valid_period" />
          </van-cell-group>
          <div class="id-card-section">
            <div class="id-card-item">
              <div class="id-card-label">身份证正面</div>
              <div class="id-card-preview-large">
                <img
                  v-if="currentWorker.id_card_front"
                  :src="getUploadUrl(currentWorker.id_card_front)"
                  alt="身份证正面"
                  loading="lazy"
                  @error="onIdCardError($event)"
                />
                <div v-else class="no-photo">暂无照片</div>
              </div>
            </div>
            <div class="id-card-item">
              <div class="id-card-label">身份证反面</div>
              <div class="id-card-preview-large">
                <img
                  v-if="currentWorker.id_card_back"
                  :src="getUploadUrl(currentWorker.id_card_back)"
                  alt="身份证反面"
                  loading="lazy"
                  @error="onIdCardError($event)"
                />
                <div v-else class="no-photo">暂无照片</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </van-popup>

    <van-popup v-model:show="showRejectDialog" position="bottom" round :style="{ height: '40%' }">
      <div class="popup-content">
        <div class="popup-header">
          <span class="popup-title">退回原因</span>
          <van-icon name="cross" @click="showRejectDialog = false" />
        </div>
        <div class="popup-body">
          <van-field
            v-model="rejectReason"
            name="reject_reason"
            rows="4"
            autosize
            type="textarea"
            maxlength="500"
            show-word-limit
            placeholder="请输入退回原因（10-500字符）"
            class="reject-reason-input"
          />
          <div class="reject-tip">退回原因需清晰、具体，说明工单被退回的具体问题</div>
        </div>
        <div class="popup-footer">
          <van-button type="default" @click="showRejectDialog = false">取消</van-button>
          <van-button type="danger" @click="confirmReject">确认退回</van-button>
        </div>
      </div>
    </van-popup>
  </div>
</template>

<style scoped>
.spot-work-detail {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.content {
  padding-bottom: 20px;
}

:deep(.van-cell-group--inset) {
  margin: 12px;
}

:deep(.van-cell__title) {
  flex: none;
  width: 28%;
  min-width: 90px;
}

:deep(.van-cell__value) {
  flex: 1;
  width: 72%;
}

.status-done {
  display: inline-block;
  padding: 2px 8px;
  font-size: 12px;
  color: var(--color-bg-card);
  background-color: var(--color-success);
  border-radius: 4px;
}

.status-pending {
  display: inline-block;
  padding: 2px 8px;
  font-size: 12px;
  color: var(--color-bg-card);
  background-color: var(--color-primary);
  border-radius: 4px;
}

.status-action {
  display: inline-block;
  padding: 3px 10px;
  font-size: 14px;
  color: var(--color-bg-card);
  background-color: var(--color-warning);
  border-radius: 4px;
}

.id-card-section {
  display: flex;
  gap: 12px;
  padding: 12px 16px;
  background: var(--color-bg-card);
}

.id-card-item {
  flex: 1;
}

.id-card-label {
  font-size: 12px;
  color: var(--color-text-secondary);
  margin-bottom: 8px;
}

.photo-section {
  padding: 12px 16px;
}

.photo-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.photo-item {
  position: relative;
  aspect-ratio: 1;
  border-radius: 8px;
  overflow: hidden;
}

.photo-item img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.delete-icon {
  position: absolute;
  top: 4px;
  right: 4px;
  font-size: 18px;
  color: var(--color-danger);
  background: rgba(255, 255, 255, 0.8);
  border-radius: 50%;
  padding: 2px;
}

.photo-add {
  aspect-ratio: 1;
  border: 1px dashed var(--color-border-light);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  color: var(--color-text-secondary);
  font-size: 12px;
}

.photo-add-wrapper {
  margin-top: 8px;
}

.empty-photos {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 0;
  color: var(--color-text-secondary);
  gap: 12px;
}

.empty-photos span {
  font-size: 14px;
}

.photo-tip {
  margin-top: 8px;
  font-size: 12px;
  color: var(--color-text-secondary);
}

.signature-preview {
  width: 80px;
  height: 40px;
  object-fit: contain;
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 4px;
}

.action-buttons {
  padding: 12px 16px;
  background: var(--color-bg-card);
  display: flex;
  flex-direction: row;
  gap: 12px;
  width: 100%;
  box-sizing: border-box;
  margin-top: 12px;
}

.action-buttons :deep(.van-button) {
  flex: 1;
  margin: 0;
  height: 44px;
  font-size: 16px;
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

.popup-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px 0;
}

.popup-footer {
  padding: 12px 16px;
  padding-bottom: max(12px, env(safe-area-inset-bottom));
  border-top: 1px solid var(--color-border-light);
  display: flex;
  gap: 12px;
}

.popup-footer .van-button {
  flex: 1;
  min-height: 44px;
  font-size: 16px;
  border-radius: 8px;
}

.order-id-cell {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}

.order-id-text {
  color: var(--color-text-primary);
  word-break: break-all;
  text-align: right;
}

.order-id-cell :deep(.van-button) {
  flex-shrink: 0;
  height: 24px;
  padding: 0 8px;
  font-size: 12px;
  white-space: nowrap;
  transform: scale(0.8);
  transform-origin: right center;
  margin-left: -4px;
}

.workers-summary {
  font-size: 14px;
  color: var(--color-primary);
  font-weight: 500;
}

.worker-photos {
  display: flex;
  gap: 8px;
}

.photo-icon {
  font-size: 18px;
}

.photo-icon.done {
  color: var(--color-success);
}

.photo-icon.pending {
  color: var(--color-text-placeholder);
}

.id-card-preview-large {
  width: 100%;
  aspect-ratio: 1.5;
  border-radius: 8px;
  overflow: hidden;
  background: var(--color-bg-page);
  display: flex;
  align-items: center;
  justify-content: center;
}

.id-card-preview-large img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.no-photo {
  color: var(--color-text-secondary);
  font-size: 12px;
}

.status-tag {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.status-in-progress {
  background: #e0f7fa;
  color: #00bcd4;
}

.status-waiting {
  background: var(--color-info-subtle);
  color: var(--color-primary);
}

.status-completed {
  background: var(--color-success-subtle);
  color: var(--color-success);
}

.status-returned {
  background: var(--color-danger-subtle);
  color: var(--color-danger);
}

.reject-reason-input {
  margin: 12px 16px;
  background: var(--color-bg-page);
  border-radius: 8px;
}

.reject-tip {
  margin: 0 16px;
  font-size: 12px;
  color: var(--color-text-secondary);
  line-height: 1.5;
}
</style>
