<script setup lang="ts">
import { assetUrl } from '../../../utils/assets'
import { ArrowUpRight, Ban, ChevronRight } from 'lucide-vue-next'
import type { BuildSummary } from '../planner.types'

defineProps<{ build: BuildSummary }>()
</script>

<template>
  <article class="build">
    <RouterLink class="build-toggle" :to="{ name: 'build', params: { id: build.id } }" :data-build-id="build.id" :aria-label="build.name+' 查看详情'">
      <div class="build-heading">
        <strong>{{build.name}}</strong><span>查看详情<ChevronRight/></span>
      </div>
      <div class="items" v-if="build.required_covenants.length">
        <small>必需盟约</small>
        <span v-for="c in build.required_covenants" :key="c.id">
          <img :src="assetUrl(c.icon_path)" alt="">{{c.name}}<b v-if="c.count">×{{c.count}}</b>
        </span>
      </div>
      <div v-if="build.required_operators.length || build.assist_operators?.length" class="items lineup-row">
        <small>{{ build.assist_operators?.length ? '阵容干员' : '核心干员' }}</small>
        <div class="units">
          <template v-for="(units,label) in {'核心干员':build.required_operators,'外援干员':build.assist_operators}" :key="label">
            <span v-for="op in units" :key="op.id" :title="label+' · '+op.name">
              <img class="tier-avatar" :src="assetUrl(op.icon_path)" :data-tier="op.tier" alt="" loading="lazy">
              <span v-if="label==='外援干员'" class="assist-tag">外援</span>
              <span class="unit-name">{{op.name}}</span>
            </span>
          </template>
        </div>
      </div>
      <div v-if="build.recommended_strategies.length" class="items">
        <small>推荐策略</small>
        <span v-for="st in build.recommended_strategies.slice(0,3)" :key="st.id" :title="st.command_name">
          <img :src="assetUrl(st.icon_path)" alt="">{{st.name}}
        </span>
        <span v-if="build.recommended_strategies.length>3" class="more-strategies"
              :title="build.recommended_strategies.slice(3).map(st=>st.name).join('、')">
          +{{build.recommended_strategies.length-3}}
        </span>
      </div>
    </RouterLink>
    <footer v-if="build.recommended_covenants.length || build.source_url" class="support">
      <div v-if="build.recommended_covenants.length" class="items">
        <small>推荐盟约</small>
        <span v-for="c in build.recommended_covenants" :key="c.id" :class="{unavailable:c.is_banned}">
          <img :src="assetUrl(c.icon_path)" alt="">{{c.name}}
          <b v-if="c.count">×{{c.count}}</b>
          <template v-if="c.is_banned"><Ban/>已禁用</template>
        </span>
      </div>
      <a v-if="build.source_url" :href="build.source_url" target="_blank" rel="noopener noreferrer">{{build.source_platform||'查看攻略'}}<ArrowUpRight/></a>
    </footer>
  </article>
</template>
