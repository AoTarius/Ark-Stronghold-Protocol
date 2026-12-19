<script setup lang="ts">
import { computed, reactive, onMounted, onUnmounted, ref, watch } from 'vue'
import { api } from '@ark/shared'
import OperatorBook from './OperatorBook.vue'
import CatalogList from './CatalogList.vue'
import CatalogDetail from './CatalogDetail.vue'
import { catalogCards } from './catalog'
import { books, matchBook, operatorBook } from './routes'
import type { Directory } from './types'
import './catalog.css'

const props=defineProps<{path:string; restricted:Set<number>}>()
const emit=defineEmits<{visit:[path:string]; back:[path:string]}>()
const data=ref<Directory>()
const failed=ref(false)

const book=computed(()=>matchBook(props.path))
const base=computed(()=>book.value?.path ?? '')
const savedFilters=reactive(Object.fromEntries(books.map(b=>[b.path,{group:'',search:''}])))
const cards=computed(()=>data.value ? catalogCards(base.value,data.value) : [])
const entry=computed(()=>cards.value.find(c=>base.value+'/'+c.id===props.path))
watch(entry,item=>{if(item) document.title=item.name+' · '+book.value?.name})

function visit(event:MouseEvent,path:string) {
  if(event.metaKey||event.ctrlKey||event.shiftKey||event.altKey||event.button) return
  event.preventDefault()
  if (path!==props.path) emit('visit',path)
}

let loading=false
async function load() {
  if (loading || !props.path) return
  loading=true
  failed.value=false
  try {data.value=await api('operators')}
  catch {failed.value=true}
  finally {loading=false}
}
watch(()=>props.path,(path,old)=>{if(path && !old) load()})
onMounted(()=>{load(); window.addEventListener('focus',load)})
onUnmounted(()=>window.removeEventListener('focus',load))
</script>

<template>
<main class="wrap book">
  <div v-if="failed" class="empty" role="alert">图鉴加载失败<button @click="load">重试</button></div>
  <div v-else-if="!data" class="empty" role="status">正在加载{{book?.name||operatorBook.name}}…</div>
  <template v-else>
    <!-- 跨图鉴保留普通／精锐开关，筛选条件由干员页按路径重置。 -->
    <OperatorBook :path="path" :data="data" :restricted="restricted" :visit="visit" @back="emit('back',$event)" />
    <template v-if="book && book!==operatorBook">
      <CatalogDetail v-if="path!==base" :base="base" :title="book.name" :entry="entry"
        :operators="data.operators" :restricted="restricted" :visit="visit" @back="emit('back',base)" />
      <CatalogList v-else :base="base" :title="book.name" :cards="cards" :visit="visit"
        v-model:filters="savedFilters[base]" />
    </template>
  </template>
</main>
</template>
