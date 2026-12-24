import type { RouteLocationNormalized, RouteRecordRaw } from 'vue-router'

const catalogPage = {
  meta: { catalog: true },
  props: (route: RouteLocationNormalized) => ({ path: route.path.replace(/\/$/, '') }),
  component: () => import('../features/catalog/CatalogPage.vue')
}

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'planner',
    component: () => import('../features/planner/PlannerPage.vue')
  },
  {
    path: '/builds/:id(\\d+)',
    name: 'build',
    props: true,
    component: () => import('../features/build-detail/BuildDetailPage.vue')
  },
  {
    path: '/operators/:id(\\d+)?',
    name: '/operators',
    ...catalogPage
  },
  {
    path: '/operators/assist/:id(\\d+)?',
    name: '/operators/assist',
    ...catalogPage
  },
  {
    path: '/equipment/:id(\\d+)?',
    name: '/equipment',
    ...catalogPage
  },
  {
    path: '/strategies/:id(\\d+)?',
    name: '/strategies',
    ...catalogPage
  },
  {
    path: '/covenants/:id(\\d+)?',
    name: '/covenants',
    ...catalogPage
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/'
  }
]
