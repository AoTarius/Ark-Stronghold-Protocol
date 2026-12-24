<script setup lang="ts">
import { ref, watch } from 'vue'
import type { Stage } from '../buildDetail.types'
import { rounds } from '../composables/useBuildStages'

const props = defineProps<{ stages: Stage[]; index: number }>()
const emit = defineEmits<{ select: [index: number] }>()
const tabs = ref<HTMLDivElement>()

watch(() => props.index, i => {
  const bar = tabs.value
  const target = bar?.children[i] as HTMLElement | undefined
  if (bar && target) bar.scrollLeft = target.offsetLeft - (bar.clientWidth - target.offsetWidth) / 2
}, { flush: 'post' })
</script>

<template>
  <div class="timeline" ref="tabs" role="group" aria-label="选择运营阶段">
    <button v-for="(s,i) in stages" :key="i" :aria-pressed="i===index"
      :title="s.name" @click="emit('select', i)">{{ rounds(s,i) }}</button>
  </div>
</template>

<style scoped>
.timeline { display:flex; position:relative; overflow-x:auto; margin:var(--space-5) 0 var(--space-6); scrollbar-width:thin }
.timeline button { min-width:80px; flex:1; padding:var(--space-3) var(--space-2); background:var(--color-bg-control); color:var(--color-text-secondary);
  font:600 var(--font-size-body)/1.4 var(--font-mono); border-bottom:2px solid var(--color-border-control); outline-offset:-3px }
.timeline button:hover { color:var(--color-text-primary) }
.timeline button[aria-pressed=true] { color:var(--color-on-primary); border-color:var(--color-primary); background:var(--color-primary); font-weight:700 }
.floating .timeline { margin:0 0 var(--space-2) 44px }
.floating .timeline button { min-width:58px; padding:8px 4px; font-size:var(--font-size-small) }
@media(max-width:800px) {
  .timeline button { min-width:68px; font-size:var(--font-size-small) }
}
</style>
