import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { reactive } from 'vue'

const uiState = reactive({
  theme: 'dark' as 'dark' | 'light',
})

const { fetchFooterMock } = vi.hoisted(() => ({
  fetchFooterMock: vi.fn(),
}))

vi.mock('@/stores/ui', () => ({
  useUIStore: () => uiState,
}))

vi.mock('@/api/site', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/site')>()
  return {
    ...actual,
    fetchSiteFooterConfig: fetchFooterMock,
  }
})

import SiteFooterPanel from './SiteFooterPanel.vue'

describe('SiteFooterPanel', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-07-21T01:02:03+08:00'))
    fetchFooterMock.mockReset()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('每秒正计时更新，未配置备案号时隐藏备案链接', async () => {
    fetchFooterMock.mockResolvedValueOnce({
      launch_date: '2026-07-20',
      copyright_text: "Starlitn'blog",
      footer_note: '在星夜里记录技术与生活',
      icp_number: '',
      icp_url: 'https://beian.miit.gov.cn/',
      police_record: '',
      police_url: '',
    })

    const wrapper = mount(SiteFooterPanel)
    await flushPromises()

    expect(wrapper.text()).toContain('已稳定运行')
    expect(wrapper.text()).toContain('1天')
    expect(wrapper.text()).toContain('01时')
    expect(wrapper.text()).toContain('02分')
    expect(wrapper.text()).toContain('03秒')
    expect(wrapper.findAll('.footer-link')).toHaveLength(0)

    await vi.advanceTimersByTimeAsync(1000)
    expect(wrapper.text()).toContain('04秒')
    wrapper.unmount()
  })

  it('配置备案号后自动渲染可点击备案链接', async () => {
    fetchFooterMock.mockResolvedValueOnce({
      launch_date: '2026-07-20',
      copyright_text: "Starlitn'blog",
      footer_note: '',
      icp_number: '粤ICP备2026000001号',
      icp_url: 'https://beian.miit.gov.cn/',
      police_record: '粤公网安备44000000000001号',
      police_url: 'https://beian.mps.gov.cn/',
    })

    const wrapper = mount(SiteFooterPanel)
    await flushPromises()

    const links = wrapper.findAll('.footer-link')
    expect(links).toHaveLength(2)
    expect(links[0]!.text()).toBe('粤ICP备2026000001号')
    expect(links[0]!.attributes('href')).toBe('https://beian.miit.gov.cn/')
    expect(links[1]!.text()).toBe('粤公网安备44000000000001号')
    wrapper.unmount()
  })
})
