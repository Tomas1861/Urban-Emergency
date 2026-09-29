<script setup>
import {computed,ref,watch,onUnmounted} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import {auth} from '../workbench/auth.js'
import http from '../api/client.js'
const props=defineProps({busy:Boolean,phase:String})
const route=useRoute(),router=useRouter(),tasks=ref([]),experiences=ref([]),loading=ref(false),error=ref('')
const activityId=computed(()=>String(route.query.activity||'')),activity=computed(()=>auth.user?.activities.find(a=>a.id===activityId.value))
const duties=computed(()=>new Set(activity.value?.duties||[])),canDispatch=computed(()=>duties.value.has('coordinator')),canReview=computed(()=>duties.value.has('reviewer'))
const statusNames={assigned:'待开始',in_progress:'执行中',submitted:'待验收',accepted:'已验收',exception:'异常待处理',returned:'退回补做',cancelled:'已取消',queued:'等待提炼',generating:'提炼中',generation_failed:'提炼失败',candidate:'候选待审核',published:'已发布',rejected:'已退回',revoked:'已撤回'}
const evidenceCount=computed(()=>tasks.value.reduce((n,t)=>n+(t.evidence?.length||0),0)),gaps=computed(()=>tasks.value.filter(t=>['exception','returned'].includes(t.status)))
let sequence=0
async function refresh(){const seq=++sequence;tasks.value=[];experiences.value=[];error.value='';loading.value=false;if(!activity.value)return;loading.value=true;try{const result=await Promise.all([http.get('/api/workbench/tasks',{params:{activity_id:activityId.value},silent:true}),http.get('/api/workbench/experiences',{params:{activity_id:activityId.value},silent:true})]);if(seq===sequence){tasks.value=result[0];experiences.value=result[1]}}catch(e){if(seq===sequence)error.value=e.response?.data?.message||e.message}finally{if(seq===sequence)loading.value=false}}
watch([activityId,()=>auth.user?.id],refresh,{immediate:true});onUnmounted(()=>{sequence++})
function work(section){router.push({path:'/workbench/'+section,query:{activity:activityId.value}})}
</script>
<template>
<section class="phase-feedback" v-if="activity">
<header><div><span>{{phase==='preparation'?'筹备之后，如何落实与复用':'处置之后，如何核验与改进'}}</span><h2>{{phase==='preparation'?'方案进入岗位，结果回到下一次准备。':'现场反馈更新判断，验收结果形成候选经验。'}}</h2></div><button class="btn small" :disabled="loading||busy" @click="refresh">刷新台账</button></header>
<p class="muted">{{activity.name}} · 以下为活动共享台账，当前任务未标注事前／事中阶段，不将全部记录认定为当前阶段成果。</p>
<p v-if="error" role="alert">读取失败：{{error}}。未显示统计，请重试。</p><p v-else-if="loading">正在读取授权记录…</p>
<template v-else>
<div class="feedback-columns"><section><h3>{{phase==='preparation'?'准备措施如何落实':'处置任务进展如何'}}</h3><p>{{phase==='preparation'?'岗位安排写入预案后，由调度人员分派实际任务；执行人员按 SOP 提交结果，独立人员验收。':'从事件方案进入岗位执行；通过结果、照片和异常反馈，判断哪些措施需要补充或修订。'}}</p><b>{{tasks.length}} 项可见任务 · {{evidenceCount}} 份照片</b><p v-if="!tasks.length" class="muted">暂无可见任务，尚不能据此评价措施效果。</p><article v-for="t in tasks.slice(0,3)" :key="t.id"><strong>{{t.title}}</strong><small>{{statusNames[t.status]||t.status}} · {{t.assignee||'责任人待核实'}}</small><p>验收条件：{{t.completion_criteria||'待填写'}}</p></article><button v-if="canDispatch" class="btn small" :disabled="busy" @click="work('dispatch')">分派与跟踪任务 →</button></section>
<section><h3>{{phase==='preparation'?'哪些事实仍需补证':'哪些反馈触发重新研判'}}</h3><p>异常或退回不代表处理完成。补充现场依据、核对结果后，再由有权人员验收；照片已上传也不等于结论已证实。</p><b>{{gaps.length}} 项异常或退回</b><p v-if="!gaps.length" class="muted">暂无可见异常或退回记录，不代表现场没有风险。</p><article v-for="t in gaps.slice(0,3)" :key="t.id"><strong>{{t.title}}</strong><p>{{t.result||'请在任务中查看补证或退回意见。'}}</p></article><button v-if="canReview" class="btn small" :disabled="busy" @click="work('reviews')">核验结果与依据 →</button></section>
<section><h3>{{phase==='preparation'?'哪些经验可供本次准备使用':'本次结果如何供后续任务使用'}}</h3><p>{{phase==='preparation'?'事前编制读取已审核的适用经验，仍需结合本次活动核对；准备任务验收后也可形成新的候选。':'任务验收后，Agent 自动提炼候选；经验审核人核对来源和适用范围后发布，供后续任务引用。'}}</p><b>{{experiences.filter(e=>e.status==='published').length}} 条可见已发布经验</b><p class="muted">候选仅对有权限者可见；撤回后不再供新任务采用，历史快照保留。</p><article v-for="e in experiences.slice(0,3)" :key="e.id"><strong>{{e.title}}</strong><small>{{statusNames[e.status]||e.status}} · 来源 {{e.work_id}}</small><p>适用范围：{{e.scope||'待审核'}}</p></article><button class="btn small" :disabled="busy" @click="work('experience')">查看来源与经验 →</button></section></div>
</template>
<footer>同一业务链：活动／事件 → 证据与判断 → 方案版本 → 岗位行动 → 验收 → 经审核的经验。<button class="text-btn" :disabled="busy" @click="router.push({path:'/showcase/ontology',query:{activity:activityId,view:'records'}})">追溯关联记录 →</button></footer>
<details><summary>当前实现边界</summary><p>以已有资料、任务和版本记录关联流程。摄像头／无人机接入、照片自动研判、动态 Agent 组装尚未实现；异常不会自动改写已批准方案，需有权人员核对修订。本页读取台账，不自动派发任务或发布经验。</p></details>
</section>
</template>
<style scoped>
.phase-feedback{margin-top:28px;padding:24px;background:#f4f7fa;border:1px solid #dce7ed;border-radius:14px}.phase-feedback header{display:flex;justify-content:space-between;gap:20px;align-items:center}.phase-feedback header span{font-size:12px;color:#388577}.phase-feedback h2{font-size:20px;margin:10px 0}.phase-feedback p{font-size:13px;line-height:1.8;color:#647785}.feedback-columns{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin:20px 0}.feedback-columns>section{padding:20px;background:white;border:1px solid #e2eaf0;border-radius:10px}.feedback-columns h3{font-size:16px;margin:0}.feedback-columns b{font-size:14px;color:#347a70}.feedback-columns article{padding:13px 0;border-bottom:1px solid #edf1f4;font-size:13px;overflow-wrap:anywhere}.feedback-columns small{display:block;margin-top:8px;color:#7e8f9c}.feedback-columns button{margin-top:16px}.phase-feedback footer{font-size:13px;line-height:2;color:#58717f}.phase-feedback summary{font-size:12px;color:#7a8e9b;margin-top:16px;cursor:pointer}@media(max-width:1000px){.feedback-columns{grid-template-columns:1fr}.phase-feedback header{flex-wrap:wrap}}
</style>
