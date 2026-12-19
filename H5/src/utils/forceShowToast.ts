import { showFailToast, showSuccessToast } from 'vant'

let activeToast: ReturnType<typeof showFailToast> | null = null

export function forceShowFailToast(message: string) {
  if (activeToast) {
    activeToast.close()
    activeToast = null
  }
  activeToast = showFailToast({ message, duration: 2000, forbidClick: false })
  setTimeout(() => {
    if (activeToast) {
      activeToast = null
    }
  }, 2100)
}

export function forceShowSuccessToast(message: string) {
  if (activeToast) {
    activeToast.close()
    activeToast = null
  }
  activeToast = showSuccessToast({ message, duration: 1500, forbidClick: false })
  setTimeout(() => {
    if (activeToast) {
      activeToast = null
    }
  }, 1600)
}
