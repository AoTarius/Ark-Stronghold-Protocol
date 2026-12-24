<script setup lang="ts">
import { assetUrl } from '../../../utils/assets'
import { Users } from 'lucide-vue-next'
import type { BannedGroup } from '../planner.types'

defineProps<{ count: number; groups: BannedGroup[] }>()
</script>

<template>
  <article class="banned-list">
    <div class="heading"><h2><Users/>被禁干员</h2><span class="badge">{{count}}</span></div>
    <div class="ban-content">
      <div v-if="!groups.length" class="none"><Users/>暂未禁用任何干员</div>
      <div v-for="g in groups" class="group" :key="g.covenant.id">
        <div><img :src="assetUrl(g.covenant.icon_path)" alt="">{{g.covenant.name}}</div>
        <div><small v-if="!g.operators.length">暂无被禁干员</small>
          <figure v-for="o in g.operators" :key="o.id" :title="o.name">
            <img :src="assetUrl(o.icon_path)" alt="">
            <figcaption>{{o.name}}</figcaption>
          </figure>
        </div>
      </div>
    </div>
  </article>
</template>
