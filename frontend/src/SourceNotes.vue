<script setup lang="ts">
import type { Series } from './metrics'
defineProps<{rows:Series[]}>()
</script>

<template>
  <template v-for="s in rows" :key="s.indicator+s.region?.code">
    <aside v-for="p in s.points.filter(p=>p.fallback)" :key="p.year">
      {{ s.region.name }} · {{ s.title }} · {{ p.year }} 年：{{ p.source }} 补位。
      <a :href="`/api/v2/lineage/${s.indicator}/${s.region.code}/${p.year}?snapshot_id=${s.snapshot_id}`" target="_blank" rel="noopener">查看原始记录</a>
    </aside>
  </template>
</template>
