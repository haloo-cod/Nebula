<template>
  <footer class="site-footer-panel" :class="`site-footer-panel--${ui.theme}`">
    <!-- 第一行：网站存活正计时 -->
    <div class="footer-uptime-row">
      <span class="uptime-badge">
        <span class="uptime-dot" aria-hidden="true"></span>
        <span class="uptime-prefix">已稳定运行</span>
      </span>
      <div class="uptime-clock" translate="no" aria-live="off">
        <span class="uptime-unit">
          <strong class="uptime-num">{{ uptime.days }}</strong>
          <span class="uptime-label">天</span>
        </span>
        <span class="uptime-unit">
          <strong class="uptime-num">{{ pad(uptime.hours) }}</strong>
          <span class="uptime-label">时</span>
        </span>
        <span class="uptime-unit">
          <strong class="uptime-num">{{ pad(uptime.minutes) }}</strong>
          <span class="uptime-label">分</span>
        </span>
        <span class="uptime-unit">
          <strong class="uptime-num">{{ pad(uptime.seconds) }}</strong>
          <span class="uptime-label">秒</span>
        </span>
      </div>
    </div>

    <!-- 第二行：版权、副文案与可选备案号（未填备案时自动隐藏） -->
    <div class="footer-meta-row">
      <span class="footer-copyright" translate="no">
        © {{ copyrightYears }} {{ config.copyright_text || "Starlitn'blog" }}
      </span>
      <template v-if="config.footer_note">
        <span class="footer-sep" aria-hidden="true">·</span>
        <span class="footer-note">{{ config.footer_note }}</span>
      </template>
      <template v-if="config.icp_number">
        <span class="footer-sep" aria-hidden="true">·</span>
        <a
          v-if="config.icp_url"
          :href="config.icp_url"
          target="_blank"
          rel="noopener noreferrer"
          class="footer-link"
        >
          {{ config.icp_number }}
        </a>
        <span v-else class="footer-record">{{ config.icp_number }}</span>
      </template>
      <template v-if="config.police_record">
        <span class="footer-sep" aria-hidden="true">·</span>
        <a
          v-if="config.police_url"
          :href="config.police_url"
          target="_blank"
          rel="noopener noreferrer"
          class="footer-link"
        >
          {{ config.police_record }}
        </a>
        <span v-else class="footer-record">{{ config.police_record }}</span>
      </template>
    </div>
  </footer>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useUIStore } from '@/stores/ui'
import { DEFAULT_SITE_FOOTER, fetchSiteFooterConfig, type SiteFooterConfig } from '@/api/site'
import { calculateSiteUptime, formatCopyrightYears } from '@/utils/siteUptime'

const ui = useUIStore()

const config = ref<SiteFooterConfig>({ ...DEFAULT_SITE_FOOTER })
const nowMs = ref(Date.now())
let timer: ReturnType<typeof setInterval> | null = null

const uptime = computed(() => calculateSiteUptime(config.value.launch_date, nowMs.value))
const copyrightYears = computed(() =>
  formatCopyrightYears(config.value.launch_date, new Date(nowMs.value)),
)

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

onMounted(async () => {
  timer = setInterval(() => {
    nowMs.value = Date.now()
  }, 1000)

  try {
    const remote = await fetchSiteFooterConfig()
    config.value = { ...DEFAULT_SITE_FOOTER, ...remote }
  } catch {
    // 后端不可用时平滑回退默认建站日期与页脚文案
  }
})

onUnmounted(() => {
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
})
</script>

<style scoped>
.site-footer-panel {
  position: relative;
  overflow: hidden;
  width: 100%;
  height: 100%;
  padding: 0.65rem 1rem;
  box-sizing: border-box;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  color: var(--sf-text);
}

.site-footer-panel--dark {
  --sf-text: rgba(244, 248, 255, 0.96);
  --sf-muted: rgba(226, 236, 250, 0.84);
  --sf-accent: rgba(140, 218, 214, 0.98);
  --sf-dot: #5eead4;
  --sf-dot-glow: rgba(94, 234, 212, 0.55);
  --sf-pill-bg: rgba(12, 18, 36, 0.28);
  --sf-pill-border: rgba(255, 255, 255, 0.16);
  --sf-chip-bg: rgba(255, 255, 255, 0.1);
  --sf-chip-border: rgba(255, 255, 255, 0.16);
  --sf-shadow: 0 1px 3px rgba(0, 0, 0, 0.45);
}

.site-footer-panel--light {
  --sf-text: rgba(26, 35, 54, 0.94);
  --sf-muted: rgba(42, 54, 76, 0.84);
  --sf-accent: rgba(13, 116, 110, 0.98);
  --sf-dot: #0d9488;
  --sf-dot-glow: rgba(13, 148, 136, 0.4);
  --sf-pill-bg: rgba(255, 255, 255, 0.36);
  --sf-pill-border: rgba(255, 255, 255, 0.55);
  --sf-chip-bg: rgba(255, 255, 255, 0.42);
  --sf-chip-border: rgba(255, 255, 255, 0.62);
  --sf-shadow: 0 1px 2px rgba(255, 255, 255, 0.45);
}

.footer-uptime-row,
.footer-meta-row {
  max-width: 100%;
  background: var(--sf-pill-bg);
  border: 1px solid var(--sf-pill-border);
  backdrop-filter: blur(8px) saturate(1.1);
  -webkit-backdrop-filter: blur(8px) saturate(1.1);
  border-radius: 999px;
}

.footer-uptime-row {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.24rem 0.72rem;
}

.uptime-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.38rem;
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--sf-muted);
  text-shadow: var(--sf-shadow);
  letter-spacing: 0.04em;
}

.uptime-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--sf-dot);
  box-shadow: 0 0 8px var(--sf-dot-glow);
  animation: uptime-pulse 2.4s ease-in-out infinite;
}

.uptime-clock {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
}

.uptime-unit {
  display: inline-flex;
  align-items: baseline;
  gap: 0.12rem;
  padding: 0.1rem 0.42rem;
  border-radius: 999px;
  background: var(--sf-chip-bg);
  border: 1px solid var(--sf-chip-border);
}

.uptime-num {
  font-family: 'SFMono-Regular', 'Cascadia Mono', 'Consolas', monospace;
  font-size: 0.94rem;
  font-weight: 700;
  line-height: 1.15;
  color: var(--sf-accent);
  font-variant-numeric: tabular-nums;
  text-shadow: var(--sf-shadow);
}

.uptime-label {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--sf-muted);
}

.footer-meta-row {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 0.35rem;
  padding: 0.2rem 0.78rem;
  font-size: 0.76rem;
  line-height: 1.35;
  color: var(--sf-muted);
  text-shadow: var(--sf-shadow);
  text-align: center;
}

.footer-copyright {
  font-weight: 600;
  color: var(--sf-text);
}

.footer-sep {
  opacity: 0.55;
}

.footer-link {
  color: var(--sf-muted);
  text-decoration: none;
  transition: color 0.2s ease;
}

.footer-link:hover {
  color: var(--sf-accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

@keyframes uptime-pulse {
  0%,
  100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.5;
    transform: scale(0.86);
  }
}

@media (prefers-reduced-motion: reduce) {
  .uptime-dot {
    animation: none;
  }
}

@media (max-width: 768px) {
  .site-footer-panel {
    padding: 0.75rem 0.85rem;
    gap: 0.5rem;
  }

  .footer-uptime-row,
  .footer-meta-row {
    border-radius: 14px;
  }

  .uptime-num {
    font-size: 0.88rem;
  }
}
</style>
