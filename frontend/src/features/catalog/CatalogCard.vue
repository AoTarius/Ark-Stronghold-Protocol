<script setup lang="ts">
import { assetUrl } from '../../utils/assets'
import { ChevronRight } from 'lucide-vue-next'
import { roman } from './catalog'
import type { Card } from './catalog.types'

defineProps<{item:Card; category:string}>()
</script>

<template>
<RouterLink class="card" :to="{ name: category, params: { id: item.id } }">
  <div class="portrait">
    <img :src="assetUrl(item.icon_path)" loading="lazy" alt="">
    <b v-if="item.tier" class="tier-badge" :data-tier="item.tier">{{roman[item.tier]}}</b>
  </div>
  <div class="info">
    <div class="line"><strong>{{item.name}}</strong></div>
    <div class="bonds"><span>{{item.group}} · {{item.meta}}</span></div>
  </div>
  <div class="effect">
    <span class="mechanic" :class="{'effect-basic':category==='equipment'}">{{item.label}}<ChevronRight/></span>
    <p>{{item.effect}}</p>
  </div>
</RouterLink>
</template>
