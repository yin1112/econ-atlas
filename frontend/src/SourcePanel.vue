<script setup lang="ts">
import {computed,ref} from 'vue'
import {fmt,useCycle} from './cycle'

type Point = {indicator:string;title:string;period:string;value:number;unit:string;source:string;
  batch:string;url:string;economy:string;published_at?:string;basis?:{survey?:string}}
type Trade = Point & {chapter:string;partner:number;hs:string;flow:string;share:number|null}
type Result = {points:Point[];trade:Trade[];failed:string[];
  survey?:{hits:number;n:number;baseline_hits:number;baseline_n:number}}
const props=defineProps<{region:string;year:number;snapshot:string}>()
const open=ref(false)
const flow=ref('X')
const {data,error,retry}=useCycle<Result>(()=>open.value?
  `sources/${props.region}/${props.year}?snapshot_id=${props.snapshot}`:'')
const series=computed(()=>{
  const groups=new Map<string,Point[]>()
  for(const p of data.value?.points??[]){
    if(!groups.has(p.indicator)) groups.set(p.indicator,[])
    groups.get(p.indicator)!.push(p)
  }
  return [...groups.values()]
})
const partners:Record<number,string>={0:'全球',842:'美国',392:'日本',276:'德国',156:'中国'}
const chapters:Record<string,string>={TOTAL:'全部','27':'矿物燃料等','84':'机械等','85':'电气设备等','87':'车辆等'}
</script>

<template>
  <section aria-label="扩展数据" class="sources">
    <button :aria-expanded="open" @click="open=!open">景气、贸易与商品价格</button>
    <template v-if="open">
      <p v-if="error">{{ error }} <button @click="retry++">重试</button></p>
      <p v-else-if="!data">正在读取…</p>
      <template v-else>
        <h3>{{ year }} 年 · 各序列年内末次观测</h3>
        <p v-if="data.failed.length">最近同步失败，保留已有批次：{{ data.failed.join('、') }}</p>
        <p>展开核对原期和批次。全球商品为美元基准价；OECD CLI 与自算 LEI 分列。缺期不补值。</p>
        <p v-if="!data.points.some(p=>p.economy===region)">本国当年暂无扩展观测。</p>
        <details v-for="rows in series" :key="rows[0].indicator">
          <summary>{{ rows[0].economy==='WLD'?'全球 · ':'' }}{{ rows[0].title }} · {{ rows.at(-1)?.period }}
            <b>{{ fmt(rows.at(-1)!.value,rows[0].unit) }}</b> · {{ rows[0].source }}</summary>
          <p v-for="r in rows" :key="r.period">{{ r.period }} · {{ fmt(r.value,r.unit) }}
            <a :href="r.url" target="_blank" rel="noopener">{{ r.source }} {{ r.basis?.survey }} 原件</a>
            <small>{{ r.published_at??'发布时间未核实' }} · {{ r.batch }}</small>
          </p>
        </details>
        <p v-if="data.survey">截至所选调查年，日本短观下季景气方向命中 {{ data.survey.hits }}/{{ data.survey.n }}，
          方向延续基准 {{ data.survey.baseline_hits }}/{{ data.survey.baseline_n }}。排除持平和缺季，非 GDP 预测。</p>
        <h3>货物贸易 · {{ year }}</h3>
        <p v-if="!data.trade.length">当年暂无贸易明细。</p>
        <template v-else>
          <label>贸易流向 <select v-model="flow"><option value="X">出口</option><option value="M">进口</option></select></label>
          <p>仅列指定伙伴和商品章，份额分母为同版全球同向总额。各层级不可加总。</p>
          <div class="scroll"><table>
            <thead><tr><th>伙伴</th><th>HS 章</th><th>美元</th><th>份额</th></tr></thead>
            <tbody><tr v-for="r in data.trade.filter(p=>p.flow===flow)" :key="r.indicator">
              <td>{{ partners[r.partner]??r.partner }}</td><td>{{ r.hs }} · {{ chapters[r.chapter] }}</td>
              <td><a :href="r.url" :title="r.batch" target="_blank" rel="noopener">{{ fmt(r.value) }}</a></td><td>{{ fmt(r.share,'%') }}</td>
            </tr></tbody>
          </table></div>
        </template>
      </template>
    </template>
  </section>
</template>

<style scoped>
.sources {margin-block:1rem;overflow-wrap:anywhere;min-width:0}
details {padding:.65rem 0;border-bottom:1px solid #ccd8dc}
summary {cursor:pointer}
small {display:block}
</style>
