import { defineStore } from 'pinia'
import { ref } from 'vue'
import { usePlannerFilters } from './composables/usePlannerFilters.ts'
import { usePlannerResults } from './composables/usePlannerResults.ts'
import type { PlannerSnapshot } from './planner.types'

type Selection = Pick<PlannerSnapshot, 'bans' | 'prefs' | 'tab' | 'mode'>

export const usePlannerStore = defineStore('planner', () => {
  const bans = ref<number[]>([])
  const filters = usePlannerFilters(bans)
  const results = usePlannerResults(filters.payload)

  // 只记录本局选择。请求结果与加载状态不进入浏览器历史。
  function selection(): Selection {
    return JSON.parse(JSON.stringify({
      bans: bans.value, prefs: filters.prefs, tab: filters.tab.value, mode: filters.mode.value
    }))
  }

  async function restore(saved?: Selection) {
    if (results.ready.value) return
    if (saved) {
      bans.value = [...saved.bans]
      Object.assign(filters.prefs, structuredClone(saved.prefs))
      filters.tab.value = saved.tab
      filters.mode.value = saved.mode
    }
    await results.load()
  }

  // 图鉴刷新只需恢复禁用名单，不提前加载推荐页选项。
  async function restoreCatalogBans(saved?: number[]) {
    if (results.ready.value || !saved?.length) return
    bans.value = [...saved]
    await results.update()
  }

  return { bans, ...filters, ...results, selection, restore, restoreCatalogBans }
})
