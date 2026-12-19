<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { Plus, Search, SlidersHorizontal, RotateCcw, X, ArrowUpRight, Pencil, ChevronLeft, ChevronRight, Download } from 'lucide-vue-next'
import type { Item } from '@ark/shared'
import BuildTransfer from './BuildTransfer.vue'
import OptionPicker from './OptionPicker.vue'
import AssistPicker from './AssistPicker.vue'

type Entry = Item & { is_enabled: number; profession: string; sort_order?: number }
type Stage = { operators: number[]; assist_operators: number[] }
type Build = {
  id: number; name: string; description: string | null; source_platform: string | null; source_url: string | null
  required_covenants: number[]; recommended_covenants: number[]; required_operators: number[]
  assist_operators: number[]; recommended_strategies: number[]; recommended_equipment: number[]
  covenant_targets: unknown[]; stages: Stage[]; is_enabled: number; updated_at: string
}
const props = defineProps<{ db: Record<string, any>; playerUrl: string; busy: boolean }>()
const emit = defineEmits<{
  imported: [message:string]
  edit: [row?: Build]
  status: [ids: number[], enabled: boolean, done: () => void]
}>()
const builds = computed<Build[]>(() => props.db.builds)
const columns = [
  {key:'covenants', label:'必需盟约', field:'required_covenants'},
  {key:'operators', label:'核心干员', field:'required_operators'},
  {key:'assist_operators', label:'外援', field:'assist_operators'},
  {key:'strategies', label:'推荐策略', field:'recommended_strategies'},
] as const
const categories = [
  {key:'operators', label:'必需干员'},
  {key:'strategies', label:'推荐策略'}, {key:'equipment', label:'推荐装备'}
] as const
const entries = (key: string): Entry[] => props.db[key]
const catalog = computed(() => {
  const make = (key: string) => new Map(entries(key).map(x => [x.id,x]))
  return { covenants:make('covenants'), operators:make('operators'), strategies:make('strategies'),
    assist_operators:make('assist_operators'), equipment:make('equipment') }
})
const core = computed(() => entries('covenants').filter(x=>x.type==='core').sort((a,b)=>(a.sort_order??0)-(b.sort_order??0)))
const secondary = computed(() => entries('covenants').filter(x=>x.type==='secondary'))
const selectedSecondary = computed({
  get: () => filters.covenants.filter(id => catalog.value.covenants.get(id)?.type === 'secondary'),
  set: (ids: number[]) => {
    const primary = filters.covenants.filter(id => catalog.value.covenants.get(id)?.type === 'core')
    filters.covenants = [...primary, ...ids]
  }
})
const sources = computed(() => [...new Set(builds.value.map(b=>b.source_platform).filter((s): s is string=>!!s))])
const enabled = computed(() => builds.value.filter(b=>b.is_enabled).length)
const statusTabs = computed(()=>[
  {key:'all',label:'全部玩法',count:builds.value.length},
  {key:'1',label:'已启用',count:enabled.value},
  {key:'0',label:'已停用',count:builds.value.length-enabled.value},
])
const missing = computed(() => builds.value.filter(b=>!b.stages.length).length)
const fields = {
  description:'缺少描述', stages:'缺少阶段', covenant_targets:'缺少目标人数',
  recommended_strategies:'缺少推荐策略', recommended_equipment:'缺少推荐装备', source_url:'缺少攻略链接',
  invalid:'干员或外援失效'
} as const
function defaults() {
  return { query:'', status:'all', source:'', assists:'', gaps:[] as (keyof typeof fields)[],
    all:false, recommended:false, covenants:[] as number[], operators:[] as number[],
    strategies:[] as number[], equipment:[] as number[], assist_operators:[] as number[] }
}
const filters = reactive(defaults())
const advanced = ref(false)
const sort = ref('id')
const page = ref(1)
const size = ref(20)
const selected = ref<number[]>([])
const viewport = ref<HTMLDivElement>()
const chips = computed(() => {
  const tags = []
  for (const key of Object.keys(catalog.value) as (keyof typeof catalog.value)[]) {
    for (const id of filters[key]) tags.push({key,id,name:catalog.value[key].get(id)?.name ?? '#'+id})
  }
  return tags
})
function toggle<T>(items: T[], id:T) {
  const index = items.indexOf(id)
  if (index<0) items.push(id)
  else items.splice(index,1)
}
function reset() {
  Object.assign(filters,defaults())
  sort.value='id'
}
const indexed = computed(() => {
  const maps = catalog.value
  return builds.value.map(b=>{
    const operators = new Set([...b.required_operators,...b.stages.flatMap(s=>s.operators)])
    const assists = new Set([...b.assist_operators,...b.stages.flatMap(s=>s.assist_operators)])
    const invalid = [...operators].some(id=>!maps.operators.get(id)?.is_enabled) ||
      [...assists].some(id=>!maps.assist_operators.has(id))
    const terms = [b.name]
    const add = (key:keyof typeof maps, ids:Iterable<number>) => {
      for (const id of ids) {
        const row = maps[key].get(id)
        if (row) terms.push(row.name)
      }
    }
    add('operators',operators)
    add('assist_operators',assists)
    add('covenants',[...b.required_covenants,...b.recommended_covenants])
    add('equipment',b.recommended_equipment)
    add('strategies',b.recommended_strategies)
    return {b,assists,invalid,terms:terms.join(' ').toLowerCase()}
  })
})
function matches(ids:number[], values:number[]) {
  return !ids.length || (filters.all ? ids.every(id=>values.includes(id)) : ids.some(id=>values.includes(id)))
}
const results = computed(() => {
  const f=filters, query=f.query.trim().toLowerCase()
  const rows=indexed.value.filter(({b,terms,assists,invalid})=>{
    if (query && (/^#?\d+$/.test(query) ? b.id!==Number(query.replace('#','')) : !terms.includes(query))) return false
    if (f.status!=='all' && b.is_enabled!==Number(f.status)) return false
    if (f.source && (f.source==='-' ? b.source_platform : b.source_platform!==f.source)) return false
    if (f.assists && Boolean(assists.size)!==(f.assists==='yes')) return false
    if (!f.gaps.every(k=>k==='invalid' ? invalid : !b[k]?.length)) return false
    return matches(f.covenants,f.recommended ? [...b.required_covenants,...b.recommended_covenants] : b.required_covenants)
      && matches(f.operators,b.required_operators) && matches(f.assist_operators,[...assists])
      && matches(f.strategies,b.recommended_strategies) && matches(f.equipment,b.recommended_equipment)
  })
  return rows.sort((left,right)=>{
    const a=left.b, b=right.b
    switch(sort.value) {
      case 'new': return b.id-a.id
      case 'latest': return b.updated_at.localeCompare(a.updated_at) || a.id-b.id
      case 'oldest': return a.updated_at.localeCompare(b.updated_at) || a.id-b.id
      case 'name': return a.name.localeCompare(b.name,'zh-CN')
      case 'stages': return b.stages.length-a.stages.length || a.id-b.id
      default: return a.id-b.id
    }
  })
})
const pages=computed(()=>Math.max(1,Math.ceil(results.value.length/size.value)))
const windowPages=computed(()=>{
  const start=Math.max(1,Math.min(page.value-2,pages.value-4))
  return Array.from({length:Math.min(5,pages.value)},(_,i)=>start+i)
})
const visible=computed(()=>results.value.slice((page.value-1)*size.value,page.value*size.value))
const checked=computed(()=>visible.value.filter(({b})=>selected.value.includes(b.id)).length)
const selection=computed(()=>results.value.filter(({b})=>selected.value.includes(b.id)).map(x=>x.b))
function checkPage() {
  const ids=new Set(visible.value.map(({b})=>b.id))
  selected.value=checked.value===ids.size ? selected.value.filter(id=>!ids.has(id)) : [...new Set([...selected.value,...ids])]
}
function changeStatus(rows:Build[], enabled:boolean) {
  const ids=rows.filter(b=>!!b.is_enabled!==enabled).map(b=>b.id)
  if (!ids.length) return
  const target=rows.length===1 ? '「'+rows[0].name+'」' : ids.length+' 条玩法'
  if (confirm('确认'+(enabled?'启用':'停用')+target+'？保存后立即生效。')) {
    emit('status',ids,enabled,()=>{ selected.value=[] })
  }
}
const transfer=ref<InstanceType<typeof BuildTransfer>>()
function imported(message:string) {
  selected.value=[]
  emit('imported',message)
}
function scrollTop() { if(viewport.value) viewport.value.scrollTop=0 }
watch(filters,()=>{ selected.value=[]; page.value=1; scrollTop() })
watch([size,sort],()=>{ page.value=1; scrollTop() })
watch(page,scrollTop)
watch(pages,n=>{page.value=Math.min(n,page.value)})
watch(builds,()=>{selected.value=selection.value.map(b=>b.id)})
</script>

<template>
<div class="manager">
  <div class="top"><h2>玩法管理</h2>
    <BuildTransfer ref="transfer" :busy="busy" :total="builds.length" :filtered="results.map(r=>r.b.id)"
      :selected="selection.map(b=>b.id)" @imported="imported"/>
    <button class="primary" @click="emit('edit')"><Plus/>新增玩法</button></div>
  <div class="quick">
    <button v-for="t in statusTabs" :key="t.key" :aria-pressed="filters.status===t.key" @click="filters.status=t.key">
      {{ t.label }} <span>{{ t.count }}</span>
    </button>
    <button title="在当前条件下筛选缺少阶段的玩法" :aria-pressed="filters.gaps.includes('stages')" @click="toggle(filters.gaps,'stages')">缺少阶段 <span>{{ missing }}</span></button>
  </div>
  <div class="filters">
    <div class="line">
      <label class="find"><Search/><input type="search" aria-label="搜索玩法" v-model="filters.query" placeholder="搜索 ID、玩法、盟约、干员等" title="可搜索 ID、玩法、盟约、干员、外援、策略或装备"></label>
      <select aria-label="攻略来源" v-model="filters.source">
        <option value="">全部来源</option><option v-for="s in sources" :key="s">{{s}}</option><option value="-">未填写来源</option>
      </select>
      <button :aria-expanded="advanced" :class="{active:advanced}" @click="advanced=!advanced"><SlidersHorizontal/>高级筛选</button>
      <button class="plain" @click="reset"><RotateCcw/>重置</button>
    </div>
    <div class="line scope">
      <strong>核心盟约</strong>
      <label><input type="checkbox" v-model="filters.recommended">包含推荐盟约</label>
      <select v-model="filters.all" aria-label="同类多选匹配方式" title="同类条件匹配方式">
        <option :value="false">满足任一</option><option :value="true">同时满足</option>
      </select>
    </div>
    <div class="core">
      <button v-for="c in core" :key="c.id" :aria-pressed="filters.covenants.includes(c.id)" @click="toggle(filters.covenants,c.id)">
        <img :src="'/assets/'+c.icon_path" alt="">{{ c.name }}
      </button>
    </div>
    <div v-if="advanced" class="advanced">
      <div class="line">
        <strong>资料检查</strong>
        <label v-for="(title,key) in fields" :key="key"><input v-model="filters.gaps" type="checkbox" :value="key">{{ title }}</label>
        <select v-model="filters.assists" aria-label="外援配置"><option value="">不限外援</option><option value="yes">有外援</option><option value="no">无外援</option></select>
      </div>
      <div class="advanced-picks">
        <OptionPicker v-model="selectedSecondary" kind="covenants" :items="secondary"
          label="附加盟约" :exclude="[]" hint="" />
        <OptionPicker v-for="c in categories" :key="c.key" v-model="filters[c.key]" :kind="c.key"
          :items="entries(c.key)" :label="c.label" :exclude="[]" hint=""/>
        <AssistPicker v-model="filters.assist_operators" :items="db.assist_operators" :catalog="db.operator_catalog"/>
      </div>
    </div>
    <div class="line tags" v-if="chips.length || filters.gaps.length || filters.assists">
      <button v-for="t in chips" :key="t.key+t.id" @click="toggle(filters[t.key],t.id)">{{t.name}}<X/></button>
      <button v-for="g in filters.gaps" :key="g" @click="toggle(filters.gaps,g)">{{fields[g]}}<X/></button>
      <button v-if="filters.assists" @click="filters.assists=''">{{filters.assists==='yes'?'有外援':'无外援'}}<X/></button>
    </div>
  </div>
  <div class="line tools">
    <strong aria-live="polite">{{results.length}} 条结果</strong>
    <template v-if="selection.length">
      <span>已选 {{selection.length}} 条</span>
      <button v-if="selection.length<results.length" class="plain" @click="selected=results.map(r=>r.b.id)">选中全部结果</button>
      <button :disabled="busy||!selection.some(b=>!b.is_enabled)" @click="changeStatus(selection,true)">批量启用</button>
      <button class="danger" :disabled="busy||!selection.some(b=>b.is_enabled)" @click="changeStatus(selection,false)">批量停用</button>
      <button @click="transfer?.exportSelected()"><Download/>导出选中</button>
      <button class="plain" @click="selected=[]">取消选择</button>
    </template>
    <select aria-label="排序方式" v-model="sort">
      <option value="id">ID 升序</option><option value="new">ID 降序</option><option value="latest">最近修改</option>
      <option value="oldest">最久未修改</option><option value="stages">阶段最多</option><option value="name">玩法名称</option>
    </select>
  </div>
  <div class="viewport" ref="viewport">
    <table>
      <thead><tr>
        <th><input type="checkbox" aria-label="全选本页" :disabled="!visible.length" :checked="!!visible.length&&checked===visible.length"
          :indeterminate="checked>0&&checked<visible.length" @change="checkPage"></th>
        <th>ID</th><th>玩法名称</th><th v-for="c in columns" :key="c.key">{{c.label}}</th><th>阶段</th><th>状态</th><th>操作</th>
      </tr></thead>
      <tbody>
        <tr v-for="{b,invalid} in visible" :key="b.id" :class="{off:!b.is_enabled,chosen:selected.includes(b.id)}">
          <td><input type="checkbox" :aria-label="'选择 '+b.name" :value="b.id" v-model="selected"></td>
          <td class="id">{{b.id}}</td>
          <td class="title"><button @click="emit('edit',b)">{{b.name}}</button>
            <span>{{b.source_platform||'未填写来源'}} · {{b.updated_at.slice(0,10)}} 更新</span>
            <small v-if="invalid" class="warn">干员或外援失效</small>
          </td>
          <td v-for="c in columns" :key="c.key">
            <div class="icons" :class="c.key">
              <template v-for="id in b[c.field].slice(0,4)" :key="id">
                <img v-if="catalog[c.key].has(id)" class="tier-avatar"
                  :data-tier="c.key==='operators'?catalog.operators.get(id)?.tier:undefined" :src="'/assets/'+catalog[c.key].get(id)?.icon_path"
                  :alt="catalog[c.key].get(id)?.name" :title="catalog[c.key].get(id)?.name">
                <span v-else class="warn" title="已失效">!</span>
              </template>
              <small v-if="b[c.field].length>4" :title="b[c.field].slice(4).map(id=>catalog[c.key].get(id)?.name).join('、')">+{{b[c.field].length-4}}</small>
              <span v-if="!b[c.field].length">—</span>
            </div>
          </td>
          <td><span :class="{warn:!b.stages.length}">{{b.stages.length||'暂无'}}</span></td>
          <td><button class="state" :class="{on:b.is_enabled}" :disabled="busy" :title="b.is_enabled?'点击停用':'点击启用'" @click="changeStatus([b],!b.is_enabled)">{{b.is_enabled?'已启用':'已停用'}}</button></td>
          <td><div class="actions">
            <a v-if="b.is_enabled" :href="playerUrl+'builds/'+b.id" target="_blank" rel="noopener" title="预览" :aria-label="'预览 '+b.name"><ArrowUpRight/></a>
            <button title="编辑" :aria-label="'编辑 '+b.name" @click="emit('edit',b)"><Pencil/></button>
          </div></td>
        </tr>
      </tbody>
    </table>
    <div v-if="!visible.length" class="empty"><p>没有符合条件的玩法</p><button @click="reset">重置筛选</button></div>
  </div>
  <div class="line footer">
    <select aria-label="每页条数" v-model="size"><option v-for="n in [10,20,50,100]" :key="n" :value="n">每页 {{n}} 条</option></select>
    <span>{{page}} / {{pages}}</span>
    <button aria-label="上一页" :disabled="page===1" @click="page--"><ChevronLeft/></button>
    <button v-for="n in windowPages" :key="n" :aria-current="page===n?'page':undefined" @click="page=n">{{n}}</button>
    <button aria-label="下一页" :disabled="page===pages" @click="page++"><ChevronRight/></button>
  </div>
</div>
</template>

<style scoped>
.manager { font-variant-numeric:tabular-nums }
.top,.line,.quick,.find,.scope label,.advanced label,.icons,.actions { display:flex; align-items:center; gap:var(--space-2) }
.line { flex-wrap:wrap }
.top { flex-wrap:wrap; margin:var(--space-5) 0 var(--space-3) }
.top h2 { font-size:var(--font-size-title) }
.quick { gap:var(--space-6); overflow-x:auto }
.quick button { flex:none; background:none; border:none; border-bottom:2px solid transparent; border-radius:0; color:var(--color-text-secondary); padding:10px 0 }
.quick button[aria-pressed=true] { color:var(--color-primary); border-color:currentColor }
.quick span { font-size:var(--font-size-caption); color:inherit; font-weight:600 }
.filters { background:var(--color-bg-card); border:1px solid var(--color-border); border-radius:0 var(--radius-lg) var(--radius-lg) var(--radius-lg); padding:var(--space-4) }
.manager :is(input,select,button):focus-visible,.actions a:focus-visible { outline:2px solid var(--color-primary); outline-offset:-2px }
.manager select { font-size:var(--font-size-small); height:36px; padding-block:6px }
.filters button,.tools button,.footer button { font-size:var(--font-size-small); padding:7px var(--space-3); gap:6px }
.filters > .line:first-child > :is(.find,select,button) { height:var(--control-height) }
.find { min-width:0; background:var(--color-bg-control); border:1px solid var(--color-border-control); border-radius:var(--radius-sm); flex:1 1 320px; padding:0 var(--space-3); color:var(--color-text-muted) }
.find:focus-within { border-color:var(--color-primary) }
.find input { width:100%; background:none; border:0; padding:0; color:var(--color-text-primary) }
.manager .find input:focus-visible { outline:none }
.find svg { flex:none }
.find input::placeholder { color:var(--color-text-muted) }
.manager button.plain { background:transparent; border-color:transparent; color:var(--color-text-muted) }
.manager button.plain:hover { color:var(--color-primary) }
.scope,.advanced { font-size:var(--font-size-small); gap:var(--space-4); margin-top:14px }
.scope label,.advanced label { color:var(--color-text-secondary); cursor:pointer; gap:5px }
.manager input[type=checkbox] { width:15px; height:15px; cursor:pointer; margin:0 }
.scope select { margin-left:auto; padding-block:3px; height:30px; border:0; background-color:var(--color-bg-card); color:var(--color-text-secondary) }
.core { display:grid; grid-template-columns:repeat(10,minmax(0,1fr)); gap:6px; margin-top:var(--space-2) }
.core button { padding:var(--space-2) 2px; gap:5px }
.core img { width:23px; height:23px }
.core button[aria-pressed=true],.filters button.active,.footer button[aria-current],.tags button { color:var(--color-primary); background:var(--color-primary-bg); border-color:var(--color-primary-border) }
.advanced { border-top:1px solid var(--color-border); padding-top:var(--space-3) }
.advanced .line { gap:10px 18px }
.advanced-picks { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr)); align-items:start; gap:var(--space-2); margin-top:var(--space-3) }
.advanced-picks :deep(details[open]) { grid-column:1/-1 }
.advanced-picks :deep(details) { min-width:0; overflow-wrap:anywhere }
.tags { margin-top:var(--space-3) }
.tags button { font-size:var(--font-size-caption); padding:3px var(--space-2); border-color:transparent }
.tags svg { width:13px }
.tools { margin:var(--space-4) 0 10px; font-size:var(--font-size-small) }
.tools strong { font-size:var(--font-size-reading) }
.tools select { margin-left:auto }
.tools button { padding:6px 9px }
.tools span { color:var(--color-primary) }
.viewport { border:1px solid var(--color-border); border-top:2px solid var(--color-primary-border); border-radius:var(--radius-md); overflow:auto; max-height:68dvh; scrollbar-width:thin; scrollbar-color:var(--color-scrollbar) var(--color-bg-card) }
table { width:100%; min-width:1060px; border-spacing:0; font-size:var(--font-size-small); text-align:left; background:var(--color-bg-card) }
th,td { padding:var(--space-3) 10px; border-bottom:1px solid var(--color-border); white-space:nowrap }
th { background:var(--color-bg-raised); position:sticky; top:0; z-index:2; font-weight:500; color:var(--color-text-secondary) }
th:first-child,td:first-child { width:40px; padding-left:var(--space-4) }
td:first-child input,th input { vertical-align:middle }
tbody tr:last-child td { border-bottom:none }
td { background:inherit }
tr { background:var(--color-bg-card) }
tbody tr:hover { background:var(--color-bg-hover) }
tr.chosen { background:var(--color-primary-bg) }
tr.chosen td:first-child { box-shadow:inset 3px 0 var(--color-primary) }
tr.off td:not(:first-child,:last-child,:has(.state)) { opacity:.75 }
.id { font:var(--font-size-caption) var(--font-mono); color:var(--color-text-muted) }
.title { white-space:normal; min-width:175px; max-width:330px; width:29% }
.title button { border:0; padding:0; background:none; white-space:normal; text-align:left; font-weight:600; overflow-wrap:anywhere; font-size:var(--font-size-body); line-height:1.5; justify-content:start }
.title span { display:block; font-size:var(--font-size-micro); margin-top:3px; color:var(--color-text-muted) }
.icons { gap:3px }
.icons.operators { gap:calc(var(--avatar-tier-border-width) * 2 + 2px) }
.icons img { width:29px; height:29px }
.icons img:not([data-tier]) { border-radius:var(--radius-sm); background:var(--color-bg-portrait) }
.icons.covenants img { width:24px; height:24px; background:transparent }
.icons.assist_operators img { border:1px solid var(--color-warning) }
.icons small { color:var(--color-text-secondary) }
.warn { color:var(--color-warning) }
.state { border:none; background:none; padding:5px 0; gap:6px; color:var(--color-text-secondary) }
.state::before { content:''; border-radius:50%; width:6px; height:6px; background:currentColor }
.state.on { color:var(--color-positive) }
.state:not(.on) { color:var(--color-danger) }
.state:hover { text-decoration:underline }
.actions { gap:var(--space-1); justify-content:center }
.actions button,.actions a { justify-content:center; color:var(--color-text-secondary); width:32px; height:32px; padding:0; border:1px solid transparent; background:none; border-radius:var(--radius-sm) }
.actions :is(a,button):hover { color:var(--color-primary); border-color:var(--color-primary-border); background:var(--color-primary-bg) }
td:last-child,th:last-child { position:sticky; right:0; text-align:center; border-left:1px solid var(--color-border) }
td:last-child { z-index:1 }
.footer { margin:14px 0; justify-content:flex-end; font-size:var(--font-size-small) }
.footer select { margin-right:auto }
.footer span { margin-right:var(--space-2) }
.footer button { width:34px; height:34px; padding:0 }
.empty button { margin:auto }
@media(max-width:1120px) {
  .core { grid-template-columns:repeat(5,minmax(0,1fr)) }
}
@media(max-width:680px) {
  .top h2 { width:100% }
  .top > button { flex:1; gap:var(--space-1); font-size:var(--font-size-caption); padding:var(--space-2) 0 }
  .quick { gap:var(--space-2); justify-content:space-between; font-size:var(--font-size-caption) }
  .quick button { gap:var(--space-1) }
  .filters { padding:10px }
  .filters > .line:first-child select { flex:1 }
  .filters > .line:first-child button { flex:none }
  .find { flex-basis:100% }
  .core button { flex-direction:column; font-size:var(--font-size-micro) }
  .scope { gap:7px; font-size:var(--font-size-caption) }
  .filters .line>button { font-size:var(--font-size-caption); padding:6px }
  .footer { gap:var(--space-1) }
  .footer span { display:none }
  .footer button { width:28px }
  .filters select,.footer select { font-size:var(--font-size-caption); padding-left:6px; height:32px }
  .advanced-picks { grid-template-columns:1fr }
  .title { min-width:165px; width:165px }
  th,td { padding:9px 6px }
  td:last-child,th:last-child { position:sticky; right:0 }
  .actions { flex-direction:column; gap:0 }
  .actions a,.actions button { width:28px; height:28px }
}
</style>
