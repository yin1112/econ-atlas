<script setup lang="ts">
import { fmt, useCycle, type Clock } from './cycle'
const props=defineProps<{region:string;start:string;end:string;query:string}>()
const emit=defineEmits<{select:[quarter:string]}>()
type History = {
  rows:(Clock & {quarter:string;visible_at:string|null;first_phase:string;revised:boolean})[]
  turns:{quarter:string;direction:string;confirmed_period:string|null;confirmed_at:string|null}[]
  backtest:{n:number;hits:number;baseline:number;false_positive:number;missed:number}
}
const {data,error,retry}=useCycle<History>(()=>`cycle-history/${props.region}?start=${props.start}&end=${props.end}&${props.query}`)
</script>

<template>
  <h3>历史周期与拐点</h3>
  <p v-if="error">{{ error }} <button @click="retry++">重试</button></p>
  <template v-else-if="data">
    <p>增长动能反向后，下一季同向才确认。点击季度查看当期输入。</p>
    <div class="strip">
      <button v-for="r in data.rows" :key="r.quarter" :data-phase="r.phase" @click="emit('select',r.quarter)">
        {{ r.quarter }}<br>{{ r.phase }}
      </button>
    </div>
    <p v-for="t in data.turns" :key="t.quarter">{{ t.quarter }} {{ t.direction }} ·
      {{ t.confirmed_period ? `${t.confirmed_period} 确认` : '未确认' }} {{ t.confirmed_at || '' }}</p>
    <details><summary>初次可知与修订对照</summary>
      <p v-for="r in data.rows" :key="r.quarter">{{ r.quarter }} · {{ r.visible_at ? `${r.visible_at} ${r.first_phase}` : '无完整发布版本' }} {{ r.revised?'· 象限已变化':'' }}</p>
    </details>
    <h3>历史时点回测</h3>
    <p v-if="data.backtest.n">领先指数方向命中 {{ data.backtest.hits }}/{{ data.backtest.n }} · 方向延续基准 {{ fmt(data.backtest.baseline*100,'%') }} · 误报 {{ data.backtest.false_positive }} · 漏报 {{ data.backtest.missed }}</p>
    <p v-else>不可回测：缺少连续且可核验的历史发布版本或领先信号。最新修订值不代替当时数据。</p>
  </template>
  <p v-else>正在核对历史发布版本…</p>
</template>

<style scoped>
.strip{display:flex;overflow:auto;gap:5px;padding-bottom:10px}
.strip button{flex:none;background:#eef2f3}
[data-phase=复苏]{background:#dcf3eb!important}
[data-phase=过热]{background:#ffebdf!important}
[data-phase=滞胀]{background:#f9efd0!important}
[data-phase=双降]{background:#e1edff!important}
</style>
