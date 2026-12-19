<script setup lang="ts">
import { ArrowUp, ArrowDown, Plus } from 'lucide-vue-next'
import type { Item } from '@ark/shared'
import AssistPicker from './AssistPicker.vue'
import OptionPicker from './OptionPicker.vue'

type Option = Item & { is_enabled: number; tier?: number }
type Stage = {
  name: string
  start_round: number | null
  end_round: number | null
  recommended_level: number | null
  operators: number[]
  core_operators: number[]
  assist_operators: number[]
  description: string
}
defineProps<{
  operators: Option[]
  assists: (Item & { profession: string })[]
  catalog: Pick<Item, 'id' | 'name'>[]
}>()
const stages = defineModel<Stage[]>('stages', { required: true })

function addStage() {
  stages.value.push({ name: '', start_round: null, end_round: null, recommended_level: null,
    operators: [], core_operators: [], assist_operators: [], description: '' })
}
function move(index: number, delta: number) {
  const [stage] = stages.value.splice(index, 1)
  stages.value.splice(index + delta, 0, stage)
}
function setOperators(stage: Stage, ids: number[]) {
  stage.operators = ids
  stage.core_operators = stage.core_operators.filter(id => ids.includes(id))
}
function setNumber(event: Event) {
  const value = (event.target as HTMLInputElement).valueAsNumber
  return Number.isNaN(value) ? null : value
}
// 排序后让展开状态和干员搜索内容跟随原阶段。
const keys = new WeakMap<Stage, number>()
let next = 0
function stageKey(stage: Stage) {
  if (!keys.has(stage)) keys.set(stage, ++next)
  return keys.get(stage)
}
</script>

<template>
  <details>
    <summary>阶段阵容 · {{ stages.length }} 个阶段 <small>{{ stages.map(s => s.name).join('、') }}</small></summary>
    <p>可选。按展示顺序填写，阶段核心干员不参与 Ban 筛选。</p>
    <div v-for="(s,i) in stages" :key="stageKey(s)" class="stage">
      <section>
        <b>阶段 {{ i+1 }}</b>
        <button type="button" aria-label="上移阶段" :disabled="!i" @click="move(i,-1)"><ArrowUp/></button>
        <button type="button" aria-label="下移阶段" :disabled="i===stages.length-1" @click="move(i,1)"><ArrowDown/></button>
        <button type="button" class="danger" @click="stages.splice(i,1)">移除</button>
      </section>
      <label>阶段名称<input v-model="s.name" required placeholder="例如 前期过渡"></label>
      <div class="numbers">
        <label>起始回合<input type="number" min="1" max="15" :value="s.start_round" @input="s.start_round=setNumber($event)"></label>
        <label>结束回合<input type="number" :min="s.start_round || 1" max="15" :value="s.end_round" @input="s.end_round=setNumber($event)"></label>
        <label>商店等级<input type="number" min="1" max="6" :value="s.recommended_level" @input="s.recommended_level=setNumber($event)"></label>
      </div>
      <OptionPicker label="上场干员" kind="operators" :items="operators" :exclude="[]" hint=""
        :model-value="s.operators" @update:model-value="setOperators(s,$event)" />
      <div v-if="s.operators.length">阶段核心干员
        <div class="picks">
          <label v-for="op in operators.filter(o => s.operators.includes(o.id))" :key="op.id">
            <input v-model="s.core_operators" type="checkbox" :value="op.id">
            <img class="tier-avatar" :data-tier="op.tier" :src="'/assets/'+op.icon_path" alt="">{{ op.name }}
          </label>
        </div>
      </div>
      <AssistPicker v-model="s.assist_operators" :items="assists" :catalog="catalog" />
      <label>阶段运营说明<textarea v-model="s.description" rows="3" /></label>
    </div>
    <button type="button" @click="addStage"><Plus/>添加阶段</button>
  </details>
</template>

<style scoped>
details, .stage, label { min-width: 0; overflow-wrap: anywhere }
.stage { display: grid; gap: var(--space-3); padding: 14px 0; border-top: 1px solid var(--color-border) }
.numbers { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: var(--space-2) }
section button { padding: 6px 9px }
details > button { width: 100% }
textarea { resize: vertical; min-width: 0 }
</style>
