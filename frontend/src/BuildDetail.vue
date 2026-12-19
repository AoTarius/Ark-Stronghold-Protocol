<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { ArrowLeft, ArrowUpRight, ChevronLeft, ChevronRight, Layers, Shield, Swords, BookOpen, Store, Ban } from 'lucide-vue-next'
import { api, type Item } from '@ark/shared'

type Covenant = Item & { count: number | null }
type Unit = Item & { is_core?: boolean }
type Stage = {
  name: string; start_round: number | null; end_round: number | null
  recommended_level: number | null; description: string
  operators: Unit[]; assist_operators: Unit[]
}
type Guide = {
  name: string; description: string | null; notes: string | null
  source_platform: string | null; source_url: string | null
  required_covenants: Covenant[]; recommended_covenants: Covenant[]
  required_operators: Unit[]; assist_operators: Unit[]; recommended_strategies: Item[]
  recommended_equipment: (Item & { base_effect: string; advanced_effect: string | null })[]
  stages: Stage[]
}
const props = defineProps<{ id: string; bans: number[]; fromBook?: boolean }>()
defineEmits<{ back: [] }>()
const guide = ref<Guide>()
const error = ref('')
const index = ref(0)
const stage = computed(() => guide.value?.stages[index.value])
const lineup = computed(() => {
  const current = stage.value
  if (!current) return []
  const previous = guide.value?.stages[index.value - 1]
  return (['operators', 'assist_operators'] as const).flatMap(key =>
    current[key].map(unit => ({
      ...unit, key: key + unit.id, assist: key === 'assist_operators',
      joined: previous && !previous[key].some(op => op.id === unit.id)
    })))
})
function rounds(s: Stage, i: number) {
  if (!s.start_round && !s.end_round) return '阶段 ' + (i + 1)
  if (!s.start_round) return '至 R' + s.end_round
  if (!s.end_round) return 'R' + s.start_round + ' 起'
  return 'R' + s.start_round + (s.end_round === s.start_round ? '' : '–' + s.end_round)
}
function stageTitle(s: Stage, i: number) {
  const title = s.name.replace(/^\d+·(?:R?\d+[-–~]R?\d+(?:回合)?)?\s*/, '')
  return title || '阶段 ' + (i + 1)
}
const tabs = ref<HTMLDivElement>()
function choose(i: number) {
  index.value = i
  const bar = tabs.value
  const target = bar?.children[i] as HTMLElement | undefined
  if (bar && target) bar.scrollLeft = target.offsetLeft - (bar.clientWidth - target.offsetWidth) / 2
}
let active = true
async function load() {
  error.value = ''
  try {
    const data: Guide = await api('planner/builds/' + props.id)
    if (!active) return
    guide.value = data
    document.title = data.name + ' · 卫戍协议'
  } catch (e) {
    error.value = (e as Error).message === '玩法不存在或已下架' ? (e as Error).message : '暂时无法加载玩法，请稍后重试'
  }
}
onMounted(load)
onUnmounted(() => { active = false })
</script>

<template>
  <main class="guide wrap">
    <div class="toolbar">
      <button autofocus @click="$emit('back')"><ArrowLeft/>{{ fromBook ? '返回干员详情' : '返回推荐玩法' }}</button>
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
          <article class="evolution">
            <div class="heading">
              <h2><Layers/>阶段阵容</h2>
              <template v-if="stage">
                <span class="position">{{ index+1 }} / {{ guide.stages.length }}</span>
                <button aria-label="上一阶段" :disabled="!index" @click="choose(index-1)"><ChevronLeft/></button>
                <button aria-label="下一阶段" :disabled="index===guide.stages.length-1" @click="choose(index+1)"><ChevronRight/></button>
              </template>
            </div>
            <p v-if="!stage" class="no-lineup">该玩法暂无阶段阵容推荐</p>
            <div v-else class="timeline" ref="tabs" role="group" aria-label="选择运营阶段">
              <button v-for="(s,i) in guide.stages" :key="i" :aria-pressed="i===index"
                :title="s.name" @click="choose(i)">{{ rounds(s,i) }}</button>
            </div>
            <div v-if="stage" aria-live="polite">
              <div class="stage-heading">
                <strong>{{ stageTitle(stage,index) }}</strong>
                <span v-if="stage.recommended_level"><Store/>商店 {{ stage.recommended_level }} 本</span>
              </div>
              <div v-if="lineup.length" class="lineup">
                <div v-for="op in lineup" :key="op.key" class="unit" :class="{core:op.is_core,assist:op.assist}">
                  <div class="portrait tier-avatar" :data-tier="op.tier">
                    <img :src="'/assets/'+op.icon_path" alt="">
                    <b v-if="op.is_core || op.assist">{{ op.assist ? '外援' : '核心' }}</b>
                  </div>
                  {{ op.name }}
                  <small v-if="op.joined">新上阵</small>
                </div>
              </div>
              <p v-else class="no-lineup">当前阶段暂无推荐阵容</p>
              <div v-if="stage.description" class="instructions">
                <h3>阶段运营<span class="rule"></span></h3>
                <p>{{ stage.description }}</p>
              </div>
            </div>
          </article>
          <article v-if="guide.description || guide.notes">
            <h2><BookOpen/>玩法说明</h2>
            <p v-if="guide.description">{{ guide.description }}</p>
            <template v-if="guide.notes"><h3>备注<span class="rule"></span></h3><p>{{ guide.notes }}</p></template>
          </article>
        </section>
        <section>
          <article>
            <h2><Shield/>阵容配置</h2>
            <template v-for="(items,label) in {'必需盟约':guide.required_covenants,'推荐盟约':guide.recommended_covenants}" :key="label">
              <template v-if="items.length">
                <h3>{{ label }}<span class="rule"></span></h3>
                <div class="chips">
                  <span v-for="c in items" :key="c.id" :class="{blocked:bans.includes(c.id)}">
                    <img :src="'/assets/'+c.icon_path" alt="">{{ c.name }}<b v-if="c.count">×{{ c.count }}</b>
                    <template v-if="bans.includes(c.id)"><Ban/>已禁用</template>
                  </span>
                </div>
              </template>
            </template>
            <template v-for="(items,label) in {'核心干员':guide.required_operators,'外援干员':guide.assist_operators,'推荐策略':guide.recommended_strategies}" :key="label">
              <template v-if="items.length">
                <h3>{{ label }}<span class="rule"></span></h3>
                <div class="people">
                  <span v-for="op in items" :key="op.id" :title="op.command_name || op.name">
                    <img class="tier-avatar" :src="'/assets/'+op.icon_path" :data-tier="op.tier" alt="">{{ op.name }}
                  </span>
                </div>
              </template>
            </template>
          </article>
          <article v-if="guide.recommended_equipment.length">
            <h2><Swords/>推荐装备</h2>
            <details v-for="e in guide.recommended_equipment" :key="e.id">
              <summary><img :src="'/assets/'+e.icon_path" alt="">{{ e.name }}<ChevronRight/></summary>
              <p>{{ e.base_effect }}</p>
              <p v-if="e.advanced_effect">进阶 · {{ e.advanced_effect }}</p>
            </details>
          </article>
        </section>
      </div>
    </template>
  </main>
</template>

<style scoped>
main.guide { display:block; height:auto; width:min(1160px,93%); padding-top:var(--space-6); overflow-wrap:anywhere }
.toolbar,.stage-heading,.stage-heading span,.chips,.chips span,.people,.people span,summary {
  display:flex; align-items:center; gap:var(--space-2);
}
.toolbar,.stage-heading { justify-content:space-between; flex-wrap:wrap }
.toolbar { color:var(--color-text-secondary); font-size:var(--font-size-small) }
.toolbar button { color:var(--color-primary) }
h1 { font-size:clamp(var(--font-size-title),3vw,34px); line-height:1.35; margin:var(--space-5) 0 26px; text-wrap:balance }
.columns { display:grid; grid-template-columns:minmax(0,1.85fr) minmax(320px,1fr); gap:var(--space-5) }
article { min-width:0 }
.heading { gap:var(--space-2) }
.position { margin-left:auto; margin-right:6px; font:var(--font-size-small) monospace; color:var(--color-text-muted) }
.heading button { width:32px; height:32px; border:1px solid var(--color-border-control); border-radius:var(--radius-sm) }
.heading button:enabled:hover { background:var(--color-primary-bg) }
.timeline { display:flex; position:relative; overflow-x:auto; margin:var(--space-5) 0 var(--space-6); scrollbar-width:thin }
.timeline button { min-width:80px; flex:1; padding:var(--space-3) var(--space-2); background:var(--color-bg-control); color:var(--color-text-secondary);
  font:600 var(--font-size-body)/1.4 var(--font-mono); border-bottom:2px solid var(--color-border-control); outline-offset:-3px }
.timeline button:hover { color:var(--color-text-primary) }
.timeline button[aria-pressed=true] { color:var(--color-on-primary); border-color:var(--color-primary); background:var(--color-primary); font-weight:700 }
.stage-heading strong { font-size:var(--font-size-heading) }
.stage-heading span { color:var(--color-text-secondary); font-size:var(--font-size-small); white-space:nowrap }
.stage-heading svg { color:var(--color-primary) }
.no-lineup { margin-top:18px; padding:30px var(--space-3); border-top:1px solid var(--color-border); color:var(--color-text-muted); text-align:center; font-size:var(--font-size-body) }
.lineup { display:grid; grid-template-columns:repeat(auto-fill,minmax(76px,1fr)); gap:14px 9px; margin:var(--space-5) 0 var(--space-1) }
.unit { font-size:var(--font-size-caption); text-align:center; color:var(--color-text-primary) }
.portrait { position:relative; margin-bottom:6px; overflow:hidden }
.portrait:not([data-tier]) { border-radius:var(--radius-md); border:1px solid var(--color-border-control); background:var(--color-bg-portrait) }
.portrait img { width:100%; aspect-ratio:1; display:block }
.assist .portrait { border-color:var(--color-primary) }
.portrait b { position:absolute; left:0; bottom:0; font-size:var(--font-size-micro); padding:1px 5px; border-radius:0 var(--radius-xs) 0 0; background:var(--color-primary); color:var(--color-on-primary) }
.core:not(.assist) b { background:var(--color-warning); color:var(--color-on-warning) }
.unit small { display:block; color:var(--color-positive); font-size:var(--font-size-micro) }
h3 { margin:22px 0 var(--space-3); color:var(--color-text-secondary) }
p { font-size:var(--font-size-reading); line-height:1.9; color:var(--color-text-secondary); margin-top:13px }
.chips,.people { flex-wrap:wrap }
.chips span { gap:5px; padding:5px 9px; background:var(--color-bg-raised); border-radius:var(--radius-sm); font-size:var(--font-size-small) }
.chips img { width:23px; height:23px; object-fit:contain }
.chips b { color:var(--color-warning); font:600 var(--font-size-small) monospace }
.chips .blocked,.blocked b { color:var(--color-danger); background:var(--color-danger-bg) }
.blocked img { filter:grayscale(1) }
.people { gap:10px var(--space-4) }
.people span,summary { font-size:var(--font-size-small); gap:6px }
.people img,summary img { width:34px; height:34px }
.people img:not([data-tier]),summary img { border-radius:var(--radius-sm) }
details { border-bottom:1px solid var(--color-border); padding:10px 0 }
details:first-of-type { margin-top:var(--space-2) }
details:last-child { border:0; padding-bottom:0 }
summary { cursor:pointer; list-style:none }
summary::-webkit-details-marker { display:none }
summary svg { margin-left:auto; color:var(--color-text-muted) }
details[open] svg { transform:rotate(90deg) }
details p { font-size:var(--font-size-small); margin-top:6px }
@media(max-width:800px) {
  .columns { grid-template-columns:1fr; gap:14px }
  section:empty { display:none }
  .lineup { grid-template-columns:repeat(auto-fill,minmax(64px,1fr)) }
  .timeline button { min-width:68px; font-size:var(--font-size-small) }
  .stage-heading strong { font-size:var(--font-size-subtitle) }
  .toolbar { font-size:var(--font-size-caption) }
}
</style>
