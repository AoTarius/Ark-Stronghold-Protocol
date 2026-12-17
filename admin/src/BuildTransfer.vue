<script setup lang="ts">
import { computed, ref } from 'vue'
import { Download, Upload, X } from 'lucide-vue-next'
import { api } from '@ark/shared'

const props = defineProps<{ filtered:number[]; selected:number[]; total:number; busy:boolean }>()
const emit = defineEmits<{ imported:[message:string] }>()
type Report = {
  total:number; created:number; updated:number; skipped:number; token:string; backup?:string
  issues:{index:number; name:string; reason:string}[]
  duplicates:{index:number; name:string; original:string}[]
}
const modal = ref<HTMLDialogElement>()
const picker = ref<HTMLInputElement>()
const importing = ref(false)
const pending = ref(false)
const error = ref('')
const mode = ref('skip')
const scope = ref('all')
const report = ref<Report>()
const filename = ref('')
let documentData:unknown
const ids = computed(()=>scope.value==='selected'?props.selected:scope.value==='filtered'?props.filtered:null)
const count = computed(()=>ids.value?.length ?? props.total)

function open(upload:boolean, initial='all') {
  importing.value=upload
  scope.value=initial
  mode.value='skip'
  documentData=undefined
  filename.value=''
  report.value=undefined
  error.value=''
  modal.value?.showModal()
}
defineExpose({ exportSelected:()=>open(false,'selected') })

async function run(action:()=>Promise<void>) {
  if (pending.value) return
  pending.value=true
  error.value=''
  try { await action() }
  catch (e) { error.value=(e as Error).message }
  finally { pending.value=false }
}

function download() {
  run(async()=>{
    const file=await api('admin/builds/export',{ids:ids.value})
    const link=document.createElement('a')
    link.href=URL.createObjectURL(new Blob([JSON.stringify(file,null,2)+'\n'],{type:'application/json'}))
    link.download='builds-'+file.builds.length+'.json'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),1000)
    modal.value?.close()
  })
}

async function preview() {
  report.value=undefined
  if (documentData) report.value=await api('admin/builds/import',{document:documentData,mode:mode.value})
}

function read(event:Event) {
  const input=event.target as HTMLInputElement
  const file=input.files?.[0]
  if (!file) return
  input.value=''
  filename.value=file.name
  report.value=undefined
  documentData=undefined
  run(async()=>{
    const text=await file.text()
    let parsed:unknown
    try { parsed=JSON.parse(text) }
    catch { throw new Error('JSON 格式错误，请检查文件内容') }
    if (!parsed || typeof parsed!=='object' || Array.isArray(parsed))
      throw new Error('请选择 v1 玩法文件，旧版 ID 数组需从原库重新导出')
    documentData=parsed
    await preview()
  })
}

function commit() {
  const r=report.value
  if (!r || r.issues.length || !(r.created+r.updated)) return
  if (r.updated && !confirm('将备份数据库并覆盖 '+r.updated+' 条玩法，确认继续？')) return
  run(async()=>{
    report.value=undefined
    const result:Report=await api('admin/builds/import',{document:documentData,mode:mode.value,token:r.token})
    modal.value?.close()
    emit('imported', '新增 '+result.created+' 条，覆盖 '+result.updated+' 条，跳过 '+result.skipped+' 条'+
      (result.backup?'，已备份至 data/backups/':''))
  })
}
</script>

<template>
<button :disabled="busy" @click="open(true)"><Upload/>导入玩法</button>
<button :disabled="busy||!total" @click="open(false)"><Download/>导出 JSON</button>
<dialog ref="modal" aria-labelledby="transfer-title" @cancel="pending && $event.preventDefault()">
  <section><h2 id="transfer-title">{{importing?'导入玩法':'导出玩法'}}</h2>
    <button aria-label="关闭" :disabled="pending" @click="modal?.close()"><X/></button>
  </section>
  <template v-if="importing">
    <input ref="picker" hidden type="file" accept=".json,application/json" @change="read">
    <button :disabled="pending" @click="picker?.click()"><Upload/>{{filename?'重新选择文件':'选择玩法 JSON 文件'}}</button>
    <span>{{filename || '支持规程赛季的 v1 文件，选择后自动预览。'}}</span>
    <label>相同 UUID 的玩法
      <select v-model="mode" :disabled="pending" @change="run(preview)">
        <option value="skip">跳过已有玩法</option>
        <option value="overwrite">备份后覆盖已有玩法</option>
        <option value="copy">保留原玩法，另存为副本</option>
      </select>
    </label>
    <div v-if="report" aria-live="polite">
      共 {{report.total}} 条 · 新增 {{report.created}} · 覆盖 {{report.updated}} · 跳过 {{report.skipped}}
      <details v-if="report.issues.length" open>
        <summary class="error">{{report.issues.length}} 条未通过，请修正后重新选择文件</summary>
        <p v-for="i in report.issues" :key="i.index">第 {{i.index}} 条 {{i.name}} — {{i.reason}}</p>
      </details>
      <details v-if="report.duplicates.length">
        <summary>已有玩法（{{report.duplicates.length}}）</summary>
        <p v-for="i in report.duplicates" :key="i.index">第 {{i.index}} 条 {{i.original}}<template v-if="i.name!==i.original"> → {{i.name}}</template></p>
      </details>
    </div>
  </template>
  <template v-else>
    <label>导出范围
      <select v-model="scope" :disabled="pending">
        <option value="all">全部玩法，含停用（{{total}}）</option>
        <option value="filtered" :disabled="!filtered.length">当前筛选结果，含所有分页（{{filtered.length}}）</option>
        <option value="selected" :disabled="!selected.length">已勾选玩法（{{selected.length}}）</option>
      </select>
    </label>
    <span>包含阶段、盟约人数、外援和攻略来源。跨库恢复时按名称匹配基础资料。</span>
  </template>
  <div v-if="error" role="alert" class="error">{{error}}</div>
  <footer>
    <button :disabled="pending" @click="modal?.close()">取消</button>
    <button v-if="!importing" class="primary" :disabled="pending||!count" @click="download">导出 {{count}} 条</button>
    <button v-else-if="documentData && !report" :disabled="pending" @click="run(preview)">重新预览</button>
    <button v-else class="primary" :disabled="pending||!report||!!report.issues.length||!(report.created+report.updated)" @click="commit">确认导入</button>
  </footer>
</dialog>
</template>

<style scoped>
dialog[open] { display:grid; gap:var(--space-4); overflow-wrap:anywhere }
section button { width:36px; height:36px; padding:0 }
h2 { font-size:var(--font-size-heading) }
dialog > span { overflow-wrap:anywhere; min-width:0 }
details { margin-top:var(--space-3); max-height:24dvh; overflow:auto }
p { margin:var(--space-2) 0 0; font-size:var(--font-size-small) }
footer { display:flex; justify-content:flex-end; gap:var(--space-2) }
</style>
