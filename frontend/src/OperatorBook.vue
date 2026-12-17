<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { ArrowLeft, ArrowUpRight, Ban, BookOpen, ChevronRight, Layers, RotateCcw, Search, Shield, Swords, X } from 'lucide-vue-next'
import { api, type Item } from '@ark/shared'

type Covenant = Item & { activation_count:number; description:string; extra_description:string|null }
type Operator = Item & {
  profession:string; subprofession:string|null; nation:string|null; faction:string|null
  tier?:number; trait_type?:string; trait_icon_path?:string
  trait_description?:string; trait_enhanced?:string; source_url?:string
  covenant_ids?:number[]; build_ids:number[]
}
type Directory = {
  operators:Operator[]; assists:Operator[]; covenants:Covenant[]
  builds:{id:number; name:string}[]
}
const props=defineProps<{path:string; restricted:Set<number>}>()
const emit=defineEmits<{visit:[path:string]; back:[path:string]}>()
const data=ref<Directory>()
const failed=ref(false)
const compact=window.innerWidth<=940
const search=ref(''), profession=ref(''), trait=ref(''), tier=ref(0)
const picked=ref<number[]>([]), all=ref(false), elite=ref(false), hideBanned=ref(false)
const roman=['','Ⅰ','Ⅱ','Ⅲ','Ⅳ','Ⅴ','Ⅵ']
const assist= computed(()=>props.path.startsWith('/operators/assist'))
const base=computed(()=>assist.value?'/operators/assist':'/operators')
const detail=computed(()=>props.path!==base.value)
const pool=computed(()=> (assist.value?data.value?.assists:data.value?.operators) ?? [])
const current=computed(()=>pool.value.find(o=>base.value+'/'+o.id===props.path))
const covenants=computed(()=>new Map(data.value?.covenants.map(c=>[c.id,c])))
const traits=computed(()=>[...new Set(data.value?.operators.map(o=>o.trait_type))])
const professions=computed(()=>[...new Set(pool.value.map(o=>o.profession))])
const related=computed(()=>data.value?.builds.filter(b=>current.value?.build_ids.includes(b.id)) ?? [])
const available=computed(()=>pool.value.filter(o=>{
  if (profession.value && o.profession!==profession.value) return false
  if (!assist.value) {
    if (tier.value && tier.value!==o.tier) return false
    if (trait.value && o.trait_type!==trait.value) return false
    if (hideBanned.value && props.restricted.has(o.id)) return false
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
function visit(event:MouseEvent,path:string) {
  if(event.metaKey||event.ctrlKey||event.shiftKey||event.altKey||event.button) return
  event.preventDefault()
  if (path!==props.path) emit('visit',path)
}
function limited(o:Operator) { return !assist.value && props.restricted.has(o.id) }
let loading=false
async function load() {
  if (loading || !props.path) return
  loading=true
  failed.value=false
  try {data.value=await api('operators')}
  catch {failed.value=true}
  finally {loading=false}
}
watch(current,op=>{if(op) document.title=op.name+' · 干员图鉴'})
let lastScope=base.value
watch(()=>props.path,(path,old)=>{
  if (!path) return
  if (lastScope!==base.value) reset()
  lastScope=base.value
  if (!old) load()
})
onMounted(()=>{load(); window.addEventListener('focus',load)})
onUnmounted(()=>window.removeEventListener('focus',load))
</script>

<template>
<main class="wrap book">
  <div v-if="failed" class="empty" role="alert">图鉴加载失败<button @click="load">重试</button></div>
  <div v-else-if="!data" class="empty" role="status">正在加载干员图鉴…</div>
  <template v-else-if="detail">
    <div class="return">
      <button @click="emit('back',base)"><ArrowLeft/>返回干员图鉴</button>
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
          <h3>普通效果</h3><p>{{current.trait_description}}</p>
          <h3 class="gold">精锐效果</h3><p>{{current.trait_enhanced || '暂无单独的精锐效果记录'}}</p>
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
          <a v-for="b in related" :key="b.id" class="related" :href="'/builds/'+b.id" @click="visit($event,'/builds/'+b.id)">
            {{b.name}}<ChevronRight/>
          </a>
        </article>
      </section>
    </div>
  </template>
  <template v-else>
    <div class="intro">
      <h1>干员图鉴</h1>
      <div class="switch">
        <a v-for="(n,path) in {'/operators':'局内干员','/operators/assist':'外援干员'}" :key="path"
          :href="path" :aria-current="base===path?'page':undefined" @click="visit($event,path)">
          {{n}} <small>{{path==='/operators'?data.operators.length:data.assists.length}}</small>
        </a>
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
          <label class="check"><input type="checkbox" v-model="hideBanned">隐藏本局被禁干员（{{restricted.size}}）</label>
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
          <a v-for="o in available" :key="base+o.id" :href="base+'/'+o.id" class="card"
            :class="{limited:limited(o)}" @click="visit($event,base+'/'+o.id)">
            <div class="portrait">
              <img :src="'/assets/'+o.icon_path" loading="lazy" alt="">
              <b v-if="o.tier">{{roman[o.tier]}}</b>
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
              <span class="mechanic" :class="{gold:elite}"><img :src="'/assets/'+o.trait_icon_path" alt="">{{o.trait_type}}<ChevronRight/></span>
              <p>{{elite ? o.trait_enhanced || '暂无单独的精锐效果记录' : o.trait_description}}</p>
            </div>
          </a>
        </div>
      </section>
    </div>
  </template>
</main>
</template>

<style scoped>
main.book { display:block; height:auto; padding-top:26px; overflow-wrap:anywhere }
.intro,.line,.lookup,.switch,.selects,.tiers,.filters label,.bonds,.bonds span,.mechanic,.blocked,.chosen,.return,.identity,.bond>div,.check {
  display:flex; align-items:center; gap:var(--space-2);
}
h1 { margin:0; font-size:var(--font-size-page); line-height:1.35; letter-spacing:.04em }
.intro { gap:var(--space-6); margin-bottom:var(--space-6); flex-wrap:wrap }
.lookup,.switch { background:var(--color-bg-control); border:1px solid var(--color-border); border-radius:var(--radius-md); padding:3px; gap:3px }
.lookup { height:var(--control-height); padding:0 var(--space-3); border-color:var(--color-border-control); color:var(--color-text-muted); width:300px; margin-left:auto; gap:10px }
.lookup:focus-within { border-color:var(--color-primary) }
.lookup input { outline:none; color:var(--color-text-primary) }
.switch>* { padding:6px var(--space-3); font-size:var(--font-size-small); border-radius:var(--radius-sm); color:var(--color-text-secondary); flex:1; white-space:nowrap }
.switch small { font:var(--font-size-caption) monospace }
.switch [aria-pressed=true],.switch [aria-current],.tiers [aria-pressed=true] { background:var(--color-primary-bg); color:var(--color-primary) }
.layout { display:grid; grid-template-columns:260px minmax(0,1fr); gap:22px; align-items:start }
aside,.card { background:var(--color-bg-card); border:1px solid var(--color-border); border-radius:var(--radius-lg); padding:var(--space-4) }
aside { position:sticky; top:12px; max-height:calc(100dvh - 24px); overflow-y:auto; scrollbar-width:thin; scrollbar-color:var(--color-scrollbar) transparent }
.selects { margin:var(--space-4) 0 }
.picker { flex:1; min-width:0 }
.picker select { width:100%; font-size:var(--font-size-small) }
.picker.active select { background-color:var(--color-primary-bg); border-color:var(--color-primary-border); color:var(--color-primary) }
.check { cursor:pointer; font-size:var(--font-size-small); color:var(--color-text-secondary) }
.check input { flex:none; margin:0 }
details { margin-top:18px; border-top:1px solid var(--color-border); padding-top:14px }
summary { cursor:pointer; font-weight:600 }
summary small { color:var(--color-primary); margin-left:6px }
details .switch { margin-top:var(--space-3) }
h3 { margin:18px 0 10px }
.filters { display:grid; grid-template-columns:repeat(auto-fit,minmax(102px,1fr)); gap:5px }
.filters label { position:relative; cursor:pointer; font-size:var(--font-size-small); gap:5px; border-radius:var(--radius-sm); padding:6px; background:var(--color-bg-raised); border:1px solid transparent }
.filters input { position:absolute; width:1px; height:1px; opacity:0 }
.filters img,.bonds img,.mechanic img { width:20px; height:20px; object-fit:contain }
.filters label:hover,.filters label:focus-within { border-color:var(--color-border-hover) }
.filters label:has(:checked),.chosen button { color:var(--color-primary); border-color:var(--color-primary-border); background:var(--color-primary-bg) }
.layout section { gap:14px }
.controls-row,.chosen,.tiers,.bonds,.return { flex-wrap:wrap }
.controls-row { min-height:42px; gap:14px }
.tiers { gap:var(--space-1) }
.tiers button,.chosen button { padding:7px 11px; border-radius:var(--radius-sm); font-size:var(--font-size-small) }
.tiers button:hover { background:var(--color-primary-bg) }
.count { margin-left:auto; color:var(--color-text-muted); font-size:var(--font-size-small) }
.chosen button { padding:var(--space-1) 9px }
.roster { display:grid; grid-template-columns:repeat(auto-fill,minmax(min(100%,295px),1fr)); gap:14px }
.roster.assists { grid-template-columns:repeat(auto-fill,minmax(min(100%,225px),1fr)) }
.card { display:grid; grid-template-columns:78px minmax(0,1fr); grid-template-rows:auto 1fr; align-items:start; gap:13px; color:inherit }
.card:hover,.card:focus-visible { background:var(--color-bg-hover); border-color:var(--color-border-hover) }
.portrait { position:relative; border-radius:var(--radius-sm); background:var(--color-bg-portrait); overflow:hidden }
.portrait img { display:block; width:100%; aspect-ratio:1 }
.portrait b { position:absolute; left:0; bottom:0; min-width:26px; text-align:center; border-radius:0 var(--radius-xs) 0 0; color:var(--color-primary); background:var(--color-primary-subtle); font:600 var(--font-size-small)/1.6 serif }
.line strong { font-size:var(--font-size-subtitle) }
.info { align-self:center }
em { font-size:var(--font-size-caption); font-style:normal; margin-left:auto; color:var(--color-text-muted); white-space:nowrap }
.bonds { margin-top:9px; gap:var(--space-1) 10px }
.bonds span { gap:var(--space-1); color:var(--color-text-secondary); font-size:var(--font-size-caption) }
.bonds img { width:17px; height:17px }
.effect { grid-column:1/-1; border-top:1px solid var(--color-border); padding-top:11px }
.mechanic,.eyebrow { color:var(--color-primary); font-size:var(--font-size-small); font-weight:600 }
.mechanic svg { margin-left:auto }
.card p { font-size:var(--font-size-small); line-height:1.7; color:var(--color-text-secondary); display:-webkit-box; -webkit-box-orient:vertical; -webkit-line-clamp:3; overflow:hidden }
.assists .card { grid-template-rows:auto; grid-template-columns:64px 1fr; padding:var(--space-3) }
.assists .info p { margin:2px 0 0; font-size:var(--font-size-caption) }
.blocked { color:var(--color-danger); font-size:var(--font-size-caption); margin-top:var(--space-1) }
.limited .portrait img { filter:grayscale(1) }
.return,.related { justify-content:space-between }
.return { margin-bottom:22px; color:var(--color-text-muted) }
.return button,.related:hover,.empty button { color:var(--color-primary) }
.profile { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.3fr); gap:var(--space-5) }
.identity { gap:var(--space-6); background:linear-gradient(115deg,var(--color-primary-bg),var(--color-bg-card) 80%) }
.identity>img { width:35%; max-width:156px; border-radius:var(--radius-md); background:var(--color-bg-portrait) }
.identity h1 { margin:var(--space-2) 0 0 }
.profile p { color:var(--color-text-secondary); line-height:1.9; font-size:var(--font-size-reading) }
.profile .muted { color:var(--color-text-muted); font-size:var(--font-size-small) }
.profile h2 { margin-bottom:var(--space-4) }
.profile h3 { margin-bottom:var(--space-1); font-size:var(--font-size-body); font-weight:600 }
.profile .mechanic { font-size:var(--font-size-reading) }
.gold { color:var(--color-warning) }
.bond+.bond,.related { margin-top:var(--space-4); padding-top:var(--space-4); border-top:1px solid var(--color-border) }
.bond img { width:30px; height:30px }
.bond strong { font-size:var(--font-size-subtitle) }
.bond small { margin-left:auto; color:var(--color-text-muted) }
@media(max-width:940px){
  .layout { grid-template-columns:1fr; gap:14px }
  aside { position:static; max-height:none }
  .filters { grid-template-columns:repeat(auto-fill,minmax(110px,1fr)) }
  .intro { gap:var(--space-3); margin-bottom:14px }
  .profile { grid-template-columns:1fr }
}
@media(max-width:760px){
  main.book { padding-top:18px }
  .intro h1 { font-size:var(--font-size-title-sm) }
  .intro .switch { margin-left:auto }
  .switch>* { padding:6px; gap:var(--space-1) }
  .lookup,.tiers { width:100% }
  .tiers button { flex:1; padding:7px 0; white-space:nowrap }
  .count { margin:0 auto 0 0 }
  .controls-row { gap:var(--space-2) }
  .identity { gap:14px }
  .identity h1 { font-size:var(--font-size-title) }
  .filters { grid-template-columns:repeat(auto-fit,minmax(94px,1fr)) }
  .filters label { padding:6px 3px; font-size:var(--font-size-caption) }
  .card { grid-template-columns:70px 1fr }
}
</style>
