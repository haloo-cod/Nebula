import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { ref } from 'vue'
import type * as ElementPlus from 'element-plus'

const {
  apiGet,
  apiPost,
  apiPut,
  fetchPostCategoriesMock,
  routerPush,
  msgSuccess,
  msgError,
  msgWarning,
  routeParams,
} = vi.hoisted(() => ({
  apiGet: vi.fn(),
  apiPost: vi.fn(),
  apiPut: vi.fn(),
  fetchPostCategoriesMock: vi.fn(),
  routerPush: vi.fn(),
  msgSuccess: vi.fn(),
  msgError: vi.fn(),
  msgWarning: vi.fn(),
  routeParams: { id: 'new' } as { id?: string },
}))

vi.mock('vue-router', () => ({
  useRoute: () => ({ params: routeParams }),
  useRouter: () => ({ push: routerPush }),
}))

vi.mock('vditor', () => ({
  default: class MockVditor {
    getValue() {
      return '# 正文'
    }
    setValue() {}
    setTheme() {}
    insertMD() {}
    destroy() {}
  },
}))

vi.mock('vditor/dist/index.css', () => ({}))

vi.mock('@/api/client', () => ({
  api: {
    get: apiGet,
    post: apiPost,
    put: apiPut,
  },
  resolveUrl: (url: string) => url,
}))

vi.mock('@/api/posts', () => ({
  fetchPostCategories: fetchPostCategoriesMock,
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
  }
})

import PostEditor from './PostEditor.vue'

interface PostEditorExposed {
  categories: string[]
  categoryOptions: string[]
  form: {
    slug: string
    title: string
    date: string | null
    category: string
  }
  handleSave: () => Promise<void>
}

function mountPostEditor() {
  return mount(PostEditor, {
    global: {
      stubs: {
        StorageBackendSelect: { template: '<div />' },
        ImagePickerDialog: { template: '<div />' },
        EmojiPicker: { template: '<div />' },
        ElCard: { template: '<div><slot /><slot name="header" /></div>' },
        ElButton: { template: '<button @click="$emit(\'click\')"><slot /></button>' },
        ElSwitch: { template: '<input type="checkbox" />' },
        ElFormItem: { template: '<div><slot /></div>' },
        ElInput: { template: '<input />' },
        ElDatePicker: { template: '<input class="date-picker" />' },
        ElSelect: { template: '<select class="category-select"><slot /></select>' },
        ElOption: {
          props: ['label', 'value'],
          template: '<option :value="value">{{ label }}</option>',
        },
        ElTag: { template: '<span><slot /></span>' },
        ElIcon: { template: '<i />' },
      },
    },
  })
}

describe('PostEditor 文章分类下拉复用与新建', () => {
  beforeEach(() => {
    routeParams.id = 'new'
    apiGet.mockReset()
    apiPost.mockReset()
    apiPut.mockReset()
    fetchPostCategoriesMock.mockReset()
    routerPush.mockReset()
    msgSuccess.mockReset()
    msgError.mockReset()
    msgWarning.mockReset()
  })

  it('挂载时加载已有分类，支持直接选择复用或输入新分类并去除首尾空格', async () => {
    fetchPostCategoriesMock.mockResolvedValueOnce(['技术', '生活', '动漫'])
    apiPost.mockResolvedValueOnce({})

    const wrapper = mountPostEditor()
    await flushPromises()

    expect(fetchPostCategoriesMock).toHaveBeenCalledWith(true)
    const options = wrapper.findAll('.category-select option').map((el) => el.text())
    expect(options).toEqual(['技术', '生活', '动漫'])

    const vm = wrapper.vm as unknown as PostEditorExposed
    expect(vm.form.date).toMatch(/^\d{4}-\d{2}-\d{2}$/)
    vm.form.title = '测试新分类文章'
    vm.form.category = '  工程实践  '
    await vm.handleSave()

    expect(apiPost).toHaveBeenCalledWith(
      '/api/v1/posts',
      expect.objectContaining({
        title: '测试新分类文章',
        date: vm.form.date,
        category: '工程实践',
      }),
      true,
    )
    expect(vm.categories).toContain('工程实践')
    expect(msgSuccess).toHaveBeenCalledWith('文章已创建')
  })

  it('编辑已有文章时即使当前分类不在接口返回列表中也会出现在下拉选项里', async () => {
    routeParams.id = 'legacy-post'
    fetchPostCategoriesMock.mockResolvedValueOnce(['技术', '生活'])
    apiGet.mockResolvedValueOnce({
      id: 9,
      slug: 'legacy-post',
      title: '老文章',
      description: '',
      date: '2026-7-8',
      cover_url: '',
      category: '旧分类',
      tags: [],
      is_draft: false,
      is_pinned: false,
      content_md: '# hello',
      content_html: '<h1>hello</h1>',
      created_at: '2026-08-01T00:00:00',
      updated_at: '2026-08-01T00:00:00',
    })

    const wrapper = mountPostEditor()
    await flushPromises()

    const vm = wrapper.vm as unknown as PostEditorExposed
    expect(vm.categoryOptions).toEqual(['旧分类', '技术', '生活'])
    expect(vm.form.date).toBe('2026-07-08')
  })
})
