import { onScopeDispose, ref } from 'vue'
import { getBuildDetail } from '../buildDetail.api.ts'
import type { Guide } from '../buildDetail.types'

export function useBuildDetail(id: string) {
  const guide = ref<Guide>()
  const error = ref('')
  let revision = 0

  // 离开详情或重试后，忽略上一次请求的结果。
  onScopeDispose(() => { revision++ })

  async function load() {
    const current = ++revision
    error.value = ''
    try {
      const data = await getBuildDetail(id)
      if (current === revision) guide.value = data
    } catch (cause) {
      if (current !== revision) return
      error.value = cause instanceof Error && cause.message === '玩法不存在或已下架'
        ? cause.message : '暂时无法加载玩法，请稍后重试'
    }
  }

  return { guide, error, load }
}
