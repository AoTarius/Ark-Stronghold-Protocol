<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Check, Minus, Plus } from 'lucide-vue-next'
import type { Item } from '@ark/shared'

type Option = Item & { base_effect?: string; advanced_effect?: string; tier?: number; sort_order?: number; is_enabled: number }
const props = defineProps<{ label: string; kind: string; items: Option[]; exclude: number[]; hint: string }>()
const selected = defineModel<number[]>({ required: true })
type Target = { covenant_id: number; count: number }
const targets = defineModel<Target[]>('targets')
function countFor(id: number) {
  return targets.value?.find(t => t.covenant_id === id)?.count
}
function setCount(id: number, count: number) {
  const next = targets.value?.filter(t => t.covenant_id !== id) ?? []
  if (Number.isFinite(count) && count > 0) next.push({ covenant_id: id, count })
  targets.value = next
}
function stepCount(id: number, step: number) {
  setCount(id, Math.max(0, Math.trunc(countFor(id) ?? 0) + step))
}
watch(selected, (ids, previous) => {
  if (!targets.value) return
  const removed = previous.filter(id => !ids.includes(id))
  if (removed.length) targets.value = targets.value.filter(t => !removed.includes(t.covenant_id))
})
const search = ref('')
const list = ref<HTMLElement>()
const names = computed(() => props.items.filter(x => selected.value.includes(x.id)).map(x => {
  const count = countFor(x.id)
  return count == null ? x.name : x.name + ' × ' + count
}))
const groups = computed(() => {
  const matches = props.items.filter(x => x.name.toLowerCase().includes(search.value.trim().toLowerCase()))
  if (props.kind === 'operators' || props.kind === 'equipment') {
    return [6, 5, 4, 3, 2, 1].map(tier => ({
      title: '一二三四五六'[tier - 1] + '阶',
      items: matches.filter(x => x.tier === tier)
    }))
  }
  if (props.kind === 'covenants') {
    matches.sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))
    return [
      { title: '核心盟约', items: matches.filter(x => x.type === 'core') },
      { title: '附加盟约', items: matches.filter(x => x.type === 'secondary') }
    ]
  }
  return [{ title: '', items: matches }]
})
function jump(index: number) {
  const target = list.value?.children[index] as HTMLElement | undefined
  if (list.value && target) list.value.scrollTop = target.offsetTop
}
</script>

<template>
  <details>
    <summary>{{ label }} · {{ selected.length }} 项 <small>{{ names.join('、') }}</small></summary>
    <p v-if="hint">{{ hint }}</p>
    <p v-if="targets" class="count-hint">勾选后可调整目标人数，也可直接输入。留空表示不限。</p>
    <input v-model="search" type="search" :aria-label="'搜索' + label" placeholder="搜索名称"
      @keydown.enter.prevent @input="jump(0)">
    <div class="jump" v-if="kind === 'operators' || kind === 'equipment'">
      <button v-for="(group, index) in groups" :key="group.title" type="button"
        :disabled="!group.items.length" @click="jump(index)">{{ group.title }}</button>
    </div>
    <div ref="list" class="options">
      <div v-for="group in groups" :key="group.title" v-show="group.items.length">
        <h4 v-if="group.title">{{ group.title }} · {{ group.items.length }}</h4>
        <div class="picks" :class="{ counted: targets }">
          <div v-for="item in group.items" :key="item.id" class="option">
            <label :title="exclude.includes(item.id) ? '已在另一组选中，请先取消勾选' : [item.base_effect, item.advanced_effect].filter(Boolean).join('\n')">
              <input type="checkbox" v-model="selected" :disabled="exclude.includes(item.id)" :value="item.id">
              <span v-if="targets" class="tick" aria-hidden="true"><Check :stroke-width="3" /></span>
              <img class="tier-avatar" :data-tier="kind==='operators'?item.tier:undefined" :src="'/assets/' + item.icon_path" alt="">
              {{ item.name }}{{ item.is_enabled ? '' : '（停用）' }}
            </label>
            <div v-if="targets && selected.includes(item.id)" class="stepper">
              <button type="button" :disabled="!countFor(item.id)" :aria-label="'减少' + item.name + '目标人数'"
                @click="stepCount(item.id, -1)"><Minus /></button>
              <input type="number" inputmode="numeric" min="1" step="1"
                :aria-label="item.name + '目标人数'" placeholder="不限" :value="countFor(item.id)"
                @input="setCount(item.id, ($event.target as HTMLInputElement).valueAsNumber)" @keydown.enter.prevent>
              <button type="button" :aria-label="'增加' + item.name + '目标人数'"
                @click="stepCount(item.id, 1)"><Plus /></button>
            </div>
          </div>
        </div>
      </div>
      <p v-if="!groups.some(g => g.items.length)">没有匹配的选项</p>
    </div>
  </details>
</template>

<style scoped>
details { min-width: 0 }
.count-hint { margin: 6px 0 0; font-size: var(--font-size-caption) }
.counted { grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr)); gap: 6px }
.counted .option {
  display: flex; align-items: center; gap: var(--space-1); padding: 0 6px 0 10px;
  border: 1px solid transparent; border-radius: var(--radius-md); background: var(--color-bg-raised);
}
.counted .option:has(:enabled):hover { border-color: var(--color-border-hover) }
.counted .option:has(:checked) { background: var(--color-primary-bg); border-color: var(--color-primary-border) }
.counted label { flex: 1; min-width: 0; min-height: 44px; gap: 6px; align-self: stretch }
.counted img { width: 21px; height: 21px }
.counted input[type=checkbox] { position: absolute; width: 1px; height: 1px; opacity: 0 }
.tick {
  display: grid; place-items: center; flex: none; width: 15px; height: 15px;
  border-radius: var(--radius-xs); border: 1px solid var(--color-border-check); color: var(--color-on-primary);
}
.tick svg { width: 12px; height: 12px; visibility: hidden }
:checked + .tick { background: var(--color-primary); border-color: var(--color-primary) }
:checked + .tick svg { visibility: visible }
:focus-visible + .tick { outline: 2px solid var(--color-primary); outline-offset: 3px }
.stepper {
  display: flex; align-items: center; flex: none; padding: 2px; border-radius: var(--radius-sm);
  background: var(--color-primary-subtle); border: 1px solid var(--color-primary-border);
}
.stepper button { width: 26px; height: 26px; background: transparent; border: 0; padding: 0; color: var(--color-primary) }
.stepper button:enabled:hover { color: var(--color-primary); background: var(--color-primary-bg) }
.stepper button:enabled:active { background: var(--color-primary-pressed) }
.stepper svg { width: 14px; height: 14px }
.stepper input {
  appearance: textfield; width: 34px; padding: 0; border: 0; background: transparent;
  text-align: center; font-weight: 600; font-variant-numeric: tabular-nums;
}
.stepper input::placeholder { font-size: var(--font-size-micro); color: var(--color-text-muted); font-weight: 400 }
.stepper input::-webkit-inner-spin-button, .stepper input::-webkit-outer-spin-button { appearance: none; margin: 0 }
.stepper:focus-within { border-color: var(--color-primary) }
.stepper:has(:invalid) { border-color: var(--color-danger) }
input[type=search] { margin: 10px 0 6px; width: 100%; background: var(--color-bg-control) }
.jump { display: flex; gap: var(--space-1); margin: var(--space-1) 0 var(--space-2) }
.jump button { flex: 1; padding: var(--space-1) 0; font-size: var(--font-size-caption) }
.options { position: relative; max-height: min(360px, 42dvh); overflow-y: auto; overscroll-behavior: contain }
h4 { position: sticky; top: 0; margin: 0; padding: 6px 0; color: var(--color-primary); background: var(--color-bg-raised); border-bottom: 1px solid var(--color-border) }
.picks { padding-bottom: var(--space-2) }
.picks label:has(:disabled) { opacity: var(--opacity-disabled); cursor: not-allowed }
.picks label:has(:checked) { color: var(--color-primary) }
</style>
