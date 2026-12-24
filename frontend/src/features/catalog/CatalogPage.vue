<script setup lang="ts">
import { computed, reactive, nextTick, onActivated, onDeactivated, ref, watch } from 'vue'
import { returnFromDetail, savedPlanner, savedScroll } from '../../router'
import { usePlannerStore } from '../planner/planner.store'
import { api } from '@ark/shared'
import OperatorBook from './OperatorBook.vue'
import CatalogList from './CatalogList.vue'
import CatalogDetail from './CatalogDetail.vue'
import { catalogCards } from './catalog'
import { operatorTabs, routes } from '../../router/routes'
import type { Directory } from './catalog.types'
import './catalog.css'

const props=defineProps<{ category: string; title: string; id?: string }>()
const planner = usePlannerStore()
const visible = ref(false)
const data=ref<Directory>()
const failed=ref(false)

const isOperator = computed(() => operatorTabs.some(tab => tab.name === props.category))
const savedFilters = reactive(Object.fromEntries(
  routes.filter(route => route.meta?.catalog).map(route => [route.name, { group: '', search: '' }])
))
const cards = computed(() => data.value ? catalogCards(props.category, data.value) : [])
const entry = computed(() => cards.value.find(card => String(card.id) === props.id))
watch([entry, visible], ([item, shown]) => {
  if (shown && item) document.title = item.name + ' · ' + props.title
})

let loading=false
async function load() {
  if (loading) return
  loading=true
  failed.value=false
  try {data.value=await api('operators')}
  catch {failed.value=true}
  finally {loading=false}
}
onActivated(async () => {
  visible.value = true
  window.addEventListener('focus', load)
  const { category, id } = props
  const scroll = !data.value && savedScroll()
  await Promise.all([load(), planner.restoreCatalogBans(savedPlanner()?.bans)])
  await nextTick()
  if (scroll && visible.value && props.category === category && props.id === id) window.scrollTo(scroll)
})
onDeactivated(() => {
  visible.value = false
  window.removeEventListener('focus', load)
})
</script>

<template>
<main class="wrap book">
  <div v-if="failed" class="empty" role="alert">图鉴加载失败<button @click="load">重试</button></div>
  <div v-else-if="!data" class="empty" role="status">正在加载{{title}}…</div>
  <template v-else>
    <!-- 跨图鉴保留普通／精锐开关，筛选条件由干员页按类别重置。 -->
    <OperatorBook :visible="visible" :active="isOperator" :category="category" :id="id" :title="title"
      :data="data" @back="returnFromDetail(category)" />
    <template v-if="!isOperator">
      <CatalogDetail v-if="id" :category="category" :title="title" :entry="entry"
        :operators="data.operators" @back="returnFromDetail(category)" />
      <CatalogList v-else :category="category" :title="title" :cards="cards"
        v-model:filters="savedFilters[category]" />
    </template>
  </template>
</main>
</template>
