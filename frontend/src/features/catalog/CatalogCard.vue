<script setup lang="ts">
import { ChevronRight } from 'lucide-vue-next'
import { roman } from './catalog'
import type { Card } from './catalog.types'

defineProps<{item:Card; base:string}>()
</script>

<template>
<RouterLink class="card" :to="base+'/'+item.id">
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
</RouterLink>
</template>
