import { describe, it, expect, vi, beforeEach } from 'vitest'
import { useFormValidation, type RequiredField } from '../composables/useFormValidation'

vi.mock('../utils/forceShowToast', () => ({
  forceShowFailToast: vi.fn(),
}))

describe('isEmpty 行为验证（通过 validateRequired 间接测试）', () => {
  let validateRequired: (fields: RequiredField[]) => boolean

  beforeEach(() => {
    const validation = useFormValidation()
    validateRequired = validation.validateRequired
  })

  describe('undefined / null 应判定为空', () => {
    it('undefined 值应校验失败', () => {
      const result = validateRequired([
        { key: 'test', label: '测试', value: () => undefined },
      ])
      expect(result).toBe(false)
    })

    it('null 值应校验失败', () => {
      const result = validateRequired([
        { key: 'test', label: '测试', value: () => null },
      ])
      expect(result).toBe(false)
    })
  })

  describe('空字符串应判定为空', () => {
    it('空字符串应校验失败', () => {
      const result = validateRequired([
        { key: 'test', label: '测试', value: () => '' },
      ])
      expect(result).toBe(false)
    })

    it('纯空格字符串应校验失败', () => {
      const result = validateRequired([
        { key: 'test', label: '测试', value: () => '   ' },
      ])
      expect(result).toBe(false)
    })

    it('有内容的字符串应校验通过', () => {
      const result = validateRequired([
        { key: 'test', label: '测试', value: () => 'hello' },
      ])
      expect(result).toBe(true)
    })
  })

  describe('空数组应判定为空', () => {
    it('空数组应校验失败', () => {
      const result = validateRequired([
        { key: 'photos', label: '照片', value: () => [] },
      ])
      expect(result).toBe(false)
    })

    it('非空数组应校验通过', () => {
      const result = validateRequired([
        { key: 'photos', label: '照片', value: () => ['url1'] },
      ])
      expect(result).toBe(true)
    })
  })

  describe('数字 0 不应被 isEmpty 判定为空（核心修复点）', () => {
    it('workerCount=0 时 isEmpty 模式应校验通过', () => {
      const result = validateRequired([
        { key: 'workerCount', label: '施工人员', value: () => 0 },
      ])
      expect(result).toBe(true)
    })

    it('正整数应校验通过', () => {
      const result = validateRequired([
        { key: 'workerCount', label: '施工人员', value: () => 5 },
      ])
      expect(result).toBe(true)
    })

    it('负数在 isEmpty 模式下应校验通过（isEmpty 不检查数值大小）', () => {
      const result = validateRequired([
        { key: 'count', label: '数量', value: () => -1 },
      ])
      expect(result).toBe(true)
    })
  })

  describe('布尔值 false 不应被 isEmpty 判定为空', () => {
    it('false 在 isEmpty 模式下应校验通过', () => {
      const result = validateRequired([
        { key: 'flag', label: '标志', value: () => false },
      ])
      expect(result).toBe(true)
    })

    it('true 应校验通过', () => {
      const result = validateRequired([
        { key: 'flag', label: '标志', value: () => true },
      ])
      expect(result).toBe(true)
    })
  })
})

describe('isBlank 行为验证（blankCheck: true 模式）', () => {
  let validateRequired: (fields: RequiredField[]) => boolean

  beforeEach(() => {
    const validation = useFormValidation()
    validateRequired = validation.validateRequired
  })

  describe('数字 0 在 blankCheck 模式下应判定为空', () => {
    it('workerCount=0 + blankCheck=true 应校验失败', () => {
      const result = validateRequired([
        { key: 'workerCount', label: '施工人员', value: () => 0, blankCheck: true },
      ])
      expect(result).toBe(false)
    })

    it('workerCount=1 + blankCheck=true 应校验通过', () => {
      const result = validateRequired([
        { key: 'workerCount', label: '施工人员', value: () => 1, blankCheck: true },
      ])
      expect(result).toBe(true)
    })

    it('workerCount=5 + blankCheck=true 应校验通过', () => {
      const result = validateRequired([
        { key: 'workerCount', label: '施工人员', value: () => 5, blankCheck: true },
      ])
      expect(result).toBe(true)
    })

    it('负数 + blankCheck=true 应校验失败', () => {
      const result = validateRequired([
        { key: 'count', label: '数量', value: () => -1, blankCheck: true },
      ])
      expect(result).toBe(false)
    })
  })

  describe('isBlank 继承 isEmpty 的所有判定', () => {
    it('undefined + blankCheck=true 应校验失败', () => {
      const result = validateRequired([
        { key: 'test', label: '测试', value: () => undefined, blankCheck: true },
      ])
      expect(result).toBe(false)
    })

    it('空字符串 + blankCheck=true 应校验失败', () => {
      const result = validateRequired([
        { key: 'test', label: '测试', value: () => '', blankCheck: true },
      ])
      expect(result).toBe(false)
    })

    it('空数组 + blankCheck=true 应校验失败', () => {
      const result = validateRequired([
        { key: 'photos', label: '照片', value: () => [], blankCheck: true },
      ])
      expect(result).toBe(false)
    })

    it('非空字符串 + blankCheck=true 应校验通过', () => {
      const result = validateRequired([
        { key: 'test', label: '测试', value: () => 'hello', blankCheck: true },
      ])
      expect(result).toBe(true)
    })
  })
})

describe('零星用工单提交场景模拟', () => {
  let validateRequired: (fields: RequiredField[]) => boolean

  beforeEach(() => {
    const validation = useFormValidation()
    validateRequired = validation.validateRequired
  })

  it('完整表单数据应校验通过', () => {
    const applyFormData = {
      projectId: 'proj-001',
      projectName: '测试项目',
      workDateStart: '2026-06-02',
      workDateEnd: '2026-06-02',
      workContent: '维修设备',
    }
    const workerCount = 3
    const currentPhotos = ['url1', 'url2']
    const signature = 'data:image/png;base64,...'

    const result = validateRequired([
      { key: 'projectName', label: '项目名称', value: () => applyFormData.projectName, message: '请选择项目名称' },
      { key: 'workDateStart', label: '计划开始日期', value: () => applyFormData.workDateStart, message: '请选择计划开始日期' },
      { key: 'workDateEnd', label: '计划结束日期', value: () => applyFormData.workDateEnd, message: '请选择计划结束日期' },
      { key: 'workContent', label: '工作内容', value: () => applyFormData.workContent, message: '请填写工作内容' },
      { key: 'workerCount', label: '施工人员', value: () => workerCount, message: '请录入施工人员', blankCheck: true },
      { key: 'photos', label: '现场照片', value: () => currentPhotos, message: '请上传现场照片' },
      { key: 'signature', label: '班组签字', value: () => signature, message: '请完成班组签字' },
    ])

    expect(result).toBe(true)
  })

  it('workerCount=0 + blankCheck=true 应阻止提交（业务正确：没有施工人员不能提交）', () => {
    const applyFormData = {
      projectId: 'proj-001',
      projectName: '测试项目',
      workDateStart: '2026-06-02',
      workDateEnd: '2026-06-02',
      workContent: '维修设备',
    }
    const workerCount = 0
    const currentPhotos = ['url1']
    const signature = 'data:image/png;base64,...'

    const result = validateRequired([
      { key: 'projectName', label: '项目名称', value: () => applyFormData.projectName, message: '请选择项目名称' },
      { key: 'workDateStart', label: '计划开始日期', value: () => applyFormData.workDateStart, message: '请选择计划开始日期' },
      { key: 'workDateEnd', label: '计划结束日期', value: () => applyFormData.workDateEnd, message: '请选择计划结束日期' },
      { key: 'workContent', label: '工作内容', value: () => applyFormData.workContent, message: '请填写工作内容' },
      { key: 'workerCount', label: '施工人员', value: () => workerCount, message: '请录入施工人员', blankCheck: true },
      { key: 'photos', label: '现场照片', value: () => currentPhotos, message: '请上传现场照片' },
      { key: 'signature', label: '班组签字', value: () => signature, message: '请完成班组签字' },
    ])

    expect(result).toBe(false)
  })

  it('签名缺失应阻止提交', () => {
    const applyFormData = {
      projectId: 'proj-001',
      projectName: '测试项目',
      workDateStart: '2026-06-02',
      workDateEnd: '2026-06-02',
      workContent: '维修设备',
    }
    const workerCount = 3
    const currentPhotos = ['url1']
    const signature = ''

    const result = validateRequired([
      { key: 'projectName', label: '项目名称', value: () => applyFormData.projectName, message: '请选择项目名称' },
      { key: 'workDateStart', label: '计划开始日期', value: () => applyFormData.workDateStart, message: '请选择计划开始日期' },
      { key: 'workDateEnd', label: '计划结束日期', value: () => applyFormData.workDateEnd, message: '请选择计划结束日期' },
      { key: 'workContent', label: '工作内容', value: () => applyFormData.workContent, message: '请填写工作内容' },
      { key: 'workerCount', label: '施工人员', value: () => workerCount, message: '请录入施工人员', blankCheck: true },
      { key: 'photos', label: '现场照片', value: () => currentPhotos, message: '请上传现场照片' },
      { key: 'signature', label: '班组签字', value: () => signature, message: '请完成班组签字' },
    ])

    expect(result).toBe(false)
  })

  it('照片缺失应阻止提交', () => {
    const applyFormData = {
      projectId: 'proj-001',
      projectName: '测试项目',
      workDateStart: '2026-06-02',
      workDateEnd: '2026-06-02',
      workContent: '维修设备',
    }
    const workerCount = 3
    const currentPhotos: string[] = []
    const signature = 'data:image/png;base64,...'

    const result = validateRequired([
      { key: 'projectName', label: '项目名称', value: () => applyFormData.projectName, message: '请选择项目名称' },
      { key: 'workDateStart', label: '计划开始日期', value: () => applyFormData.workDateStart, message: '请选择计划开始日期' },
      { key: 'workDateEnd', label: '计划结束日期', value: () => applyFormData.workDateEnd, message: '请选择计划结束日期' },
      { key: 'workContent', label: '工作内容', value: () => applyFormData.workContent, message: '请填写工作内容' },
      { key: 'workerCount', label: '施工人员', value: () => workerCount, message: '请录入施工人员', blankCheck: true },
      { key: 'photos', label: '现场照片', value: () => currentPhotos, message: '请上传现场照片' },
      { key: 'signature', label: '班组签字', value: () => signature, message: '请完成班组签字' },
    ])

    expect(result).toBe(false)
  })

  it('workerCount=0 不加 blankCheck 时应校验通过（修复前的bug场景）', () => {
    const result = validateRequired([
      { key: 'workerCount', label: '施工人员', value: () => 0, message: '请录入施工人员' },
    ])
    expect(result).toBe(true)
  })

  it('workerCount=0 加 blankCheck 时应校验失败（修复后的正确行为）', () => {
    const result = validateRequired([
      { key: 'workerCount', label: '施工人员', value: () => 0, message: '请录入施工人员', blankCheck: true },
    ])
    expect(result).toBe(false)
  })
})

describe('fetchWorkerCount 调用逻辑模拟', () => {
  it('projectId 为空时 workerCount 应设为 0', async () => {
    let workerCount = 1
    const projectId = ''
    const fetchWorkerCount = async () => {
      if (!projectId) {
        workerCount = 0
        return
      }
    }

    await fetchWorkerCount()
    expect(workerCount).toBe(0)
  })

  it('projectId 存在且 API 返回数据时 workerCount 应更新', async () => {
    let workerCount = 0
    const projectId = 'proj-001'
    const mockApiResponse = { code: 200, data: [{ id: 1 }, { id: 2 }, { id: 3 }] }

    const fetchWorkerCount = async () => {
      if (!projectId) {
        workerCount = 0
        return
      }
      if (mockApiResponse.code === 200) {
        workerCount = mockApiResponse.data?.length || 0
      }
    }

    await fetchWorkerCount()
    expect(workerCount).toBe(3)
  })

  it('projectId 存在但 API 返回空数组时 workerCount 应为 0', async () => {
    let workerCount = 0
    const projectId = 'proj-001'
    const mockApiResponse = { code: 200, data: [] }

    const fetchWorkerCount = async () => {
      if (!projectId) {
        workerCount = 0
        return
      }
      if (mockApiResponse.code === 200) {
        workerCount = mockApiResponse.data?.length || 0
      }
    }

    await fetchWorkerCount()
    expect(workerCount).toBe(0)
  })

  it('API 请求失败时 workerCount 应保持原值（不被覆盖为0）', async () => {
    let workerCount = 5
    const projectId = 'proj-001'

    const fetchWorkerCount = async () => {
      if (!projectId) {
        workerCount = 0
        return
      }
      try {
        throw new Error('Network error')
      } catch {
        // catch 块中不修改 workerCount
      }
    }

    await fetchWorkerCount()
    expect(workerCount).toBe(5)
  })

  it('onActivated 中 await fetchWorkerCount 应确保 workerCount 在后续操作前更新', async () => {
    let workerCount = 0
    const projectId = 'proj-001'
    let restoreDone = false

    const restoreFormFromStorage = () => {
      // 模拟从 sessionStorage 恢复 projectId
      restoreDone = true
    }

    const fetchWorkerCount = async () => {
      if (!projectId) {
        workerCount = 0
        return
      }
      await new Promise((resolve) => setTimeout(resolve, 10))
      workerCount = 3
    }

    const onActivatedLogic = async () => {
      restoreFormFromStorage()
      await fetchWorkerCount()
      // 此时 workerCount 应该已经更新
    }

    await onActivatedLogic()
    expect(restoreDone).toBe(true)
    expect(workerCount).toBe(3)
  })

  it('handleSubmit 中 workerCount=0 时重新获取应能更新', async () => {
    let workerCount = 0
    const projectId = 'proj-001'
    let apiCallCount = 0

    const fetchWorkerCount = async () => {
      if (!projectId) {
        workerCount = 0
        return
      }
      apiCallCount++
      workerCount = 2
    }

    // 模拟 handleSubmit 中的逻辑
    if (projectId && workerCount <= 0) {
      await fetchWorkerCount()
    }

    expect(apiCallCount).toBe(1)
    expect(workerCount).toBe(2)
  })

  it('handleSubmit 中 workerCount>0 时不应重新获取', async () => {
    let workerCount = 3
    const projectId = 'proj-001'
    let apiCallCount = 0

    const fetchWorkerCount = async () => {
      apiCallCount++
      workerCount = 5
    }

    if (projectId && workerCount <= 0) {
      await fetchWorkerCount()
    }

    expect(apiCallCount).toBe(0)
    expect(workerCount).toBe(3)
  })
})

describe('旧 isEmpty 行为对比（回归保护）', () => {
  let validateRequired: (fields: RequiredField[]) => boolean

  beforeEach(() => {
    const validation = useFormValidation()
    validateRequired = validation.validateRequired
  })

  it('旧版: workerCount=0 会被 isEmpty 判定为空而阻止提交（已修复）', () => {
    // 旧版 isEmpty 中 typeof value === 'number' && value <= 0 会返回 true
    // 新版 isEmpty 中已移除此判断，0 不再被判定为空
    // 但 blankCheck: true 可以恢复此行为
    const resultWithoutBlankCheck = validateRequired([
      { key: 'workerCount', label: '施工人员', value: () => 0 },
    ])
    expect(resultWithoutBlankCheck).toBe(true)

    const resultWithBlankCheck = validateRequired([
      { key: 'workerCount', label: '施工人员', value: () => 0, blankCheck: true },
    ])
    expect(resultWithBlankCheck).toBe(false)
  })

  it('旧版: boolean false 会被 isEmpty 判定为空（已修复）', () => {
    const result = validateRequired([
      { key: 'flag', label: '标志', value: () => false },
    ])
    expect(result).toBe(true)
  })
})
