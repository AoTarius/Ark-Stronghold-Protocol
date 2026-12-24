<script setup lang="ts">
import AppHeader from './layouts/AppHeader.vue'
import './style.css'
</script>

<template>
  <AppHeader />
  <RouterView v-slot="{ Component, route }">
    <KeepAlive include="PlannerPage,CatalogPage">
      <component :is="Component" :key="route.meta.catalog ? 'catalog' : route.path" />
    </KeepAlive>
  </RouterView>
</template>
