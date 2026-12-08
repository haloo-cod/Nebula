import { describe, expect, it } from 'vitest'
import { calculateSiteUptime, formatCopyrightYears } from './siteUptime'

describe('siteUptime', () => {
  it('按北京时间 00:00:00 精确计算网站存活的天/时/分/秒', () => {
    const now = Date.parse('2026-07-22T03:04:05+08:00')
    expect(calculateSiteUptime('2026-07-20', now)).toEqual({
      days: 2,
      hours: 3,
      minutes: 4,
      seconds: 5,
    })
  })

  it('当前时间早于建站日期时钳位为全零而非负数', () => {
    const earlier = Date.parse('2026-07-19T12:00:00+08:00')
    expect(calculateSiteUptime('2026-07-20', earlier)).toEqual({
      days: 0,
      hours: 0,
      minutes: 0,
      seconds: 0,
    })
  })

  it('同年返回单年，跨年自动展示起止年份区间', () => {
    expect(formatCopyrightYears('2026-07-20', new Date('2026-12-08T00:00:00+08:00'))).toBe('2026')
    expect(formatCopyrightYears('2026-07-20', new Date('2028-01-01T00:00:00+08:00'))).toBe(
      '2026 - 2028',
    )
  })
})
