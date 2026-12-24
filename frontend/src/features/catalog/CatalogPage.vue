<script setup lang="ts">
import { usePageTitle } from '../../composables/usePageTitle'
import { computed, reactive, nextTick, onActivated, onDeactivated, ref } from 'vue'
import { returnFromDetail, savedPlanner, savedScroll } from '../../router'
import { usePlannerStore } from '../planner/planner.store'
import { useCatalogData } from './composables/useCatalogData'
import OperatorBook from './OperatorBook.vue'
import CatalogList from './CatalogList.vue'
import CatalogDetail from './CatalogDetail.vue'
import { catalogCards } from './catalog'
import { operatorTabs, routes } from '../../router/routes'
import './catalog.css'

const props=defineProps<{ category: string; title: string; id?: string }>()
const planner = usePlannerStore()
const visible = ref(false)
const { data, failed, load } = useCatalogData()

const isOperator = computed(() => operatorTabs.some(tab => tab.name === props.category))
const savedFilters = reactive(Object.fromEntries(
  routes.filter(route => route.meta?.catalog).map(route => [route.name, { group: '', search: '' }])
))
const cards = computed(() => data.value ? catalogCards(props.category, data.value) : [])
const entry = computed(() => cards.value.find(card => String(card.id) === props.id))
const pool = computed(() => props.category === 'assists' ? data.value?.assists : data.value?.operators)
const operator = computed(() => isOperator.value && props.id
  ? pool.value?.find(op => String(op.id) === props.id) : undefined)

usePageTitle(
  () => failed.value ? undefined : (operator.value ?? entry.value)?.name,
  () => props.title
)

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
    <OperatorBook :active="isOperator" :category="category" :id="id" :title="title"
      :data="data" :pool="pool ?? []" :current="operator" @back="returnFromDetail(category)" />
    <template v-if="!isOperator">
      <CatalogDetail v-if="id" :category="category" :title="title" :entry="entry"
        :operators="data.operators" @back="returnFromDetail(category)" />
      <CatalogList v-else :category="category" :title="title" :cards="cards"
        v-model:filters="savedFilters[category]" />
    </template>
  </template>
</main>
</template>
