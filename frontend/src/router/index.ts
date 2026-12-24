import { createRouter, createWebHistory, onBeforeRouteLeave } from 'vue-router'
import { routes } from './routes'
import { matchBook } from '../features/catalog/catalog.navigation'
import type { PlannerSnapshot } from '../features/planner/planner.types'

type PlannerHistory = PlannerSnapshot & { id?: number; y: number }

export function savedPlanner(): PlannerHistory | undefined {
  return history.state?.planner
}

function savePlanner(planner: PlannerHistory) {
  history.replaceState({ ...history.state, planner }, '')
}

export function usePlannerHistory(snapshot: () => PlannerSnapshot) {
  onBeforeRouteLeave((to, from) => {
    if (history.state?.current !== from.fullPath) return
    const id = to.name === 'build' ? Number(to.params.id) : undefined
    savePlanner({ ...snapshot(), id, y: window.scrollY })
  })
}

export function savedScroll(): ScrollToOptions | undefined {
  return history.state?.scroll ?? undefined
}

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, saved) {
    if (to.fullPath === from.fullPath) return false
    return saved ?? { top: 0 }
  }
})

const pageTitle = document.title
let pending: PlannerHistory | undefined
// 前进和后退时浏览器已经切到了目标历史项，不能用离开页的快照覆盖它。
router.beforeEach((_to, from) => {
  pending = history.state?.current === from.fullPath ? savedPlanner() : undefined
})
router.afterEach((to, _from, failure) => {
  if (failure) return
  // 仅原列表历史项保留返回位置。从导航栏重新进入推荐页时从顶部开始。
  if (pending && !savedPlanner()) savePlanner({ ...pending, id: undefined, y: 0 })
  const book = matchBook(to.path)
  document.title = book ? book.name + ' · 卫戍协议' : pageTitle
})

export function previousPath() {
  const back = history.state?.back
  return typeof back === 'string' ? router.resolve(back).path : undefined
}

export function returnFromDetail(fallback: string) {
  if (previousPath()) router.back()
  else router.replace(fallback)
}
