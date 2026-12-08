import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { reactive } from 'vue'
import type { Album } from '@/types'

const uiState = reactive({
  liquidGlassEnabled: false,
  theme: 'dark' as 'dark' | 'light',
  liquidGlassBlur: 12,
  currentBgUrl: '/uploads/bg.jpg',
})

vi.mock('@/stores/ui', () => ({
  useUIStore: () => uiState,
}))

import AlbumCard from './AlbumCard.vue'

function makeAlbum(overrides: Partial<Album> = {}): Album {
  return {
    id: '3',
    title: '花生与葱花',
    description: '日常随拍',
    cover: '/uploads/1.jpg',
    date: '2026.08.25',
    orientation: 'landscape',
    photoCount: 7,
    photos: [{ url: '/uploads/1.jpg' }, { url: '/uploads/2.jpg' }, { url: '/uploads/3.jpg' }],
    ...overrides,
  }
}

describe('AlbumCard', () => {
  it('在降级玻璃模式下展示真实照片总数而非 3 张预览长度', () => {
    uiState.liquidGlassEnabled = false
    const wrapper = mount(AlbumCard, {
      props: { album: makeAlbum() },
      global: {
        stubs: {
          LiquidGlass: { template: '<div><slot /></div>' },
          PanelFallbackGlass: { template: '<div><slot /></div>' },
        },
      },
    })

    expect(wrapper.find('.unit-overlay__count').text()).toBe('7 张照片')
    expect(wrapper.find('.album-info__date').text()).toBe('2026.08.25')
  })

  it('在液态玻璃模式下同样展示真实照片总数', () => {
    uiState.liquidGlassEnabled = true
    const wrapper = mount(AlbumCard, {
      props: { album: makeAlbum({ photoCount: 12 }) },
      global: {
        stubs: {
          LiquidGlass: { template: '<div><slot /></div>' },
          PanelFallbackGlass: { template: '<div><slot /></div>' },
        },
      },
    })

    expect(wrapper.find('.unit-overlay__count').text()).toBe('12 张照片')
  })
})
