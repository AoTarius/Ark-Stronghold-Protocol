<script setup lang="ts">
import { computed, reactive, nextTick, onActivated, onDeactivated, ref, watch } from 'vue'
import { returnFromDetail, savedPlanner, savedScroll } from '../../router'
import { usePlannerStore } from '../planner/planner.store'
import { api } from '@ark/shared'
import OperatorBook from './OperatorBook.vue'
import CatalogList from './CatalogList.vue'
import CatalogDetail from './CatalogDetail.vue'
import { catalogCards } from './catalog'
import { books, matchBook, operatorBook } from './catalog.navigation'
import type { Directory } from './catalog.types'
import './catalog.css'

const props=defineProps<{path:string}>()
const planner = usePlannerStore()
const visible = ref(false)
const data=ref<Directory>()
const failed=ref(false)

const book=computed(()=>matchBook(props.path))
const base=computed(()=>book.value?.path ?? '')
const savedFilters=reactive(Object.fromEntries(books.map(b=>[b.path,{group:'',search:''}])))
const cards=computed(()=>data.value ? catalogCards(base.value,data.value) : [])
const entry=computed(()=>cards.value.find(c=>base.value+'/'+c.id===props.path))
watch([entry, visible], ([item, shown]) => {
  if (shown && item) document.title = item.name + ' · ' + book.value?.name
})

let loading=false
async function load() {
  if (loading || !props.path) return
  loading=true
  failed.value=false
  try {data.value=await api('operators')}
  catch {failed.value=true}
  finally {loading=false}
}
onActivated(async () => {
  visible.value = true
  window.addEventListener('focus', load)
  const path = props.path
  const scroll = !data.value && savedScroll()
  await Promise.all([load(), planner.restoreCatalogBans(savedPlanner()?.bans)])
  await nextTick()
  if (scroll && visible.value && props.path === path) window.scrollTo(scroll)
})
onDeactivated(() => {
  visible.value = false
  window.removeEventListener('focus', load)
})
</script>

<template>
<main class="wrap book">
  <div v-if="failed" class="empty" role="alert">图鉴加载失败<button @click="load">重试</button></div>
  <div v-else-if="!data" class="empty" role="status">正在加载{{book?.name||operatorBook.name}}…</div>
  <template v-else>
    <!-- 跨图鉴保留普通／精锐开关，筛选条件由干员页按路径重置。 -->
    <OperatorBook :visible="visible" :path="path" :data="data" @back="returnFromDetail($event)" />
    <template v-if="book && book!==operatorBook">
      <CatalogDetail v-if="path!==base" :base="base" :title="book.name" :entry="entry"
        :operators="data.operators" @back="returnFromDetail(base)" />
      <CatalogList v-else :base="base" :title="book.name" :cards="cards"
        v-model:filters="savedFilters[base]" />
    </template>
  </template>
</main>
</template>
