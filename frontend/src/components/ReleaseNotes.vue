<script setup lang="ts">
import { ref } from 'vue'
import { History, X } from 'lucide-vue-next'
import releases from '../../../CHANGELOG.md'

const dialog = ref<HTMLDialogElement>()
const list = ref<HTMLElement>()
function open() {
  dialog.value?.showModal()
  list.value?.scrollTo(0, 0)
}
</script>

<template>
  <button aria-label="更新日志" title="更新日志" aria-haspopup="dialog" @click="open">
    <History/><span>更新日志</span>
  </button>
  <Teleport to="body">
    <dialog ref="dialog" aria-labelledby="release-title" @click.self="dialog?.close()">
      <div class="panel">
        <div class="heading">
          <h2 id="release-title"><History/>更新日志</h2>
          <button class="reset" aria-label="关闭更新日志" autofocus @click="dialog?.close()"><X/></button>
        </div>
        <div ref="list" class="releases" tabindex="0" role="region" aria-label="历史版本">
          <section v-for="(release, index) in releases" :key="release.version">
            <h3>
              {{ release.version }} <span v-if="!index">最新</span>
              <time :datetime="release.date">{{ release.date }}</time>
            </h3>
            <ul><li v-for="item in release.items" :key="item">{{ item }}</li></ul>
          </section>
          <p v-if="!releases.length">暂无更新记录</p>
        </div>
      </div>
    </dialog>
  </Teleport>
</template>

<style scoped>
dialog { padding:0; width:min(92vw,520px); border-top:2px solid var(--color-primary) }
.panel { display:flex; flex-direction:column; max-height:80dvh; padding:var(--space-5) }
.heading { padding-bottom:var(--space-3) }
.reset { width:32px; height:32px }
.releases { overflow-y:auto; overscroll-behavior:contain; scrollbar-width:thin }
section { gap:var(--space-2) }
section + section { margin-top:var(--space-4); border-top:1px dashed var(--color-border) }
h3 { font:700 var(--font-size-subtitle) var(--font-mono); gap:var(--space-2); letter-spacing:0 }
h3 span { color:var(--color-on-warning); background:var(--color-warning); padding:1px 6px; font:600 var(--font-size-caption) var(--font-sans) }
time { margin-left:auto; color:var(--color-text-muted); font:400 var(--font-size-caption) var(--font-mono) }
ul { margin:0; padding-left:var(--space-5); line-height:1.8; color:var(--color-text-secondary) }
li + li { margin-top:var(--space-2) }
li::marker { color:var(--color-primary) }
</style>
