<script setup lang="ts">
import { assetUrl } from '../../../utils/assets'
import { Ban, ChevronDown, RotateCcw } from 'lucide-vue-next'
import type { Item } from '@ark/shared'

defineProps<{ bans: number[]; groups: { label: string; items: Item[] }[] }>()
const showBans = defineModel<boolean>('showBans', { required: true })
const emit = defineEmits<{ ban: [id: number]; reset: [] }>()
</script>

<template>
  <article>
    <div class="heading ban-heading">
      <h2><Ban/>当局 Ban 位</h2><span class="badge">{{bans.length}}</span>
      <button class="ban-toggle" aria-controls="ban-options" :aria-expanded="showBans" @click="showBans=!showBans">
        {{showBans?'收起':'选择'}}<ChevronDown/>
      </button>
      <button class="reset" @click="emit('reset')"><RotateCcw/>重置全部</button>
    </div>
    <div id="ban-options" :class="{open:showBans}">
      <div v-for="(g,i) in groups" :key="g.label" class="block">
        <h3>{{g.label}} <span class="rule"></span></h3>
        <div :class="['grid',i?'secondary':'']">
          <button v-for="c in g.items" :key="c.id" :aria-pressed="bans.includes(c.id)" @click="emit('ban', c.id)" :class="{banned:bans.includes(c.id)}">
            <img :src="assetUrl(c.icon_path)" alt="">{{c.name}}<Ban v-if="bans.includes(c.id)" class="corner"/>
          </button>
        </div>
      </div>
    </div>
  </article>
</template>
