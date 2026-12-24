<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ArrowLeft, ArrowUpRight, Ban, BookOpen, ChevronRight, Layers, RotateCcw, Search, Shield, Swords, X } from 'lucide-vue-next'
import { assistPath, operatorBook, operatorTabs } from './catalog.navigation'
import { roman } from './catalog'
import type { Directory, Operator } from './catalog.types'

import { previousPath } from '../../router'
import { usePlannerStore } from '../planner/planner.store'

const planner = usePlannerStore()
const props=defineProps<{path:string; data:Directory; visible:boolean}>()
const emit=defineEmits<{back:[path:string]}>()
const fromCovenant=computed(()=>props.path.startsWith(operatorBook.path+'/') && previousPath()?.startsWith('/covenants/'))
const compact=window.innerWidth<=940
const search=ref(''), profession=ref(''), trait=ref(''), tier=ref(0)
const picked=ref<number[]>([]), all=ref(false), elite=ref(false), hideBanned=ref(false)
const assist=computed(()=>props.path.startsWith(assistPath))
const base=computed(()=>assist.value ? assistPath : operatorBook.path)
const active=computed(()=>props.path===operatorBook.path || props.path.startsWith(operatorBook.path+'/'))
const detail=computed(()=>props.path!==base.value)
const pool=computed(()=> (assist.value?props.data.assists:props.data.operators))
const current=computed(()=>!active.value ? undefined : pool.value.find(o=>base.value+'/'+o.id===props.path))
const covenants=computed(()=>new Map(props.data.covenants.map(c=>[c.id,c])))
const traits=computed(()=>[...new Set(props.data.operators.map(o=>o.trait_type))])
const professions=computed(()=>[...new Set(pool.value.map(o=>o.profession))])
const related=computed(()=>props.data.builds.filter(b=>current.value?.build_ids.includes(b.id)))
const available=computed(()=>pool.value.filter(o=>{
  if (profession.value && o.profession!==profession.value) return false
  if (!assist.value) {
    if (tier.value && tier.value!==o.tier) return false
    if (trait.value && o.trait_type!==trait.value) return false
    if (hideBanned.value && planner.restricted.has(o.id)) return false
    const match=(id:number)=>o.covenant_ids?.includes(id)
    if (picked.value.length && !(all.value?picked.value.every(match):picked.value.some(match))) return false
  }
  const term=search.value.trim().toLowerCase()
  return !term || [o.name,o.profession,o.subprofession,o.faction,o.nation,o.trait_type,o.trait_description,
    o.trait_enhanced,...(o.covenant_ids??[]).map(id=>covenants.value.get(id)?.name)]
    .some(text=>text?.toLowerCase().includes(term))
}))
function bonds(o:Operator) {
  return (o.covenant_ids??[]).map(id=>covenants.value.get(id)!).filter(Boolean)
}
function reset() {
  search.value=''; profession.value=''; tier.value=0; trait.value=''; picked.value=[]; hideBanned.value=false; all.value=false
}
function limited(o:Operator) { return !assist.value && planner.restricted.has(o.id) }
watch([current, () => props.visible], ([op, shown]) => {
  if (shown && op) document.title = op.name + ' · ' + operatorBook.name
}, { immediate: true })
// 仅切换图鉴或干员类别时清空筛选。
let lastScope=base.value
watch(()=>props.path,path=>{
  if (!path) return
  if (!active.value || lastScope!==base.value) reset()
  lastScope=base.value
})
</script>

<template>
<template v-if="active">
  <template v-if="detail">
    <div class="return">
      <button @click="emit('back',base)"><ArrowLeft/>返回{{fromCovenant?'盟约详情':operatorBook.name}}</button>
      <a v-if="current?.source_url" :href="current.source_url" target="_blank" rel="noopener noreferrer">PRTS 资料<ArrowUpRight/></a>
    </div>
    <div v-if="!current" class="empty">未找到该干员，可能已停用或外援资格发生变化。</div>
    <div v-else class="profile">
      <section>
        <article class="identity">
          <img :src="'/assets/'+current.icon_path" alt="">
          <div>
            <div class="eyebrow">{{assist?'外援干员':roman[current.tier!]+' 阶干员'}} · {{current.profession}}</div>
            <h1>{{current.name}}</h1>
            <p v-if="current.subprofession">{{current.subprofession}}</p>
            <span class="blocked" v-if="limited(current)"><Ban/>本局已禁用</span>
          </div>
        </article>
        <article v-if="current.trait_description">
          <h2><Swords/>卫戍特质</h2>
          <div class="mechanic"><img :src="'/assets/'+current.trait_icon_path" alt="">{{current.trait_type}}</div>
          <div class="section-labels">
            <h3 class="effect-basic">普通效果</h3><p>{{current.trait_description}}</p>
            <h3 class="effect-advanced">精锐效果</h3><p>{{current.trait_enhanced || '暂无单独的精锐效果记录'}}</p>
          </div>
        </article>
        <article v-if="current.faction || current.nation">
          <h2><BookOpen/>干员资料</h2>
          <p v-if="current.nation">国家／地区　{{current.nation}}</p>
          <p v-if="current.faction">所属阵营　{{current.faction}}</p>
          <p v-if="assist">当前可作为外援选用，暂不参与局内 Ban 判定。</p>
        </article>
      </section>
      <section>
        <article v-if="bonds(current).length">
          <h2><Shield/>所属盟约</h2>
          <div v-for="c in bonds(current)" :key="c.id" class="bond">
            <div><img :src="'/assets/'+c.icon_path" alt=""><strong>{{c.name}}</strong>
              <small>{{c.type==='core'?'核心':'附加'}}盟约 · {{c.activation_count}} 人激活</small>
            </div>
            <p>{{c.description}}</p><p v-if="c.extra_description" class="muted">{{c.extra_description}}</p>
          </div>
        </article>
        <article>
          <h2><Layers/>关联玩法 <span class="badge">{{related.length}}</span></h2>
          <p v-if="!related.length" class="muted">暂无关联玩法</p>
          <RouterLink v-for="b in related" :key="b.id" class="related" :to="'/builds/'+b.id">
            {{b.name}}<ChevronRight/>
          </RouterLink>
        </article>
      </section>
    </div>
  </template>
  <template v-else>
    <div class="intro">
      <h1>{{operatorBook.name}}</h1>
      <div class="switch">
        <RouterLink v-for="(n,path) in operatorTabs" :key="path"
          :to="path" :aria-current="base===path?'page':undefined">
          {{n}} <small>{{path===operatorBook.path?data.operators.length:data.assists.length}}</small>
        </RouterLink>
      </div>
      <label class="lookup"><Search/><input type="search" v-model="search" aria-label="搜索干员"
        :placeholder="assist?'搜索名称、分支或阵营':'搜索干员、盟约或特质'"></label>
    </div>
    <div class="layout">
      <aside>
        <div class="line"><strong>筛选条件</strong><button class="reset" @click="reset"><RotateCcw/>重置</button></div>
        <div class="selects">
          <label class="picker" :class="{active:profession}">
            <select v-model="profession" aria-label="职业">
              <option value="">全部职业</option>
              <option v-for="p in professions" :key="p">{{p}}</option>
            </select>
          </label>
          <label v-if="!assist" class="picker" :class="{active:trait}">
            <select v-model="trait" aria-label="特质">
              <option value="">全部特质</option>
              <option v-for="t in traits" :key="t">{{t}}</option>
            </select>
          </label>
        </div>
        <template v-if="!assist">
          <label class="check"><input type="checkbox" v-model="hideBanned">隐藏本局被禁干员（{{planner.restricted.size}}）</label>
          <details :open="!compact">
            <summary>盟约筛选 <small v-if="picked.length">已选 {{picked.length}}</small></summary>
            <div class="switch">
              <button :aria-pressed="!all" @click="all=false">满足任一</button>
              <button :aria-pressed="all" @click="all=true">同时具备</button>
            </div>
            <template v-for="(label,type) in {core:'核心盟约',secondary:'附加盟约'}" :key="type">
              <h3>{{label}}<span class="rule"></span></h3>
              <div class="filters">
                <label v-for="c in data.covenants.filter(x=>x.type===type)" :key="c.id">
                  <input type="checkbox" :value="c.id" v-model="picked">
                  <img :src="'/assets/'+c.icon_path" alt="">{{c.name}}
                </label>
              </div>
            </template>
          </details>
        </template>
        <p v-else>仅列出当前可选外援。已启用的局内干员不会重复出现。</p>
      </aside>
      <section>
        <div class="line controls-row">
          <div v-if="!assist" class="tiers">
            <button v-for="n in [0,6,5,4,3,2,1]" :key="n" :aria-pressed="tier===n" @click="tier=n">{{n?roman[n]+' 阶':'全阶'}}</button>
          </div>
          <span class="count" aria-live="polite">{{available.length}} 名干员</span>
          <div v-if="!assist" class="switch">
            <button :aria-pressed="!elite" @click="elite=false">普通</button>
            <button :aria-pressed="elite" @click="elite=true">精锐</button>
          </div>
        </div>
        <div v-if="picked.length&&!assist" class="chosen">
          <button v-for="id in picked" :key="id" @click="picked=picked.filter(n=>n!==id)">{{covenants.get(id)?.name}}<X/></button>
        </div>
        <div v-if="!available.length" class="empty">没有符合条件的干员<button @click="reset">重置筛选</button></div>
        <div class="roster" :class="{assists:assist}">
          <RouterLink v-for="o in available" :key="base+o.id" :to="base+'/'+o.id" class="card"
            :class="{limited:limited(o)}">
            <div class="portrait">
              <img :src="'/assets/'+o.icon_path" loading="lazy" alt="">
              <b v-if="o.tier" class="tier-badge" :data-tier="o.tier" :aria-label="o.tier+'阶'">{{roman[o.tier]}}</b>
            </div>
            <div class="info">
              <div class="line"><strong>{{o.name}}</strong><em>{{o.profession}}</em></div>
              <span v-if="limited(o)" class="blocked"><Ban/>本局已禁用</span>
              <div v-if="!assist" class="bonds">
                <span v-for="c in bonds(o)" :key="c.id"><img :src="'/assets/'+c.icon_path" alt="">{{c.name}}</span>
              </div>
              <p v-else>{{o.subprofession}}<br>{{o.faction||o.nation}}</p>
            </div>
            <div v-if="!assist" class="effect">
              <span class="mechanic" :class="elite?'effect-advanced':'effect-basic'"><img :src="'/assets/'+o.trait_icon_path" alt="">{{o.trait_type}}<ChevronRight/></span>
              <p>{{elite ? o.trait_enhanced || '暂无单独的精锐效果记录' : o.trait_description}}</p>
            </div>
          </RouterLink>
        </div>
      </section>
    </div>
  </template>
</template>
</template>
