<script setup lang="ts">
/**
 * 站点配置页
 * 支持编辑首页页脚文案、建站起始日期（网站存活正计时）及预留的 ICP/公安备案号。
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Setting } from '@element-plus/icons-vue'
import AdminPageHeader from '@/admin/components/AdminPageHeader.vue'
import {
  DEFAULT_SITE_FOOTER,
  fetchSiteFooterConfig,
  updateSiteFooterConfig,
  type SiteFooterConfig,
} from '@/api/site'
import { calculateSiteUptime, formatCopyrightYears } from '@/utils/siteUptime'

const loading = ref(false)
const saving = ref(false)
const form = ref<SiteFooterConfig>({ ...DEFAULT_SITE_FOOTER })
const nowMs = ref(Date.now())
let timer: ReturnType<typeof setInterval> | null = null

const previewUptime = computed(() => calculateSiteUptime(form.value.launch_date, nowMs.value))
const previewYears = computed(() =>
  formatCopyrightYears(form.value.launch_date, new Date(nowMs.value)),
)

const plannedItems = [
  { title: 'SEO 与元信息', desc: '站点描述、关键词、默认社交分享图' },
  { title: '全站公告与维护开关', desc: '按需展示顶部公告条或临时维护提示' },
  { title: '评论与注册策略', desc: '集中控制评论审核、新用户注册及邮箱验证开关' },
]

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

/** 加载当前站点页脚配置。 */
async function loadConfig() {
  loading.value = true
  try {
    const remote = await fetchSiteFooterConfig()
    form.value = { ...DEFAULT_SITE_FOOTER, ...remote }
  } catch {
    ElMessage.error('加载站点配置失败')
  } finally {
    loading.value = false
  }
}

/** 保存站点页脚配置到后端。 */
async function handleSave() {
  saving.value = true
  try {
    const payload: SiteFooterConfig = {
      launch_date: (form.value.launch_date || '').trim() || DEFAULT_SITE_FOOTER.launch_date,
      copyright_text: (form.value.copyright_text || '').trim(),
      footer_note: (form.value.footer_note || '').trim(),
      icp_number: (form.value.icp_number || '').trim(),
      icp_url: (form.value.icp_url || '').trim(),
      police_record: (form.value.police_record || '').trim(),
      police_url: (form.value.police_url || '').trim(),
    }
    const saved = await updateSiteFooterConfig(payload)
    form.value = { ...DEFAULT_SITE_FOOTER, ...saved }
    ElMessage.success('站点页脚配置已保存')
  } catch (err: unknown) {
    ElMessage.error(err instanceof Error ? err.message : '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  void loadConfig()
  timer = setInterval(() => {
    nowMs.value = Date.now()
  }, 1000)
})

onUnmounted(() => {
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
})
</script>

<template>
  <div class="admin-page">
    <AdminPageHeader
      eyebrow="SYSTEM"
      title="站点配置"
      subtitle="管理首页页脚文案、建站存活正计时与备案号（备案留空时前台自动隐藏）。"
    >
      <template #actions>
        <el-button type="primary" :loading="saving" @click="handleSave">保存配置</el-button>
      </template>
    </AdminPageHeader>

    <section v-loading="loading" class="admin-surface footer-config-card">
      <div class="section-head">
        <div>
          <h2>首页页脚与网站存活计时</h2>
          <p>展示在首页右下角液态玻璃卡片中，建站时间按北京时间 00:00:00 起算。</p>
        </div>
      </div>

      <!-- 实时预览 -->
      <div class="footer-preview">
        <div class="preview-uptime">
          <span class="preview-dot"></span>
          <span>已稳定运行</span>
          <strong>{{ previewUptime.days }}</strong> 天
          <strong>{{ pad(previewUptime.hours) }}</strong> 时
          <strong>{{ pad(previewUptime.minutes) }}</strong> 分
          <strong>{{ pad(previewUptime.seconds) }}</strong> 秒
        </div>
        <div class="preview-meta">
          <span>© {{ previewYears }} {{ form.copyright_text || "Starlitn'blog" }}</span>
          <span v-if="form.footer_note">· {{ form.footer_note }}</span>
          <span v-if="form.icp_number">· {{ form.icp_number }}</span>
          <span v-if="form.police_record">· {{ form.police_record }}</span>
        </div>
      </div>

      <el-form label-position="top" class="config-form" @submit.prevent="handleSave">
        <div class="form-grid">
          <el-form-item label="建站起始日期（存活计时起点）">
            <el-date-picker
              v-model="form.launch_date"
              type="date"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              placeholder="选择建站日期"
              :clearable="false"
              style="width: 100%"
            />
          </el-form-item>

          <el-form-item label="版权名称">
            <el-input v-model="form.copyright_text" placeholder="如：Starlitn'blog" />
          </el-form-item>

          <el-form-item label="页脚副文案 / 标语" class="span-full">
            <el-input
              v-model="form.footer_note"
              placeholder="如：在星夜里记录技术与生活（留空不显示）"
              clearable
            />
          </el-form-item>

          <el-form-item label="ICP 备案号（未备案留空自动隐藏）">
            <el-input v-model="form.icp_number" placeholder="如：粤ICP备2026000001号" clearable />
          </el-form-item>

          <el-form-item label="ICP 备案查询链接">
            <el-input v-model="form.icp_url" placeholder="https://beian.miit.gov.cn/" clearable />
          </el-form-item>

          <el-form-item label="公安备案号（可选，留空隐藏）">
            <el-input
              v-model="form.police_record"
              placeholder="如：粤公网安备44000000000001号"
              clearable
            />
          </el-form-item>

          <el-form-item label="公安备案链接">
            <el-input v-model="form.police_url" placeholder="https://beian.mps.gov.cn/" clearable />
          </el-form-item>
        </div>
      </el-form>
    </section>

    <section class="admin-surface config-roadmap">
      <div class="roadmap-head">
        <span class="roadmap-icon">
          <el-icon :size="20"><Setting /></el-icon>
        </span>
        <div>
          <h2>后续规划配置项</h2>
          <p>其余全站参数将在后续版本逐步接入同一配置中心。</p>
        </div>
      </div>

      <div class="roadmap-grid">
        <div v-for="item in plannedItems" :key="item.title" class="roadmap-item">
          <span class="admin-status-dot is-primary">{{ item.title }}</span>
          <p>{{ item.desc }}</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.footer-config-card,
.config-roadmap {
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.section-head h2,
.roadmap-head h2 {
  margin: 0 0 4px;
  color: var(--admin-text-color);
  font-size: 16px;
}

.section-head p,
.roadmap-head p {
  margin: 0;
  color: var(--admin-text-secondary);
  font-size: 13px;
}

.footer-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 16px 20px;
  border-radius: 12px;
  border: 1px dashed var(--admin-border-color);
  background: var(--admin-panel-subtle);
  text-align: center;
}

.preview-uptime {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 6px;
  font-size: 13px;
  color: var(--admin-text-secondary);
}

.preview-uptime strong {
  color: var(--admin-primary-color);
  font-variant-numeric: tabular-nums;
}

.preview-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #10b981;
}

.preview-meta {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--admin-text-muted);
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 4px 18px;
}

.span-full {
  grid-column: 1 / -1;
}

.roadmap-head {
  display: flex;
  align-items: center;
  gap: 14px;
}

.roadmap-icon {
  display: grid;
  width: 40px;
  height: 40px;
  place-items: center;
  border: 1px solid var(--admin-border-color);
  border-radius: 10px;
  background: var(--admin-fill-bg);
  color: var(--admin-primary-color);
  flex-shrink: 0;
}

.roadmap-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.roadmap-item {
  padding: 14px 16px;
  border: 1px solid var(--admin-border-color);
  border-radius: 10px;
  background: var(--admin-panel-subtle);
}

.roadmap-item p {
  margin: 6px 0 0 13px;
  color: var(--admin-text-secondary);
  font-size: 12.5px;
}

@media (max-width: 768px) {
  .form-grid,
  .roadmap-grid {
    grid-template-columns: 1fr;
  }
}
</style>
