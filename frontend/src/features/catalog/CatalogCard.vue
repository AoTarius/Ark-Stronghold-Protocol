<script setup lang="ts">
import { ChevronRight } from 'lucide-vue-next'
import { roman } from './catalog'
import type { Card, Visit } from './types'

defineProps<{item:Card; base:string; visit:Visit}>()
</script>

<template>
<a class="card" :href="base+'/'+item.id" @click="visit($event,base+'/'+item.id)">
  <div class="portrait">
    <img :src="'/assets/'+item.icon_path" loading="lazy" alt="">
    <b v-if="item.tier" class="tier-badge" :data-tier="item.tier">{{roman[item.tier]}}</b>
  </div>
  <div class="info">
    <div class="line"><strong>{{item.name}}</strong></div>
    <div class="bonds"><span>{{item.group}} · {{item.meta}}</span></div>
  </div>
  <div class="effect">
    <span class="mechanic" :class="{'effect-basic':base==='/equipment'}">{{item.label}}<ChevronRight/></span>
    <p>{{item.effect}}</p>
  </div>
</a>
</template>
