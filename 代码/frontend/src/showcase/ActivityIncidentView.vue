<script setup>
import {ref,watch} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import {getActivity} from '../api/activities.js'
import {listEvents} from '../api/events.js'
import {fetchPreparationVersions} from './riskAgent.js'
import {eventEntry,eventStage,incidentStages,canReviewEvent} from './incidentWorkflow.js'
import StatusChip from '../components/StatusChip.vue'
import AssistantPanel from '../workbench/AssistantPanel.vue'
import XiaozhiMark from '../components/XiaozhiMark.vue'
import http from '../api/client.js'
const route=useRoute(),router=useRouter(),activity=ref(null),events=ref([]),preparation=ref(null),error=ref(''),loading=ref(false)
const assistanceItems=ref([]),assistanceError=ref(false),selectedEvent=ref(null)
let sequence=0
async function load(){
 const id=route.query.activity,current=++sequence;activity.value=null;events.value=[];preparation.value=null;assistanceItems.value=[];assistanceError.value=false;selectedEvent.value=null
 if(!id||id==='demo')return
 loading.value=true;error.value=''
 try{const [a,e,v]=await Promise.all([getActivity(id),listEvents(id),fetchPreparationVersions(id)])
 if(current===sequence){activity.value=a;events.value=e;preparation.value=v.find(row=>row.approval)}
 try{const inbox=await http.get(`/api/activities/${id}/assistance`,{silent:true});if(current===sequence)assistanceItems.value=inbox.items}catch{if(current===sequence)assistanceError.value=true}}
 catch(e){if(current===sequence)error.value=e.response?.data?.message||e.message}
 finally{if(current===sequence)loading.value=false}
}
watch(()=>route.query.activity,load,{immediate:true})
function assistanceSummary(e){if(assistanceError.value)return '协助记录暂不可用';const rows=assistanceItems.value.filter(x=>x.event_id===e.id);const actions=rows.filter(x=>x.can_handle).length;return rows.length?`与你相关 ${rows.length} 项 · 需要你处理 ${actions} 项`:'暂无已关联协助事项'}
function stageLabel(e){return incidentStages.find(s=>s.name===eventStage(e.status))?.label||'事件核查'}
function visit(e,name){router.push({name,params:{id:e.id},query:{activity:activity.value.id}})}
</script>
<template>
<section class="incident-hub">
 <header><div><small>ACTIVITY · INCIDENT RESPONSE</small><h2>{{activity?.name||'活动'}} · 事中处置</h2><p>以事件组织研判，以岗位落实执行，审核与验收分别留痕。</p></div><div class="incident-actions"><button class="btn" :disabled="loading" @click="load">刷新事件</button><button class="btn primary" :disabled="loading||!activity" @click="router.push({name:'event-new',query:{activityId:activity.id,activity:activity.id}})">记录突发事件</button></div></header>
 <p v-if="loading" class="incident-message">正在读取活动与处置记录…</p><p v-else-if="error" class="incident-message" role="alert">{{error}}</p>
 <template v-else-if="activity">
 <div class="incident-preparation"><div><b>{{preparation?'已有事前方案可供引用':'事前方案待编制与审核'}}</b><p>{{preparation?`已确认 V${preparation.number} · 确认人 ${preparation.approval.name}。事件检索可引用，具体适用性仍需核对。`:'可以先登记现场事件；事前资料不足须明确保留，不据此认定现场安全。'}}</p></div><router-link :to="{path:'/showcase/decision',query:{activity:activity.id,phase:'preparation'}}">{{preparation?'查看事前方案':'进入事前筹备'}} →</router-link></div>
 <div class="incident-guide"><div><b>01 事实与依据</b><p>登记现场、核查未知、检索资料。</p></div><div><b>02 方案与审核</b><p>小智起草，人工修改并独立审核。</p></div><div><b>03 岗位与验收</b><p>调度到人，执行反馈，独立验收。</p></div><div><b>04 复盘与经验</b><p>回看记录，提炼候选，专人发布。</p></div></div>
 <div class="incident-list-heading"><h3>本活动突发事件 <span>{{events.length}}</span></h3><span>按当前状态进入下一步</span></div>
 <article v-for="event in events" :key="event.id" class="incident-event"><div class="incident-event-heading"><h3>{{event.event_name||'待核查事件'}}</h3><StatusChip :status="event.status"/></div><div class="incident-facts"><span><small>发生时间</small>{{event.occurred_at?new Date(event.occurred_at).toLocaleString('zh-CN'):'时间待核实'}}</span><span><small>地点</small>{{event.location||'地点待核实'}}</span><span><small>影响</small>{{event.current_impact||'影响待核实'}}</span><span><small>当前环节</small>{{stageLabel(event)}}</span></div><button class="event-assistance" @click="selectedEvent=event"><XiaozhiMark :size="22"/><span>小智协助 · {{assistanceSummary(event)}}</span><span>查看 →</span></button><div class="incident-actions"><button class="btn primary" @click="router.push(eventEntry({...event,activity_id:activity.id}))">进入{{stageLabel(event)}} →</button><button class="btn" @click="visit(event,'execution-panel')">查看执行记录</button><button class="btn" :disabled="!canReviewEvent(event.status)" :title="canReviewEvent(event.status)?'进入事件复盘报告':'事件结束后编制复盘报告'" @click="visit(event,'report-editor')">事件复盘报告</button></div></article>
 <div v-if="!events.length" class="incident-message">尚无事件记录。发生异常时，先登记时间、位置、来源和待核问题。</div>
 <footer><router-link :to="{path:'/showcase/activities',query:{activity:activity.id}}">活动资料与场地 →</router-link><router-link :to="{path:'/workbench/dispatch',query:{activity:activity.id}}">岗位协同调度 →</router-link><router-link :to="{path:'/showcase/decision',query:{activity:activity.id,phase:'experience'}}">活动整体复盘 →</router-link></footer>
 </template>
<el-drawer :model-value="!!selectedEvent" @update:model-value="v=>{if(!v)selectedEvent=null}" title="小智协助 · 当前事件" size="min(620px, 95vw)" append-to-body destroy-on-close><AssistantPanel v-if="selectedEvent&&activity" :activity-id="activity.id" :event-id="selectedEvent.id"/></el-drawer>
</section>
</template>
<style scoped>
.event-assistance{display:flex;width:100%;gap:9px;align-items:center;background:#f4f8f7;border:1px solid #e0eae5;border-radius:7px;color:#48776c;padding:10px 12px;margin-bottom:14px;cursor:pointer;text-align:left;font-size:12px}.event-assistance>span:last-child{margin-left:auto;white-space:nowrap}

.incident-hub{margin-top:20px;color:#263e4b}.incident-hub header{display:flex;align-items:center;justify-content:space-between;gap:18px;margin-bottom:20px}.incident-hub header small{font-size:10px;letter-spacing:1.8px;color:#6c928a}.incident-hub h2{font-size:21px;margin:8px 0}.incident-hub p{font-size:12px;color:#78909b;line-height:1.8;margin:6px 0}.incident-actions{display:flex;gap:8px;flex-wrap:wrap}.incident-preparation{display:flex;justify-content:space-between;align-items:center;gap:20px;padding:18px 20px;border:1px solid #dce8e5;background:#eef6f3;border-radius:10px}.incident-preparation b{font-size:13px;color:#397b6c}.incident-hub a{font-size:12px;color:#367f71;text-decoration:none;white-space:nowrap}.incident-guide{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:18px 0 25px}.incident-guide>div{padding:13px 15px;background:white;border:1px solid #e2eaf0;border-radius:9px}.incident-guide b{font-size:12px;color:#486978}.incident-guide p{font-size:11px}.incident-list-heading,.incident-event-heading{display:flex;align-items:center;justify-content:space-between;gap:15px}.incident-list-heading h3,.incident-event h3{font-size:15px;margin:0}.incident-list-heading{margin-bottom:12px}.incident-list-heading span{font-size:11px;color:#79929e}.incident-event{background:white;border:1px solid #dee8ed;border-radius:12px;padding:20px;margin-bottom:12px}.incident-facts{display:grid;grid-template-columns:1fr 2fr 1fr;gap:20px;padding:18px 0;font-size:12px;line-height:1.7}.incident-facts small{display:block;font-size:10px;color:#859aa5;margin-bottom:4px}.incident-message{padding:24px;background:#fff;border:1px dashed #cedde4;border-radius:10px}.incident-hub footer{display:flex;gap:22px;flex-wrap:wrap;margin-top:22px}.incident-hub :deep(.status-chip){font-size:11px;color:#487c6e;background:#edf5f1;padding:5px 10px;border-radius:20px}@media(max-width:800px){.incident-hub header{align-items:flex-start;flex-direction:column}.incident-guide{grid-template-columns:1fr 1fr}.incident-facts{grid-template-columns:1fr 1fr}.incident-preparation{align-items:flex-start;flex-direction:column}}@media(max-width:480px){.incident-guide,.incident-facts{grid-template-columns:1fr}.incident-event{padding:16px}}
</style>
