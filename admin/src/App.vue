<script setup lang="ts">
import { ref,computed,onMounted,onUnmounted,watch } from 'vue'
import {api} from '@ark/shared'
import {Plus, ArrowLeft, LogOut, X, Pencil, Search, Layers, BookOpen, LayoutList} from 'lucide-vue-next'
import AssistPicker from './AssistPicker.vue'
import BuildManager from './BuildManager.vue'
import MaintenanceGuide from './MaintenanceGuide.vue'
import BuildGuide from './BuildGuide.vue'
import OptionPicker from './OptionPicker.vue'
import './style.css'
type Row=Record<string,any>
const labels:Record<string,string>={builds:'玩法',operators:'干员',covenants:'盟约',strategies:'策略',equipment:'装备',draft:'版本发布'}
const fields:Record<string,string>={
  catalog_id:'关联干员图鉴',name:'名称',required_covenants:'必需盟约',recommended_covenants:'推荐盟约',required_operators:'必需干员',recommended_strategies:'推荐策略',recommended_equipment:'推荐装备',
  price:'售价',base_effect:'基础效果',advanced_effect:'进阶效果（与基础相同时留空）',
  description:'描述',notes:'备注',source_platform:'攻略平台',source_url:'来源链接',icon_path:'图标相对路径',
  profession:'职业',tier:'等阶',covenant_ids:'所属盟约',trait_type:'特质类型',trait_icon_path:'特质图标路径',
  trait_description:'基础特质',trait_enhanced:'强化特质',type:'盟约类型',activation_count:'激活人数',
  extra_description:'补充说明',is_bannable:'允许被 Ban',sort_order:'显示顺序',category:'策略分类',
  initial_hp:'初始生命值',command_name:'指令名称',command_type:'使用方式',command_cost:'指令消耗',
  unlock_condition:'解锁条件',is_enabled:'启用'
}
const keys:Record<string,string[]>={
 builds:['name','required_covenants','recommended_covenants','required_operators','assist_operators','recommended_strategies','recommended_equipment','covenant_targets','stages','description','notes','source_platform','source_url','is_enabled'],
 operators:['name','catalog_id','icon_path','profession','tier','covenant_ids','trait_type','trait_icon_path','trait_description','trait_enhanced','source_url','is_enabled'],
 covenants:['name','icon_path','type','activation_count','description','extra_description','is_bannable','sort_order','source_url','is_enabled'],
 equipment:['name','icon_path','tier','price','base_effect','advanced_effect','description','notes','source_url','is_enabled'],
 strategies:['name','icon_path','category','initial_hp','command_name','command_type','command_cost','description','unlock_condition','notes','source_url','is_enabled']
}
const arrays:Record<string,string>={required_covenants:'covenants',recommended_covenants:'covenants',covenant_ids:'covenants',required_operators:'operators',recommended_strategies:'strategies',recommended_equipment:'equipment'}
const choices:Record<string,Record<string,string>>={type:{core:'核心盟约',secondary:'附加盟约'},category:{general:'泛用型',covenant:'盟约型'},command_type:{被动效果:'被动效果',点击使用:'点击使用',拖拽使用:'拖拽使用'}}
const numbers=['catalog_id','price','tier','activation_count','sort_order','initial_hp','command_cost']
const defaults:Row={assist_operators:[],covenant_targets:[],stages:[],is_enabled:1,is_bannable:1,type:'core',category:'general',command_type:'被动效果',sort_order:0}
const db=ref<Row>(), first=ref(false), auth=ref({username:'',password:''}), page=ref('builds'), query=ref('')
const edit=ref<Row>({}), kind=ref('builds'), modal=ref<HTMLDialogElement>(), formKey=ref(0)
const error=ref(''),notice=ref(''),title=ref('基础数据更新'),busy=ref(false),checked=ref(false)
watch(notice,(message,_,cleanup)=>{
  if(!message)return
  const timer=setTimeout(()=>{notice.value=''},3200)
  cleanup(()=>clearTimeout(timer))
})
const matchedOperator=computed(()=>kind.value==='operators' && db.value?.operator_catalog.find(
  (op:Row)=>op.name===edit.value.values?.name?.trim()))
const rows=computed(()=>db.value?.[page.value]?.filter((r:Row)=>r.name.includes(query.value))||[])
async function load(){
  db.value=await api('admin/state')
}
async function run(fn:()=>Promise<void>){
  if(busy.value)return
  error.value='';notice.value='';busy.value=true
  try{await fn()}catch(e){
    error.value=(e as Error).message
    if(error.value==='请登录管理员账户'){db.value=undefined;modal.value?.close()}
  }finally{busy.value=false}
}
onMounted(()=>run(async()=>{
  first.value=(await api('admin/setup')).first
  checked.value=true
  if(!first.value)try{await load()}catch(e){if((e as Error).message!=='请登录管理员账户')throw e}
}))
function login(){run(async()=>{
  await api('admin/login',auth.value);auth.value.password='';first.value=false;await load()
})}
function logout(){run(async()=>{await api('admin/logout',{});db.value=undefined})}
function pending(k:string,id:number){return db.value?.changes.find((x:Row)=>x.entity_type===k&&x.entity_id===id)}
function openForm(k:string,row?:Row,change?:Row){
  kind.value=k;error.value='';formKey.value++
  const draft=change || (row && pending(k,row.id))
  const source=draft?JSON.parse(draft.after_data):row||{}
  const values:Row={}
  for(const key of keys[k])values[key]=source[key]??defaults[key]??(arrays[key]?[]:'')
  edit.value={id:draft?.entity_id??row?.id,change_id:draft?.id,values:JSON.parse(JSON.stringify(values))}
  modal.value?.showModal()
}
function save(){run(async()=>{
  const input=JSON.parse(JSON.stringify(edit.value))
  if(matchedOperator.value)input.values.catalog_id=matchedOperator.value.id
  for(const key of numbers)if(input.values[key]==='')input.values[key]=null
  await api('admin/save/'+kind.value,input);modal.value?.close();await load()
  notice.value=kind.value==='builds'?'玩法已保存，立即生效':'已保存至草稿，请前往版本发布'
})}
function changeStatus(ids:number[],enabled:boolean,done:()=>void){
  run(async()=>{
    const result=await api('admin/builds/status',{ids,enabled})
    done()
    await load()
    notice.value='已'+(enabled?'启用':'停用')+' '+result.changed+' 条玩法'
  })
}
function imported(message:string){
  run(async()=>{await load();notice.value=message})
}
function revoke(id:number){run(async()=>{await api('admin/changes/'+id,undefined,'DELETE');await load()})}
function publish(){
  if(!confirm('确认统一发布所有草稿变更？'))return
  run(async()=>{await api('admin/publish',{version_id:db.value?.version.id,title:title.value});await load();notice.value='版本已发布'})
}
function diff(change:Row){
 const before=JSON.parse(change.before_data||'{}'), after=JSON.parse(change.after_data)
 return Object.keys(after).filter(k=>JSON.stringify(before[k])!==JSON.stringify(after[k])).map(k=>{
  const show=(v:any)=>k==='catalog_id' ? db.value?.operator_catalog.find((x:Row)=>x.id===v)?.name ?? '—' : arrays[k]&&Array.isArray(v)?v.map(i=>db.value?.[arrays[k]].find((x:Row)=>x.id===i)?.name).join('、'):(v??'—')
  return fields[k]+'　'+show(before[k])+' → '+show(after[k])
 })
}
const manual = ref(location.hash === '#manual')
function syncTab() {
  manual.value = location.hash === '#manual'
  window.scrollTo(0, 0)
}
onMounted(()=>window.addEventListener('hashchange', syncTab))
onUnmounted(()=>window.removeEventListener('hashchange', syncTab))
const playerUrl = import.meta.env.DEV ? 'http://localhost:5173/' : '/'
</script>
<template>
<header>
  <b><Layers/>卫戍协议 · 管理端</b>
  <nav v-if="db" class="main-tabs" aria-label="管理端主导航">
    <a href="#manage" :aria-current="!manual?'page':undefined"><LayoutList/>玩法管理</a>
    <a href="#manual" :aria-current="manual?'page':undefined"><BookOpen/>维护手册</a>
  </nav>
  <a :href="playerUrl"><ArrowLeft/>玩家端</a>
  <button v-if="db" @click="logout"><LogOut/>退出</button>
</header>
<main v-if="!db" class="auth">
 <h2>{{first?'设置首位管理员':'管理员登录'}}</h2>
 <form v-if="checked" @submit.prevent="login">
 <label>用户名<input v-model.trim="auth.username" required autocomplete="username"></label>
 <label>密码<input type="password" v-model="auth.password" required minlength="8" placeholder="至少 8 位" :autocomplete="first?'new-password':'current-password'"></label>
 <button class="primary" :disabled="busy">{{first?'创建账户并登录':'登录'}}</button>
 </form><p class="error">{{error}}</p>
</main>
<template v-else>
<main v-show="manual"><MaintenanceGuide :system="db.system"/></main>
<main v-show="!manual" :class="{wide:page==='builds'}">
<nav aria-label="管理功能"><button v-for="(label,k) in labels" :key="k" :aria-current="page===k?'page':undefined" :class="{primary:page===k}" @click="page=k;query='';notice='';error=''">{{label}} · {{k==='draft'?db.changes.length:db[k].length}}</button>
</nav>
<p role="status" :class="{error}">{{error||notice}}</p>
<BuildManager v-if="page==='builds'" :db="db" :busy="busy" :player-url="playerUrl"
  @edit="row=>openForm('builds',row)" @status="changeStatus" @imported="imported" />
<template v-else-if="page!=='draft'">
<section><h2>{{labels[page]}}管理</h2><label class="search"><Search/><input v-model.trim="query" placeholder="按名称搜索"></label><button class="primary" @click="openForm(page)"><Plus/>新增{{labels[page]}}</button></section>
<p>保存到版本草稿后，统一发布才会对玩家生效。</p>
<p v-if="!rows.length" class="empty">{{query?'没有匹配的记录':'暂无记录，点击右上角新增'}}</p>
<div class="row" v-for="r in rows" :key="r.id"><img v-if="r.icon_path" class="tier-avatar" :data-tier="page==='operators'?r.tier:undefined" :src="'/assets/'+r.icon_path" alt=""><b>{{r.name}}</b>
<small v-if="pending(page,r.id)">有草稿</small><span :class="r.is_enabled?'enabled':'disabled'">{{r.is_enabled?'已启用':'已停用'}}</span>
<button @click="openForm(page,r)"><Pencil/>编辑</button></div>
</template>
<template v-else>
<h2>待发布变更</h2>
<section v-if="db.changes.length"><input v-model.trim="title" aria-label="版本名称"><button :disabled="busy||!title" class="primary" @click="publish">发布版本</button></section>
<p v-else>暂无草稿变更</p>
<div v-for="c in db.changes" :key="c.id" class="change">
<section><b>{{c.action==='create'?'新增':'修改'}}{{labels[c.entity_type]}} · {{JSON.parse(c.after_data).name}}</b><button @click="openForm(c.entity_type,undefined,c)">编辑</button><button class="danger" @click="revoke(c.id)">撤销</button></section>
<p v-for="v in diff(c)" :key="v">{{v}}</p></div>
<h2>发布历史</h2><p v-for="h in db.history" :key="h.id">{{h.title}} · {{new Date(h.published_at).toLocaleString()}}</p>
</template>
<dialog ref="modal"><form v-if="edit.values" @submit.prevent="save">
<section><h2>{{edit.id?'编辑':'新增'}}{{labels[kind]}}</h2><button type="button" aria-label="关闭" @click="modal?.close()"><X/></button></section>
<template v-for="key in keys[kind]" :key="key">
<BuildGuide v-if="key==='stages'" :key="formKey" v-model:stages="edit.values.stages" :operators="db.operators"
  :assists="db.assist_operators" :catalog="db.operator_catalog" />
<AssistPicker v-else-if="key==='assist_operators'" :key="formKey + key" v-model="edit.values[key]"
  :items="db.assist_operators" :catalog="db.operator_catalog" />
<OptionPicker v-else-if="key==='required_covenants' || key==='recommended_covenants'" :key="formKey + key"
  v-model="edit.values[key]" v-model:targets="edit.values.covenant_targets"
  :exclude="key==='recommended_covenants' ? edit.values.required_covenants : edit.values.recommended_covenants"
  :hint="key==='recommended_covenants' ? '被 Ban 时仍会推荐该玩法，并提示可能影响体验。' : ''"
  :label="fields[key]" :items="db.covenants" kind="covenants" />
<OptionPicker v-else-if="arrays[key]" :key="formKey + key" v-model="edit.values[key]"
  :exclude="[]" :hint="key==='recommended_equipment' ? '可选，可多选。装备不影响玩法筛选和排序。' : ''"
  :label="fields[key]" :items="db[arrays[key]]" :kind="arrays[key]" />
<label v-else-if="key.startsWith('is_')" class="inline"><input type="checkbox" v-model="edit.values[key]" :true-value="1" :false-value="0">{{fields[key]}}</label>
<label v-else-if="key!=='covenant_targets'">{{fields[key]}}
<span v-if="key==='catalog_id' && matchedOperator">{{matchedOperator.name}}（同名自动关联）</span>
<select v-else-if="key==='catalog_id'" v-model="edit.values[key]">
  <option value="">同名自动关联，特殊单位可留空</option>
  <option v-for="op in db.operator_catalog" :key="op.id" :value="op.id">{{op.name}}</option>
</select>
<select v-else-if="choices[key]" v-model="edit.values[key]"><option v-for="(name,value) in choices[key]" :value="value">{{name}}</option></select>
<textarea v-else-if="key.includes('description')||key.endsWith('_effect')||key==='notes'||key==='trait_enhanced'" v-model="edit.values[key]" rows="3"/>
<input v-else :type="numbers.includes(key)?'number':key==='source_url'?'url':'text'" :required="key==='name'" v-model="edit.values[key]">
</label>
</template>
<p class="error">{{error}}</p><button class="primary" :disabled="busy">{{kind==='builds'?'保存并生效':'保存至版本草稿'}}</button>
</form></dialog>
</main>
</template>
</template>
