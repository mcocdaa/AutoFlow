<template>
  <div class="palette-panel">
    <div class="palette-header">
      <div class="palette-title">
        <AppstoreOutlined class="icon" />
        <span>{{ t('palette.title') }}</span>
      </div>
      <a-input
        v-model:value="searchQuery"
        :placeholder="t('palette.searchPlaceholder')"
        allow-clear
        size="small"
        class="search-input"
      >
        <template #prefix><SearchOutlined /></template>
      </a-input>
    </div>

    <div class="palette-content">
      <a-empty
        v-if="filteredGroups.length === 0"
        :description="t('common.noMatch')"
        style="margin: 32px 0"
      />
      <div
        v-for="group in filteredGroups"
        :key="group.id"
        class="component-group"
      >
        <div class="group-title">
          <component :is="resolveGroupIcon(group.id)" class="group-icon" />
          <span>{{ group.title }}</span>
          <span class="group-count">{{ group.items.length }}</span>
        </div>

        <div class="component-list">
          <div
            v-for="item in group.items"
            :key="item.type"
            class="component-card"
            draggable="true"
            @dragstart="onDragStart($event, item)"
            @click="emit('add-node', item)"
          >
            <div class="card-top">
              <component :is="resolveItemIcon(item)" class="card-icon" />
              <span class="card-label">{{ item.label }}</span>
              <a-button
                type="text"
                size="small"
                class="add-btn"
                :aria-label="t('palette.addToCanvas')"
                v-tooltip="t('palette.addToCanvas')"
                @click.stop="emit('add-node', item)"
              >
                +
              </a-button>
            </div>
            <div class="card-type af-mono">{{ item.type }}</div>
            <div class="card-desc">{{ item.desc }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, type Component } from 'vue'
import {
  AimOutlined,
  ApiOutlined,
  AppstoreOutlined,
  BulbOutlined,
  CameraOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CodeOutlined,
  DatabaseOutlined,
  DesktopOutlined,
  DiffOutlined,
  DragOutlined,
  EditOutlined,
  FileImageOutlined,
  FileTextOutlined,
  GlobalOutlined,
  KeyOutlined,
  ReadOutlined,
  RobotOutlined,
  SafetyCertificateOutlined,
  SearchOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons-vue'
import { getPluginCatalog, type PluginCatalogItem } from '../../api/client'
import { COMPONENT_I18N, useI18n } from '../../i18n'

const { locale, t } = useI18n()

export interface ComponentItem {
  type: string
  label: string
  desc: string
  label_en?: string
  desc_en?: string
  icon: string
  category: string
  kind?: 'action' | 'check'
  defaultParams?: Record<string, unknown>
  defaultCheck?: { type: string; params: Record<string, unknown> }
}

type GroupId = 'core' | 'ai' | 'desktop' | 'check'

interface ComponentGroup {
  id: GroupId
  icon: string
  items: ComponentItem[]
}

const emit = defineEmits<{
  (e: 'add-node', item: ComponentItem): void
}>()

const searchQuery = ref('')

// Minimal offline fallback containing built-in core primitives only;
// all plugin capabilities are loaded dynamically from /api/v1/plugins/catalog.
const DEFAULT_COMPONENT_GROUPS: ComponentGroup[] = [
  {
    id: 'core',
    icon: 'thunderbolt',
    items: [
      {
        type: 'core.log',
        label: '输出日志',
        label_en: 'Log Output',
        desc: '在执行日志中记录调试信息',
        desc_en: 'Write structured debug info to run logs',
        icon: 'file-text',
        category: 'core',
        kind: 'action',
        defaultParams: { message: 'Processing flow step...' },
      },
      {
        type: 'core.sleep',
        label: '延时等待',
        label_en: 'Sleep Delay',
        desc: '暂停流程执行指定秒数',
        desc_en: 'Pause workflow execution for N seconds',
        icon: 'clock',
        category: 'core',
        kind: 'action',
        defaultParams: { seconds: 1 },
      },
    ],
  },
  {
    id: 'check',
    icon: 'safety',
    items: [
      {
        type: 'core.assert_truthy',
        label: '真值断言',
        label_en: 'Assert Truthy',
        desc: '强校验 Action 输出必须为真',
        desc_en: 'Verify action output evaluates to truthy',
        icon: 'check-circle',
        category: 'check',
        kind: 'check',
        defaultParams: { value: true },
      },
      {
        type: 'core.assert_status',
        label: '状态码断言',
        label_en: 'Assert HTTP Status',
        desc: '校验 HTTP 请求状态码为 200/201',
        desc_en: 'Verify HTTP response status code is 200/201',
        icon: 'safety',
        category: 'check',
        kind: 'check',
        defaultParams: { expected_status: 200 },
      },
      {
        type: 'core.assert_equals',
        label: '相等断言',
        label_en: 'Assert Equals',
        desc: '强校验输出或字段等于期望值',
        desc_en: 'Verify output field equals expected value',
        icon: 'diff',
        category: 'check',
        kind: 'check',
        defaultParams: { actual: '{{input}}', expected: 'ok' },
      },
      {
        type: 'text.contains',
        label: '文本包含断言',
        label_en: 'Text Contains',
        desc: '校验输出文本包含指定关键字',
        desc_en: 'Verify output text contains target keyword',
        icon: 'search',
        category: 'check',
        kind: 'check',
        defaultParams: { needle: 'ok' },
      },
      {
        type: 'core.always_true',
        label: '恒真断言',
        label_en: 'Always True',
        desc: '始终通过的占位校验断言',
        desc_en: 'Placeholder assertion that always passes',
        icon: 'check',
        category: 'check',
        kind: 'check',
        defaultParams: {},
      },
    ],
  },
]

const GROUP_ICON_MAP: Record<GroupId, Component> = {
  core: ThunderboltOutlined,
  ai: RobotOutlined,
  desktop: DesktopOutlined,
  check: SafetyCertificateOutlined,
}

const ITEM_ICON_MAP: Record<string, Component> = {
  'file-text': FileTextOutlined,
  clock: ClockCircleOutlined,
  code: CodeOutlined,
  global: GlobalOutlined,
  terminal: CodeOutlined,
  bulb: BulbOutlined,
  read: ReadOutlined,
  edit: EditOutlined,
  database: DatabaseOutlined,
  desktop: DesktopOutlined,
  aim: AimOutlined,
  drag: DragOutlined,
  key: KeyOutlined,
  thunderbolt: ThunderboltOutlined,
  camera: CameraOutlined,
  'check-circle': CheckCircleOutlined,
  safety: SafetyCertificateOutlined,
  diff: DiffOutlined,
  search: SearchOutlined,
  check: CheckCircleOutlined,
  picture: FileImageOutlined,
  api: ApiOutlined,
}

function resolveGroupIcon(groupId: GroupId): Component {
  return GROUP_ICON_MAP[groupId] ?? ApiOutlined
}

function resolveItemIcon(item: ComponentItem): Component {
  if (item.icon && ITEM_ICON_MAP[item.icon]) {
    return ITEM_ICON_MAP[item.icon]
  }
  if (item.kind === 'check' || item.category === 'check') {
    return SafetyCertificateOutlined
  }
  if (item.category === 'desktop') return DesktopOutlined
  if (item.category === 'ai') return BulbOutlined
  if (item.category === 'scraper') return GlobalOutlined
  return CodeOutlined
}

const componentGroups = ref<ComponentGroup[]>(
  DEFAULT_COMPONENT_GROUPS.map((g) => ({
    ...g,
    items: g.items.map((item) => ({ ...item })),
  })),
)

function resolveGroupId(item: PluginCatalogItem): GroupId {
  if (item.kind === 'check' || item.category === 'check') {
    return 'check'
  }
  if (item.category === 'desktop') {
    return 'desktop'
  }
  if (item.category === 'ai' || item.category === 'scraper') {
    return 'ai'
  }
  return 'core'
}

function localizeItem(item: ComponentItem): ComponentItem {
  if (locale.value === 'en') {
    if (item.label_en || item.desc_en) {
      return {
        ...item,
        label: item.label_en || item.label,
        desc: item.desc_en || item.desc,
      }
    }
    const i18nMeta = COMPONENT_I18N[item.type]?.en
    if (i18nMeta) {
      return {
        ...item,
        label: i18nMeta.label,
        desc: i18nMeta.desc,
      }
    }
    return {
      ...item,
      desc:
        item.kind === 'check' || item.category === 'check'
          ? t('palette.dynamicCheckDesc', { type: item.type })
          : t('palette.dynamicActionDesc', { type: item.type }),
    }
  }
  return item
}

const loadPluginCatalog = async () => {
  try {
    const res = await getPluginCatalog()
    const groupOrder: GroupId[] = ['core', 'ai', 'desktop', 'check']
    const groupsById = new Map<GroupId, ComponentGroup>()
    for (const id of groupOrder) {
      groupsById.set(id, { id, icon: id, items: [] })
    }
    const existingTypes = new Set<string>()

    const catalogItems: PluginCatalogItem[] = [...(res.catalog || [])]
    for (const actionType of res.actions || []) {
      if (!catalogItems.some((c) => c.type === actionType)) {
        catalogItems.push({
          type: actionType,
          label: actionType.split('.').pop() || actionType,
          desc: `动态注册动作插件: ${actionType}`,
          desc_en: `Registered action: ${actionType}`,
          icon: 'api',
          category: actionType.split('.')[0] || 'core',
          kind: 'action',
          defaultParams: {},
        })
      }
    }
    for (const checkType of res.checks || []) {
      if (!catalogItems.some((c) => c.type === checkType)) {
        catalogItems.push({
          type: checkType,
          label: checkType.split('.').pop() || checkType,
          desc: `动态注册校验断言: ${checkType}`,
          desc_en: `Registered check: ${checkType}`,
          icon: 'safety',
          category: 'check',
          kind: 'check',
          defaultParams: {},
        })
      }
    }

    for (const catItem of catalogItems) {
      if (existingTypes.has(catItem.type)) continue
      const targetGroupId = resolveGroupId(catItem)
      const group = groupsById.get(targetGroupId)!
      group.items.push({
        type: catItem.type,
        label: catItem.label,
        label_en: catItem.label_en,
        desc: catItem.desc,
        desc_en: catItem.desc_en,
        icon: catItem.icon || 'api',
        category: catItem.kind === 'check' ? 'check' : catItem.category,
        kind: catItem.kind,
        defaultParams: catItem.defaultParams || {},
      })
      existingTypes.add(catItem.type)
    }

    const populated = groupOrder
      .map((id) => groupsById.get(id)!)
      .filter((g) => g.items.length > 0)
    if (populated.length > 0) {
      componentGroups.value = populated
    }
  } catch {
    // 离线或接口不可用时回退至最小内置组件列表
  }
}

onMounted(() => {
  loadPluginCatalog()
})

const filteredGroups = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  const localized = componentGroups.value.map((group) => ({
    ...group,
    title: t(`palette.group.${group.id}`),
    items: group.items.map(localizeItem),
  }))

  if (!query) return localized

  return localized
    .map((group) => ({
      ...group,
      items: group.items.filter(
        (item) =>
          item.type.toLowerCase().includes(query) ||
          item.label.toLowerCase().includes(query) ||
          item.desc.toLowerCase().includes(query),
      ),
    }))
    .filter((group) => group.items.length > 0)
})

const onDragStart = (event: DragEvent, item: ComponentItem) => {
  if (event.dataTransfer) {
    event.dataTransfer.setData('application/autoflow-node', JSON.stringify(item))
    event.dataTransfer.effectAllowed = 'copy'
  }
}
</script>

<style scoped>
.palette-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #ffffff;
  border-right: 1px solid #e2e8f0;
  overflow: hidden;
}

.palette-header {
  padding: 14px 16px 10px;
  border-bottom: 1px solid #f1f5f9;
}

.palette-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 650;
  color: #0f172a;
  margin-bottom: 10px;
}

.palette-title .icon {
  font-size: 15px;
  color: #2563eb;
}

.group-icon {
  font-size: 13px;
  color: #475569;
}

.search-input {
  width: 100%;
}

.palette-content {
  flex: 1;
  padding: 12px 14px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.component-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.group-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.group-count {
  margin-left: auto;
  font-size: 10px;
  font-variant-numeric: tabular-nums;
  background: #f1f5f9;
  color: #94a3b8;
  padding: 1px 6px;
  border-radius: 999px;
}

.component-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.component-card {
  padding: 8px 10px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  cursor: grab;
  transition: all 0.2s;
}

.component-card:hover {
  background: #ffffff;
  border-color: #3b82f6;
  box-shadow: 0 4px 10px rgba(59, 130, 246, 0.08);
  transform: translateY(-1px);
}

.component-card:active {
  cursor: grabbing;
}

.card-top {
  display: flex;
  align-items: center;
  gap: 6px;
}

.card-icon {
  font-size: 13px;
  color: #475569;
  flex-shrink: 0;
}

.card-label {
  font-size: 12px;
  font-weight: 600;
  color: #1e293b;
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.add-btn {
  padding: 0 4px;
  height: 20px;
  font-size: 14px;
  line-height: 1;
  color: #3b82f6;
  font-weight: bold;
}

.add-btn:hover {
  color: #1d4ed8;
  background: #eff6ff;
}

.card-type {
  font-size: 10.5px;
  color: #64748b;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-desc {
  font-size: 10.5px;
  color: #94a3b8;
  margin-top: 2px;
  line-height: 1.3;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
