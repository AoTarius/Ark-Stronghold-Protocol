<script setup lang="ts">
import { assetUrl } from '../../../utils/assets'
import { computed } from 'vue'
import { Check, ChevronDown, Search, SlidersHorizontal, ThumbsDown, ThumbsUp, X } from 'lucide-vue-next'
import type { Item } from '@ark/shared'
import type { Preferences, PreferenceMode, PreferenceTab } from '../planner.types'

const props = defineProps<{
  core: Item[]
  strategies: Item[]
  bans: number[]
  prefs: Preferences
  ready: boolean
}>()
const expanded = defineModel<boolean>('expanded', { required: true })
const tab = defineModel<PreferenceTab>('tab', { required: true })
const mode = defineModel<PreferenceMode>('mode', { required: true })
const search = defineModel<string>('search', { required: true })
const emit = defineEmits<{ prefer: [id: number] }>()

function preferenceNames(value: PreferenceMode) {
  const covenants = props.core.filter(item => props.prefs.covenants[value].includes(item.id))
  const strategies = props.strategies.filter(item => props.prefs.strategies[value].includes(item.id))
  return [...covenants, ...strategies].map(item => item.name).join('、')
}
const liked = computed(() => preferenceNames('yes'))
const disliked = computed(() => preferenceNames('no'))
const options = computed(() => tab.value === 'covenants'
  ? props.core
  : props.strategies.filter(item => item.name.includes(search.value.trim())))
</script>

<template>
  <article class="preferences">
    <h2>
      <button class="pref-toggle" :aria-expanded="expanded" aria-controls="preference-options" @click="expanded=!expanded">
        <SlidersHorizontal/>玩法偏好
        <span class="pref-summary">
          <span v-if="liked" :title="liked"><ThumbsUp/>{{liked}}</span>
          <span v-if="disliked" :title="disliked"><ThumbsDown/>{{disliked}}</span>
          <span v-if="!liked&&!disliked">仅影响推荐顺序</span>
        </span>
        <ChevronDown class="chevron"/>
      </button>
    </h2>
    <div id="preference-options" v-show="expanded">
      <div class="prefbar">
        <div class="tabs"><button :class="{active:tab==='covenants'}" @click="tab='covenants'">核心盟约</button><button :class="{active:tab==='strategies'}" @click="tab='strategies'">策略</button></div>
        <div class="modes"><button :class="{yes:mode==='yes'}" @click="mode='yes'"><ThumbsUp/>想玩</button><button :class="{no:mode==='no'}" @click="mode='no'"><ThumbsDown/>不想玩</button></div>
      </div>
      <label v-if="tab==='strategies'" class="search"><Search/><input v-model="search" placeholder="搜索策略发起人"></label>
      <div class="grid pref" :class="{scroll:tab==='strategies'}">
        <button v-for="c in options" :key="c.id" :title="c.command_name||c.name" :disabled="tab==='covenants'&&bans.includes(c.id)" @click="emit('prefer', c.id)"
          :class="{yes:prefs[tab].yes.includes(c.id),no:prefs[tab].no.includes(c.id)}">
          <img :src="assetUrl(c.icon_path)" alt=""><span>{{c.name}}</span>
          <Check v-if="prefs[tab].yes.includes(c.id)" class="corner"/><X v-if="prefs[tab].no.includes(c.id)" class="corner"/>
        </button>
      </div>
      <p v-if="!options.length&&ready">没有匹配的策略</p>
      <div v-if="prefs.strategies.yes.length + prefs.strategies.no.length && tab==='covenants'" class="hint">已设置 {{prefs.strategies.yes.length + prefs.strategies.no.length}} 项策略偏好</div>
    </div>
  </article>
</template>
