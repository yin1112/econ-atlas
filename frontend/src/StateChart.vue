<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { init, use, type ECharts } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, MarkAreaComponent, MarkLineComponent, MarkPointComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import { at, colors, interval, numberText, type StateSeries } from './indicatorStates'

use([LineChart,GridComponent,MarkAreaComponent,MarkLineComponent,MarkPointComponent,SVGRenderer])
const props=defineProps<{series:StateSeries;years:number[];activeYear:number}>()
const emit=defineEmits<{preview:[year:number|null];pin:[year:number]}>()
const host=ref<HTMLDivElement>()
let chart:ECharts
const left=52
let right=102
function locate(event:MouseEvent){
  const box=host.value!.getBoundingClientRect()
  const ratio=(event.clientX-box.left-left)/(box.width-left-right)
  return props.years[Math.round(Math.min(1,Math.max(0,ratio))*(props.years.length-1))]
}
function render(){
  const {series:row,years,activeYear}=props
  const narrow=chart.getWidth()<550
  right=narrow?8:102
  const points=years.map(y=>at(row,y))
  const values=points.map(p=>p?.state_code!=null?p.value:null)
  const bounds=[...row.cuts,...values.filter((x):x is number=>x!=null)]
  const pad=Math.max(1.5,(Math.max(...bounds)-Math.min(...bounds))*.08)
  const low=Math.min(row.cuts[0]-pad,Math.min(...bounds)-pad/3)
  const high=Math.max(row.cuts.at(-1)!+pad,Math.max(...bounds)+pad/3)
  const edges=[low,...row.cuts,high]
  const pixelScale=(chart.getHeight()-54)/(high-low)
  const compact=narrow || row.cuts.some((x,i)=>i && (x-row.cuts[i-1])*pixelScale<28)
  const index=years.indexOf(activeYear), value=values[index]
  const data=values.map((v,i)=>({value:v,symbolSize:i===index?12:7}))
  // A change of definition keeps both observations but breaks the joining line.
  const starts=[0,...points.flatMap((p,i)=>i && p?.break_before?[i]:[]),years.length]
  chart.setOption({
    animation:false,grid:{left,right,top:22,bottom:32},
    xAxis:{type:'category',data:years.map(String),boundaryGap:years.length===1,
      axisLabel:{interval:narrow?'auto':(i:number)=>i%5===0,hideOverlap:true,showMaxLabel:true},
      axisLine:{onZero:false,show:false},axisTick:{show:false}},
    yAxis:{type:'value',min:low,max:high,axisLabel:{formatter:(n:number)=>`${+n.toFixed(2)}%`,width:48,overflow:'truncate'},
      splitLine:{lineStyle:{color:'#ffffff99'}}},
    series:starts.slice(0,-1).map((start,k)=>({
      type:'line',silent:true,connectNulls:false,showAllSymbol:true,symbol:'emptyCircle',
      color:'#12394b',lineStyle:{width:2.5},data:data.map((v,i)=>i>=start && i<starts[k+1]?v:null),
      ...(k===0?{
        markArea:{silent:true,data:row.labels.map((name,i)=>[
          {yAxis:edges[i],itemStyle:{color:colors[i]+'38'},label:{show:!compact,position:'right',
            formatter:`${name}\n${interval(row.cuts,i)}`,lineHeight:15,color:'#184150'}},
          {yAxis:edges[i+1]}])},
        markLine:{symbol:'none',silent:true,label:{show:false},lineStyle:{color:'#526b76'},data:[{xAxis:index}]},
        markPoint:{symbolSize:1,silent:true,data:value==null?[]:[{coord:[index,value]}],
          label:{position:value!=null && value>(low+high)/2?'bottom':'top',distance:narrow?32:48,
            align:index<years.length*.35?'left':index>years.length*.65?'right':'center',
            formatter:value==null?'':`${activeYear} · ${numberText(value,row.cuts)}%`,
            color:'white',backgroundColor:'#113544',padding:[6,9],borderRadius:5}}
      }:{})
    }))
  },true)
  showLegend.value=compact
}
const showLegend=ref(false)
const observer=new ResizeObserver(()=>{chart.resize();render()})
onMounted(()=>{
  chart=init(host.value,undefined,{renderer:'svg'})
  observer.observe(host.value!)
  render()
})
watch(()=>[props.series,props.years,props.activeYear],render)
onUnmounted(()=>{observer.disconnect();chart.dispose()})
</script>

<template>
  <div ref="host" role="img" :aria-label="`${series.title} 年度折线 ${activeYear} 年`"
    @mousemove="emit('preview',locate($event))" @mouseleave="emit('preview',null)" @click="emit('pin',locate($event))"/>
  <p v-if="showLegend"><span v-for="(name,i) in series.labels" :key="name" :style="{borderColor:colors[i]}">
    {{ name }} {{ interval(series.cuts,i) }}
  </span></p>
</template>

<style scoped>
[role=img]{height:clamp(245px,38vh,355px);cursor:crosshair;touch-action:pan-y}
span{display:inline-block;border-left:7px solid;padding:0 6px;margin:2px}
</style>
