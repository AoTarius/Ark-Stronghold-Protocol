import { computed, reactive, ref, type Ref } from 'vue'
import type { PlannerPayload, Preferences, PreferenceMode, PreferenceTab } from '../planner.types'

export function usePlannerFilters(bans: Ref<number[]>) {
  const prefs = reactive<Preferences>({ covenants: { yes: [], no: [] }, strategies: { yes: [], no: [] } })
  const tab = ref<PreferenceTab>('covenants')
  const mode = ref<PreferenceMode>('yes')
  const payload = computed<PlannerPayload>(() => ({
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
    if (tab.value === 'covenants' && bans.value.includes(id)) return
    const selection = prefs[tab.value]
    const opposite = mode.value === 'yes' ? 'no' : 'yes'
    selection[opposite] = selection[opposite].filter(item => item !== id)
    selection[mode.value] = toggle(selection[mode.value], id)
  }
  function resetFilters() {
    bans.value = []
    prefs.covenants = { yes: [], no: [] }
    prefs.strategies = { yes: [], no: [] }
    mode.value = 'yes'
    tab.value = 'covenants'
  }

  return { prefs, tab, mode, payload, ban, prefer, resetFilters }
}
