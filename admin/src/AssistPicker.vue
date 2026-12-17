<script setup lang="ts">
import { computed, ref } from 'vue'
import { X } from 'lucide-vue-next'
import type { Item } from '@ark/shared'

type Assist = Item & { profession: string }
const props = defineProps<{ items: Assist[]; catalog: Pick<Item, 'id' | 'name'>[] }>()
const selected = defineModel<number[]>({ required: true })
const open = ref(false)
const query = ref('')
const profession = ref('')
const professions = ['先锋', '近卫', '重装', '狙击', '术师', '医疗', '辅助', '特种']
const names = computed(() => new Map(props.catalog.map(i => [i.id, i.name])))
const unavailable = computed(() => selected.value.filter(id => !props.items.some(i => i.id === id)))
const groups = computed(() => {
  const matches = props.items.filter(i => i.name.toLowerCase().includes(query.value.trim().toLowerCase()))
  return professions.filter(p => !profession.value || p === profession.value)
    .map(p => ({ title: p, items: matches.filter(i => i.profession === p) }))
    .filter(g => g.items.length)
})
</script>

<template>
  <details @toggle="open = ($event.target as HTMLDetailsElement).open">
    <summary>外援干员 · {{ selected.length }} 项
      <small>{{ selected.map(id => names.get(id)).join('、') }}</small>
      <span v-if="unavailable.length" class="error"> 有失效外援</span>
    </summary>
    <template v-if="open">
      <button v-for="id in unavailable" :key="id" type="button" class="error"
        @click="selected = selected.filter(n => n !== id)">
        {{ names.get(id) || id }} 已失效，移除 <X/>
      </button>
      <div class="filters">
        <input v-model="query" placeholder="搜索外援名称" type="search" aria-label="搜索外援名称" @keydown.enter.prevent>
        <select v-model="profession" aria-label="外援职业">
          <option value="">全部职业</option>
          <option v-for="p in professions" :key="p">{{ p }}</option>
        </select>
      </div>
      <div class="options" :key="profession + query">
        <div v-for="g in groups" :key="g.title">
          <h4>{{ g.title }} · {{ g.items.length }}</h4>
          <div class="picks">
            <label v-for="i in g.items" :key="i.id">
              <input type="checkbox" v-model="selected" :value="i.id">
              <img loading="lazy" :src="'/assets/' + i.icon_path" alt="">{{ i.name }}
            </label>
          </div>
        </div>
        <p v-if="!groups.length">没有匹配的外援</p>
      </div>
    </template>
  </details>
</template>

<style scoped>
details { overflow-wrap: anywhere }
.filters { display: grid; grid-template-columns: 1fr auto; gap: 6px; margin: 10px 0 }
.options { max-height: min(360px, 42dvh); overflow-y: auto; overscroll-behavior: contain }
h4 { position: sticky; top: 0; margin: 0; padding: 6px 0; color: var(--color-primary); background: var(--color-bg-raised); border-bottom: 1px solid var(--color-border) }
.picks { padding-bottom: var(--space-2) }
.picks label:has(:checked) { color: var(--color-primary) }
img { height: 23px }
</style>
