<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { init, use, graphic, type ECharts } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { TooltipComponent, GridComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'

use([LineChart, GridComponent, TooltipComponent, SVGRenderer])
const props = defineProps<{ points: { year: number; value: number | null }[] }>()
const host = ref<HTMLDivElement>()
let chart: ECharts
const observer = new ResizeObserver(() => chart.resize())
onMounted(() => {
  chart = init(host.value!, undefined, { renderer: 'svg' })
  observer.observe(host.value!)
  chart.setOption({
    animation: false,
    grid: { left: 44, right: 22, top: 20, bottom: 32 },
    tooltip: { trigger: 'axis', valueFormatter: (v: number | null) =>
      v == null ? '—' : `${v.toFixed(3)} 万亿美元` },
    xAxis: { type: 'category', boundaryGap: false, data: props.points.map(p => p.year),
      axisLine: { show: false }, axisTick: { show: false }, axisLabel: { margin: 15 } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#e5edee', type: 'dashed' } } },
    series: [{
      name: 'GDP', type: 'line', connectNulls: false, symbol: 'circle', symbolSize: 5,
      lineStyle: { width: 3 }, color: '#008774',
      areaStyle: { color: new graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: '#8adccd' }, { offset: 1, color: '#f9fffd' },
      ]) },
      data: props.points.map(p => p.value === null ? null : p.value / 1e12),
    }],
  })
})
onUnmounted(() => { observer.disconnect(); chart.dispose() })
</script>

<template><div ref="host" role="img" aria-label="年度 GDP 趋势，单位万亿美元" style="height: 300px"></div></template>
