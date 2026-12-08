import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { ref } from 'vue'
import type * as ElementPlus from 'element-plus'

const { apiGet, apiPost, apiPut, apiDelete, msgSuccess, msgError, msgWarning } = vi.hoisted(() => ({
  apiGet: vi.fn(),
  apiPost: vi.fn(),
  apiPut: vi.fn(),
  apiDelete: vi.fn(),
  msgSuccess: vi.fn(),
  msgError: vi.fn(),
  msgWarning: vi.fn(),
}))

vi.mock('@/api/client', () => ({
  api: {
    get: apiGet,
    post: apiPost,
    put: apiPut,
    delete: apiDelete,
  },
  resolveUrl: (url: string) => url,
}))

vi.mock('@/api/images', () => ({
  uploadImage: vi.fn(),
}))

vi.mock('@/admin/composables/useStorageBackend', () => ({
  useStorageBackend: () => ({ storageBackend: ref('local') }),
}))

vi.mock('element-plus', async (importOriginal) => {
  const actual = await importOriginal<typeof ElementPlus>()
  return {
    ...actual,
    ElMessage: {
      success: msgSuccess,
      error: msgError,
      warning: msgWarning,
    },
    ElMessageBox: {
      confirm: vi.fn().mockResolvedValue('confirm'),
    },
  }
})

import AlbumList from './AlbumList.vue'

interface AlbumListExposed {
  openCreateAlbum: () => void
  openEditAlbum: (album: {
    id: number
    title: string
    description: string
    orientation: string
    cover_url: string
    cover_image_id: number | null
    photo_count: number
    date: string
    created_at: string
  }) => void
  albumForm: {
    title: string
    description: string
    orientation: string
    date: string | null
    cover_image_id: number | null
  }
  saveAlbum: () => Promise<void>
}

function mountAlbumList() {
  return mount(AlbumList, {
    global: {
      directives: {
        loading: {},
      },
      stubs: {
        AdminPageHeader: { template: '<div><slot name="actions" /></div>' },
        StorageBackendSelect: { template: '<div />' },
        ImagePickerDialog: { template: '<div />' },
        ElCard: { template: '<div><slot /></div>' },
        ElTable: { template: '<div><slot /></div>' },
        ElTableColumn: { template: '<div />' },
        ElButton: { template: '<button @click="$emit(\'click\')"><slot /></button>' },
        ElDialog: { template: '<div><slot /><slot name="footer" /></div>' },
        ElForm: { template: '<form><slot /></form>' },
        ElFormItem: { template: '<div><slot /></div>' },
        ElInput: { template: '<input />' },
        ElDatePicker: { template: '<input class="date-picker-stub" />' },
        ElRadioGroup: { template: '<div><slot /></div>' },
        ElRadio: { template: '<label><slot /></label>' },
        ElIcon: { template: '<i />' },
      },
    },
  })
}

describe('AlbumList 后台相册日期编辑', () => {
  beforeEach(() => {
    apiGet.mockReset()
    apiPost.mockReset()
    apiPut.mockReset()
    apiDelete.mockReset()
    msgSuccess.mockReset()
    msgError.mockReset()
    msgWarning.mockReset()
    apiGet.mockResolvedValue({ items: [], total: 0 })
  })

  it('编辑相册时回填原日期，并提交修改后的日期', async () => {
    apiPut.mockResolvedValueOnce({})
    const wrapper = mountAlbumList()
    await flushPromises()

    // setup script 内部状态通过 vm 读取以便验证表单交互与提交载荷
    const vm = wrapper.vm as unknown as AlbumListExposed
    vm.openEditAlbum({
      id: 5,
      title: '江门',
      description: '海边骑行',
      orientation: 'landscape',
      cover_url: '/uploads/jm.jpg',
      cover_image_id: 21,
      photo_count: 5,
      date: '2026.10.31',
      created_at: '2026-10-31T20:00:47',
    })

    expect(vm.albumForm.date).toBe('2026.10.31')

    vm.albumForm.date = '2026.09.15'
    await vm.saveAlbum()

    expect(apiPut).toHaveBeenCalledWith(
      '/api/v1/albums/5',
      {
        title: '江门',
        description: '海边骑行',
        orientation: 'landscape',
        date: '2026.09.15',
        cover_image_id: 21,
      },
      true,
    )
    expect(msgSuccess).toHaveBeenCalledWith('更新成功')
  })

  it('新建相册默认填充 YYYY.MM.DD 日期，清空后按空串提交以回退创建时间', async () => {
    apiPost.mockResolvedValueOnce({})
    const wrapper = mountAlbumList()
    await flushPromises()

    const vm = wrapper.vm as unknown as AlbumListExposed
    vm.openCreateAlbum()
    expect(vm.albumForm.date).toMatch(/^\d{4}\.\d{2}\.\d{2}$/)

    vm.albumForm.title = '冬日随拍'
    vm.albumForm.date = null
    await vm.saveAlbum()

    expect(apiPost).toHaveBeenCalledWith(
      '/api/v1/albums',
      {
        title: '冬日随拍',
        description: '',
        orientation: 'portrait',
        date: '',
        cover_image_id: null,
      },
      true,
    )
    expect(msgSuccess).toHaveBeenCalledWith('创建成功')
  })
})
