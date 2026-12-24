<script setup lang="ts">
import { usePageTitle } from '../../composables/usePageTitle'
import { onMounted } from 'vue'
import { ArrowLeft, ArrowUpRight } from 'lucide-vue-next'
import { previousRoute, returnFromDetail, savedPlanner } from '../../router'
import { usePlannerStore } from '../planner/planner.store'
import { useBuildDetail } from './composables/useBuildDetail'
import BuildOverview from './components/BuildOverview.vue'
import BuildRecommendations from './components/BuildRecommendations.vue'
import StagePanel from './components/StagePanel.vue'

const props = defineProps<{ id: string }>()
const planner = usePlannerStore()
const previous = previousRoute()
const fromBook = previous?.name === 'operators' || previous?.name === 'assists'
if (!planner.ready) planner.bans = [...(savedPlanner()?.bans ?? [])]

const { guide, error, load } = useBuildDetail(props.id)
onMounted(load)
usePageTitle(() => guide.value?.name)
</script>

<template>
  <main class="guide wrap">
    <div class="toolbar">
      <button autofocus @click="returnFromDetail('planner')"><ArrowLeft/>{{ fromBook ? '返回干员详情' : '返回推荐玩法' }}</button>
      <a v-if="guide?.source_url" :href="guide.source_url" target="_blank" rel="noopener noreferrer">
        {{ guide.source_platform || '攻略原文' }}<ArrowUpRight/>
      </a>
    </div>
    <article v-if="error" class="empty" role="alert">{{ error }}<button @click="load">重试</button></article>
    <div v-else-if="!guide" class="empty" role="status">正在加载玩法…</div>
    <template v-else>
      <h1>{{ guide.name }}</h1>
      <div class="columns">
        <section>
          <StagePanel :name="guide.name" :stages="guide.stages" />
          <BuildOverview :description="guide.description" :notes="guide.notes" />
        </section>
        <BuildRecommendations :guide="guide" :bans="planner.bans" />
      </div>
    </template>
  </main>
</template>

<style scoped>
main.guide { display:block; height:auto; width:min(1160px,93%); padding-top:var(--space-6); overflow-wrap:anywhere }
.toolbar {
  display:flex; align-items:center; gap:var(--space-2); justify-content:space-between; flex-wrap:wrap;
  color:var(--color-text-secondary); font-size:var(--font-size-small)
}
.toolbar button { color:var(--color-primary) }
h1 { font-size:clamp(var(--font-size-title),3vw,34px); line-height:1.35; margin:var(--space-5) 0 26px; text-wrap:balance }
.columns { display:grid; grid-template-columns:minmax(0,1.85fr) minmax(320px,1fr); gap:var(--space-5) }
:deep(article) { min-width:0 }
:deep(h3) { margin:22px 0 var(--space-3); color:var(--color-text-secondary) }
:deep(p) { font-size:var(--font-size-reading); line-height:1.9; color:var(--color-text-secondary); margin-top:13px }
@media(max-width:800px) {
  .columns { grid-template-columns:1fr; gap:14px }
  section:empty { display:none }
  .toolbar { font-size:var(--font-size-caption) }
}
</style>
