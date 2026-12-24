import { onActivated, onDeactivated, ref, watchPostEffect } from 'vue'

const defaultTitle = document.title

// 每个页面提供条目名和可选的图鉴名。缓存页停用期间不响应异步数据更新。
export function usePageTitle(item?: () => string | undefined, catalog?: () => string) {
  const active = ref(true)
  onActivated(() => { active.value = true })
  onDeactivated(() => { active.value = false })

  watchPostEffect(() => {
    if (!active.value) return
    const name = item?.()
    const section = catalog?.()
    const title = name || section
    const suffix = name && section ? section : '卫戍协议'
    document.title = title ? title + ' · ' + suffix : defaultTitle
  })
}
