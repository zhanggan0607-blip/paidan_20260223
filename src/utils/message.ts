import { ElMessage } from 'element-plus'

let activeMessage: ReturnType<typeof ElMessage> | null = null

export function forceShowWarning(message: string) {
  if (activeMessage) {
    activeMessage.close()
    activeMessage = null
  }
  activeMessage = ElMessage.warning({
    message,
    duration: 3000,
    onClose: () => {
      activeMessage = null
    },
  })
}

export function forceShowSuccess(message: string) {
  if (activeMessage) {
    activeMessage.close()
    activeMessage = null
  }
  activeMessage = ElMessage.success({
    message,
    duration: 3000,
    onClose: () => {
      activeMessage = null
    },
  })
}

export function forceShowError(message: string) {
  if (activeMessage) {
    activeMessage.close()
    activeMessage = null
  }
  activeMessage = ElMessage.error({
    message,
    duration: 3000,
    onClose: () => {
      activeMessage = null
    },
  })
}
