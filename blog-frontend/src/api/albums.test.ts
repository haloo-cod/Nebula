import { beforeEach, describe, expect, it, vi } from 'vitest'

const { apiGet } = vi.hoisted(() => ({
  apiGet: vi.fn(),
}))

vi.mock('./client', () => ({
  api: { get: apiGet },
  resolveUrl: (url: string) => url,
}))

import { fetchAlbumDetail, fetchAlbums } from './albums'

describe('albums API', () => {
  beforeEach(() => {
    apiGet.mockReset()
  })

  it('列表接口保留完整 photoCount，不被 3 张 preview_photos 截断', async () => {
    apiGet.mockResolvedValueOnce({
      total: 1,
      items: [
        {
          id: 3,
          title: '花生与葱花',
          description: '日常随拍',
          orientation: 'landscape',
          cover_url: '/uploads/1.jpg',
          photo_count: 7,
          date: '2026.08.25',
          created_at: '2026-08-25T15:37:15',
          preview_photos: [
            {
              id: 1,
              url: '/uploads/1.jpg',
              caption: null,
              sort_order: 1,
              created_at: '2026-08-25T15:37:15',
            },
            {
              id: 2,
              url: '/uploads/2.jpg',
              caption: null,
              sort_order: 2,
              created_at: '2026-08-25T15:37:16',
            },
            {
              id: 3,
              url: '/uploads/3.jpg',
              caption: null,
              sort_order: 3,
              created_at: '2026-08-25T15:37:17',
            },
          ],
        },
      ],
    })

    const albums = await fetchAlbums()
    expect(albums).toHaveLength(1)
    expect(albums[0]).toMatchObject({
      id: '3',
      date: '2026.08.25',
      photoCount: 7,
    })
    expect(albums[0].photos).toHaveLength(3)
  })

  it('详情接口同时映射 photoCount 与完整 photos', async () => {
    apiGet.mockResolvedValueOnce({
      id: 3,
      title: '花生与葱花',
      description: '日常随拍',
      orientation: 'landscape',
      cover_url: '/uploads/1.jpg',
      photo_count: 4,
      date: '2026.08.25',
      created_at: '2026-08-25T15:37:15',
      preview_photos: [],
      photos: [
        {
          id: 1,
          url: '/uploads/1.jpg',
          caption: '一',
          sort_order: 1,
          created_at: '2026-08-25T15:37:15',
        },
        {
          id: 2,
          url: '/uploads/2.jpg',
          caption: null,
          sort_order: 2,
          created_at: '2026-08-25T15:37:16',
        },
        {
          id: 3,
          url: '/uploads/3.jpg',
          caption: null,
          sort_order: 3,
          created_at: '2026-08-25T15:37:17',
        },
        {
          id: 4,
          url: '/uploads/4.jpg',
          caption: null,
          sort_order: 4,
          created_at: '2026-08-25T15:37:18',
        },
      ],
    })

    const detail = await fetchAlbumDetail(3)
    expect(detail.photoCount).toBe(4)
    expect(detail.photos).toHaveLength(4)
    expect(detail.date).toBe('2026.08.25')
  })
})
