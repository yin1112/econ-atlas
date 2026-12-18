<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { init, use, type ECharts } from 'echarts/core'
import { display, formatValue, type Unit } from './metrics'
import { LineChart } from 'echarts/charts'
import { TooltipComponent, GridComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'

use([LineChart, GridComponent, TooltipComponent, SVGRenderer])
const props = defineProps<{
  lines: { name: string; points: {year:number|string; value:number|null}[]; color?: string }[]
  frequency?: string
  unit: Unit
  title: string
}>()
const host = ref<HTMLDivElement>()
let chart: ECharts
const observer = new ResizeObserver(() => chart.resize())
function render() {
  const { color, divisor, label } = display[props.unit]
  chart.setOption({
    animation: false,
    grid: { left: divisor === 1 && props.unit !== '%' ? 68 : 48, right: 22, top: 20, bottom: 32 },
    tooltip: { trigger: 'axis', confine: true, valueFormatter: (v: number | null) =>
      v == null ? '—' : `${formatValue(v * divisor, props.unit)} ${label}` },
    xAxis: { type: 'category', boundaryGap: props.lines[0].points.length === 1,
      data: props.lines[0].points.map(p => p.year),
      axisLine: { show: props.unit === '%', onZero: true, lineStyle: { color: '#698094' } },
      axisTick: { show: false }, axisLabel: { margin: 15 } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#e5edee', type: 'dashed' } } },
    series: props.lines.map(line => ({
      name: line.name, type: 'line', connectNulls: false, symbol: 'circle', symbolSize: 5,
      lineStyle: { width: 3 }, color: line.color ?? color,
      areaStyle: props.lines.length === 1 ? { opacity: 0.08 } : undefined,
      data: line.points.map(p => p.value === null ? null : p.value / divisor),
    })),
  }, true)
}
onMounted(() => {
  chart = init(host.value!, undefined, { renderer: 'svg' })
  observer.observe(host.value!)
  render()
})
watch(() => props.lines, render)
onUnmounted(() => { observer.disconnect(); chart.dispose() })
</script>

<template><div ref="host" role="img" :aria-label="`${title}${frequency ?? '年度'}趋势，单位${display[unit].label}`" style="height: 300px"></div></template>
