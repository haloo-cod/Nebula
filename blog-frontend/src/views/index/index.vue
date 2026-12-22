<template>
  <div class="home-root" :class="{ 'home-locked': !showUIElements }">
    <!-- 上方面板：个人简介 + 访客统计 -->
    <div ref="homePanelsRef" class="home-panels" data-background-credit-boundary>
      <div class="home-panels-inner">
        <div class="left-panel-glass">
          <LiquidGlass
            v-if="ui.liquidGlassEnabled"
            :cornerRadius="16"
            :theme="ui.theme"
            :blur-radius="ui.liquidGlassBlur"
            :allow-reveal="allowLiquidGlassReveal"
            :ripple-trail="true"
            class="panel-liquid-glass"
          >
            <HomeProfilePanel
              :avatar="profileAvatar"
              :name="profileName"
              :bio="profileBio"
              :links="profileLinks"
              :rss-url="profileRssUrl"
            />
          </LiquidGlass>
          <PanelFallbackGlass v-else static-blur>
            <HomeProfilePanel
              :avatar="profileAvatar"
              :name="profileName"
              :bio="profileBio"
              :links="profileLinks"
              :rss-url="profileRssUrl"
            />
          </PanelFallbackGlass>
        </div>
        <div class="right-panel-glass">
          <LiquidGlass
            v-if="ui.liquidGlassEnabled"
            :cornerRadius="16"
            :theme="ui.theme"
            :blur-radius="ui.liquidGlassBlur"
            :allow-reveal="allowLiquidGlassReveal"
            :ripple-trail="true"
            class="panel-liquid-glass"
          >
            <DataDashboard />
          </LiquidGlass>
          <PanelFallbackGlass v-else static-blur>
            <DataDashboard />
          </PanelFallbackGlass>
        </div>
      </div>
    </div>

    <!-- 玻璃横条（标题） -->
    <div
      ref="titleContainerRef"
      class="title-container"
      :class="containerClass"
      :style="{ '--home-title-top': `${titleFlowTop}px` }"
    >
      <div
        class="title-glass"
        data-background-credit-boundary
        :class="{ 'title-glass--visible': showUIElements }"
      >
        <h1 class="typewriter-title" translate="no">
          {{ typewriterDone ? fullTitle : displayed }}<span class="caret caret-blink">|</span>
        </h1>
      </div>
    </div>

    <!-- 下方面板区域 -->
    <div v-if="showUIElements" class="home-bottom" data-background-credit-boundary>
      <div class="bottom-grid">
        <!-- 左侧：轮播图 -->
        <div class="bottom-left">
          <LiquidGlass
            v-if="ui.liquidGlassEnabled"
            :cornerRadius="16"
            :theme="ui.theme"
            :blur-radius="ui.liquidGlassBlur"
            :allow-reveal="allowLiquidGlassReveal"
            :ripple-trail="true"
            class="panel-liquid-glass"
          >
            <Carousel />
          </LiquidGlass>
          <PanelFallbackGlass v-else static-blur>
            <Carousel />
          </PanelFallbackGlass>
        </div>
        <!-- 右侧上：日历 -->
        <div class="bottom-right-top">
          <LiquidGlass
            v-if="ui.liquidGlassEnabled"
            :cornerRadius="16"
            :theme="ui.theme"
            :blur-radius="ui.liquidGlassBlur"
            :allow-reveal="allowLiquidGlassReveal"
            :ripple-trail="true"
            class="panel-liquid-glass"
          >
            <CalendarPanel flat />
          </LiquidGlass>
          <PanelFallbackGlass v-else static-blur>
            <CalendarPanel flat />
          </PanelFallbackGlass>
        </div>
        <!-- 右侧中：电子时钟 -->
        <div class="bottom-right-middle">
          <LiquidGlass
            v-if="ui.liquidGlassEnabled"
            :cornerRadius="16"
            :theme="ui.theme"
            :blur-radius="ui.liquidGlassBlur"
            :allow-reveal="allowLiquidGlassReveal"
            :ripple-trail="true"
            class="panel-liquid-glass"
          >
            <DigitalClockPanel />
          </LiquidGlass>
          <PanelFallbackGlass v-else static-blur>
            <DigitalClockPanel />
          </PanelFallbackGlass>
        </div>
        <!-- 右侧下：博文轮播 + 说说轮播 -->
        <div class="bottom-right-bottom">
          <div class="bottom-right-bottom-inner">
            <LiquidGlass
              v-if="ui.liquidGlassEnabled"
              :cornerRadius="16"
              :theme="ui.theme"
              :blur-radius="ui.liquidGlassBlur"
              :allow-reveal="allowLiquidGlassReveal"
              :ripple-trail="true"
              class="panel-liquid-glass"
            >
              <PostCarousel />
            </LiquidGlass>
            <PanelFallbackGlass v-else static-blur class="home-carousel-fallback">
              <PostCarousel />
            </PanelFallbackGlass>
            <LiquidGlass
              v-if="ui.liquidGlassEnabled"
              :cornerRadius="16"
              :theme="ui.theme"
              :blur-radius="ui.liquidGlassBlur"
              :allow-reveal="allowLiquidGlassReveal"
              :ripple-trail="true"
              class="panel-liquid-glass"
            >
              <MomentCarousel />
            </LiquidGlass>
            <PanelFallbackGlass v-else static-blur class="home-carousel-fallback">
              <MomentCarousel />
            </PanelFallbackGlass>
          </div>
        </div>
        <!-- 右侧底：页脚与网站存活正计时（与左侧轮播图底部齐平） -->
        <div class="bottom-right-footer">
          <LiquidGlass
            v-if="ui.liquidGlassEnabled"
            :cornerRadius="16"
            :theme="ui.theme"
            :blur-radius="ui.liquidGlassBlur"
            :allow-reveal="allowLiquidGlassReveal"
            :ripple-trail="true"
            class="panel-liquid-glass"
          >
            <SiteFooterPanel />
          </LiquidGlass>
          <PanelFallbackGlass v-else static-blur>
            <SiteFooterPanel />
          </PanelFallbackGlass>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted } from 'vue'
import PanelFallbackGlass from '@/components/panels/PanelFallbackGlass.vue'
import HomeProfilePanel from '@/components/panels/HomeProfilePanel.vue'
import DataDashboard from '@/components/panels/DataDashboard.vue'
import CalendarPanel from '@/components/panels/CalendarPanel.vue'
import DigitalClockPanel from '@/components/panels/DigitalClockPanel.vue'
import Carousel from '@/components/panels/Carousel.vue'
import PostCarousel from '@/components/panels/PostCarousel.vue'
import MomentCarousel from '@/components/panels/MomentCarousel.vue'
import SiteFooterPanel from '@/components/panels/SiteFooterPanel.vue'
import LiquidGlass from '@/components/liquid-glass/LiquidGlass.vue'
import { useTypewriter } from '@/composables/useTypewriter'
import { useUIStore } from '@/stores/ui'
import {
  avatar as fallbackAvatar,
  profile as fallbackProfile,
  socialLinks as fallbackLinks,
} from '@/data/profile'
import { fetchProfile } from '@/api/profile'
import { fetchFriendExchangeInfo, resolveFriendRssUrl } from '@/api/friends'
import type { SocialLink } from '@/types'

const ui = useUIStore()

// 个人资料（初始 fallback，API 加载后替换）
const profileAvatar = ref(fallbackAvatar)
const profileName = ref(fallbackProfile.name)
const profileBio = ref(fallbackProfile.bio)
const profileLinks = ref<SocialLink[]>(fallbackLinks)
const profileRssUrl = ref('')
const fullTitle = "Starlitn'blog"
const isMobile = ref(window.innerWidth < 768)
const showContentDirectly = history.state?.showContent === true
const skipLiquidGlassReveal = history.state?.skipLiquidGlassReveal === true
const instant = isMobile.value || showContentDirectly
const allowLiquidGlassReveal = !skipLiquidGlassReveal

const { displayed, done: typewriterDone } = useTypewriter(fullTitle, {
  speed: 120,
  startDelay: 400,
  instant,
})

const showUIElements = ref(instant)
// 上方面板提前占位，入场和展示阶段始终使用同一套标题布局坐标。
const homePanelsRef = ref<HTMLElement | null>(null)
const titleContainerRef = ref<HTMLElement | null>(null)
const titleFlowTop = ref(0)
let titleLayoutObserver: ResizeObserver | null = null
let revealTimer: ReturnType<typeof setTimeout> | null = null

if (!instant) {
  ui.showNavbar = false
}

watch(typewriterDone, (val) => {
  if (!val) return
  if (instant) {
    showUIElements.value = true
  } else {
    revealTimer = setTimeout(() => {
      titleLayoutObserver?.disconnect()
      titleLayoutObserver = null
      revealTimer = null
      showUIElements.value = true
      ui.showNavbar = true
    }, 850)
  }
})

onMounted(() => {
  if (instant || !homePanelsRef.value) return

  // offsetTop 不包含 transform，避免把当前动画位移当作布局位置反复叠加。
  const updateTitleFlowTop = () => {
    titleFlowTop.value = titleContainerRef.value?.offsetTop ?? 0
  }
  updateTitleFlowTop()
  titleLayoutObserver = new ResizeObserver(updateTitleFlowTop)
  titleLayoutObserver.observe(homePanelsRef.value)
})

onMounted(async () => {
  // 从后端 API 加载个人资料
  try {
    const data = await fetchProfile()
    if (data.profile.name) profileName.value = data.profile.name
    if (data.profile.bio) profileBio.value = data.profile.bio
    if (data.avatarUrl) profileAvatar.value = data.avatarUrl
    profileLinks.value = data.socialLinks
  } catch {
    // API 失败，保留本地 fallback
  }
})

onUnmounted(() => {
  if (revealTimer !== null) clearTimeout(revealTimer)
  titleLayoutObserver?.disconnect()
  ui.showNavbar = true
})

onMounted(async () => {
  // 与个人资料独立加载，避免其中一个接口失败遮蔽另一个接口的内容。
  try {
    const info = await fetchFriendExchangeInfo()
    profileRssUrl.value = resolveFriendRssUrl(info.rss_url)
  } catch {
    // 未成功获取配置时不展示可能过期的 RSS 地址，个人资料保持正常。
  }
})

const containerClass = computed(() => {
  if (instant) return 'title-container--centered'
  if (typewriterDone.value) return 'title-container--sliding'
  return 'title-container--initial'
})
</script>

<style scoped>
/* ============================================
   根容器
   ============================================ */
.home-root {
  position: relative;
  width: 100%;
  min-height: 100vh;
  padding: 90px 0 16px;
}

.home-locked {
  height: 100vh;
  overflow: hidden;
}

/* ============================================
   标题容器 — 阶段 1: 居中打字 → 阶段 2: 纵向归位
   ============================================ */
.title-container {
  position: relative;
  z-index: 20;
  width: 100%;
  display: flex;
  justify-content: center;
}

/* 提前保留面板空间；标题只改变纵向位移，材质淡入时不再切换定位方式。 */
.home-locked .home-panels {
  visibility: hidden;
}

.title-container--initial {
  transform: translateY(calc(50vh - var(--home-title-top, 0px) - 50% - 50px));
}

.title-container--sliding {
  transform: translateY(0);
  transition: transform 0.8s cubic-bezier(0.25, 0.46, 0.45, 0.94);
  will-change: transform;
}

.title-container--centered {
  transform: none;
}

/* ============================================
   标题文字 — 纯白细体,无任何背景
   ============================================ */
.typewriter-title {
  font-weight: 400;
  font-size: 2rem;
  color: #ffffff;
  text-shadow: 0 4px 20px rgba(0, 0, 0, 0.8);
  letter-spacing: 0.04em;
  text-align: center;
  user-select: none;
  white-space: nowrap;
  margin: 0;
}

@media (min-width: 640px) {
  .typewriter-title {
    font-size: 2.75rem;
  }
}

@media (min-width: 768px) {
  .typewriter-title {
    font-size: 2rem;
  }
}

/* ============================================
   玻璃胶囊 — 阶段 3: 与导航栏同步渐显
   ============================================ */
.title-glass {
  width: 85%;
  max-width: 1100px;
  height: 60px;
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 30px;

  background: rgba(255, 255, 255, 0);
  backdrop-filter: blur(0px);
  -webkit-backdrop-filter: blur(0px);
  border: 1px solid transparent;
  box-shadow: none;

  transition:
    background 0.8s ease-in-out,
    border-color 0.8s ease-in-out,
    box-shadow 0.8s ease-in-out;
}

.title-glass--visible {
  background: rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-color: rgba(255, 255, 255, 0.2);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.3),
    inset 0 0 20px rgba(255, 255, 255, 0.08),
    0 4px 32px rgba(0, 0, 0, 0.25);
}

.caret {
  font-weight: 300;
}

.caret-blink {
  animation: caret-pulse 1s step-end infinite;
}

@keyframes caret-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .title-container--sliding {
    transition: none;
  }
  .title-glass {
    transition: none;
  }
}

/* ============================================
   上方面板 — 个人简介 + 访客统计
   ============================================ */
.home-panels {
  position: relative;
  margin: 0 auto 10px;
  z-index: 15;
  width: 85%;
  max-width: 1100px;
  display: flex;
  flex-direction: column;
}

.home-panels-inner {
  flex: 1;
  min-height: 0;
  display: flex;
  gap: 20px;
  align-items: stretch;
}

.home-panels-inner > :first-child {
  flex: 0 0 calc(60% - 10px);
}

.home-panels-inner > :last-child {
  flex: 0 0 calc(40% - 10px);
}

.left-panel-glass,
.right-panel-glass {
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  border-radius: 16px;
}

.panel-liquid-glass {
  flex: 1;
}

.panel-fallback-glass {
  flex: 1;
  width: 100%;
  height: 100%;
  border-radius: 16px;
}

.panel-fallback-glass--empty {
  min-height: 100%;
}

@media (max-width: 768px) {
  .home-root {
    padding: 0;
  }

  .home-panels {
    width: 92%;
    margin: 70px auto 0;
    display: block;
  }

  .home-panels-inner {
    flex-direction: column;
    gap: 16px;
    align-items: stretch;
    min-height: auto;
  }

  .home-panels-inner > :first-child,
  .home-panels-inner > :last-child {
    flex: none;
    width: 100%;
  }

  /* 隐藏玻璃横条标题 */
  .title-container {
    display: none;
  }
}

/* ============================================
   下方面板区域
   ============================================ */
.home-bottom {
  position: relative;
  margin: 10px auto 0;
  z-index: 15;
  width: 85%;
  max-width: 1100px;
}

.bottom-grid {
  display: grid;
  grid-template-columns: calc(40% - 8px) calc(60% - 8px);
  grid-template-rows: 350px 96px 300px 106px;
  gap: 16px;
}

.bottom-left {
  grid-column: 1;
  grid-row: 1 / span 4;
  display: flex;
  height: 900px;
  margin-bottom: 16px;
  /* padding: 14px; */
  box-sizing: border-box;
}

.bottom-right-top {
  grid-column: 2;
  grid-row: 1;
  display: flex;
  height: 350px;
  /* padding: 14px; */
  box-sizing: border-box;
}

.bottom-right-middle {
  grid-column: 2;
  grid-row: 2;
  display: flex;
  height: 96px;
  box-sizing: border-box;
}

.bottom-right-bottom {
  grid-column: 2;
  grid-row: 3;
  display: flex;
  height: 300px;
}

.bottom-right-footer {
  grid-column: 2;
  grid-row: 4;
  display: flex;
  height: 106px;
  box-sizing: border-box;
}

.bottom-right-bottom-inner {
  display: flex;
  gap: 12px;
  width: 100%;
  height: 100%;
  box-sizing: border-box;
}

@media (max-width: 768px) {
  .home-bottom {
    width: 92%;
    margin: 16px auto 2rem;
  }

  .bottom-grid {
    grid-template-columns: 1fr;
    grid-template-rows: auto;
  }

  /* 隐藏轮播图(移动端不显示) */
  .bottom-left {
    display: none;
  }

  /* 隐藏电子时钟(移动端不显示) */
  .bottom-right-middle {
    display: none;
  }

  /* 覆写桌面端的 grid 定位,让剩余面板按源码顺序排列 */
  .bottom-right-top {
    grid-column: 1;
    grid-row: auto;
    height: 320px;
  }

  .bottom-right-bottom {
    grid-column: 1;
    grid-row: auto;
    height: auto;
  }

  .bottom-right-footer {
    grid-column: 1;
    grid-row: auto;
    height: auto;
    min-height: 96px;
  }

  .bottom-right-bottom-inner {
    flex-direction: column;
    height: auto;
    gap: 16px;
  }

  .bottom-right-bottom-inner > * {
    min-height: 280px;
  }
}
</style>
