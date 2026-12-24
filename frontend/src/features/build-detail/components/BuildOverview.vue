<script setup lang="ts">
import { BookOpen } from 'lucide-vue-next'
import type { Guide } from '../buildDetail.types'

defineProps<Pick<Guide, 'description' | 'notes'>>()
</script>

<template>
  <article v-if="description || notes">
    <h2><BookOpen/>玩法说明</h2>
    <p v-if="description">{{ description }}</p>
    <template v-if="notes"><h3>备注<span class="rule"></span></h3><p>{{ notes }}</p></template>
  </article>
</template>
