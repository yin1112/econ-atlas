<script setup lang="ts">
import { computed } from 'vue'
import type { Catalog, Study } from './metrics'
const props=defineProps<{study:Study; catalog:Catalog; years:number[]; profile?:boolean}>()
const emit=defineEmits<{selectEconomy:[code:string];selectYear:[year:number]}>()
const countries=computed(()=>props.catalog.regions.filter(r=>r.parent && r.parent!=='WLD'))
const years=computed(()=>[...new Set([props.study.year,...props.years])].sort((a,b)=>b-a))
const earlier=computed(()=>years.value.filter(y=>y<props.study.year))
const policyName=computed(()=>props.study.policy==='latest'?'各指标最新值':'最新共同年份')
</script>

<template>
  <section class="picker controls study" aria-label="研究条件">
    <label>研究对象 <select :value="study.region" @change="emit('selectEconomy',($event.target as HTMLSelectElement).value)">
      <option v-for="r in countries" :key="r.code" :value="r.code">{{ r.name }} · {{ r.code }}</option>
    </select></label>
    <label>研究年份 <select :value="study.year" @change="emit('selectYear',Number(($event.target as HTMLSelectElement).value))">
      <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
    </select></label>
    <details v-if="profile">
      <summary>时间设置{{ study.policy==='fixed'?'':` · ${policyName}` }}</summary>
      <label>年份策略 <select v-model="study.policy">
        <option value="fixed">指定年份</option><option value="common">最新共同年份</option><option value="latest">各指标最新值</option>
      </select></label>
      <button @click="study.policy='fixed'">恢复指定年份</button>
    </details>
    <details>
      <summary>趋势设置 · {{ study.base }} 年起{{ profile && study.window!=='5'?` · ${study.window==='all'?'全部历史':study.window+' 年窗口'}`:'' }}</summary>
      <label v-if="earlier.length">趋势基期 <select v-model="study.base">
        <option v-for="y in earlier" :key="y" :value="y">{{ y }}</option>
      </select></label>
      <label v-if="profile">历史窗口 <select v-model="study.window">
        <option value="5">近 5 年</option><option value="10">近 10 年</option><option value="all">全部历史</option>
      </select></label>
      <button @click="study.base=earlier.includes(2015)?2015:earlier.at(-1)??study.year;study.window='5'">恢复趋势默认</button>
    </details>
    <details v-if="profile">
      <summary>比较设置 · {{ catalog.regions.find(r=>r.code===study.reference)?.name }}</summary>
      <label>参照对象 <select v-model="study.reference">
        <option v-for="r in catalog.regions" :key="r.code" :value="r.code">{{ r.name }}</option>
      </select></label>
      <button @click="study.reference='WLD'">恢复世界参照</button>
    </details>
  </section>
</template>
