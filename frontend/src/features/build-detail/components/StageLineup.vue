<script setup lang="ts">
import { assetUrl } from '../../../utils/assets'
import type { LineupUnit } from '../buildDetail.types'

defineProps<{ lineup: LineupUnit[]; floating: boolean }>()
</script>

<template>
  <div class="lineup">
    <div v-for="op in lineup" :key="op.key" class="unit" :title="floating ? op.name : undefined" :class="{core:op.is_core,assist:op.assist}">
      <div class="portrait tier-avatar" :data-tier="op.tier">
        <img :src="assetUrl(op.icon_path)" alt="">
        <b v-if="op.is_core || op.assist">{{ op.assist ? '外援' : '核心' }}</b>
      </div>
      {{ op.name }}
    </div>
  </div>
</template>

<style scoped>
.lineup { display:grid; grid-template-columns:repeat(auto-fill,minmax(76px,1fr)); gap:14px 9px; margin:var(--space-5) 0 var(--space-1) }
.unit { font-size:var(--font-size-caption); text-align:center; color:var(--color-text-primary) }
.portrait { position:relative; margin-bottom:6px; overflow:hidden }
.portrait:not([data-tier]) { border-radius:var(--radius-md); border:1px solid var(--color-border-control); background:var(--color-bg-portrait) }
.portrait img { width:100%; aspect-ratio:1; display:block }
.assist .portrait { border-color:var(--color-primary) }
.portrait b { position:absolute; left:0; bottom:0; font-size:var(--font-size-micro); padding:1px 5px; border-radius:0 var(--radius-xs) 0 0; background:var(--color-primary); color:var(--color-on-primary) }
.core:not(.assist) b { background:var(--color-warning); color:var(--color-on-warning) }
.floating .lineup { margin:8px 0 0 }
.floating .unit { line-height:16px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis }
.floating .portrait { margin-bottom:4px; aspect-ratio:1 }
@media(max-width:800px) {
  .lineup { grid-template-columns:repeat(auto-fill,minmax(64px,1fr)) }
}
</style>
