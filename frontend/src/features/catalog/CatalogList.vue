<script setup lang="ts">
import { computed } from 'vue'
import { RotateCcw, Search } from 'lucide-vue-next'
import CatalogCard from './CatalogCard.vue'
import type { Card, Visit } from './types'

const props=defineProps<{base:string; title:string; cards:Card[]; visit:Visit}>()
const filters=defineModel<{group:string; search:string}>('filters',{required:true})
const groups=computed(()=>[...new Set(props.cards.map(c=>c.group))])
const visibleCards=computed(()=>{
  const {group,search}=filters.value
  const term=search.trim().toLowerCase()
  return props.cards.filter(c=>(!group || c.group===group) && (!term ||
    [c.name,c.label,c.effect,c.meta,...c.sections.map(([,text])=>text)].some(t=>t?.toLowerCase().includes(term))))
})
</script>

<template>
<div class="intro">
  <h1>{{title}}</h1>
  <div class="tiers">
    <button v-for="g in ['',...groups]" :key="g" :aria-pressed="filters.group===g" @click="filters.group=g">{{g||'全部'}}</button>
  </div>
  <label class="lookup"><Search/><input type="search" v-model="filters.search" placeholder="搜索名称或效果" aria-label="搜索名称或效果"></label>
</div>
<div class="line catalog-count"><span aria-live="polite">共 {{visibleCards.length}} 项</span>
  <button class="reset" @click="filters.search=''; filters.group=''"><RotateCcw/>重置筛选</button>
</div>
<div v-if="!visibleCards.length" class="empty">没有符合条件的条目</div>
<div class="roster">
  <CatalogCard v-for="item in visibleCards" :key="base+item.id" :item="item" :base="base" :visit="visit" />
</div>
</template>
