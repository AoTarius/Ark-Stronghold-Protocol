import { ref } from 'vue'
import { getCatalog } from '../catalog.api.ts'
import type { Directory } from '../catalog.types'

export function useCatalogData() {
  const data = ref<Directory>()
  const failed = ref(false)
  let pending: Promise<void> | undefined

  // 页面激活和窗口聚焦可能同时触发刷新，所有调用方等待同一份数据。
  function load() {
    if (pending) return pending
    failed.value = false
    pending = getCatalog()
      .then(result => { data.value = result })
      .catch(() => { failed.value = true })
      .finally(() => { pending = undefined })
    return pending
  }

  return { data, failed, load }
}
