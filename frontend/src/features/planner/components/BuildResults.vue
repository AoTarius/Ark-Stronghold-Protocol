<script setup lang="ts">
import { ref } from 'vue'
import { Crosshair, Search } from 'lucide-vue-next'
import BuildCard from './BuildCard.vue'
import type { BuildSort, BuildSummary } from '../types'

defineProps<{
  sortedBuilds: BuildSummary[]
  hasResults: boolean
  ready: boolean
  busy: boolean
  error: string
}>()
const buildSearch = defineModel<string>('buildSearch', { required: true })
const sort = defineModel<BuildSort>('sort', { required: true })
const emit = defineEmits<{ open: [event: MouseEvent, id: number]; retry: [] }>()
const list = ref<HTMLElement>()

function forwardOpen(event: MouseEvent, id: number) {
  emit('open', event, id)
}
function focusBuild(id: number) {
  list.value?.querySelector<HTMLElement>(`a[href="/builds/${id}"]`)?.focus({ preventScroll: true })
}
defineExpose({ focusBuild })
</script>

<template>
  <section class="matches" :aria-busy="busy">
    <div class="heading"><h2><Crosshair/>推荐玩法</h2><span class="badge" aria-live="polite">{{sortedBuilds.length}}</span>
      <label class="search build-search">
        <Search aria-hidden="true"/>
        <input type="search" v-model="buildSearch" placeholder="搜索玩法名称" aria-label="搜索玩法名称" @keydown.esc="buildSearch=''">
      </label>
      <span class="live" v-if="ready&&!error"><i></i>{{busy?'更新中':'实时匹配'}}</span>
      <select v-model="sort" aria-label="玩法排序">
        <option value="recommended">推荐顺序</option>
        <option value="updated">最近更新</option>
        <option value="name">名称排序</option>
      </select>
    </div>
    <div v-if="error" class="empty"><p>{{error}}</p><button @click="emit('retry')">重试</button></div>
    <div v-else-if="!ready" class="empty">正在加载…</div>
    <div v-else-if="!hasResults" class="empty">
      <svg class="radar" viewBox="0 0 240 188" fill="none" aria-hidden="true">
        <defs>
          <pattern id="dots" width="10" height="10" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="1" fill="var(--color-decoration)" opacity=".34"/></pattern>
          <linearGradient id="beam"><stop stop-color="var(--color-primary)" stop-opacity="0"/><stop offset="1" stop-color="var(--color-primary)" stop-opacity=".25"/></linearGradient>
        </defs>
        <path fill="url(#dots)" d="M0 16h240v156H0z"/>
        <g stroke="currentColor"><circle cx="120" cy="94" r="79" stroke-dasharray="2 6"/><circle cx="120" cy="94" r="65"/><circle cx="120" cy="94" r="45" stroke-dasharray="4 4"/><path d="M22 94h196M120 0v188" stroke-dasharray="4 6"/></g>
        <path d="M120 94V29A65 65 0 0 1 176 61Z" fill="url(#beam)"/>
        <g stroke="var(--color-primary)"><path d="m120 94 56-33M36 94h10m148 0h10M120 10v10m0 148v10"/><circle cx="120" cy="94" r="65" stroke-dasharray="21 81" stroke-width="2"/></g>
        <g stroke="var(--color-primary)" stroke-width="4" stroke-linecap="round"><path d="m133 109 19 19" stroke-width="7"/><circle cx="115" cy="89" r="26" fill="var(--color-primary-subtle)"/><path d="m108 82 14 14m0-14-14 14" stroke-width="3"/></g>
      </svg>
      <h2>未找到合适玩法</h2>
      <p>可以尝试调整 Ban 位，或稍后再来查看</p>
    </div>
    <div v-else-if="!sortedBuilds.length" class="empty">
      <h2>当前 Ban 位下没有匹配的玩法</h2>
      <button @click="buildSearch=''">清空搜索</button>
    </div>
    <div v-else ref="list" class="build-list" role="region" aria-label="推荐玩法列表">
      <BuildCard v-for="build in sortedBuilds" :key="build.id" :build="build" @open="forwardOpen" />
    </div>
  </section>
</template>
