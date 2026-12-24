import { computed, ref, type Ref } from 'vue'
import type { BuildSort, BuildSummary } from '../planner.types'

export function useBuildSearch(builds: Readonly<Ref<BuildSummary[]>>) {
  const buildSearch = ref('')
  const sort = ref<BuildSort>('recommended')
  const sortedBuilds = computed(() => {
    const query = buildSearch.value.trim().toLowerCase()
    const matches = query ? builds.value.filter(build => build.name.toLowerCase().includes(query)) : builds.value
    if (sort.value === 'updated') return [...matches].sort((a, b) => b.updated_at.localeCompare(a.updated_at))
    if (sort.value === 'name') return [...matches].sort((a, b) => a.name.localeCompare(b.name, 'zh-CN'))
    return matches
  })

  return { buildSearch, sort, sortedBuilds }
}
