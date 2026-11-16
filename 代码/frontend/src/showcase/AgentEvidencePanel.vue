<script setup>
import {computed, ref, watch, onUnmounted} from 'vue'
import {useRoute, useRouter} from 'vue-router'
import http from '../api/client.js'
import Icon from './Icon.vue'
import RiskValidationPanel from './RiskValidationPanel.vue'
import AgentComparisonPanel from './AgentComparisonPanel.vue'
import TeachingEffectPanel from './TeachingEffectPanel.vue'
import {comparisonGroups} from './labComparison.js'
const validation=ref(null)
function openValidation(section,context){validation.value?.open(section,context)}
const route=useRoute(), router=useRouter()
const scope=computed(()=>route.query.scope==='teaching'?'teaching':'business')
const activities=ref([]), listLoading=ref(false), listError=ref('')
const data=ref(null), loading=ref(false), error=ref(''), runId=ref(''), runScope=ref('business')
const activity=computed(()=>activities.value.find(a=>a.id===route.query.activity)||null)
const runs=computed(()=>(data.value?.runs||[]).filter(r=>runScope.value==='all'||(runScope.value==='test'?!!r.case_id:!r.case_id)))
const run=computed(()=>runs.value.find(r=>r.id===runId.value)||null)
const reviewed=computed(()=>(data.value?.submissions||[]).filter(s=>s.review).length)
const sources=computed(()=>Array.isArray(run.value?.context?.sources)?run.value.context.sources:[])
let listSequence=0, sequence=0
async function loadActivities(){
  const n=++listSequence;activities.value=[];listError.value='';listLoading.value=true
  try{const result=await http.get('/api/workbench/activity-center',{params:{scope:scope.value}});if(n===listSequence)activities.value=result}
  catch(e){if(n===listSequence)listError.value=e.response?.data?.message||e.message}
  finally{if(n===listSequence)listLoading.value=false}
}
async function load(){
  const n=++sequence, id=activity.value?.id;data.value=null;runId.value='';error.value='';loading.value=false
  if(!id)return
  loading.value=true
  try{const result=await http.get(`/api/activities/${encodeURIComponent(id)}/risk-validation`);if(n===sequence)data.value=result}
  catch(e){if(n===sequence)error.value=e.response?.data?.message||e.message}
  finally{if(n===sequence)loading.value=false}
}
function changeScope(value){router.replace({query:{view:'compare',scope:value}})}
function selectActivity(e){router.replace({query:{...route.query,view:'compare',scope:scope.value,activity:e.target.value||undefined}})}
watch(scope,loadActivities,{immediate:true})
watch(()=>activity.value?.id,()=>{runScope.value='business';load()})
watch(runs,rows=>{if(!rows.some(r=>r.id===runId.value))runId.value=rows[0]?.id||''})
onUnmounted(()=>{listSequence++;sequence++})
const status={success:'调用成功',failed:'调用失败',pending:'处理中'}
function formatTime(value){if(!value)return '时间未记录';const normalized=/[zZ]$|[+-]\d\d:\d\d$/.test(value)?value:value+'Z';const date=new Date(normalized);return Number.isNaN(+date)?value:date.toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false})}
</script>
<template>
<div class="al-evidence">
  <section class="panel al-evidence-heading"><div><span class="al-kicker">辅助效果对照</span><h2>用成果说明价值，用依据解释差异</h2><p>先看三种辅助条件下的风险预案成果，再回到课堂观察每名学生的判断与改进。</p></div><div class="al-scope" aria-label="记录范围"><button :class="{active:scope==='business'}" :aria-pressed="scope==='business'" @click="changeScope('business')">业务活动</button><button :class="{active:scope==='teaching'}" :aria-pressed="scope==='teaching'" @click="changeScope('teaching')">教学课堂</button></div></section>
  <div class="al-context"><label>关联{{scope==='teaching'?'课堂':'活动'}}<select :aria-label="scope==='teaching'?'关联课堂':'关联活动'" :value="activity?.id||''" :disabled="listLoading" @change="selectActivity"><option value="">{{listLoading?'正在读取…':'请选择已授权活动'}}</option><option v-for="a in activities" :key="a.id" :value="a.id">{{a.name}}</option></select></label><button class="btn" :disabled="loading||listLoading" @click="listError?loadActivities():load()"><Icon name="Refresh" :size="16"/>刷新记录</button></div>
  <p v-if="listError" class="al-error" role="alert">活动列表读取失败：{{listError}}</p>
  <div v-else-if="!listLoading&&!activity" class="panel al-empty"><Icon name="Document" :size="32"/><h3>{{activities.length?'选择一个活动，查看它的证据链':'当前范围暂无可选活动'}}</h3><p v-if="route.query.activity">链接中的活动不在当前列表，请核对业务／教学范围及授权。</p><p v-else>展示示例不会混入此处；没有运行或评价时，会明确显示尚无记录。</p><router-link class="btn" :to="{path:'/showcase/activities',query:scope==='teaching'?{view:'teaching'}:{}}">前往活动中心</router-link></div>
  <p v-if="loading" class="al-loading" role="status">正在读取本活动的执行依据…</p>
  <p v-if="error" class="al-error" role="alert">记录读取失败，当前证据状态未知：{{error}}</p>
  <template v-if="data&&activity">
    <div class="al-evidence-metrics"><article><small>固定测试案例</small><b>{{data.cases.length}}<span>个</span></b><p>合成材料，用于可重复对照</p></article><article><small>已冻结对照成果</small><b>{{data.submissions.length}}<span>份</span></b><p>人工、普通模型与小智分别登记</p></article><article><small>已独立评价</small><b>{{reviewed}}<span>份</span></b><p>由另一位有权限的人员评价</p></article><article><small>完整三组配对</small><b>{{comparisonGroups(data.submissions).filter(g=>g.complete).length}}<span>组</span></b><p>同案例、同批次且均已评价</p></article></div>
    <AgentComparisonPanel :data="data" @open="openValidation"/>
    <RiskValidationPanel ref="validation" :key="activity.id" :activity-id="activity.id" hide-entry @updated="load"/>
    <details class="al-run-archive"><summary>核对运行依据 · 来源、模型初稿与检查结果</summary>
    <div class="al-live-grid">
      <section class="panel al-run-card"><div class="panel-heading"><h2>查看一次实际调用</h2><span class="tag teal">已保存记录</span></div>
        <div class="al-run-body"><div class="al-run-controls"><label>调用类型<select v-model="runScope" aria-label="调用类型"><option value="business">活动编制</option><option value="test">合成测试</option><option value="all">全部尝试</option></select></label><label v-if="runs.length">调用记录<select v-model="runId" aria-label="调用记录"><option v-for="r in runs" :key="r.id" :value="r.id">{{formatTime(r.created_at)}} · {{status[r.status]||r.status}} · {{r.case_id||'活动编制'}} · {{r.id.slice(-6)}}</option></select></label></div>
        <p class="al-small">最近100次尝试中筛选；重试也是独立记录，调用成功不等于成果已审核。</p>
        <div v-if="!run" class="al-empty"><h3>尚无{{runScope==='test'?'合成测试':runScope==='business'?'活动编制':'调用'}}记录</h3><p>可以进入决策中心编制，或打开下方验证入口运行固定案例。浏览本页不会自动调用模型。</p></div>
        <template v-else><div class="al-run-meta"><span class="tag" :class="run.status==='success'?'teal':'orange'">{{status[run.status]||run.status}}</span><span>{{run.case_id?'合成案例 '+run.case_id:'活动资料编制'}}</span><b>{{run.model||'模型未记录'}}</b><small>{{run.prompt_version||'版本未记录'}}</small></div>
          <p class="al-id">{{run.id}}</p><p v-if="run.error" class="al-error">{{run.error}}</p><p v-if="run.legacy" class="al-warning">历史调用未保存完整资料快照，不能追认为完整证据链。</p>
          <details :key="run.id+'-input'"><summary><Icon name="Collection" :size="17"/>输入依据 <span>{{sources.length}} 项来源</span></summary><p v-if="!sources.length">此调用未保存来源条目。</p><article v-for="(source,i) in sources" :key="source.id||i" class="al-source"><b>{{source.title||source.id||'来源材料'}}</b><small>{{source.kind}} · {{source.id}}</small><pre>{{typeof source.content==='string'?source.content:JSON.stringify(source.content,null,2)}}</pre></article><details><summary>完整资料快照与指纹</summary><p class="al-id">{{run.context_digest||'未记录'}}</p><pre>{{JSON.stringify(run.context,null,2)}}</pre></details></details>
          <details :key="run.id+'-output'"><summary><Icon name="Document" :size="17"/>模型初稿 <span>{{run.output?'有保存':'无成果'}}</span></summary><pre v-if="run.output">{{JSON.stringify(run.output,null,2)}}</pre><p v-else>本次没有可展示的结构化成果。</p><p v-for="v in run.saved_versions" :key="v.id">V{{v.number}} · {{v.relation}}</p></details>
          <details :key="run.id+'-checks'" open><summary><Icon name="DocumentChecked" :size="17"/>输出检查 <span>规则辅助</span></summary><p v-if="!run.checks.length">本次没有可用检查结果，不能视为检查通过。</p><p v-for="(check,i) in run.checks" :key="i" class="al-check" :class="{failed:!check.passed}"><Icon :name="check.passed?'CircleCheck':'Warning'" :size="16"/><span><b>{{check.name}}</b> · {{check.detail}}</span><small>{{check.passed?'通过':'需核对'}}</small></p><p class="al-small">这些检查针对当次模型初稿，不能代替对人工修改后版本的审核。</p></details>
        </template></div>
      </section>
      <aside class="panel al-evaluation-card"><span class="al-kicker">真正需要回答的问题</span><h2>是否可靠？是否有帮助？</h2><ol><li><b>同材料</b><span>人工独立、普通模型和小智使用同一案例。</span></li><li><b>留成果</b><span>冻结实际输出，登记阅读、修改和交付的总用时。</span></li><li><b>独立评价</b><span>核对依据支持、要点覆盖、严重错误与可执行性。</span></li><li><b>成组比较</b><span>完整配对后再看差异，不用调用次数或接口耗时代替效果。</span></li></ol><p class="al-warning">{{data.note}}</p><button class="btn" @click="openValidation('contract')">任务约定与验证记录</button><router-link class="btn" :to="{path:'/showcase/decision',query:{activity:activity.id,phase:'preparation'}}">前往本活动编制 <Icon name="TopRight" :size="15"/></router-link><p class="al-small">当前完整对照评价覆盖风险预案 Agent，其他能力仍在各自业务页面核对成果与依据。</p></aside>
    </div>
    </details>
  </template>
  <TeachingEffectPanel v-if="activity?.class_id" :key="activity.class_id" :class-id="activity.class_id"/>
  <section v-else-if="activity" class="al-foundation"><Icon name="School" :size="22"/><div><b>把效果验证接回教学实践</b><p>切换“教学课堂”，查看已分岗学生的初稿、建议、修订理由和教师评价。业务活动与课堂成果分开保存。</p></div><button class="btn" @click="changeScope('teaching')">选择教学课堂</button></section>
</div>
</template>
<style scoped src="./agent-lab.css"></style>
