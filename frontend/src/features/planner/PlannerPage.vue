<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import BanSelector from './components/BanSelector.vue'
import BannedOperators from './components/BannedOperators.vue'
import PreferencePanel from './components/PreferencePanel.vue'
import BuildResults from './components/BuildResults.vue'
import type { PlannerSnapshot } from './types'
import { usePlannerFilters } from './composables/usePlannerFilters'
import { usePlannerResults } from './composables/usePlannerResults'
import { useBuildSearch } from './composables/useBuildSearch'

const props = defineProps<{ active: boolean }>()
const emit = defineEmits<{ open: [event: MouseEvent, id: number]; restricted: [ids: Set<number>] }>()
const bans = defineModel<number[]>('bans', { required: true })
const results = ref<InstanceType<typeof BuildResults>>()
const showBans = ref(false)
const expanded = ref(false)
const search = ref('')
const { prefs, tab, mode, payload, ban, prefer, resetFilters } = usePlannerFilters(bans)
const { covenants, strategies, result, restricted, ready, busy, error, load, update } = usePlannerResults(payload)
const { buildSearch, sort, sortedBuilds } = useBuildSearch(computed(() => result.value.builds))

const core = computed(() => covenants.value.filter(item => item.type === 'core'))
const groups = computed(() => [
  { label: '核心盟约', items: core.value.filter(x => x.is_bannable) },
  { label: '附加盟约', items: covenants.value.filter(x => x.type === 'secondary' && x.is_bannable) }
])

function reset() {
  resetFilters()
  search.value = ''
  buildSearch.value = ''
  sort.value = 'recommended'
}

watch(restricted, ids => emit('restricted', ids))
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
