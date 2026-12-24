<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { api, type Item } from '@ark/shared'
import BanSelector from './components/BanSelector.vue'
import BannedOperators from './components/BannedOperators.vue'
import PreferencePanel from './components/PreferencePanel.vue'
import BuildResults from './components/BuildResults.vue'
import type { PlannerSnapshot, PlannerResult, Preferences, PreferenceMode, PreferenceTab } from './types'

const props = defineProps<{ active: boolean }>()
const emit = defineEmits<{ open: [event: MouseEvent, id: number]; restricted: [ids: Set<number>] }>()
const bans = defineModel<number[]>('bans', { required: true })
const results = ref<InstanceType<typeof BuildResults>>()
const covenants = ref<Item[]>([])
const strategies = ref<Item[]>([])
const core = computed(() => covenants.value.filter(item => item.type === 'core'))
const prefs = reactive<Preferences>({ covenants: { yes: [], no: [] }, strategies: { yes: [], no: [] } })
const tab = ref<PreferenceTab>('covenants')
const mode = ref<PreferenceMode>('yes')
const search = ref('')
const error = ref('')
const ready = ref(false)
const busy = ref(false)
const showBans = ref(false)
const expanded = ref(false)
const sort = ref('recommended')
const buildSearch = ref('')
const result = ref<PlannerResult>({ groups: [], banned_count: 0, builds: [] })

const sortedBuilds = computed(() => {
  const query = buildSearch.value.trim().toLowerCase()
  const builds = query ? result.value.builds.filter(b => b.name.toLowerCase().includes(query)) : result.value.builds
  if (sort.value === 'updated') return [...builds].sort((a, b) => b.updated_at.localeCompare(a.updated_at))
  if (sort.value === 'name') return [...builds].sort((a, b) => a.name.localeCompare(b.name, 'zh-CN'))
  return builds
})
const groups = computed(() => [
  { label: '核心盟约', items: core.value.filter(x => x.is_bannable) },
  { label: '附加盟约', items: covenants.value.filter(x => x.type === 'secondary' && x.is_bannable) }
])
const payload = computed(() => ({
  banned_covenants: bans.value,
  preferred_covenants: prefs.covenants.yes,
  disliked_covenants: prefs.covenants.no,
  preferred_strategies: prefs.strategies.yes,
  disliked_strategies: prefs.strategies.no
}))

function toggle(list: number[], id: number) {
  return list.includes(id) ? list.filter(item => item !== id) : [...list, id]
}
function ban(id: number) {
  prefs.covenants.yes = prefs.covenants.yes.filter(item => item !== id)
  prefs.covenants.no = prefs.covenants.no.filter(item => item !== id)
  bans.value = toggle(bans.value, id)
}
function prefer(id: number) {
  const selection = prefs[tab.value]
  const opposite = mode.value === 'yes' ? 'no' : 'yes'
  selection[opposite] = selection[opposite].filter(item => item !== id)
  selection[mode.value] = toggle(selection[mode.value], id)
}
function reset() {
  bans.value = []
  prefs.covenants = { yes: [], no: [] }
  prefs.strategies = { yes: [], no: [] }
  mode.value = 'yes'
  tab.value = 'covenants'
  search.value = ''
  buildSearch.value = ''
  sort.value = 'recommended'
}

// 快速切换 Ban 位时，只有最后一次请求可以更新列表和图鉴标记。
let revision = 0
async function update() {
  const request = ++revision
  busy.value = true
  try {
    const data: PlannerResult = await api('planner/recommend', payload.value)
    if (request !== revision) return
    result.value = data
    error.value = ''
    emit('restricted', new Set(data.groups.flatMap(group => group.operators.map(op => op.id))))
  } catch (e) {
    if (request === revision) error.value = (e as Error).message
  } finally {
    if (request === revision) busy.value = false
  }
}
async function load() {
  try {
    const data = await api('planner/options')
    covenants.value = data.covenants
    strategies.value = data.strategies
    ready.value = true
    await update()
  } catch {
    error.value = '无法连接后端，请检查服务后重试'
  }
}
watch(payload, () => {
  if (ready.value && props.active) update()
})
function refreshList() {
  if (props.active) load()
}

onMounted(() => window.addEventListener('focus', refreshList))
onUnmounted(() => window.removeEventListener('focus', refreshList))

function openBuild(event: MouseEvent, id: number) {
  emit('open', event, id)
}

// 浏览器历史只能保存普通数据，不能保存 Vue 的响应式代理。
function snapshot(): PlannerSnapshot {
  return JSON.parse(JSON.stringify({
    bans: bans.value, prefs, tab: tab.value, mode: mode.value, search: search.value,
    buildSearch: buildSearch.value, sort: sort.value, showBans: showBans.value, expanded: expanded.value
  }))
}

// 推荐页通过 v-show 保留实例，只有首次进入或刷新后才需要还原筛选条件。
async function restore(saved?: PlannerSnapshot) {
  if (ready.value) return
  if (saved) {
    bans.value = saved.bans
    Object.assign(prefs, saved.prefs)
    tab.value = saved.tab
    mode.value = saved.mode
    search.value = saved.search
    buildSearch.value = saved.buildSearch ?? ''
    showBans.value = saved.showBans ?? false
    expanded.value = saved.expanded ?? false
    sort.value = saved.sort ?? 'recommended'
  }
  await load()
}

async function restoreCatalogBans(saved?: PlannerSnapshot) {
  if (ready.value || !saved?.bans.length) return
  bans.value = saved.bans
  await nextTick()
  await update()
}

function focusBuild(id: number) {
  results.value?.focusBuild(id)
}
defineExpose({ snapshot, restore, restoreCatalogBans, focusBuild })
</script>

<template>
  <main v-show="active" class="wrap planner">
    <section class="controls">
      <BanSelector v-model:show-bans="showBans" :bans="bans" :groups="groups" @ban="ban" @reset="reset" />
      <BannedOperators :groups="result.groups" :count="result.banned_count" />
    </section>
    <PreferencePanel v-model:expanded="expanded" v-model:tab="tab" v-model:mode="mode" v-model:search="search"
      :core="core" :strategies="strategies" :bans="bans" :prefs="prefs" :ready="ready" @prefer="prefer" />
    <BuildResults ref="results" v-model:build-search="buildSearch" v-model:sort="sort"
      :sorted-builds="sortedBuilds" :has-results="result.builds.length > 0" :ready="ready"
      :busy="busy" :error="error" @open="openBuild" @retry="load" />
  </main>
</template>
