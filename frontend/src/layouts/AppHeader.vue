<script setup lang="ts">
import { Crosshair, Settings2 } from 'lucide-vue-next'
import HelpDialog from '../components/HelpDialog.vue'
import ReleaseNotes from '../components/ReleaseNotes.vue'
import { books } from '../features/catalog/catalog.navigation'

const adminUrl = import.meta.env.DEV ? 'http://localhost:5174/admin/' : '/admin/'
</script>

<template>
  <header>
    <div class="wrap bar">
      <div class="brand"><svg width="40" height="43" viewBox="0 0 40 43" fill="currentColor" aria-hidden="true">
        <path d="M20 1 38 8v5L20 6 2 13V8zM2 16l5-2v14l13 9 13-9V14l5 2v15L20 43 2 31z"/>
        <path d="m20 10 10 17-5 3-5-10-5 10-5-3z"/><path d="m20 26 3 6-3 2-3-2z"/>
      </svg><div>卫戍协议<small>STRONGHOLD PROTOCOL</small></div></div>
      <span class="divider"></span>
      <nav class="main-tabs" aria-label="玩家功能">
        <RouterLink to="/" :aria-current="!$route.meta.catalog ? 'page' : undefined">
          <Crosshair/>玩法推荐
        </RouterLink>
        <RouterLink v-for="book in books" :key="book.path" :to="book.path"
          :aria-current="$route.path.startsWith(book.path) ? 'page' : undefined">
          <component :is="book.icon"/>{{ book.name }}
        </RouterLink>
      </nav>
      <nav class="utilities" aria-label="辅助功能">
        <ReleaseNotes/>
        <HelpDialog/>
        <a :href="adminUrl" aria-label="管理端" title="管理端"><Settings2/><span>管理端</span></a>
      </nav>
    </div>
  </header>
</template>
