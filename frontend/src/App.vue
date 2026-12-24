<script setup lang="ts">
import CatalogPage from './features/catalog/CatalogPage.vue'
import { matchBook } from './features/catalog/routes'
import AppHeader from './layouts/AppHeader.vue'
import PlannerPage from './features/planner/PlannerPage.vue'
import type { PlannerSnapshot } from './features/planner/types'
import BuildDetail from './BuildDetail.vue'
import { computed, nextTick, onUnmounted, onMounted, ref } from 'vue'
import './style.css'

const planner = ref<InstanceType<typeof PlannerPage>>()
const bans = ref<number[]>([])
const restricted = ref(new Set<number>())
const routeId = () => location.pathname.match(/^\/builds\/(\d+)\/?$/)?.[1]
const detailId = ref(routeId())
const bookPath = ref('')
const visitedBook = ref(false)
const historyFromBook = ref(false)
const plannerVisible = computed(()=>!bookPath.value && !detailId.value)
type PlannerHistory = PlannerSnapshot & { id?: number; y: number }
let plannerState: PlannerHistory | undefined = history.state?.planner
function openTab(event: MouseEvent, path: string) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return
  event.preventDefault()
  if (location.pathname === path) return
  if (plannerVisible.value) savePlanner()
  history.pushState({planner:plannerState, bans:[...bans.value]}, '', path)
  navigate()
}
function visitBook(path: string) {
  history.replaceState({...history.state, scroll:window.scrollY}, '')
  history.pushState({planner:plannerState, fromBook:true, fromCovenant:bookPath.value.startsWith('/covenants/'), bans:[...bans.value]}, '', path)
  navigate()
}
function leaveBook(path: string) {
  if (history.state?.fromBook) history.back()
  else {
    history.replaceState({...history.state, scroll:0}, '', path)
    navigate()
  }
}
const pageTitle = document.title
function savePlanner(id?: number) {
  if (!planner.value) return
  plannerState = { ...planner.value.snapshot(), id, y: window.scrollY }
  history.replaceState({ planner: plannerState }, '')
}
function openBuild(event: MouseEvent, id: number) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return
  event.preventDefault()
  savePlanner(id)
  history.pushState({fromPlanner:true, planner:plannerState, bans:[...bans.value]}, '', '/builds/' + id)
  navigate()
}
async function navigate() {
  historyFromBook.value = !!history.state?.fromBook
  detailId.value = routeId()
  const path = location.pathname.replace(/\/$/, '')
  const book = matchBook(path)
  bookPath.value = book ? path : ''
  if (book) {
    visitedBook.value = true
    document.title = book.name+' · 卫戍协议'
    await planner.value?.restoreCatalogBans(history.state?.planner)
    await nextTick()
    window.scrollTo(0,history.state?.scroll ?? 0)
    return
  }
  if (detailId.value) {
    bans.value = history.state?.bans ?? []
    window.scrollTo(0, 0)
    return
  }
  document.title = pageTitle
  const saved = history.state?.planner
  await planner.value?.restore(saved)
  await nextTick()
  if (!plannerVisible.value) return
  window.scrollTo(0, saved?.y ?? 0)
  if (saved?.id) planner.value?.focusBuild(saved.id)
}
function returnToList() {
  if (history.state?.fromPlanner || history.state?.fromBook) history.back()
  else {
    history.replaceState(null, '', '/')
    navigate()
  }
}
onMounted(() => {
  history.scrollRestoration = 'manual'
  navigate()
  window.addEventListener('popstate', navigate)
})
onUnmounted(() => {
  window.removeEventListener('popstate', navigate)
})
</script>

<template>
<AppHeader :book-path="bookPath" @navigate="openTab" />
<BuildDetail v-if="detailId" :key="detailId" :id="detailId" :bans="bans" :from-book="historyFromBook" @back="returnToList" />
<CatalogPage v-if="visitedBook" v-show="bookPath" :path="bookPath" :restricted="restricted"
  @visit="visitBook" @back="leaveBook" />
<PlannerPage ref="planner" v-model:bans="bans" :active="plannerVisible"
  @restricted="restricted = $event" @open="openBuild" />
</template>
