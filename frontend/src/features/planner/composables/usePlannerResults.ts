import { computed, ref, type Ref } from 'vue'
import { getPlannerOptions, getRecommendations } from '../planner.api.ts'
import type { PlannerOptions, PlannerPayload, PlannerResult } from '../planner.types'

export function usePlannerResults(payload: Readonly<Ref<PlannerPayload>>) {
  const options = ref<PlannerOptions>({ covenants: [], strategies: [] })
  const result = ref<PlannerResult>({ groups: [], banned_count: 0, builds: [] })
  const restricted = computed(() => new Set(result.value.groups.flatMap(group => group.operators.map(op => op.id))))
  const ready = ref(false)
  const busy = ref(false)
  const error = ref('')

  // 刷新选项与切换 Ban 位共用请求序号，旧请求不能改写新结果、错误或加载状态。
  let revision = 0
  async function request(refreshOptions: boolean) {
    const current = ++revision
    busy.value = true
    let loadingOptions = refreshOptions
    try {
      if (refreshOptions) {
        const data = await getPlannerOptions()
        if (current !== revision) return
        options.value = data
        ready.value = true
        loadingOptions = false
      }
      const data = await getRecommendations(payload.value)
      if (current !== revision) return
      result.value = data
      error.value = ''
    } catch (cause) {
      if (current !== revision) return
      error.value = loadingOptions ? '无法连接后端，请检查服务后重试'
        : cause instanceof Error ? cause.message : '推荐加载失败，请重试'
    } finally {
      if (current === revision) busy.value = false
    }
  }

  return {
    options,
    covenants: computed(() => options.value.covenants),
    strategies: computed(() => options.value.strategies),
    result, restricted, ready, busy, error,
    load: () => request(true),
    update: () => request(false),
  }
}
