import { ref } from 'vue'
import type { FieldRule, FormInstance } from 'vant'
import { forceShowFailToast } from '../utils/forceShowToast'

export interface RequiredField {
  key: string
  label: string
  value: () => any
  message?: string
  blankCheck?: boolean
}

function isEmpty(value: any): boolean {
  if (value === undefined || value === null) return true
  if (typeof value === 'string' && value.trim() === '') return true
  if (Array.isArray(value) && value.length === 0) return true
  return false
}

function isBlank(value: any): boolean {
  if (isEmpty(value)) return true
  if (typeof value === 'number' && value <= 0) return true
  return false
}

export function useFormValidation() {
  const formRef = ref<FormInstance>()

  const requiredRule = (label: string, trigger: 'onBlur' | 'onChange' | 'onSubmit' = 'onBlur'): FieldRule[] => [
    {
      required: true,
      message: `请输入${label}`,
      trigger,
    },
  ]

  const requiredSelectRule = (label: string, trigger: 'onBlur' | 'onChange' | 'onSubmit' = 'onBlur'): FieldRule[] => [
    {
      required: true,
      message: `请选择${label}`,
      trigger,
    },
  ]

  const requiredUploadRule = (label: string): FieldRule[] => [
    {
      required: true,
      message: `请上传${label}`,
      trigger: 'onSubmit',
    },
  ]

  const phoneRule = (): FieldRule[] => [
    {
      pattern: /^1[3-9]\d{9}$/,
      message: '请输入正确的手机号码',
      trigger: 'onBlur',
    },
  ]

  const idCardRule = (): FieldRule[] => [
    {
      pattern: /^[1-9]\d{5}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]$/,
      message: '请输入正确的身份证号码',
      trigger: 'onBlur',
    },
  ]

  const minLengthRule = (label: string, min: number): FieldRule[] => [
    {
      validator: (value: string) => !value || value.length >= min,
      message: `${label}至少需要${min}个字符`,
      trigger: 'onBlur',
    },
  ]

  const maxLengthRule = (label: string, max: number): FieldRule[] => [
    {
      validator: (value: string) => !value || value.length <= max,
      message: `${label}不能超过${max}个字符`,
      trigger: 'onBlur',
    },
  ]

  const validateRequired = (fields: RequiredField[]): boolean => {
    for (const field of fields) {
      const value = field.value()
      const empty = field.blankCheck ? isBlank(value) : isEmpty(value)
      if (empty) {
        const msg = field.message || `请填写${field.label}`
        console.warn(`[validateRequired] 校验失败: key=${field.key}, label=${field.label}, value=`, value)
        forceShowFailToast(msg)
        return false
      }
    }
    return true
  }

  const validateForm = async (): Promise<boolean> => {
    if (!formRef.value) return true
    formRef.value.resetValidation()
    try {
      await formRef.value.validate()
      return true
    } catch {
      return false
    }
  }

  const showValidationToast = (message: string) => {
    forceShowFailToast(message)
  }

  const resetValidation = (name?: string | string[]) => {
    formRef.value?.resetValidation(name)
  }

  return {
    formRef,
    requiredRule,
    requiredSelectRule,
    requiredUploadRule,
    phoneRule,
    idCardRule,
    minLengthRule,
    maxLengthRule,
    validateRequired,
    validateForm,
    showValidationToast,
    resetValidation,
  }
}
