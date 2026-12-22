<script setup lang="ts">
/**
 * 文章编辑页 — 新建 / 编辑文章
 * 集成 Vditor Markdown 编辑器（支持 sv/ir/wysiwyg 三种模式切换）
 * 图片粘贴/拖拽自动上传到后端图床
 */
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import Vditor from 'vditor'
import 'vditor/dist/index.css'
import { api, resolveUrl } from '@/api/client'
import { fetchPostCategories } from '@/api/posts'
import { uploadEditorImages } from '@/utils/editorUpload'
import { useStorageBackend } from '@/admin/composables/useStorageBackend'
import StorageBackendSelect from '@/admin/components/StorageBackendSelect.vue'
import ImagePickerDialog, { type PickerImage } from '@/admin/components/ImagePickerDialog.vue'
import EmojiPicker from '@/admin/components/EmojiPicker.vue'

/** 后端文章详情（与 PostDetail schema 对应） */
interface PostDetail {
  id: number
  slug: string
  title: string
  description: string
  date: string
  cover_url: string
  category: string
  tags: string[]
  is_draft: boolean
  is_pinned: boolean
  content_md: string
  content_html: string
  created_at: string
  updated_at: string
}

const route = useRoute()
const router = useRouter()

/** 是否为编辑模式（路由参数有 slug 且不为 'new'） */
const isEdit = ref(false)
const saving = ref(false)
const showCoverPicker = ref(false)
const showMediaPicker = ref(false)
const showEmojiPicker = ref(false)
const selectedEmoji = ref('')

/** 表单数据 */
const form = ref({
  slug: '',
  title: '',
  description: '',
  date: '' as string | null,
  cover_url: '',
  category: '',
  tags: [] as string[],
  is_draft: false,
  is_pinned: false,
  content_md: '',
})

/** 获取本地当天日期（YYYY-MM-DD），作为新建文章时的默认发布日期。 */
function formatTodayIsoDate(): string {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

/** 将历史不补零日期（如 2026-7-22）规范化为 YYYY-MM-DD，确保日期选择器正确回填。 */
function normalizePostDate(raw: string | null | undefined): string {
  const trimmed = (raw || '').trim()
  const match = /^(\d{4})[-.](\d{1,2})[-.](\d{1,2})$/.exec(trimmed)
  if (!match) return trimmed
  const [, year, month, day] = match
  return `${year}-${month!.padStart(2, '0')}-${day!.padStart(2, '0')}`
}

/** 已有文章分类列表（供下拉复用） */
const categories = ref<string[]>([])

/** 合并后端分类与当前文章已填分类，避免编辑时选项缺失。 */
const categoryOptions = computed(() => {
  const current = (form.value.category || '').trim()
  if (!current || categories.value.includes(current)) return categories.value
  return [current, ...categories.value]
})

/** 标签输入 */
const tagInput = ref('')

/** Vditor 实例 */
let vditor: Vditor | null = null
const editorRef = ref<HTMLDivElement | null>(null)
const { storageBackend } = useStorageBackend()

/** 初始化 Vditor 编辑器 */
function initVditor(content = '') {
  if (!editorRef.value) return
  const isDark = document.documentElement.classList.contains('dark')

  vditor = new Vditor(editorRef.value, {
    height: 500,
    mode: 'ir',
    theme: isDark ? 'dark' : 'classic',
    // 三种模式都可用
    toolbar: [
      {
        name: 'full-emoji',
        tip: '选择表情',
        icon: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="9" cy="10" r="1" fill="currentColor"/><circle cx="15" cy="10" r="1" fill="currentColor"/><path d="M8.5 14.5c1.8 2 5.2 2 7 0" fill="none" stroke="currentColor" stroke-linecap="round"/></svg>',
        click: () => {
          showEmojiPicker.value = true
        },
      },
      'headings',
      'bold',
      'italic',
      'strike',
      '|',
      'line',
      'quote',
      'list',
      'ordered-list',
      'check',
      '|',
      'code',
      'inline-code',
      'link',
      'upload',
      {
        name: 'media-library',
        tip: '从媒体库选择图片',
        icon: '<svg viewBox="0 0 24 24"><path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h13A1.5 1.5 0 0 1 20 5.5v13a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5v-13ZM6 6v12h12V6H6Zm1.5 9.5 2.7-3.2 2.1 2.4 1.6-1.9 2.6 3.2h-9ZM9 10.5A1.5 1.5 0 1 0 9 7.5a1.5 1.5 0 0 0 0 3Z"/></svg>',
        click: () => {
          showMediaPicker.value = true
        },
      },
      'table',
      '|',
      'undo',
      'redo',
      '|',
      'edit-mode',
      'fullscreen',
      'outline',
      'preview',
    ],
    placeholder: '开始写作...',
    cache: { enable: false },
    value: content,
    upload: {
      max: 10 * 1024 * 1024,
      accept: 'image/*',
      handler(files) {
        const editor = vditor
        return uploadEditorImages(files, storageBackend.value, (markdown) => {
          if (vditor === editor) editor?.insertMD(markdown)
        }).catch((error: unknown) => {
          if (vditor === editor)
            editor?.tip(error instanceof Error ? error.message : '图片上传失败')
          return null
        })
      },
    },
    preview: {
      // 移除预览区的 Desktop/Tablet/Mobile/公众号/知乎 按钮
      actions: [],
      theme: {
        current: isDark ? 'dark' : 'ant-design',
      },
    },
    after: () => {
      // 编辑器就绪后设置内容
      if (content && vditor) {
        vditor.setValue(content)
      }
    },
  })
}

/** 后台主题切换时同步 Vditor 编辑区和预览区。 */
function handleAdminThemeChange(event: Event) {
  const customEvent = event as CustomEvent<{ isDark: boolean }>
  const isDark = customEvent.detail.isDark
  vditor?.setTheme(isDark ? 'dark' : 'classic', isDark ? 'dark' : 'ant-design')
}

/** 获取编辑器当前内容 */
function getEditorContent(): string {
  return vditor?.getValue() ?? ''
}

/** 新建文章时生成 slug 预览，最终值仍由后端校验和唯一化。 */
function previewSlug(title: string): string {
  return title
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 180)
}

/** 保存文章（新建 or 更新） */
async function handleSave() {
  const content_md = getEditorContent()
  if (!form.value.title.trim()) {
    ElMessage.warning('请填写文章标题')
    return
  }
  if (!form.value.slug.trim()) form.value.slug = previewSlug(form.value.title) || 'post'

  saving.value = true
  try {
    const normalizedCategory = (form.value.category || '').trim()
    const normalizedDate = normalizePostDate(form.value.date)
    form.value.category = normalizedCategory
    form.value.date = normalizedDate
    const payload = {
      ...form.value,
      date: normalizedDate,
      category: normalizedCategory,
      content_md,
    }

    if (isEdit.value) {
      await api.put(`/api/v1/posts/${form.value.slug}`, payload, true)
      if (normalizedCategory && !categories.value.includes(normalizedCategory)) {
        categories.value = [normalizedCategory, ...categories.value]
      }
      ElMessage.success('文章已更新')
    } else {
      await api.post('/api/v1/posts', payload, true)
      if (normalizedCategory && !categories.value.includes(normalizedCategory)) {
        categories.value = [normalizedCategory, ...categories.value]
      }
      ElMessage.success('文章已创建')
      router.push('/admin/posts')
    }
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : '保存失败'
    ElMessage.error(msg)
  } finally {
    saving.value = false
  }
}

/** 添加标签 */
function addTag() {
  const tag = tagInput.value.trim()
  if (tag && !form.value.tags.includes(tag)) {
    form.value.tags.push(tag)
  }
  tagInput.value = ''
}

/** 移除标签 */
function removeTag(tag: string) {
  form.value.tags = form.value.tags.filter((t) => t !== tag)
}

/** 从已上传图片中选择文章封面。 */
function handleCoverSelected(image: PickerImage) {
  form.value.cover_url = image.url
}

/** 将已上传图片插入 Markdown 编辑器当前光标位置。 */
function handleMediaSelected(image: PickerImage) {
  vditor?.insertMD(`![${image.original_name}](${resolveUrl(image.url)})`)
}

/** 将全量 Emoji 选择器选中的字符插入 Markdown。 */
function handleEmojiSelected(emoji: string) {
  if (!emoji) return
  vditor?.insertMD(emoji)
  selectedEmoji.value = ''
}

/** 返回列表 */
function goBack() {
  router.push('/admin/posts')
}

onMounted(() => {
  window.addEventListener('admin-theme-change', handleAdminThemeChange)
  void fetchPostCategories(true)
    .then((list) => {
      categories.value = list
    })
    .catch(() => undefined)
  const slug = route.params.id as string
  if (slug && slug !== 'new') {
    isEdit.value = true
    // 先加载文章内容，再初始化编辑器
    api
      .get<PostDetail>(`/api/v1/posts/${slug}`, true)
      .then((detail) => {
        form.value = {
          slug: detail.slug,
          title: detail.title,
          description: detail.description,
          date: normalizePostDate(detail.date),
          cover_url: detail.cover_url,
          category: detail.category,
          tags: detail.tags,
          is_draft: detail.is_draft,
          is_pinned: detail.is_pinned,
          content_md: detail.content_md,
        }
        initVditor(detail.content_md)
      })
      .catch(() => {
        ElMessage.error('加载文章失败')
        initVditor('')
      })
  } else {
    isEdit.value = false
    form.value.date = formatTodayIsoDate()
    initVditor('')
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('admin-theme-change', handleAdminThemeChange)
  vditor?.destroy()
  vditor = null
})
</script>

<template>
  <div class="post-editor-page">
    <!-- 顶部操作栏 -->
    <div class="editor-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回列表
      </el-button>
      <div class="header-actions">
        <el-switch v-model="form.is_draft" active-text="草稿" inactive-text="发布" />
        <el-switch v-model="form.is_pinned" active-text="置顶" />
        <el-button type="primary" :loading="saving" @click="handleSave">
          {{ isEdit ? '更新文章' : '创建文章' }}
        </el-button>
      </div>
    </div>

    <!-- 元数据表单 -->
    <el-card shadow="never" class="meta-card">
      <div class="meta-grid">
        <el-form-item label="标题">
          <el-input v-model="form.title" placeholder="文章标题" />
        </el-form-item>
        <el-form-item label="Slug">
          <el-input
            :model-value="isEdit ? form.slug : previewSlug(form.title) || '保存后自动生成'"
            disabled
          />
        </el-form-item>
        <el-form-item label="分类">
          <el-select
            v-model="form.category"
            filterable
            allow-create
            default-first-option
            clearable
            placeholder="选择已有分类，或输入新分类"
            style="width: 100%"
            @clear="form.category = ''"
          >
            <el-option v-for="cat in categoryOptions" :key="cat" :label="cat" :value="cat" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期">
          <el-date-picker
            v-model="form.date"
            type="date"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            placeholder="选择发布日期"
            clearable
            style="width: 100%"
            @clear="form.date = ''"
          />
        </el-form-item>
        <el-form-item label="摘要">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="文章摘要" />
        </el-form-item>
        <el-form-item label="封面图">
          <div class="cover-field">
            <img
              v-if="form.cover_url"
              :src="resolveUrl(form.cover_url)"
              alt="文章封面预览"
              class="cover-preview"
            />
            <div v-else class="cover-empty">未设置封面</div>
            <div class="cover-actions">
              <div>
                <el-button type="primary" plain @click="showCoverPicker = true">
                  从已上传图片选择
                </el-button>
                <el-button v-if="form.cover_url" @click="form.cover_url = ''">清空</el-button>
              </div>
              <el-input v-model="form.cover_url" placeholder="也可手动填写封面图 URL" />
            </div>
          </div>
        </el-form-item>
        <el-form-item label="标签">
          <div class="tags-input">
            <el-tag
              v-for="tag in form.tags"
              :key="tag"
              closable
              @close="removeTag(tag)"
              class="tag-item"
            >
              {{ tag }}
            </el-tag>
            <el-input
              v-model="tagInput"
              size="small"
              placeholder="输入标签后回车"
              style="width: 140px"
              @keyup.enter="addTag"
            />
          </div>
        </el-form-item>
      </div>
    </el-card>

    <!-- Markdown 编辑器 -->
    <el-card shadow="never" class="editor-card">
      <template #header>
        <div class="editor-card-header">
          <span>正文内容</span>
          <StorageBackendSelect />
        </div>
      </template>
      <div ref="editorRef" class="vditor-container"></div>
    </el-card>
    <div class="editor-emoji-picker">
      <EmojiPicker
        v-model="selectedEmoji"
        :open="showEmojiPicker"
        hide-trigger
        external-trigger-selector=".vditor-toolbar [data-type='full-emoji']"
        @update:open="showEmojiPicker = $event"
        @update:model-value="handleEmojiSelected"
      />
    </div>
    <ImagePickerDialog
      v-model="showCoverPicker"
      title="选择文章封面"
      @select="handleCoverSelected"
    />
    <ImagePickerDialog
      v-model="showMediaPicker"
      title="从媒体库选择图片"
      @select="handleMediaSelected"
    />
  </div>
</template>

<style scoped>
.post-editor-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.editor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding: 12px 16px;
  border: 1px solid var(--admin-border-color);
  border-radius: var(--admin-surface-radius);
  background: var(--admin-panel-bg);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}

.meta-card {
  border-radius: var(--admin-surface-radius);
}

.meta-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 20px;
}

.meta-grid .el-form-item:nth-child(5),
.meta-grid .el-form-item:nth-child(6),
.meta-grid .el-form-item:nth-child(7) {
  grid-column: 1 / -1;
}

.tags-input {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.cover-field {
  display: flex;
  gap: 14px;
  align-items: flex-start;
}

.cover-preview,
.cover-empty {
  width: 180px;
  height: 102px;
  flex-shrink: 0;
  border: 1px solid var(--admin-border-color);
  border-radius: 8px;
  object-fit: cover;
}

.cover-empty {
  display: grid;
  place-items: center;
  color: var(--admin-text-muted);
  background: var(--admin-fill-bg);
  font-size: 12px;
}

.cover-actions {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 8px;
}

.tag-item {
  margin: 0;
}

.editor-card {
  border-radius: var(--admin-surface-radius);
  overflow: visible !important;
}

.editor-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.editor-card :deep(.el-card__body) {
  overflow: visible !important;
}

.vditor-container {
  min-height: 500px;
}

.vditor-container :deep(.vditor) {
  border-color: var(--admin-border-color);
  border-radius: 8px;
  overflow: hidden;
}

.vditor-container :deep(.vditor-toolbar) {
  border-bottom-color: var(--admin-border-color);
  background: var(--admin-panel-subtle);
}

.vditor-container :deep(.vditor-toolbar [data-type='full-emoji'] svg) {
  display: block;
  width: 16px;
  height: 16px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
}

.editor-emoji-picker {
  position: fixed;
  top: 96px;
  right: 32px;
  z-index: 2000;
}

@media (max-width: 640px) {
  .cover-field {
    flex-direction: column;
  }

  .cover-preview,
  .cover-empty {
    width: 100%;
  }

  .editor-emoji-picker {
    top: 76px;
    right: 16px;
  }
}
</style>
