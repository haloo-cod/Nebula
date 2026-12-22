/**
 * 站点存活正计时与版权年份格式化工具
 */

/** 站点运行时间拆分结构 */
export interface SiteUptime {
  days: number
  hours: number
  minutes: number
  seconds: number
}

const DEFAULT_LAUNCH_DATE = '2026-07-20'

/**
 * 将建站日期（YYYY-MM-DD 或 YYYY.MM.DD）解析为北京时间 00:00:00 对应的 UTC 毫秒时间戳。
 * 固定使用 +08:00，保证不同时区访客看到的存活时间一致。
 */
export function parseLaunchTimestamp(launchDate: string): number {
  const cleaned = (launchDate || '').trim().replace(/\./g, '-')
  const match = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(cleaned)
  if (!match) {
    return Date.parse(`${DEFAULT_LAUNCH_DATE}T00:00:00+08:00`)
  }
  const [, year, month, day] = match
  const iso = `${year}-${month!.padStart(2, '0')}-${day!.padStart(2, '0')}T00:00:00+08:00`
  const parsed = Date.parse(iso)
  return Number.isNaN(parsed) ? Date.parse(`${DEFAULT_LAUNCH_DATE}T00:00:00+08:00`) : parsed
}

/** 计算自建站日期以来的运行天数、小时、分钟与秒数（早于建站日时钳位为 0）。 */
export function calculateSiteUptime(launchDate: string, nowMs = Date.now()): SiteUptime {
  const startMs = parseLaunchTimestamp(launchDate)
  const totalSeconds = Math.max(0, Math.floor((nowMs - startMs) / 1000))
  const days = Math.floor(totalSeconds / 86400)
  const hours = Math.floor((totalSeconds % 86400) / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60
  return { days, hours, minutes, seconds }
}

/** 按建站年份与当前年份生成版权年份区间（同年显示单年，跨年显示起止区间）。 */
export function formatCopyrightYears(launchDate: string, now = new Date()): string {
  const match = /^(\d{4})/.exec((launchDate || '').trim())
  const startYear = match ? Number(match[1]) : 2026
  const currentYear = now.getFullYear()
  if (!Number.isFinite(startYear) || startYear >= currentYear) {
    return String(currentYear)
  }
  return `${startYear} - ${currentYear}`
}
