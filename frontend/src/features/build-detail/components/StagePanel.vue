<script setup lang="ts">
import { toRef } from 'vue'
import { ChevronLeft, ChevronRight, ChevronDown, Layers, Store, PictureInPicture2, Minimize2, Maximize2 } from 'lucide-vue-next'
import { useStageWindow } from '../../../composables/useStageWindow'
import { useBuildStages, stageTitle } from '../composables/useBuildStages'
import type { Stage } from '../buildDetail.types'
import StageTimeline from './StageTimeline.vue'
import StageLineup from './StageLineup.vue'

const props = defineProps<{ name: string; stages: Stage[] }>()
const { index, stage, lineup, selectStage } = useBuildStages(toRef(props, 'stages'))
const { pip, lock, opening, message, expanded, open, close, panel, fitWindow,
  sizes, columns, setColumns, panelStyle, lineupStyle, compact, moving, toggleCompact, toggleButton } = useStageWindow()

function toggleNotes() {
  expanded.value = !expanded.value
  fitWindow()
}

function choose(i: number) {
  selectStage(i)
  fitWindow()
}
</script>

<template>
  <article class="evolution">
    <div class="heading">
      <h2><Layers/>阶段阵容</h2>
      <template v-if="stage">
        <button class="float-trigger" :disabled="opening" title="在置顶小窗中查看阶段阵容"
          @click="open(name, lineup.length)">
          <PictureInPicture2/><span>悬浮窗</span>
        </button>
        <span class="position">{{ index+1 }} / {{ stages.length }}</span>
        <button aria-label="上一阶段" :disabled="!index" @click="choose(index-1)"><ChevronLeft/></button>
        <button aria-label="下一阶段" :disabled="index===stages.length-1" @click="choose(index+1)"><ChevronRight/></button>
      </template>
    </div>
    <p v-if="message" class="window-message" role="status">{{ message }}</p>
    <dialog ref="lock" class="window-lock" aria-labelledby="window-title" @cancel.prevent="close">
      <h2 id="window-title"><PictureInPicture2/>悬浮窗使用中</h2>
      <p>{{ name }} 的阶段阵容已移至悬浮窗。关闭后可继续使用本页。</p>
      <button class="primary" @click="close">关闭悬浮窗并返回</button>
    </dialog>
    <p v-if="!stage" class="no-lineup">该玩法暂无阶段阵容推荐</p>
    <Teleport v-else :to="pip?.document.body ?? 'body'" :disabled="!pip">
      <button v-if="pip" ref="toggleButton" class="fold-toggle" :class="{ compact }"
        :aria-expanded="!compact" :aria-label="compact ? '展开悬浮窗' : '收起悬浮窗'"
        :title="compact ? '展开悬浮窗' : '收起悬浮窗'" @click="toggleCompact">
        <Maximize2 v-if="compact"/><Minimize2 v-else/>
      </button>
      <div v-show="!compact" ref="panel" :inert="moving" :class="{ floating: pip }" :style="pip ? panelStyle : undefined">
        <StageTimeline :stages="stages" :index="index" @select="choose" />
        <div aria-live="polite">
          <div class="stage-heading">
            <strong>{{ stageTitle(stage,index) }}</strong>
            <div v-if="pip" class="column-switch" role="group" aria-label="每行干员数量">
              <button v-for="size in sizes" :key="size" :aria-pressed="columns === size"
                :aria-label="'每行 ' + size + ' 人'" :title="'每行 ' + size + ' 人'"
                @click="setColumns(size)">{{ size }}</button>
            </div>
            <span v-if="stage.recommended_level"><Store/>商店 {{ stage.recommended_level }} 本</span>
            <button v-if="pip && stage.description" class="notes-toggle" :aria-expanded="expanded"
              :title="expanded ? '收起阶段运营' : '展开阶段运营'" :aria-label="expanded ? '收起阶段运营' : '展开阶段运营'"
              @click="toggleNotes"><ChevronDown/></button>
          </div>
          <StageLineup v-if="lineup.length" :lineup="lineup" :floating="!!pip"
            :style="pip ? lineupStyle : undefined" />
          <p v-else class="no-lineup">当前阶段暂无推荐阵容</p>
          <div v-if="stage.description && (!pip || expanded)" class="instructions">
            <h3>阶段运营<span class="rule"></span></h3>
            <p>{{ stage.description }}</p>
          </div>
        </div>
      </div>
    </Teleport>
  </article>
</template>

<style scoped>
.stage-heading,.stage-heading span { display:flex; align-items:center; gap:var(--space-2) }
.stage-heading { justify-content:space-between; flex-wrap:wrap }
.heading { gap:var(--space-2) }
.position { margin-left:auto; margin-right:6px; font:var(--font-size-small) monospace; color:var(--color-text-muted) }
.heading button { width:32px; height:32px; border:1px solid var(--color-border-control); border-radius:var(--radius-sm) }
.heading button:enabled:hover { background:var(--color-primary-bg) }
.stage-heading strong { font-size:var(--font-size-heading) }
.stage-heading span { color:var(--color-text-secondary); font-size:var(--font-size-small); white-space:nowrap }
.stage-heading svg { color:var(--color-primary) }
.no-lineup { margin-top:18px; padding:30px var(--space-3); border-top:1px solid var(--color-border); color:var(--color-text-muted); text-align:center; font-size:var(--font-size-body) }
h3 { margin:22px 0 var(--space-3); color:var(--color-text-secondary) }
p { font-size:var(--font-size-reading); line-height:1.9; color:var(--color-text-secondary); margin-top:13px }
/* 悬浮窗与详情共用同一个阵容面板。 */
.heading .float-trigger {
  width:auto; margin-left:auto; padding:0 var(--space-2); gap:5px;
  color:var(--color-primary); background:var(--color-primary-subtle);
  border-color:var(--color-primary-border); font-size:var(--font-size-small);
}
.float-trigger + .position { margin-left:var(--space-1) }
.window-message { color:var(--color-warning); font-size:var(--font-size-small) }
:global(html:has(.window-lock[open])) { overflow:hidden }
.window-lock { border-top:2px solid var(--color-primary) }
.window-lock button { margin:var(--space-5) 0 0 auto; padding:9px 14px; border-radius:var(--radius-sm) }
:global(body:has(> .floating)) { background:var(--color-bg-card) }
.floating {
  background:var(--color-bg-card); overflow-wrap:anywhere; transform-origin:30px 30px;
}
.fold-toggle {
  position:absolute; z-index:1; top:12px; left:12px; width:36px; height:36px;
  color:var(--color-primary); background:var(--color-primary-bg);
  border:1px solid var(--color-primary-border); border-radius:var(--radius-sm);
  outline-offset:-3px;
}
.fold-toggle:hover { background:var(--color-primary); color:var(--color-on-primary) }
.fold-toggle svg { width:19px; height:19px }
.fold-toggle.compact {
  position:fixed; inset:0; width:100%; height:100%; border:0; border-radius:0;
}
.fold-toggle.compact svg { width:26px; height:26px }
@media(prefers-reduced-motion:no-preference) {
  .fold-toggle.compact svg { animation:reveal-icon .2s ease-out }
  @keyframes reveal-icon { from { opacity:0; transform:scale(.6) } }
}
.floating .stage-heading { flex-wrap:nowrap; min-height:32px }
.floating .stage-heading strong { margin-right:auto; font-size:var(--font-size-subtitle) }
.notes-toggle {
  flex:none; width:32px; height:32px; border:1px solid var(--color-primary-border);
  border-radius:var(--radius-sm); color:var(--color-primary); background:var(--color-primary-bg);
}
.column-switch {
  display:flex; flex:none; border:1px solid var(--color-border-control);
  border-radius:var(--radius-sm); background:var(--color-bg-control);
}
.column-switch button {
  width:32px; height:30px; font:600 var(--font-size-small) var(--font-mono);
  color:var(--color-text-secondary); outline-offset:-3px;
}
.column-switch button:hover { background:var(--color-primary-bg) }
.column-switch button[aria-pressed=true] { background:var(--color-primary); color:var(--color-on-primary) }
.column-switch button[aria-pressed=true]:focus-visible { outline-color:var(--color-on-primary) }
.notes-toggle[aria-expanded=true] svg { transform:rotate(180deg) }
.floating h3 { margin:var(--space-3) 0 var(--space-1) }
.floating p { margin-top:var(--space-1); font-size:var(--font-size-body); line-height:1.65 }
@media(max-width:460px) {
  .heading { flex-wrap:wrap; gap:6px }
  .position { display:none }
  .heading h2 { font-size:var(--font-size-subtitle); gap:5px }
}
@media(max-width:800px) {
  .stage-heading strong { font-size:var(--font-size-subtitle) }
}
</style>
