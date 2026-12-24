<script setup lang="ts">
import { assetUrl } from '../../../utils/assets'
import { Ban, ChevronRight, Shield, Swords } from 'lucide-vue-next'
import type { Guide } from '../buildDetail.types'

defineProps<{ guide: Guide; bans: number[] }>()
</script>

<template>
  <section>
    <article>
      <h2><Shield/>阵容配置</h2>
      <template v-for="(items,label) in {'必需盟约':guide.required_covenants,'推荐盟约':guide.recommended_covenants}" :key="label">
        <template v-if="items.length">
          <h3>{{ label }}<span class="rule"></span></h3>
          <div class="chips">
            <span v-for="c in items" :key="c.id" :class="{blocked:bans.includes(c.id)}">
              <img :src="assetUrl(c.icon_path)" alt="">{{ c.name }}<b v-if="c.count">×{{ c.count }}</b>
              <template v-if="bans.includes(c.id)"><Ban/>已禁用</template>
            </span>
          </div>
        </template>
      </template>
      <template v-for="(items,label) in {'核心干员':guide.required_operators,'外援干员':guide.assist_operators,'推荐策略':guide.recommended_strategies}" :key="label">
        <template v-if="items.length">
          <h3>{{ label }}<span class="rule"></span></h3>
          <div class="people">
            <span v-for="op in items" :key="op.id" :title="op.command_name || op.name">
              <img class="tier-avatar" :src="assetUrl(op.icon_path)" :data-tier="op.tier" alt="">{{ op.name }}
            </span>
          </div>
        </template>
      </template>
    </article>
    <article v-if="guide.recommended_equipment.length">
      <h2><Swords/>推荐装备</h2>
      <details v-for="e in guide.recommended_equipment" :key="e.id">
        <summary><img :src="assetUrl(e.icon_path)" alt="">{{ e.name }}<ChevronRight/></summary>
        <p>{{ e.base_effect }}</p>
        <p v-if="e.advanced_effect">进阶 · {{ e.advanced_effect }}</p>
      </details>
    </article>
  </section>
</template>

<style scoped>
.chips,.chips span,.people,.people span,summary { display:flex; align-items:center; gap:var(--space-2) }
.chips,.people { flex-wrap:wrap }
.chips span { gap:5px; padding:5px 9px; background:var(--color-bg-raised); border-radius:var(--radius-sm); font-size:var(--font-size-small) }
.chips img { width:23px; height:23px; object-fit:contain }
.chips b { color:var(--color-warning); font:600 var(--font-size-small) monospace }
.chips .blocked,.blocked b { color:var(--color-danger); background:var(--color-danger-bg) }
.blocked img { filter:grayscale(1) }
.people { gap:10px var(--space-4) }
.people span,summary { font-size:var(--font-size-small); gap:6px }
.people img,summary img { width:34px; height:34px }
.people img:not([data-tier]),summary img { border-radius:var(--radius-sm) }
details { border-bottom:1px solid var(--color-border); padding:10px 0 }
details:first-of-type { margin-top:var(--space-2) }
details:last-child { border:0; padding-bottom:0 }
summary { cursor:pointer; list-style:none }
summary::-webkit-details-marker { display:none }
summary svg { margin-left:auto; color:var(--color-text-muted) }
details[open] svg { transform:rotate(90deg) }
details p { font-size:var(--font-size-small); margin-top:6px }
</style>
