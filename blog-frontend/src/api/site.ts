/**
 * 站点全局配置 API
 * 对应后端 /api/v1/site 路由
 */

import { api } from './client'

/** 首页页脚文案、备案信息与建站存活时间配置 */
export interface SiteFooterConfig {
  launch_date: string // 建站日期（YYYY-MM-DD，按北京时间 00:00:00 起算）
  copyright_text: string // 版权归属文字
  footer_note: string // 页脚副文案 / 标语
  icp_number: string // ICP 备案号（为空时前台隐藏）
  icp_url: string // ICP 备案跳转链接
  police_record: string // 公安备案号（为空时前台隐藏）
  police_url: string // 公安备案跳转链接
}

/** 未拉取到后端配置时的前端默认兜底 */
export const DEFAULT_SITE_FOOTER: SiteFooterConfig = {
  launch_date: '2026-07-20',
  copyright_text: "Starlitn'blog",
  footer_note: '在星夜里记录技术与生活',
  icp_number: '',
  icp_url: 'https://beian.miit.gov.cn/',
  police_record: '',
  police_url: '',
}

/** 获取首页页脚与建站运行时间配置（公开接口） */
export async function fetchSiteFooterConfig(): Promise<SiteFooterConfig> {
  return api.get<SiteFooterConfig>('/api/v1/site/footer')
}

/** 更新首页页脚与建站运行时间配置（管理员） */
export async function updateSiteFooterConfig(payload: SiteFooterConfig): Promise<SiteFooterConfig> {
  return api.put<SiteFooterConfig>('/api/v1/site/footer', payload, true)
}
