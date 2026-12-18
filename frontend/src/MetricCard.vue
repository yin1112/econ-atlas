<script setup lang="ts">
import { display, formatValue, type Series } from './metrics'

defineProps<{ series: Series; year?: number; value: number | null }>()
defineEmits<{ history: [] }>()
</script>

<template>
  <div>
    <button class="history" title="查看历史趋势" @click="$emit('history')">{{ series.title }} ↗</button>
    <strong>{{ formatValue(value, series.unit) }}{{ series.unit === '%' && value != null ? '%' : '' }}</strong>
    <small>{{ year ?? '暂无观测' }} · {{ display[series.unit].label }} · 公布值</small>
  </div>
</template>

<style scoped>
.history { background:transparent; color:#007565; text-align:left; padding:4px 0; font-weight:600 }
.history:hover { text-decoration:underline }
</style>
