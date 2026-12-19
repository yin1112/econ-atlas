<script setup lang="ts">
import {computed,ref,watch} from 'vue'
import {fmt,useCycle,type CycleResult} from './cycle'
import type {Region,Study} from './metrics'
import CycleCompare from './CycleCompare.vue'
import CycleTimeline from './CycleTimeline.vue'
const props=defineProps<{study:Study;places:Region[];policy:string;snapshot:string;detail?:boolean}>()
const quarter=ref(4)
const expanded=ref(!!props.detail)
const cutoff=ref('')
const historical=ref(false)
const selected=computed(()=>`${props.study.year}-Q${quarter.value}`)
const query=computed(()=>historical.value?
  `mode=as_of&as_of=${encodeURIComponent(cutoff.value+':00Z')}`:'mode=latest')
const {data,error,retry}=useCycle<CycleResult>(()=>props.policy==='latest'||historical.value&&!cutoff.value?'':
  `cycle/${props.study.region}/${selected.value}?${query.value}${!historical.value&&props.snapshot?'&snapshot_id='+props.snapshot:''}`)
const locked=computed(()=>`${query.value}&snapshot_id=${data.value?.snapshot_id}`)
const names:Record<string,string>={LEI:'领先',CEI:'同步',LAG:'滞后'}
const labels:Record<string,string>={
  EU_STOCK:'Eurostat 产成品库存调查',ILO_UN:'ILOSTAT 15 岁以上失业率',
  GDP_YOY_Q:'实际 GDP 同比',CPI_YOY_M:'CPI 同比均值',INDPRO:'工业生产同比',
  CPILFESL:'核心 CPI 同比',M2SL:'M2 同比',POLICY_RATE:'季末政策利率',
  PRIVATE_NFC_CREDIT_GDP:'私人非金融信贷 / GDP',CREDIT_IMPULSE:'信用脉冲',
  INVENTORY_YOY:'实际库存同比',ISRATIO:'库存销售比',UNRATE:'平均失业率',
  HOUSE_INDEX:'实际住宅价格同比',HOUST:'住宅开工同比',USSTHPI:'住宅价格同比',
  PCECC96:'实际消费同比',RRSFS:'实际零售同比',AMTMNO:'制造业新订单同比',
  UNEMPLOYMENT_Q:'季度失业率',FINAL_CONSUMPTION_Q:'实际最终消费同比（含政府）',
  FINAL_CONSUMPTION_SA_Q:'季调实际最终消费同比（含政府）',
  CN_ORDERS:'制造业 PMI 新订单',CN_PURCHASES:'制造业 PMI 采购量',
  CN_STOCK:'制造业 PMI 产成品库存',CN_JOBS:'制造业 PMI 从业人员',
}
const focus=ref('')
watch([selected,()=>props.study.region,query],()=>focus.value='')
const evidence=computed(()=>data.value?.evidence??[])
const detail=useCycle<CycleResult>(()=>focus.value&&data.value?`cycle/${props.study.region}/${focus.value}?${locked.value}`:'')
</script>

<template>
  <section aria-label="经济周期分析" class="cycle">
    <div class="meta">
      <h2>经济周期分析 <small>{{ study.region }} · {{ selected }}</small></h2>
      <button v-if="!props.detail && policy!=='latest'" :aria-expanded="expanded" @click="expanded=!expanded">{{ expanded?'收起分析':'展开周期分析' }}</button>
    </div>
    <p v-if="policy==='latest'">各指标最新值可能不在同一季度。请选择指定年份或共同年份进行周期判断。</p>
    <template v-else>
      <div v-if="expanded" class="controls">
        <label>研究季度 <select v-model="quarter"><option v-for="q in 4" :key="q" :value="q">第 {{ q }} 季度</option></select></label>
        <label>数据版本 <select v-model="historical"><option :value="false">最新修订重算</option><option :value="true">历史时点</option></select></label>
        <label v-if="historical">截止时间（UTC）<input type="datetime-local" v-model="cutoff"></label>
      </div>
      <p v-if="historical && cutoff">历史时点 · {{ cutoff }} UTC</p>
      <p v-if="historical&&!cutoff">请选择研究截止时间。</p>
      <p v-else-if="error" role="alert">{{ error }} <button @click="retry++">重试</button></p>
      <template v-else-if="data">
        <div v-if="expanded" class="facts">
          <div><small>增长与通胀动能象限</small><strong>{{ data.clock.phase }}</strong><small>{{ data.reliability }} · 实验规则</small></div>
          <div><small>实际 GDP 同比</small><strong>{{ fmt(data.clock.growth,'%') }}</strong><small>较上季 {{ fmt(data.clock.momentum,' 个百分点') }}</small></div>
          <div><small>季度 CPI 同比均值</small><strong>{{ fmt(data.clock.inflation,'%') }}</strong><small>较上季 {{ fmt(data.clock.pressure,' 个百分点') }}</small></div>
        </div>
        <b v-else>{{ data.clock.phase }} · {{ data.reliability }} · 实验规则</b>
        <p v-if="data.gaps.length">缺少完整证据：{{ data.gaps.join('、') }}。检查相邻两季及来源发布版本。</p>
        <small>{{ data.basis }}。象限只描述增长和通胀的变化方向，不能单独认定衰退或物价高企。</small>
        <template v-if="expanded">
          <h3>周期时钟 · 增长动能 × 通胀变化</h3>
          <div class="clock">
            <div v-for="(phase,i) in ['复苏','过热','双降','滞胀']" :key="phase" :class="{active:data.clock.phase===phase}">
              <b>{{ phase }}</b><br>增长{{ i<2?'↑':'↓' }} · 通胀{{ i%2?'↑':'↓' }}
            </div>
          </div>
          <h3>景气指数 · 过去 20 季标准化</h3>
          <div class="facts"><div v-for="(s,key) in data.indices" :key="key">
            <small>{{ names[key] }} · {{ key }}</small><strong>{{ fmt(s.value) }}</strong>
            <small>权重覆盖 {{ fmt(100*s.coverage,'%') }}</small>
            <small v-for="(p,k) in s.inputs" :key="k">{{ labels[k]||k }} · 贡献 {{ fmt(p.contribution) }} · 历史分位 {{ fmt(p.percentile,'%') }}</small>
            <small v-if="s.gaps.length">缺口 {{ s.gaps.map(k=>labels[k]||k).join('、') }}</small>
          </div></div>
          <h3>八维证据 · 与增长动能对照</h3>
          <small v-if="study.region==='CHN'">制造业 PMI 是扩散指数，50% 为分界线。从业人员指数不代表全国失业率，库存指数不代表实际库存水平。</small>
          <p>同向：{{ data.support?.join('、')||'暂无' }} · 反向：{{ data.conflicts?.join('、')||'暂无' }}</p>
          <div class="facts"><div v-for="(d,key) in data.dimensions" :key="key">
            <b>{{ key }}</b>
            <template v-if="d"><p>{{ labels[d.indicator]||d.indicator }} · {{ fmt(d.value,d.indicator==='ISRATIO'?'':d.indicator==='EU_STOCK'?' 余额点':d.indicator==='CREDIT_IMPULSE'?' 个百分点':'%') }}</p>
              <small v-if="key==='库存'">{{ d.phase||'缺少库存水平，无法判断补库或去库' }}</small>
              <small v-if="d.indicator==='CREDIT_IMPULSE'">私人非金融部门融资流量占 GDP 比重的同比变化</small>
              <small>较上季 {{ fmt(d.delta,d.indicator==='ISRATIO'?'':d.indicator==='EU_STOCK'?' 点':' 个百分点') }}</small></template>
            <p v-else>证据不足</p>
          </div></div>
          <details>
            <summary>计算方法与原始证据（{{ evidence.length }}）</summary>
            <p>{{ historical&&study.region==='CHN'?'实际 GDP 同比取国家统计局当季初步核算值':'实际 GDP 同比 =（本季实际值 ÷ 去年同季 − 1）× 100%' }}；CPI 为三个月同比均值。两项均减去上季读数。模型 {{ data.model_version }} · 快照 {{ data.snapshot_id }}</p>
            <p v-for="p in evidence" :key="p.indicator+p.period">
              {{ p.period }} · {{ p.title||p.indicator }} {{ fmt(p.value) }} {{ p.unit }}
              <a :href="p.url" target="_blank" rel="noopener">{{ p.source }}</a> ·
              <a :href="`/api/v2/lineage/${p.indicator}/${study.region}/${p.period}?batch=${p.batch}&${locked}`" target="_blank" rel="noopener">原始记录</a>
            </p>
          </details>
          <CycleTimeline :region="study.region" :start="`${Math.min(study.year,study.base)}-Q1`" :end="selected" :query="locked" @select="focus=$event" />
          <aside v-if="focus">
            <h3>{{ focus }} · 当季证据</h3>
            <p v-if="detail.error.value">{{ detail.error.value }}</p>
            <template v-if="detail.data.value">
              <b>{{ detail.data.value.clock.phase }}</b>
              <p v-for="p in detail.data.value.evidence.filter(p=>['GDP_REAL_Q','GDP_REAL_SA_Q','CPI_YOY_M','CN_GDP_YOY','CN_CPI_YOY','ARCH_GDPC1','ARCH_CPIAUCNS'].includes(p.indicator))" :key="p.indicator+p.period">
                {{ p.title }} · {{ p.period }} · {{ fmt(p.value) }} {{ p.unit }} <a :href="p.url" target="_blank" rel="noopener">{{ p.source }}</a>
              </p>
            </template>
            <button @click="focus=''">关闭证据</button>
          </aside>
          <CycleCompare :key="study.region+study.reference" :reference="study.reference" :region="study.region" :places="places" :quarter="selected" :query="locked" />
        </template>
      </template>
      <p v-else>正在核对周期证据…</p>
    </template>
  </section>
</template>

<style scoped>
.cycle{overflow-wrap:anywhere;min-width:0}
.cycle h3{margin:24px 0 8px}
.cycle small{display:block}
.cycle summary{cursor:pointer;color:#007565}
.clock{display:grid;grid-template-columns:1fr 1fr;gap:4px;max-width:510px}
.clock div{text-align:center;background:#eef5f6;border-radius:9px;padding:14px 4px;font-size:13px}
.clock .active{background:#007564;color:white}
.clock b{font-size:17px}
.controls{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}
input{max-width:100%}
</style>
