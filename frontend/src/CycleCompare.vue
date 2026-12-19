<script setup lang="ts">
import { ref } from 'vue'
import { fmt, useCycle, type Clock } from './cycle'
import type { Region } from './metrics'
const props=defineProps<{region:string;reference:string;places:Region[];quarter:string;query:string}>()
const options=props.places.filter(r=>r.code!==props.region)
const initial=options.find(r=>r.code===props.reference)??options[0]
const peers=ref<string[]>(initial?[initial.code]:[])
const {data,error,retry}=useCycle<{rows:{economy:string;clock:Clock;gaps:string[];cli:number|null}[]}>(()=>peers.value.length?
  `cycle-compare?economies=${[props.region,...peers.value].join(',')}&quarter=${props.quarter}&${props.query}`:'')
</script>

<template>
  <h3>同季比较 · {{ quarter }}</h3>
  <div class="chips">
    <label v-for="p in places.filter(p=>p.code!==region)" :key="p.code">
      <input type="checkbox" v-model="peers" :value="p.code" :disabled="peers.length>=4&&!peers.includes(p.code)"> {{ p.name }}
    </label>
  </div>
  <p v-if="error">{{ error }} <button @click="retry++">重试</button></p>
  <div v-if="data" class="scroll">
    <table><thead><tr><th>经济体</th><th>动能象限</th><th>增长变化</th><th>通胀变化</th><th>OECD CLI 季均</th></tr></thead>
      <tbody><tr v-for="r in data.rows" :key="r.economy">
        <td>{{ places.find(p=>p.code===r.economy)?.name }}</td><td>{{ r.clock.phase }}<small v-if="r.gaps.length"> · {{ r.gaps.join('、') }}</small></td>
        <td>{{ fmt(r.clock.momentum,' 个百分点') }}</td><td>{{ fmt(r.clock.pressure,' 个百分点') }}</td>
        <td>{{ fmt(r.cli) }}</td>
      </tr></tbody>
    </table>
  </div>
</template>
