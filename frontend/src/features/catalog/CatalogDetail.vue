<script setup lang="ts">
import { computed } from 'vue'
import { ArrowLeft, ArrowUpRight, Ban, Shield } from 'lucide-vue-next'
import { operatorBook } from './routes'
import { roman } from './catalog'
import type { Card, Operator, Visit } from './types'

import { usePlannerStore } from '../planner/planner.store'

const planner = usePlannerStore()
const props=defineProps<{
  base:string; title:string; entry?:Card; operators:Operator[]; visit:Visit
}>()
const emit=defineEmits<{back:[]}>()
const members=computed(()=>props.operators.filter(o=>props.entry && o.covenant_ids?.includes(props.entry.id)))
</script>

<template>
<div class="return">
  <button @click="emit('back')"><ArrowLeft/>返回{{title}}</button>
  <a v-if="entry?.source_url" :href="entry.source_url" target="_blank" rel="noopener noreferrer">PRTS 资料<ArrowUpRight/></a>
</div>
<div v-if="!entry" class="empty">未找到该条目，可能已停用。</div>
<div v-else class="profile">
  <section>
    <article class="identity">
      <img :src="'/assets/'+entry.icon_path" alt="">
      <div><div class="eyebrow">{{entry.group}}</div><h1>{{entry.name}}</h1><p>{{entry.meta}}</p></div>
    </article>
    <article v-if="base==='/covenants'">
      <h2><Shield/>所属干员 <span class="badge">{{members.length}}</span></h2>
      <p v-if="!members.length" class="muted">暂无所属干员</p>
      <div class="members">
        <a v-for="op in members" :key="op.id" :href="operatorBook.path+'/'+op.id" @click="visit($event,operatorBook.path+'/'+op.id)">
          <img :src="'/assets/'+op.icon_path" alt="">
          <div>{{op.name}}<div class="muted">{{roman[op.tier!]}} 阶 · {{op.profession}}</div></div>
          <Ban v-if="planner.restricted.has(op.id)" class="blocked" aria-label="本局已禁用"/>
        </a>
      </div>
    </article>
  </section>
  <section>
    <article class="description section-labels">
      <h2 class="effect-basic">{{entry.label}}</h2><p>{{entry.effect}}</p>
      <template v-for="[heading,text,tone] in entry.sections" :key="heading">
        <template v-if="text">
          <h2 :class="tone">{{heading}}</h2>
          <p>{{text}}</p>
        </template>
      </template>
    </article>
  </section>
</div>
</template>
