<script setup lang="ts">
import { usePageTitle } from '../../composables/usePageTitle'
import { computed, nextTick, onActivated, onDeactivated, ref, watch } from 'vue'
import { savedPlanner, usePlannerHistory } from '../../router'
import BanSelector from './components/BanSelector.vue'
import BannedOperators from './components/BannedOperators.vue'
import PreferencePanel from './components/PreferencePanel.vue'
import BuildResults from './components/BuildResults.vue'
import type { PlannerSnapshot } from './planner.types'
import { storeToRefs } from 'pinia'
import { usePlannerStore } from './planner.store'
import { useBuildSearch } from './composables/useBuildSearch'

usePageTitle()

let active = false
const planner = usePlannerStore()
const results = ref<InstanceType<typeof BuildResults>>()
const showBans = ref(false)
const expanded = ref(false)
const search = ref('')
const { bans, prefs, tab, mode, payload, covenants, strategies, result, ready, busy, error } = storeToRefs(planner)
const { ban, prefer, resetFilters, load, update } = planner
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

watch(payload, () => {
  if (ready.value && active) update()
})

usePlannerHistory(snapshot)

onActivated(async () => {
  active = true
  window.addEventListener('focus', load)
  const saved = savedPlanner()
  await restore(saved)
  await nextTick()
  if (!active) return
  if (saved?.y) window.scrollTo(0, saved.y)
  if (saved?.id) results.value?.focusBuild(saved.id)
})
onDeactivated(() => {
  active = false
  window.removeEventListener('focus', load)
})

function snapshot(): PlannerSnapshot {
  return {
    ...planner.selection(), search: search.value, buildSearch: buildSearch.value,
    sort: sort.value, showBans: showBans.value, expanded: expanded.value
  }
}

async function restore(saved?: PlannerSnapshot) {
  if (ready.value) return
  if (saved) {
    search.value = saved.search
    buildSearch.value = saved.buildSearch ?? ''
    showBans.value = saved.showBans ?? false
    expanded.value = saved.expanded ?? false
    sort.value = saved.sort ?? 'recommended'
  }
  await planner.restore(saved)
}
</script>

<template>
  <main class="wrap planner">
    <section class="controls">
      <BanSelector v-model:show-bans="showBans" :bans="bans" :groups="groups" @ban="ban" @reset="reset" />
      <BannedOperators :groups="result.groups" :count="result.banned_count" />
    </section>
    <PreferencePanel v-model:expanded="expanded" v-model:tab="tab" v-model:mode="mode" v-model:search="search"
      :core="core" :strategies="strategies" :bans="bans" :prefs="prefs" :ready="ready" @prefer="prefer" />
    <BuildResults ref="results" v-model:build-search="buildSearch" v-model:sort="sort"
      :sorted-builds="sortedBuilds" :has-results="result.builds.length > 0" :ready="ready"
      :busy="busy" :error="error" @retry="load" />
  </main>
</template>
