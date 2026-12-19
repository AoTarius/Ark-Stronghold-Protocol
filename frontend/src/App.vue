<script setup lang="ts">
import CatalogPage from './features/catalog/CatalogPage.vue'
import { books, matchBook } from './features/catalog/routes'
import ReleaseNotes from './components/ReleaseNotes.vue'
import BuildDetail from './BuildDetail.vue'
import {computed, nextTick, onUnmounted, onMounted, reactive, ref, watch} from 'vue'
import {api, type Item} from '@ark/shared'
import {Ban, RotateCcw, CircleHelp, Settings2, X, ThumbsUp, ThumbsDown, Search, Crosshair, Users, ArrowUpRight, Check, ChevronDown, ChevronRight, SlidersHorizontal} from 'lucide-vue-next'
import './style.css'

type Pact = Item & {count?:number}
interface Build {
  id:number;name:string;updated_at:string;description:string;notes:string;source_url:string;source_platform:string
  recommended_covenants:(Pact & {is_banned:boolean})[]
  required_covenants:Pact[]; required_operators:Item[]; assist_operators:Item[]; recommended_strategies:Item[]
}
interface Result {groups:{covenant:Item;operators:Item[]}[]; banned_count:number;builds:Build[]}
const covenants=ref<Item[]>([]), strategies=ref<Item[]>([])
const core=computed(()=>covenants.value.filter(c=>c.type==='core'))
const bans=ref<number[]>([])
const prefs=reactive({covenants:{yes:[] as number[],no:[] as number[]},strategies:{yes:[] as number[],no:[] as number[]}})
const tab=ref<'covenants'|'strategies'>('covenants'), mode=ref<'yes'|'no'>('yes')
const search=ref(''), help=ref<HTMLDialogElement>(), error=ref(''), ready=ref(false), busy=ref(false)
const routeId = () => location.pathname.match(/^\/builds\/(\d+)\/?$/)?.[1]
const detailId = ref(routeId())
const bookPath = ref('')
const visitedBook = ref(false)
const historyFromBook = ref(false)
const plannerVisible = computed(()=>!bookPath.value && !detailId.value)
const restricted = computed(()=>new Set(result.value.groups.flatMap(g=>g.operators.map(o=>o.id))))
let plannerState = history.state?.planner
function openTab(event: MouseEvent, path: string) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return
  event.preventDefault()
  if (location.pathname === path) return
  if (plannerVisible.value) savePlanner()
  history.pushState({planner:plannerState, bans:[...bans.value]}, '', path)
  navigate()
}
function visitBook(path: string) {
  history.replaceState({...history.state, scroll:window.scrollY}, '')
  history.pushState({planner:plannerState, fromBook:true, fromCovenant:bookPath.value.startsWith('/covenants/'), bans:[...bans.value]}, '', path)
  navigate()
}
function leaveBook(path: string) {
  if (history.state?.fromBook) history.back()
  else {
    history.replaceState({...history.state, scroll:0}, '', path)
    navigate()
  }
}
const list = ref<HTMLElement>()
const showBans = ref(false)
const expanded = ref(false)
const sort = ref('recommended')
const buildSearch = ref('')
const pageTitle = document.title
function savePlanner(id?: number) {
  const planner = { id, y: window.scrollY, showBans: showBans.value, expanded: expanded.value, sort: sort.value, buildSearch: buildSearch.value,
    bans: bans.value, prefs, tab: tab.value, mode: mode.value, search: search.value }
  plannerState = JSON.parse(JSON.stringify(planner))
  history.replaceState({planner:plannerState}, '')
}
function openBuild(event: MouseEvent, id: number) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return
  event.preventDefault()
  savePlanner(id)
  history.pushState({fromPlanner:true, planner:plannerState, bans:[...bans.value]}, '', '/builds/' + id)
  navigate()
}
async function navigate() {
  historyFromBook.value = !!history.state?.fromBook
  detailId.value = routeId()
  const path = location.pathname.replace(/\/$/, '')
  const book = matchBook(path)
  bookPath.value = book ? path : ''
  if (book) {
    visitedBook.value = true
    document.title = book.name+' · 卫戍协议'
    if (!ready.value && history.state?.planner?.bans?.length) {
      bans.value = history.state.planner.bans
      await update()
    }
    await nextTick()
    window.scrollTo(0,history.state?.scroll ?? 0)
    return
  }
  if (detailId.value) {
    bans.value = history.state?.bans ?? []
    window.scrollTo(0, 0)
    return
  }
  document.title = pageTitle
  const saved = history.state?.planner
  if (!ready.value && saved) {
    bans.value = saved.bans
    Object.assign(prefs, saved.prefs)
    tab.value = saved.tab
    mode.value = saved.mode
    search.value = saved.search
    buildSearch.value = saved.buildSearch ?? ''
    showBans.value = saved.showBans ?? false
    expanded.value = saved.expanded ?? false
    sort.value = saved.sort ?? "recommended"
  }
  if (!ready.value) await load()
  await nextTick()
  if (!plannerVisible.value) return
  window.scrollTo(0, saved?.y ?? 0)
  list.value?.querySelector<HTMLElement>(`a[href="/builds/${saved?.id}"]`)?.focus({preventScroll:true})
}
function returnToList() {
  if (history.state?.fromPlanner || history.state?.fromBook) history.back()
  else {
    history.replaceState(null, '', '/')
    navigate()
  }
}
const result=ref<Result>({groups:[],banned_count:0,builds:[]})
const sortedBuilds=computed(()=>{
  const query = buildSearch.value.trim().toLowerCase()
  const builds = query ? result.value.builds.filter(b=>b.name.toLowerCase().includes(query)) : result.value.builds
  if(sort.value==='updated') return [...builds].sort((a,b)=>b.updated_at.localeCompare(a.updated_at))
  if(sort.value==='name') return [...builds].sort((a,b)=>a.name.localeCompare(b.name,'zh-CN'))
  return builds
})
function preferenceNames(value:'yes'|'no') {
  return [...core.value.filter(c=>prefs.covenants[value].includes(c.id)),
          ...strategies.value.filter(c=>prefs.strategies[value].includes(c.id))].map(x=>x.name).join('、')
}
const liked=computed(()=>preferenceNames('yes'))
const disliked=computed(()=>preferenceNames('no'))
const groups=computed(()=>[
  {label:'核心盟约',items:core.value.filter(x=>x.is_bannable)},
  {label:'附加盟约',items:covenants.value.filter(x=>x.type==='secondary'&&x.is_bannable)}
])
const options=computed(()=>tab.value==='covenants'?core.value:strategies.value.filter(x=>x.name.includes(search.value.trim())))
const payload=computed(()=>({
  banned_covenants:bans.value,preferred_covenants:prefs.covenants.yes,disliked_covenants:prefs.covenants.no,
  preferred_strategies:prefs.strategies.yes,disliked_strategies:prefs.strategies.no
}))
function remove(list:number[],id:number){const index=list.indexOf(id);if(index>=0)list.splice(index,1)}
function toggle(list:number[],id:number){if(list.includes(id)) remove(list,id);else list.push(id)}
function ban(id:number){
  remove(prefs.covenants.yes,id);remove(prefs.covenants.no,id);toggle(bans.value,id)
}
function prefer(id:number){
  const p=prefs[tab.value]
  remove(p[mode.value==='yes'?'no':'yes'],id);toggle(p[mode.value],id)
}
function reset(){
  for(const list of Object.values(payload.value))list.length=0
  mode.value='yes';tab.value='covenants';search.value='';buildSearch.value='';sort.value='recommended'
}
let revision=0
async function update(){
  const request=++revision
  busy.value=true
  try{
    const data=await api('planner/recommend',payload.value)
    if(request===revision){result.value=data;error.value=''}
  }catch(e){if(request===revision)error.value=(e as Error).message}
  finally{if(request===revision)busy.value=false}
}
async function load(){
  try{
    const data=await api('planner/options')
    covenants.value=data.covenants;strategies.value=data.strategies;ready.value=true
    await update()
  }catch{error.value='无法连接后端，请检查服务后重试'}
}
watch(payload,()=>{ if (ready.value && plannerVisible.value) update() },{deep:true})
function refreshList() { if (plannerVisible.value) load() }
onMounted(() => {
  history.scrollRestoration = 'manual'
  navigate()
  window.addEventListener('popstate', navigate)
  window.addEventListener('focus', refreshList)
})
onUnmounted(() => {
  window.removeEventListener('popstate', navigate)
  window.removeEventListener('focus', refreshList)
})
const adminUrl = import.meta.env.DEV ? 'http://localhost:5174/admin/' : '/admin/'
</script>

<template>
<header><div class="wrap bar">
  <div class="brand"><svg width="40" height="43" viewBox="0 0 40 43" fill="currentColor" aria-hidden="true">
    <path d="M20 1 38 8v5L20 6 2 13V8zM2 16l5-2v14l13 9 13-9V14l5 2v15L20 43 2 31z"/>
    <path d="m20 10 10 17-5 3-5-10-5 10-5-3z"/><path d="m20 26 3 6-3 2-3-2z"/>
  </svg><div>卫戍协议<small>STRONGHOLD PROTOCOL</small></div></div>
  <span class="divider"></span>
  <nav class="main-tabs" aria-label="玩家功能">
    <a href="/" :aria-current="!bookPath?'page':undefined" @click="openTab($event,'/')"><Crosshair/>玩法推荐</a>
    <a v-for="b in books" :key="b.path" :href="b.path" :aria-current="bookPath.startsWith(b.path)?'page':undefined"
      @click="openTab($event,b.path)"><component :is="b.icon"/>{{b.name}}</a>
  </nav>
  <nav class="utilities" aria-label="辅助功能"><ReleaseNotes/><button aria-label="使用说明" title="使用说明" @click="help?.showModal()"><CircleHelp/><span>使用说明</span></button><a :href="adminUrl" aria-label="管理端" title="管理端"><Settings2/><span>管理端</span></a></nav>
</div></header>
<BuildDetail v-if="detailId" :key="detailId" :id="detailId" :bans="bans" :from-book="historyFromBook" @back="returnToList" />
<CatalogPage v-if="visitedBook" v-show="bookPath" :path="bookPath" :restricted="restricted"
  @visit="visitBook" @back="leaveBook" />
<main v-show="plannerVisible" class="wrap planner">
  <section class="controls">
    <article>
      <div class="heading ban-heading">
        <h2><Ban/>当局 Ban 位</h2><span class="badge">{{bans.length}}</span>
        <button class="ban-toggle" aria-controls="ban-options" :aria-expanded="showBans" @click="showBans=!showBans">
          {{showBans?'收起':'选择'}}<ChevronDown/>
        </button>
        <button class="reset" @click="reset"><RotateCcw/>重置全部</button>
      </div>
      <div id="ban-options" :class="{open:showBans}">
        <div v-for="(g,i) in groups" :key="g.label" class="block">
          <h3>{{g.label}} <span class="rule"></span></h3>
          <div :class="['grid',i?'secondary':'']">
            <button v-for="c in g.items" :key="c.id" :aria-pressed="bans.includes(c.id)" @click="ban(c.id)" :class="{banned:bans.includes(c.id)}">
              <img :src="'/assets/'+c.icon_path" alt="">{{c.name}}<Ban v-if="bans.includes(c.id)" class="corner"/>
            </button>
          </div>
        </div>
      </div>
    </article>
    <article class="banned-list">
      <div class="heading"><h2><Users/>被禁干员</h2><span class="badge">{{result.banned_count}}</span></div>
      <div class="ban-content">
        <div v-if="!result.groups.length" class="none"><Users/>暂未禁用任何干员</div>
        <div v-for="g in result.groups" class="group" :key="g.covenant.id">
          <div><img :src="'/assets/'+g.covenant.icon_path" alt="">{{g.covenant.name}}</div>
          <div><small v-if="!g.operators.length">暂无被禁干员</small>
            <figure v-for="o in g.operators" :key="o.id" :title="o.name">
              <img :src="'/assets/'+o.icon_path" alt="">
              <figcaption>{{o.name}}</figcaption>
            </figure>
          </div>
        </div>
      </div>
    </article>
  </section>
  <article class="preferences">
    <h2>
      <button class="pref-toggle" :aria-expanded="expanded" aria-controls="preference-options" @click="expanded=!expanded">
        <SlidersHorizontal/>玩法偏好
        <span class="pref-summary">
          <span v-if="liked" :title="liked"><ThumbsUp/>{{liked}}</span>
          <span v-if="disliked" :title="disliked"><ThumbsDown/>{{disliked}}</span>
          <span v-if="!liked&&!disliked">仅影响推荐顺序</span>
        </span>
        <ChevronDown class="chevron"/>
      </button>
    </h2>
    <div id="preference-options" v-show="expanded">
      <div class="prefbar">
        <div class="tabs"><button :class="{active:tab==='covenants'}" @click="tab='covenants'">核心盟约</button><button :class="{active:tab==='strategies'}" @click="tab='strategies'">策略</button></div>
        <div class="modes"><button :class="{yes:mode==='yes'}" @click="mode='yes'"><ThumbsUp/>想玩</button><button :class="{no:mode==='no'}" @click="mode='no'"><ThumbsDown/>不想玩</button></div>
      </div>
      <label v-if="tab==='strategies'" class="search"><Search/><input v-model="search" placeholder="搜索策略发起人"></label>
      <div class="grid pref" :class="{scroll:tab==='strategies'}">
        <button v-for="c in options" :key="c.id" :title="c.command_name||c.name" :disabled="tab==='covenants'&&bans.includes(c.id)" @click="prefer(c.id)"
          :class="{yes:prefs[tab].yes.includes(c.id),no:prefs[tab].no.includes(c.id)}">
          <img :src="'/assets/'+c.icon_path" alt=""><span>{{c.name}}</span>
          <Check v-if="prefs[tab].yes.includes(c.id)" class="corner"/><X v-if="prefs[tab].no.includes(c.id)" class="corner"/>
        </button>
      </div>
      <p v-if="!options.length&&ready">没有匹配的策略</p>
      <div v-if="prefs.strategies.yes.length + prefs.strategies.no.length && tab==='covenants'" class="hint">已设置 {{prefs.strategies.yes.length + prefs.strategies.no.length}} 项策略偏好</div>
    </div>
  </article>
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
      <div v-if="error" class="empty"><p>{{error}}</p><button @click="load">重试</button></div>
      <div v-else-if="!ready" class="empty">正在加载…</div>
      <div v-else-if="!result.builds.length" class="empty">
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
        <article v-for="b in sortedBuilds" :key="b.id" class="build">
          <a class="build-toggle" :href="'/builds/'+b.id" :aria-label="b.name+' 查看详情'" @click="openBuild($event,b.id)">
            <div class="build-heading">
              <strong>{{b.name}}</strong><span>查看详情<ChevronRight/></span>
            </div>
            <div class="items" v-if="b.required_covenants.length">
              <small>必需盟约</small>
              <span v-for="c in b.required_covenants" :key="c.id">
                <img :src="'/assets/'+c.icon_path" alt="">{{c.name}}<b v-if="c.count">×{{c.count}}</b>
              </span>
            </div>
            <div v-if="b.required_operators.length || b.assist_operators?.length" class="items lineup-row">
              <small>{{ b.assist_operators?.length ? '阵容干员' : '核心干员' }}</small>
              <div class="units">
                <template v-for="(units,label) in {'核心干员':b.required_operators,'外援干员':b.assist_operators}" :key="label">
                  <span v-for="op in units" :key="op.id" :title="label+' · '+op.name">
                    <img class="tier-avatar" :src="'/assets/'+op.icon_path" :data-tier="op.tier" alt="" loading="lazy">
                    <span v-if="label==='外援干员'" class="assist-tag">外援</span>
                    <span class="unit-name">{{op.name}}</span>
                  </span>
                </template>
              </div>
            </div>
            <div v-if="b.recommended_strategies.length" class="items">
              <small>推荐策略</small>
              <span v-for="st in b.recommended_strategies.slice(0,3)" :key="st.id" :title="st.command_name">
                <img :src="'/assets/'+st.icon_path" alt="">{{st.name}}
              </span>
              <span v-if="b.recommended_strategies.length>3" class="more-strategies"
                    :title="b.recommended_strategies.slice(3).map(st=>st.name).join('、')">
                +{{b.recommended_strategies.length-3}}
              </span>
            </div>
          </a>
          <footer v-if="b.recommended_covenants.length || b.source_url" class="support">
            <div v-if="b.recommended_covenants.length" class="items">
              <small>推荐盟约</small>
              <span v-for="c in b.recommended_covenants" :key="c.id" :class="{unavailable:c.is_banned}">
                <img :src="'/assets/'+c.icon_path" alt="">{{c.name}}
                <b v-if="c.count">×{{c.count}}</b>
                <template v-if="c.is_banned"><Ban/>已禁用</template>
              </span>
            </div>
            <a v-if="b.source_url" :href="b.source_url" target="_blank" rel="noopener noreferrer">{{b.source_platform||'查看攻略'}}<ArrowUpRight/></a>
            <p v-if="b.recommended_covenants.some(c=>c.is_banned)">推荐盟约被 Ban，仍可游玩，但可能影响体验。</p>
          </footer>
        </article>
      </div>
  </section>
</main>
<dialog ref="help"><div class="heading"><h2>使用说明</h2><button class="reset" aria-label="关闭" @click="help?.close()"><X/></button></div>
  <h3>1　选择当局 Ban 位</h3><p>手机上先点「选择」展开列表。点击盟约进行禁用，再次点击可取消。干员的核心盟约全部被禁时才会出局，没有核心盟约时则看全部附加盟约。被禁干员会在所属的每个已禁盟约下按等阶从高到低展示，总人数只计一次。</p>
  <h3>2　标记玩法偏好</h3><p>展开「玩法偏好」，先选「想玩」或「不想玩」，再点击核心盟约或策略。再次点击同一选项即可取消。偏好只调整顺序。</p>
  <h3>3　查看推荐</h3><p>系统自动排除缺少必需盟约或干员的玩法。推荐盟约被 Ban 时，玩法仍会显示，卡片下方会标出受影响的盟约。点击玩法卡片进入详情，按回合查看阵容变化和运营说明。返回列表会保留当局选择。</p>
  <h3>4　图鉴</h3><p>在顶部切换到图鉴，按职业、等阶和盟约查找干员。点击卡片可对照普通和精锐特质，查看盟约效果和关联玩法。外援单独列出，不参与当前 Ban 判定。装备可按等阶查看基础和进阶效果，策略可查看指令与解锁条件，盟约详情列出全部所属干员。</p>
</dialog>
</template>
