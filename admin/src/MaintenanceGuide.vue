<script setup lang="ts">
import { computed, ref } from 'vue'
import { Check, CircleCheck, Copy, Server, Terminal } from 'lucide-vue-next'
import { guides } from './maintenance'

const environments = { production:'生产环境', preview:'预发布环境', development:'本地开发', unknown:'未识别' }
defineProps<{system?: {
  version:string|null
  revision:string|null
  database_version:number
  environment:keyof typeof environments
}}>()

const selected = ref(0)
const guide = computed(() => guides[selected.value])
const copied = ref('')
const failed = ref('')

async function copy(command:string) {
  copied.value = failed.value = ''
  try {
    await navigator.clipboard.writeText(command)
    copied.value = command
  } catch {
    failed.value = command
  }
}
</script>

<template>
<div class="manual">
  <h2>维护手册</h2>
  <div v-if="system" class="system" role="region" aria-labelledby="system-title">
    <h3 id="system-title"><Server/>系统信息</h3>
    <dl>
      <div><dt>应用版本</dt><dd>{{system.version ?? (system.environment==='development' ? '开发版' : '未记录')}}</dd></div>
      <div><dt>数据库结构版本</dt><dd>v{{system.database_version}}</dd></div>
      <div><dt>Git 提交编号</dt><dd><code :title="system.revision ?? undefined">{{system.revision?.slice(0,7) ?? '未记录'}}</code></dd></div>
      <div><dt>运行环境</dt><dd>{{environments[system.environment]}}</dd></div>
    </dl>
  </div>
  <p class="intro"><Terminal/>在项目根目录的终端运行命令。复制命令不会执行操作。</p>
  <div class="layout">
    <div class="topics" role="group" aria-label="维护主题">
      <button v-for="(item,index) in guides" :key="item.label" :aria-pressed="selected===index"
        @click="selected=index; copied=failed=''">
        <component :is="item.icon"/>{{item.label}}
      </button>
    </div>
    <article :key="guide.label" aria-labelledby="guide-title">
      <h3 id="guide-title">{{guide.title}}</h3>
      <p>{{guide.intro}}</p>
      <ol>
        <li v-for="(step,index) in guide.steps" :key="step.title">
          <div class="number" aria-hidden="true">{{index+1}}</div>
          <h4>{{step.title}}<small v-if="step.writes">写入数据库</small></h4>
          <p>{{step.text}}</p>
          <div class="command" v-if="step.command">
            <code>{{step.command}}</code>
            <button :aria-label="'复制命令 '+step.command" @click="copy(step.command)">
              <template v-if="copied===step.command"><Check/>已复制</template>
              <template v-else><Copy/>复制</template>
            </button>
          </div>
          <p role="status" v-if="step.command && failed===step.command">无法访问剪贴板，请选中命令手动复制。</p>
        </li>
      </ol>
      <div class="verify"><h4><CircleCheck/>完成后检查</h4><p>{{guide.verify}}</p></div>
    </article>
  </div>
</div>
</template>

<style scoped>
.manual { margin-top:var(--space-6) }
h2 { font-size:var(--font-size-title) }
.system { display:flex; align-items:center; gap:var(--space-6); margin:var(--space-4) 0; padding:var(--space-4) var(--space-5); border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-bg-card) }
.system h3 { display:flex; align-items:center; gap:var(--space-2); color:var(--color-primary); font-size:var(--font-size-reading) }
dl { flex:1; display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:var(--space-3); margin:0 }
dt { font-size:var(--font-size-caption); color:var(--color-text-muted) }
dd { margin:var(--space-1) 0 0; font-weight:600; overflow-wrap:anywhere }
.intro,.topics button,h4 { display:flex; align-items:center; gap:var(--space-2) }
.intro { margin:var(--space-2) 0 var(--space-5); color:var(--color-text-muted); font-size:var(--font-size-small) }
.layout { display:grid; grid-template-columns:200px minmax(0,1fr); gap:var(--space-6); align-items:start }
.topics { display:grid; gap:var(--space-1); position:sticky; top:var(--space-4) }
.topics button { justify-content:flex-start; gap:var(--space-3); color:var(--color-text-secondary); background:transparent; border-color:transparent }
.topics button:hover { color:var(--color-primary); background:var(--color-bg-hover) }
.topics button[aria-pressed=true] { color:var(--color-primary); background:var(--color-primary-bg); border-color:var(--color-primary-border) }
article { padding:var(--space-6); border:1px solid var(--color-border); background:var(--color-bg-card); border-radius:var(--radius-lg) }
h3,h4,ol { margin:0; padding:0 }
h3 { font-size:var(--font-size-heading) }
h4 { font-size:var(--font-size-reading); flex-wrap:wrap; min-height:26px }
small { color:var(--color-warning); font-weight:500 }
p { color:var(--color-text-secondary); line-height:1.8; margin:var(--space-2) 0 0 }
ol { list-style:none; margin-top:var(--space-5); border-top:1px solid var(--color-border) }
li { position:relative; padding:var(--space-5) 0 0 38px }
.number { position:absolute; left:0; display:grid; place-items:center; width:26px; height:26px; border-radius:var(--radius-sm); font:600 var(--font-size-small) var(--font-mono); color:var(--color-primary); background:var(--color-primary-bg) }
.command { display:flex; align-items:center; gap:var(--space-2); margin-top:var(--space-3); padding:6px 6px 6px var(--space-3); background:var(--color-bg-control); border:1px solid var(--color-border); border-radius:var(--radius-md) }
code { font:var(--font-size-small)/1.6 var(--font-mono); user-select:all; overflow-wrap:anywhere }
.command button { flex:none; margin-left:auto; padding:6px var(--space-2); font-size:var(--font-size-caption) }
.verify { margin-top:var(--space-6); padding-top:var(--space-4); border-top:1px solid var(--color-border) }
.verify h4 { color:var(--color-primary) }
@media(max-width:760px) {
  .system { display:grid; gap:var(--space-3); padding:var(--space-4) }
  dl { grid-template-columns:repeat(2,minmax(0,1fr)) }
  .layout { grid-template-columns:minmax(0,1fr); gap:var(--space-3) }
  .topics { position:static; display:flex; flex-wrap:wrap }
  .topics button { padding:6px var(--space-2); font-size:var(--font-size-small); gap:var(--space-1) }
  article { padding:var(--space-4) }
  li { padding-left:0 }
  li h4 { padding-left:34px }
  .command { flex-wrap:wrap }
}
</style>
