<script setup lang="ts">
import { ref, watch } from 'vue'
import type { Catalog, Metric, Study } from './metrics'
import FinancePanel from './FinancePanel.vue'

const props = defineProps<{ catalog:Catalog; study:Study; initial:string }>()
const emit = defineEmits<{ select:[code:string] }>()
const labels = {available:'有效观测', missing:'年度缺失', uncovered:'来源未覆盖',
  not_applicable:'不适用', not_synced:'尚未同步'}
type Coverage = Metric & {
  status:keyof typeof labels; first:string|null; last:string|null; count:number
  dataset:string; source_code:string; frequency:string
  selected_source?:string; fallback?:boolean
}
const region = ref(props.initial)
const latest = new Date().getFullYear()
const years = Array.from({length:latest-1999},(_,i)=>latest-i)
const retry = ref(0)
const failed = ref(false)
const data = ref<{ series:Coverage[]; sync_failed:boolean; synced_at:string|null }>()
watch([region,()=>props.study.year,retry],async (_,__,cleanup)=>{
  const ctrl = new AbortController()
  cleanup(()=>ctrl.abort())
  failed.value = false
  data.value = undefined
  try {
    const res = await fetch(`/api/v2/coverage/${region.value}/${props.study.year}`, {
      signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(15000)])
    })
    if (!res.ok) throw new Error('覆盖查询失败')
    const result = await res.json()
    if (result.synced_at !== props.catalog.synced_at) throw new Error('快照变化')
    if (!ctrl.signal.aborted) data.value = result
  } catch {
    if (!ctrl.signal.aborted) failed.value = true
  }
},{immediate:true})
</script>

<template>
  <section class="picker controls">
    <label>查询地区 <select v-model="region" @change="emit('select',region)">
      <option v-for="r in catalog.regions" :key="r.code" :value="r.code">{{ r.name }} · {{ r.code }}</option>
    </select></label>
    <label>研究年份 <select v-model="study.year">
      <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
    </select></label>
  </section>
  <FinancePanel :region="region" :year="study.year" />
  <section v-if="failed" role="alert">覆盖查询失败，请重试或刷新快照。<button @click="retry++">重试</button></section>
  <section v-else-if="!data" role="status">正在核对覆盖范围…</section>
  <section v-else class="research">
    <h2>来源序列 <small>{{ region }} · {{ study.year }} 年</small></h2>
    <aside v-if="data.sync_failed && !catalog.sync_failed">最近同步失败。以下为上次成功快照。</aside>
    <p>自 2000 年起统计。首末年之间可能有缺口。年度缺失表示其他年份有值；来源未覆盖表示采集期内没有有效值；不适用表示该口径不用于此地区。</p>
    <div class="scroll" tabindex="0">
      <table aria-label="数据覆盖情况">
        <thead><tr><th>指标 / 来源代码</th><th>研究年状态</th><th>起始年</th><th>截止年</th><th>有效年数</th><th>上游更新</th></tr></thead>
        <tbody><tr v-for="s in data.series" :key="s.indicator">
          <td><a :href="s.source" target="_blank" rel="noopener">{{ s.title }}</a>
            <p>{{ s.dataset }} · {{ s.source_code }} · {{ s.frequency === 'A' ? '年度' : s.frequency }}</p></td>
          <td>{{ labels[s.status] }}<p v-if="s.fallback">{{ s.selected_source }} 补位</p></td><td>{{ s.first ?? '—' }}</td><td>{{ s.last ?? '—' }}</td>
          <td>{{ s.count }}</td><td>{{ s.upstream_date ?? '未知' }}</td>
        </tr></tbody>
      </table>
    </div>
    <p v-if="data.synced_at">本地同步：{{ new Date(data.synced_at).toLocaleString('zh-CN') }}</p>
  </section>
</template>

<style scoped>
.scroll { max-height:65vh }
</style>
