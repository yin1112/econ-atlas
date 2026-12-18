<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { init, use, type ECharts } from 'echarts/core'
import { display, formatValue, type Point, type Unit } from './metrics'
import { LineChart } from 'echarts/charts'
import { TooltipComponent, GridComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'

use([LineChart, GridComponent, TooltipComponent, SVGRenderer])
const props = defineProps<{ points: Point[]; unit: Unit; title: string }>()
const host = ref<HTMLDivElement>()
let chart: ECharts
const observer = new ResizeObserver(() => chart.resize())
onMounted(() => {
  const { color, divisor, label } = display[props.unit]
  chart = init(host.value!, undefined, { renderer: 'svg' })
  observer.observe(host.value!)
  chart.setOption({
    animation: false,
    grid: { left: 44, right: 22, top: 20, bottom: 32 },
    tooltip: { trigger: 'axis', confine: true, valueFormatter: (v: number | null) =>
      v == null ? '—' : `${formatValue(v * divisor, props.unit)} ${label}` },
    xAxis: { type: 'category', boundaryGap: false, data: props.points.map(p => p.year),
      axisLine: { show: props.unit === '%', onZero: true, lineStyle: { color: '#698094' } },
      axisTick: { show: false }, axisLabel: { margin: 15 } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#e5edee', type: 'dashed' } } },
    series: [{
      name: props.title, type: 'line', connectNulls: false, symbol: 'circle', symbolSize: 5,
      lineStyle: { width: 3 }, color, areaStyle: { opacity: 0.08 },
      data: props.points.map(p => p.value === null ? null : p.value / divisor),
    }],
  })
})
onUnmounted(() => { observer.disconnect(); chart.dispose() })
</script>

<template><div ref="host" role="img" :aria-label="`${title}年度趋势，单位${display[unit].label}`" style="height: 300px"></div></template>
