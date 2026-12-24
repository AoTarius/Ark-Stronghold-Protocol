import type { RouteLocationNormalized, RouteRecordRaw } from 'vue-router'
import { BookOpen, Crosshair, ScrollText, Shield, Swords } from 'lucide-vue-next'

const catalogPage = {
  props: (route: RouteLocationNormalized) => ({
    category: route.name,
    title: route.meta.title,
    id: route.params.id || undefined
  }),
  component: () => import('../features/catalog/CatalogPage.vue')
}

const operatorTitle = '干员图鉴'

export const routes = [
  {
    path: '/',
    name: 'planner',
    meta: { title: '玩法推荐', icon: Crosshair },
    component: () => import('../features/planner/PlannerPage.vue')
  },
  {
    path: '/builds/:id(\\d+)',
    name: 'build',
    meta: { navParent: 'planner' },
    props: true,
    component: () => import('../features/build-detail/BuildDetailPage.vue')
  },
  {
    path: '/operators/:id(\\d+)?',
    name: 'operators',
    meta: { catalog: true, title: operatorTitle, icon: BookOpen, tab: '局内干员' },
    ...catalogPage
  },
  {
    path: '/operators/assist/:id(\\d+)?',
    name: 'assists',
    meta: { catalog: true, title: operatorTitle, navParent: 'operators', tab: '外援干员' },
    ...catalogPage
  },
  {
    path: '/equipment/:id(\\d+)?',
    name: 'equipment',
    meta: { catalog: true, title: '装备图鉴', icon: Swords },
    ...catalogPage
  },
  {
    path: '/strategies/:id(\\d+)?',
    name: 'strategies',
    meta: { catalog: true, title: '策略图鉴', icon: ScrollText },
    ...catalogPage
  },
  {
    path: '/covenants/:id(\\d+)?',
    name: 'covenants',
    meta: { catalog: true, title: '盟约图鉴', icon: Shield },
    ...catalogPage
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: { name: 'planner', params: {} }
  }
] satisfies RouteRecordRaw[]

// 有图标的路由进入主导航，干员子标签沿用路由表顺序。
export const navigation = routes.flatMap(({ name, meta }) =>
  meta?.icon ? [{ name, title: meta.title, icon: meta.icon }] : []
)

export const operatorTabs = routes.flatMap(({ name, meta }) =>
  meta?.tab ? [{ name, title: meta.tab }] : []
)
